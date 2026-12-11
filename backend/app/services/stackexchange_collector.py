"""
Stack Exchange & IBM TechQA Collector for AccessHire AI
Fetches genuine human-authored Q&A from official Stack Exchange API v2.3
and IBM TechQA (train split, Apache 2.0), strips HTML, assigns multi-role tags,
and saves raw backups + normalized `rag_corpus` JSONs.
"""

import gzip
import html
import json
import logging
import os
import re
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from app.core.config import settings
from app.schemas.dataset import DatasetQuestionSchema
from app.services.storage_provider import BaseStorageProvider, get_storage_provider

logger = logging.getLogger("accesshire.se_collector")

# CC BY-SA version cutoff timestamps (UTC)
CC_40_CUTOFF = 1525219200  # 2018-05-02 00:00:00 UTC
CC_30_CUTOFF = 1302220800  # 2011-04-08 00:00:00 UTC

# 10 Approved Stack Exchange Communities mapped to domains and job roles
SE_SITE_CONFIGS: List[Dict[str, Any]] = [
    {
        "site": "stackoverflow",
        "name": "Stack Overflow",
        "domain": "Software Engineering",
        "default_roles": ["Software Developer", "Backend Developer"],
        "tagged": "python;javascript;typescript;reactjs;sql;docker;kubernetes;algorithms",
        "pages": 3,
    },
    {
        "site": "softwareengineering",
        "name": "Software Engineering SE",
        "domain": "Software Engineering",
        "default_roles": ["Software Developer", "Backend Developer", "Systems Engineer"],
        "tagged": None,
        "pages": 2,
    },
    {
        "site": "dba",
        "name": "Database Administrators SE",
        "domain": "Databases & SQL",
        "default_roles": ["Backend Developer", "Data Analyst", "Data Scientist"],
        "tagged": None,
        "pages": 2,
    },
    {
        "site": "datascience",
        "name": "Data Science SE",
        "domain": "Data Science & Machine Learning",
        "default_roles": ["Data Scientist", "AI/ML Engineer", "Data Analyst"],
        "tagged": None,
        "pages": 2,
    },
    {
        "site": "stats",
        "name": "Cross Validated",
        "domain": "Statistics & Machine Learning",
        "default_roles": ["Data Scientist", "AI/ML Engineer", "Data Analyst"],
        "tagged": None,
        "pages": 2,
    },
    {
        "site": "ai",
        "name": "Artificial Intelligence SE",
        "domain": "Artificial Intelligence & Deep Learning",
        "default_roles": ["AI/ML Engineer", "Data Scientist"],
        "tagged": None,
        "pages": 2,
    },
    {
        "site": "security",
        "name": "Information Security SE",
        "domain": "Cybersecurity",
        "default_roles": ["Cybersecurity Engineer", "Systems Engineer"],
        "tagged": None,
        "pages": 2,
    },
    {
        "site": "serverfault",
        "name": "Server Fault",
        "domain": "Cloud & Infrastructure",
        "default_roles": ["Cloud/DevOps Engineer", "Systems Engineer", "Network Engineer"],
        "tagged": None,
        "pages": 2,
    },
    {
        "site": "unix",
        "name": "Unix & Linux SE",
        "domain": "Systems & Operating Systems",
        "default_roles": ["Systems Engineer", "Cloud/DevOps Engineer", "Cybersecurity Engineer"],
        "tagged": None,
        "pages": 2,
    },
    {
        "site": "networkengineering",
        "name": "Network Engineering SE",
        "domain": "Networking",
        "default_roles": ["Network Engineer", "Cloud/DevOps Engineer"],
        "tagged": None,
        "pages": 2,
    },
]

TAG_ROLE_MAP: Dict[str, List[str]] = {
    "javascript": ["Frontend Developer", "Software Developer"],
    "typescript": ["Frontend Developer", "Software Developer"],
    "reactjs": ["Frontend Developer"],
    "react": ["Frontend Developer"],
    "css": ["Frontend Developer"],
    "html": ["Frontend Developer"],
    "python": ["Software Developer", "Backend Developer", "Data Scientist", "AI/ML Engineer"],
    "sql": ["Backend Developer", "Data Analyst", "Data Scientist"],
    "postgresql": ["Backend Developer", "Data Analyst"],
    "mysql": ["Backend Developer", "Data Analyst"],
    "mongodb": ["Backend Developer"],
    "docker": ["Cloud/DevOps Engineer", "Backend Developer"],
    "kubernetes": ["Cloud/DevOps Engineer", "Systems Engineer"],
    "aws": ["Cloud/DevOps Engineer"],
    "linux": ["Systems Engineer", "Cloud/DevOps Engineer"],
    "bash": ["Systems Engineer", "Cloud/DevOps Engineer"],
    "networking": ["Network Engineer", "Systems Engineer"],
    "bgp": ["Network Engineer"],
    "tcp": ["Network Engineer", "Systems Engineer"],
    "cryptography": ["Cybersecurity Engineer"],
    "tls": ["Cybersecurity Engineer", "Network Engineer"],
    "owasp": ["Cybersecurity Engineer", "Backend Developer"],
    "machine-learning": ["AI/ML Engineer", "Data Scientist"],
    "deep-learning": ["AI/ML Engineer"],
    "neural-network": ["AI/ML Engineer"],
    "pandas": ["Data Analyst", "Data Scientist"],
    "statistics": ["Data Scientist", "Data Analyst"],
    "algorithms": ["Software Developer"],
}


def strip_html(raw_html: str) -> str:
    """Remove HTML tags and decode HTML entities cleanly."""
    if not raw_html:
        return ""
    text = re.sub(r"<pre><code>(.*?)</code></pre>", r"\n```\n\1\n```\n", raw_html, flags=re.DOTALL)
    text = re.sub(r"<code>(.*?)</code>", r"`\1`", text, flags=re.DOTALL)
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def get_se_license(creation_date: Optional[int]) -> str:
    """Determine exact Stack Exchange CC BY-SA license version from creation_date."""
    if not creation_date:
        return "CC BY-SA 4.0"
    if creation_date >= CC_40_CUTOFF:
        return "CC BY-SA 4.0"
    if creation_date >= CC_30_CUTOFF:
        return "CC BY-SA 3.0"
    return "CC BY-SA 2.5"


def infer_roles(tags: List[str], default_roles: List[str]) -> List[str]:
    """Assign one or more job-role tags based on post tags and site defaults."""
    roles = set(default_roles)
    for t in tags:
        if t.lower() in TAG_ROLE_MAP:
            roles.update(TAG_ROLE_MAP[t.lower()])
    return sorted(roles)


class StackExchangeCollector:
    """Collects, cleans, and normalizes authentic Q&A from Stack Exchange API v2.3."""

    def __init__(self, base_dir: Optional[str] = None):
        self.base_dir = base_dir or settings.DATASET_STORAGE_DIR
        self.storage: BaseStorageProvider = get_storage_provider(
            self.base_dir, settings.STORAGE_BACKEND
        )

    def _api_get(self, url: str) -> Dict[str, Any]:
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": "AccessHire-AI-Research/1.0",
                "Accept-Encoding": "gzip",
            },
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw_bytes = resp.read()
            if resp.headers.get("Content-Encoding") == "gzip" or raw_bytes[:2] == b"\x1f\x8b":
                raw_bytes = gzip.decompress(raw_bytes)
            return json.loads(raw_bytes.decode("utf-8"))

    def collect_site(self, cfg: Dict[str, Any]) -> Dict[str, Any]:
        site = cfg["site"]
        raw_path = os.path.join("raw", f"se_{site}_raw.json")
        processed_path = os.path.join("processed", f"se_{site}_rag.json")

        if self.storage.exists(raw_path):
            raw_bundle = self.storage.read_json(raw_path)
            if raw_bundle.get("questions"):
                logger.info("Raw data for %s already exists, reusing local backup.", site)
            else:
                raw_bundle = None
        else:
            raw_bundle = None

        if raw_bundle is None:
            questions_by_id: Dict[int, Dict[str, Any]] = {}
            tag_list = cfg["tagged"].split(";") if cfg.get("tagged") else [None]
            for single_tag in tag_list:
                for page in range(1, cfg["pages"] + 1):
                    params = {
                        "order": "desc",
                        "sort": "votes",
                        "site": site,
                        "pagesize": 100,
                        "page": page,
                        "filter": "withbody",
                    }
                    if single_tag:
                        params["tagged"] = single_tag
                    url = f"https://api.stackexchange.com/2.3/questions?{urllib.parse.urlencode(params)}"
                    try:
                        data = self._api_get(url)
                        for q in data.get("items", []):
                            if q.get("accepted_answer_id") and q.get("is_answered"):
                                questions_by_id[q["question_id"]] = q
                        if not data.get("has_more"):
                            break
                        backoff = data.get("backoff", 0)
                        time.sleep(max(0.5, backoff + 0.2))
                    except Exception as exc:
                        logger.warning("Failed fetching page %d (tag=%s) for %s: %s", page, single_tag, site, exc)
                        break

            questions: List[Dict[str, Any]] = list(questions_by_id.values())

            # Fetch accepted answers in batches of 100
            ans_ids = [str(q["accepted_answer_id"]) for q in questions if q.get("accepted_answer_id")]
            answers_map: Dict[int, Dict[str, Any]] = {}
            for i in range(0, len(ans_ids), 100):
                batch_ids = ";".join(ans_ids[i : i + 100])
                ans_url = (
                    f"https://api.stackexchange.com/2.3/answers/{batch_ids}"
                    f"?order=desc&sort=activity&site={site}&pagesize=100&filter=withbody"
                )
                try:
                    ans_data = self._api_get(ans_url)
                    for ans in ans_data.get("items", []):
                        answers_map[ans["answer_id"]] = ans
                    time.sleep(0.3)
                except Exception as exc:
                    logger.warning("Failed fetching answers batch for %s: %s", site, exc)

            raw_bundle = {"site": site, "questions": questions, "answers": answers_map}
            self.storage.write_json(raw_path, raw_bundle)

        # Normalize into DatasetQuestionSchema
        questions_raw = raw_bundle.get("questions", [])
        answers_map = raw_bundle.get("answers", {})
        normalized: List[Dict[str, Any]] = []
        seen_titles = set()
        removed = 0

        for q in questions_raw:
            title = html.unescape(q.get("title", "")).strip()
            body = strip_html(q.get("body", ""))
            ans_id = q.get("accepted_answer_id")
            ans_obj = answers_map.get(str(ans_id)) or answers_map.get(ans_id)
            ans_body = strip_html(ans_obj.get("body", "")) if ans_obj else ""

            if not title or not ans_body or title in seen_titles:
                removed += 1
                continue
            seen_titles.add(title)

            q_text = f"{title}\n\n{body}" if body else title
            tags = q.get("tags", [])
            roles = infer_roles(tags, cfg["default_roles"])
            score = q.get("score", 0)
            difficulty = "hard" if score >= 50 else ("medium" if score >= 15 else "easy")
            c_date = q.get("creation_date")
            license_str = get_se_license(c_date)
            author = (q.get("owner") or {}).get("display_name", "community_contributor")

            schema_obj = DatasetQuestionSchema(
                question_id=f"se_{site}_{q['question_id']}",
                question=q_text,
                answer_or_solution=ans_body,
                domain=cfg["domain"],
                topic=tags[0] if tags else cfg["domain"],
                difficulty=difficulty,
                question_type="conceptual_qa",
                source_dataset=cfg["name"],
                source_reference=q.get("link"),
                license=license_str,
                tags=sorted(set(tags + roles)),
                split="rag_corpus",
                context=None,
                extra_metadata={
                    "post_id": q["question_id"],
                    "author": author,
                    "creation_date": c_date,
                    "score": score,
                    "job_roles": roles,
                },
            )
            normalized.append(schema_obj.model_dump())

        self.storage.write_json(processed_path, normalized)
        return {
            "dataset": cfg["name"],
            "raw_count": len(questions_raw),
            "processed_count": len(normalized),
            "removed": removed,
        }

    def collect_all(self) -> List[Dict[str, Any]]:
        results = []
        for cfg in SE_SITE_CONFIGS:
            logger.info("Collecting %s...", cfg["name"])
            res = self.collect_site(cfg)
            results.append(res)
            logger.info(
                "%s: raw=%d, processed=%d, removed=%d",
                res["dataset"],
                res["raw_count"],
                res["processed_count"],
                res["removed"],
            )
        return results
