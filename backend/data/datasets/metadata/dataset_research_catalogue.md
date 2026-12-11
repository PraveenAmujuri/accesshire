# AccessHire AI – Comprehensive Real-World Dataset Research & Collection Audit

**Document Purpose:** Research, licensing audit, role-coverage analysis, and IEEE-reproducible collection methodology for expanding the **AccessHire AI** technical interview corpus.  
**Status:** Research & Audit Only (No new downloads, embeddings, or MongoDB writes executed).

---

## 1. Comprehensive Dataset Research Catalogue

| Dataset Name | Original Publisher | Official URL | Research Paper / DOI | Domain | Job Roles | Original Record Count | Question Count | Answer Availability | Data Origin | License | Commercial / LLM Usage | Download Method | Download Size | Quality Concerns | Recommendation |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **Stack Overflow** | Stack Exchange, Inc. / Community | https://stackoverflow.com / https://api.stackexchange.com | N/A | General Software, Web, Backend, Cloud | Software Eng, Frontend, Backend, DevOps, Systems | ~24M+ questions | ~24M+ | Yes (Accepted & voted answers) | Human-authored community Q&A | CC BY-SA 2.5 / 3.0 / 4.0 (date-dependent) | Permitted with Attribution + ShareAlike | Stack Exchange API / SEDE / Official Data Dump | Filtered API subset: ~50–200 MB | Duplicates, outdated answers; filter by `score >= 10` & `is_answered=true` | **Include** (Filtered) |
| **Software Engineering SE** | Stack Exchange, Inc. / Community | https://softwareengineering.stackexchange.com | N/A | Architecture, Design Patterns, SDLC | Software Eng, Backend, Systems | ~65k+ questions | ~65k+ | Yes | Human-authored community Q&A | CC BY-SA 2.5 / 3.0 / 4.0 | Permitted with Attribution + ShareAlike | Stack Exchange API / SEDE | Filtered: ~10–30 MB | Opinion-based threads; filter by accepted answer & score | **Include** (Filtered) |
| **Database Administrators SE** | Stack Exchange, Inc. / Community | https://dba.stackexchange.com | N/A | RDBMS, NoSQL, Indexing, Query Tuning | Backend, Data Analyst, Data Scientist | ~110k+ questions | ~110k+ | Yes | Human-authored community Q&A | CC BY-SA 3.0 / 4.0 | Permitted with Attribution + ShareAlike | Stack Exchange API / SEDE | Filtered: ~10–25 MB | Engine-specific syntax; tag by PostgreSQL/MySQL/MongoDB | **Include** (Filtered) |
| **Data Science SE** | Stack Exchange, Inc. / Community | https://datascience.stackexchange.com | N/A | ML Pipelines, Feature Eng, Evaluation | Data Scientist, AI/ML Eng, Data Analyst | ~38k+ questions | ~38k+ | Yes | Human-authored community Q&A | CC BY-SA 3.0 / 4.0 | Permitted with Attribution + ShareAlike | Stack Exchange API / SEDE | Filtered: ~5–15 MB | Beginner/homework questions; filter by `score >= 5` | **Include** (Filtered) |
| **Cross Validated (Stats SE)** | Stack Exchange, Inc. / Community | https://stats.stackexchange.com | N/A | Statistics, Probability, ML Theory | Data Scientist, AI/ML Eng, Data Analyst | ~210k+ questions | ~210k+ | Yes | Human-authored community Q&A | CC BY-SA 2.5 / 3.0 / 4.0 | Permitted with Attribution + ShareAlike | Stack Exchange API / SEDE | Filtered: ~10–25 MB | Heavy LaTeX math formatting | **Include** (Filtered) |
| **Artificial Intelligence SE** | Stack Exchange, Inc. / Community | https://ai.stackexchange.com | N/A | Deep Learning, NLP, RL, Search | AI/ML Engineer | ~15k+ questions | ~15k+ | Yes | Human-authored community Q&A | CC BY-SA 3.0 / 4.0 | Permitted with Attribution + ShareAlike | Stack Exchange API / SEDE | Filtered: ~5 MB | Smaller volume; some theoretical/philosophical Qs | **Include** (Filtered) |
| **Information Security SE** | Stack Exchange, Inc. / Community | https://security.stackexchange.com | N/A | AppSec, Crypto, Auth, Network Security | Cybersecurity Engineer / Analyst | ~75k+ questions | ~75k+ | Yes | Human-authored community Q&A | CC BY-SA 3.0 / 4.0 | Permitted with Attribution + ShareAlike | Stack Exchange API / SEDE | Filtered: ~10–20 MB | Policy/compliance vs technical; filter by technical tags | **Include** (Filtered) |
| **Server Fault** | Stack Exchange, Inc. / Community | https://serverfault.com | N/A | SysAdmin, Cloud, Containers, CI/CD | Cloud / DevOps, Systems, Network | ~330k+ questions | ~330k+ | Yes | Human-authored community Q&A | CC BY-SA 2.5 / 3.0 / 4.0 | Permitted with Attribution + ShareAlike | Stack Exchange API / SEDE | Filtered: ~15–30 MB | Legacy OS/hardware questions; filter by recent/cloud tags | **Include** (Filtered) |
| **Unix & Linux SE** | Stack Exchange, Inc. / Community | https://unix.stackexchange.com | N/A | Linux Internals, Shell, Kernel, Permissions | Systems Eng, Cloud/DevOps, Cybersecurity | ~230k+ questions | ~230k+ | Yes | Human-authored community Q&A | CC BY-SA 2.5 / 3.0 / 4.0 | Permitted with Attribution + ShareAlike | Stack Exchange API / SEDE | Filtered: ~10–25 MB | Distro-specific quirks | **Include** (Filtered) |
| **Network Engineering SE** | Stack Exchange, Inc. / Community | https://networkengineering.stackexchange.com | N/A | Routing, Switching, BGP, TCP/IP, DNS | Network Engineer, Cloud/DevOps | ~25k+ questions | ~25k+ | Yes | Human-authored community Q&A | CC BY-SA 3.0 / 4.0 | Permitted with Attribution + ShareAlike | Stack Exchange API / SEDE | Filtered: ~5–15 MB | Vendor-specific CLI (Cisco/Juniper) | **Include** (Filtered) |
| **Web Applications SE** | Stack Exchange, Inc. / Community | https://webapps.stackexchange.com | N/A | Web Apps, Browser/SaaS Workflows | Frontend Developer (minor) | ~50k+ questions | ~50k+ | Yes | Human-authored community Q&A | CC BY-SA 2.5 / 3.0 / 4.0 | Permitted with Attribution + ShareAlike | Stack Exchange API / SEDE | N/A | Mostly end-user SaaS support, not engineering | **Exclude** (Use Stack Overflow `[javascript]`, `[react]`, `[css]` instead) |
| **IBM TechQA** | IBM Research AI | https://research.ibm.com/publications/the-techqa-dataset | *The TechQA Dataset*, Castelli et al., ACL 2020 (arXiv:1911.02984) | IT Technical Support & Enterprise Systems | Systems Eng, Cloud/DevOps (Troubleshooting) | 1,400 Q&A + 801,998 Technotes | 1,400 (600 train, 310 dev, 490 test) | Yes (Technote spans) | Real-world customer support Q&A | Apache License 2.0 | Explicitly permitted | Hugging Face (`PrimeQA/TechQA`) / IBM | ~15 MB (Q&A); Technotes multi-GB | Product-specific (IBM WebSphere/DB2); not general interview Qs | **Supplementary** (Train split only for troubleshooting scenarios) |
| **Asked Before CS Interview Questions** | Community (`adithegod`) | https://huggingface.co/datasets/adithegod/asked_before_cs_interview_questions | N/A | CS Core, System Design, Cloud, Aptitude | Software Eng, Backend, Systems | ~1,770 | ~1,770 | Partial / Varies | Community-compiled interview questions | CC BY 4.0 (as listed on HF card) | Permitted with Attribution | Hugging Face Hub | < 5 MB | Unverified company-frequency claims; mixed quality | **Supplementary** (Verify per-row quality before RAG) |
| **CodePrep** | `ethanvillalovoz/codeprep` & `giganticode/codeprep` | https://github.com/ethanvillalovoz/codeprep | N/A | Coding Interview App / Code Preprocessing | N/A | N/A (App/Toolkit) | 0 (Not a static dataset) | N/A | Software tool / LLM-generated app | Open-source | N/A | GitHub | N/A | Not an authentic human-authored Q&A dataset | **Exclude** |
| **NIST NVD** | National Institute of Standards & Technology (NIST) | https://nvd.nist.gov/ | N/A | Cybersecurity Vulnerabilities (CVEs/CVSS) | Cybersecurity Engineer / Analyst | ~250k+ CVEs | 0 (Structured vulnerability records) | N/A (Descriptions & severity) | Real-world vulnerability database | Public Domain (17 U.S.C. § 105) | Permitted with required NVD API notice | NVD REST API 2.0 | ~50–200 MB | Supporting knowledge/scenario source, NOT interview Q&A | **Supplementary** (Scenario grounding only, not direct Q&A) |
| **CIC-IDS2017** | Canadian Institute for Cybersecurity (UNB) | https://www.unb.ca/cic/datasets/ids-2017.html | Sharafaldin et al., ICISSP 2018 | Network Intrusion & Traffic Flows | Cybersecurity, Network Engineer | ~2.8M+ network flows | 0 (Packet/flow CSVs & PCAPs) | N/A | Real-world simulated network traffic | CIC Academic/Research Terms (often cited CC BY 4.0) | Academic/Research permitted | UNB CIC Archive | Multi-GB | Raw network flow telemetry, NOT interview Q&A | **Exclude** (Out of scope for text Q&A RAG) |

---

## 2. Existing AccessHire Dataset Audit

| Dataset | Original Publisher | Original Paper | Verified License | Total Raw Records | RAG Corpus | Eval Split | Quality & Suitability |
|---|---|---|---|---|---|---|---|
| **MBPP (Sanitized)** | Google Research | Austin et al., 2021 (*Program Synthesis with LLMs*) | **CC-BY-4.0** | 427 | 339 | 86 | **High.** Human-verified Python coding tasks with reference code & unit tests. Ideal for Software/Backend coding rounds. |
| **Spider** | Yale University LILY Lab | Yu et al., EMNLP 2018 | **CC BY-SA 4.0** | 700 (sampled from 7,000 train / 1,034 dev) | 500 | 200 | **High.** Authentic cross-domain Text-to-SQL. Ideal for Backend, Data Analyst, Data Scientist. |
| **SParC** | Yale LILY Lab & Salesforce | Yu et al., ACL 2019 | **CC BY-SA 4.0** | 700 | 498 | 200 | **High.** Multi-turn conversational SQL. Ideal for adaptive follow-up SQL probing. |
| **CS-Bench** | PRIS-NLP Research Group | Wu & Pan et al., 2024 | **CC BY-NC 4.0** | 236 (English valid) | 0 | 236 | **Evaluation Only.** Non-commercial license & benchmark contamination risk; strictly isolated in `evaluation/`. |
| **CodeMMLU** | FPT Software AI Center | arXiv:2410.01999 (2024) | **MIT** | 200 (`dbms_sql` sample) | 0 | 200 | **Evaluation Only.** Multi-choice benchmark; strictly isolated in `evaluation/`. |
| **ML & DS Question Bank** | Shamim Hasan (`haoxianc` mirror) | Kaggle (2025) | **MIT** | 1,000 | 20 | 0 | **Low.** 1,000 rows were synthetic `(Sample N)` repeats of 20 base prompts without answers. Deduplicated to 20. |
| **TIQA** | Unverified | Unverified | **UNKNOWN** | 0 | 0 | 0 | **Excluded.** Redistribution rights unclear. |

---

## 3. Technical Job Role Coverage Matrix (Target: ~22,000–25,000 Authentic Records)

| # | Job Role Family | Primary Authentic Sources | Target RAG Records |
|---|---|---|---|
| 1 | **Software Developer / Engineer** | MBPP (339) + Stack Overflow (`algorithms`, `oop`, `design-patterns`) + Software Engineering SE | ~3,500 |
| 2 | **Frontend Developer** | Stack Overflow (`javascript`, `typescript`, `reactjs`, `css`, `html`, `accessibility`) | ~2,500 |
| 3 | **Backend Developer** | Spider (500) + SParC (498) + Stack Overflow (`python`, `java`, `nodejs`, `rest`, `microservices`) + DBA SE | ~3,000 |
| 4 | **Data Analyst** | Spider/SParC (shared SQL) + Stack Overflow (`sql`, `pandas`, `excel`, `data-visualization`) + DBA SE | ~2,000 |
| 5 | **Data Scientist** | Cross Validated (`statistics`, `probability`, `regression`) + Data Science SE + ML/DS Bank (20) | ~2,500 |
| 6 | **AI / ML Engineer** | Artificial Intelligence SE + Data Science SE (`deep-learning`, `nlp`, `pytorch`, `transformers`) | ~2,500 |
| 7 | **Cybersecurity Engineer / Analyst** | Information Security SE (`cryptography`, `owasp`, `penetration-testing`, `tls`) + NIST NVD (scenario grounding) | ~2,000 |
| 8 | **Cloud / DevOps Engineer** | Server Fault (`docker`, `kubernetes`, `aws`, `terraform`, `ci-cd`) + Stack Overflow (`docker`, `kubernetes`) | ~2,500 |
| 9 | **Network Engineer** | Network Engineering SE (`bgp`, `ospf`, `routing`, `tcp-ip`, `vlan`) + Server Fault (`networking`) | ~1,500 |
| 10 | **Systems Engineer** | Unix & Linux SE (`linux`, `bash`, `kernel`, `systemd`) + Server Fault + IBM TechQA (train, 600) | ~2,000 |
| **Total** | **All 10 Role Families** | **Deduplicated by canonical `question_id` (no double-counting)** | **~24,000** |

---

## 4. Recommended Collection & Download Order

1. **Phase A – Stack Exchange API / SEDE Filtered Extraction (CC BY-SA 4.0 / 3.0)**:
   - Query high-signal, human-authored Q&A (`is_answered=true`, `accepted_answer_id != null`, `score >= 10`, non-closed) across the 10 approved SE communities.
   - Store original `question_id`, `creation_date`, `owner.display_name`, `link`, and exact CC BY-SA version for full attribution compliance.
2. **Phase B – IBM TechQA (Apache 2.0)**:
   - Import only the 600-pair `train` split for enterprise troubleshooting scenarios (keep `dev` and `test` in `evaluation/`).
3. **Phase C – Supplementary Interview Datasets**:
   - Inspect `adithegod/asked_before_cs_interview_questions` (CC BY 4.0) for unique, non-duplicate conceptual CS questions.

---

## 5. IEEE Research Methodology Proposal

- **Selection Criteria**: Human-authored or peer-reviewed benchmark origin; verified open license (CC BY 4.0, CC BY-SA 3.0/4.0, Apache 2.0, MIT); non-empty question and accepted/reference answer.
- **Exclusion Criteria**: Unverified/proprietary licenses (TIQA); AI-generated synthetic filler; raw telemetry/packet dumps (CIC-IDS2017); opinion-only or unanswered threads (`score < 5`).
- **Deduplication & Cleaning**: Exact-match + SHA-256 `content_hash` deduplication across overlapping Stack Exchange tags so cross-role questions are stored once in `interview_questions` with multi-role `tags`.
- **Provenance & License Compliance**: Every MongoDB document retains `source_dataset`, `source_reference` (original URL/ID), and `license` (preserving CC BY-SA attribution).
- **Train/Retrieval vs. Evaluation Separation**: `CS-Bench` (236), `CodeMMLU` (200), `MBPP-eval` (86), `Spider-dev` (200), and `SParC-dev` (200) remain strictly in `backend/data/datasets/evaluation/` and are **never** ingested into MongoDB Atlas `interview_questions`.
- **Limitations & Biases**: Stack Exchange data skews toward debugging/implementation questions rather than live behavioral/system-design interviews; CC BY-SA 4.0 requires downstream attribution.

---

## 6. Identified Licensing & Reproducibility Risks

1. **CC BY-SA ShareAlike Obligation**: Stack Exchange, Spider, and SParC are licensed under CC BY-SA. AccessHire AI must preserve attribution metadata (`source_reference`, author/site link, license) in retrieved/displayed outputs.
2. **CC BY-NC Non-Commercial Restriction**: `CS-Bench` is CC BY-NC 4.0 and must remain strictly in academic evaluation, never in commercial RAG.
3. **API Rate Limits**: Stack Exchange API enforces daily quotas (300/day unauthenticated, 10,000/day with free app key). Use SEDE (`data.stackexchange.com`) or authenticated API pagination with backoff.
