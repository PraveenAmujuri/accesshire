def _register_and_login(client, email: str, categories=None):
    payload = {
        "name": email.split("@")[0],
        "email": email,
        "password": "password123",
    }
    if categories is not None:
        payload["accessibility_preferences"] = {"disability_categories": categories}
    res = client.post("/api/auth/register", json=payload)
    assert res.status_code == 201
    return res.json()["access_token"]


def test_job_profile_crud_archive_restore_and_delete(client):
    token = _register_and_login(client, "jp_owner@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    # Create
    create_res = client.post(
        "/api/job-profiles",
        headers=headers,
        json={
            "job_title": "AI Engineer",
            "job_domain": "Artificial Intelligence",
            "job_description": "Build LLM and RAG pipelines with Python and FastAPI.",
            "required_skills": ["Python", "RAG", "FastAPI"],
            "experience_level": "intermediate",
            "preferred_difficulty": "hard",
            "source": "custom",
        },
    )
    assert create_res.status_code == 201
    profile = create_res.json()
    pid = profile["profile_id"]
    assert profile["job_title"] == "AI Engineer"
    assert profile["is_archived"] is False

    # List
    list_res = client.get("/api/job-profiles", headers=headers)
    assert list_res.status_code == 200
    assert any(p["profile_id"] == pid for p in list_res.json())

    # Get single
    get_res = client.get(f"/api/job-profiles/{pid}", headers=headers)
    assert get_res.status_code == 200
    assert get_res.json()["preferred_difficulty"] == "hard"

    # Update
    upd_res = client.put(
        f"/api/job-profiles/{pid}",
        headers=headers,
        json={"preferred_difficulty": "medium", "experience_level": "advanced"},
    )
    assert upd_res.status_code == 200
    assert upd_res.json()["preferred_difficulty"] == "medium"
    assert upd_res.json()["experience_level"] == "advanced"

    # Archive
    arch_res = client.patch(
        f"/api/job-profiles/{pid}/archive",
        headers=headers,
        json={"is_archived": True},
    )
    assert arch_res.status_code == 200
    assert arch_res.json()["is_archived"] is True

    # Excluded from default list, included when include_archived=true
    active_list = client.get("/api/job-profiles", headers=headers).json()
    assert all(p["profile_id"] != pid for p in active_list)
    all_list = client.get("/api/job-profiles?include_archived=true", headers=headers).json()
    assert any(p["profile_id"] == pid for p in all_list)

    # Restore
    rest_res = client.patch(
        f"/api/job-profiles/{pid}/archive",
        headers=headers,
        json={"is_archived": False},
    )
    assert rest_res.status_code == 200
    assert rest_res.json()["is_archived"] is False

    # Delete
    del_res = client.delete(f"/api/job-profiles/{pid}", headers=headers)
    assert del_res.status_code == 200
    assert client.get(f"/api/job-profiles/{pid}", headers=headers).status_code == 404


def test_job_profile_ownership_enforced(client):
    token_a = _register_and_login(client, "owner_a@example.com")
    token_b = _register_and_login(client, "owner_b@example.com")

    create_res = client.post(
        "/api/job-profiles",
        headers={"Authorization": f"Bearer {token_a}"},
        json={"job_title": "Backend Dev"},
    )
    pid = create_res.json()["profile_id"]

    headers_b = {"Authorization": f"Bearer {token_b}"}
    assert client.get(f"/api/job-profiles/{pid}", headers=headers_b).status_code == 403
    assert client.put(f"/api/job-profiles/{pid}", headers=headers_b, json={"job_title": "Hacked"}).status_code == 403
    assert client.patch(f"/api/job-profiles/{pid}/archive", headers=headers_b, json={"is_archived": True}).status_code == 403
    assert client.delete(f"/api/job-profiles/{pid}", headers=headers_b).status_code == 403


def test_job_parse_reuses_agent_1(client):
    token = _register_and_login(client, "parser@example.com")
    res = client.post(
        "/api/jobs/parse",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "title": "Senior AI Engineer",
            "description": "Senior role building RAG and LLM systems with Python, LangChain, and FastAPI.",
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["job_title"] == "Senior AI Engineer"
    assert data["experience_level"] == "advanced"
    assert "Python" in data["required_skills"]


def test_recommendations_unbiased_by_disability_categories(client):
    token_none = _register_and_login(client, "rec_none@example.com", categories=[])
    token_autism = _register_and_login(client, "rec_autism@example.com", categories=["autism", "speech_disability"])

    res_none = client.get(
        "/api/jobs/recommendations?skills=Python,FastAPI,RAG,LLM",
        headers={"Authorization": f"Bearer {token_none}"},
    )
    res_autism = client.get(
        "/api/jobs/recommendations?skills=Python,FastAPI,RAG,LLM",
        headers={"Authorization": f"Bearer {token_autism}"},
    )
    assert res_none.status_code == 200
    assert res_autism.status_code == 200

    # Identical skills must produce identical rankings regardless of disability categories
    assert res_none.json() == res_autism.json()
    top_role = res_none.json()[0]
    assert top_role["job_title"] == "AI Engineer"
    assert top_role["is_practice_role"] is True
    assert "disability_categories" not in top_role
