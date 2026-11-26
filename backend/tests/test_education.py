from __future__ import annotations

from collections.abc import AsyncIterator

import pytest
from httpx import ASGITransport, AsyncClient

from app.api.v1 import auth as auth_api
from app.api.v1 import education as edu_api
from app.core.config import Settings, get_settings
from app.core.security import create_access_token
from app.main import create_app
from app.models.identity import UserRole
from app.repositories.education import InMemoryEducationRepository
from app.repositories.identity import InMemoryIdentityRepository


@pytest.fixture
async def edu_client() -> AsyncIterator[AsyncClient]:
    settings = Settings(app_env="test", log_level="WARNING")
    edu_repo = InMemoryEducationRepository()
    id_repo = InMemoryIdentityRepository()
    app = create_app(settings_override=settings)
    app.dependency_overrides[edu_api.get_education_repository] = lambda: edu_repo
    app.dependency_overrides[auth_api.get_identity_repository] = lambda: id_repo
    app.dependency_overrides[get_settings] = lambda: settings

    transport = ASGITransport(app=app, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        yield client


async def test_public_education_hub_trilingual_and_fix_cards(edu_client: AsyncClient) -> None:
    for lang in ("en", "si", "ta"):
        resp = await edu_client.get(f"/api/v1/education/hub?lang={lang}")
        assert resp.status_code == 200
        body = resp.json()
        assert body["locale"] == lang
        assert body["emergency_number"] == "1990"
        assert len(body["track_a_lessons"]) >= 3
        assert len(body["track_b_lessons"]) >= 3
        assert len(body["species_guide"]) == 4
        assert len(body["myth_fact_cards"]) >= 4
        assert len(body["fix_cards"]) == 6
        assert len(body["quizzes"]) == 2


async def test_clinical_cms_blocks_unapproved_draft_from_public(edu_client: AsyncClient) -> None:
    settings = Settings(app_env="test")
    analyst_token, _ = create_access_token(
        user_id="ndcu-editor",
        role=UserRole.NDCU_ANALYST.value,
        assigned_gn_codes=[],
        assigned_moh_code=None,
        settings=settings,
    )
    headers = {"Authorization": f"Bearer {analyst_token}"}

    # 1. Create a new clinical draft
    created = await edu_client.post(
        "/api/v1/admin/content",
        headers=headers,
        json={
            "slug": "post-flood-cleanup-guide",
            "track": "mosquito_prevention",
            "order_index": 9,
            "title_en": "Post-Flood Clean-Up Guide",
            "title_si": "ගංවතුර පසු පිරිසිදු කිරීම",
            "title_ta": "வெள்ளத்திற்குப் பிந்தைய சுத்தம்",
            "summary_en": "Preventing breeding surges 1-3 weeks after floods.",
            "summary_si": "ගංවතුරෙන් සති 1-3 කට පසු මදුරු බෝවීම වැළැක්වීම.",
            "summary_ta": "வெள்ளத்திற்குப் பின் நுளம்பு பெருக்கத்தைத் தடுத்தல்.",
            "points_en": ["Drain flood-trapped containers within 7 days."],
            "points_si": ["දින 7 ක් ඇතුළත රැඳුණු ජලය ඉවත් කරන්න."],
            "points_ta": ["7 நாட்களுக்குள் தேங்கிய நீரை அகற்றவும்."],
        },
    )
    assert created.status_code == 200
    assert created.json()["status"] == "draft"

    # 2. Draft MUST NOT leak on public endpoints
    public_item = await edu_client.get("/api/v1/education/items/post-flood-cleanup-guide")
    assert public_item.status_code == 404
    public_hub = await edu_client.get("/api/v1/education/hub?lang=en")
    slugs = {i["slug"] for i in public_hub.json()["track_a_lessons"]}
    assert "post-flood-cleanup-guide" not in slugs

    # 3. Direct jump draft -> published is blocked (422)
    direct_pub = await edu_client.patch(
        "/api/v1/admin/content/post-flood-cleanup-guide/workflow",
        headers=headers,
        json={"target_status": "published"},
    )
    assert direct_pub.status_code == 422

    # 4. Move to in_review -> attempting approve without named clinician fails (422)
    in_rev = await edu_client.patch(
        "/api/v1/admin/content/post-flood-cleanup-guide/workflow",
        headers=headers,
        json={"target_status": "in_review"},
    )
    assert in_rev.status_code == 200

    no_reviewer = await edu_client.patch(
        "/api/v1/admin/content/post-flood-cleanup-guide/workflow",
        headers=headers,
        json={"target_status": "approved"},
    )
    assert no_reviewer.status_code == 422

    # 5. Approve with named clinician -> publish -> now visible publicly with attribution
    approved = await edu_client.patch(
        "/api/v1/admin/content/post-flood-cleanup-guide/workflow",
        headers=headers,
        json={
            "target_status": "approved",
            "clinical_reviewer_name": "Dr. A. Fernando",
            "clinical_reviewer_org": "NDCU Ministry of Health",
        },
    )
    assert approved.status_code == 200

    published = await edu_client.patch(
        "/api/v1/admin/content/post-flood-cleanup-guide/workflow",
        headers=headers,
        json={"target_status": "published"},
    )
    assert published.status_code == 200

    now_public = await edu_client.get("/api/v1/education/items/post-flood-cleanup-guide")
    assert now_public.status_code == 200
    assert now_public.json()["attribution"]["reviewer_name"] == "Dr. A. Fernando"


async def test_quiz_grading_suggestions_and_nearest_care_finder(edu_client: AsyncClient) -> None:
    attempt = await edu_client.post(
        "/api/v1/education/quizzes/quiz-illness-v1/attempt",
        json={"lang": "en", "answers": {"q3-fever-med": 0, "q4-warning-sign": 2}},
    )
    assert attempt.status_code == 200
    assert attempt.json()["score"] == 2
    assert attempt.json()["percentage"] == 100.0

    suggestion = await edu_client.post(
        "/api/v1/education/suggestions",
        json={
            "content_slug": "how-dengue-spreads",
            "lang": "ta",
            "suggested_text": "Use local estate community phrasing for roof gutters.",
        },
    )
    assert suggestion.status_code == 200
    assert suggestion.json()["status"] == "open"

    # Nearest care finder from Maharagama coordinates (6.848, 79.9265) ranks Colombo/LK-11 nearest
    care = await edu_client.get("/api/v1/education/care-finder?lat=6.8480&lng=79.9265&lang=en")
    assert care.status_code == 200
    facilities = care.json()["facilities"]
    assert len(facilities) >= 3
    assert facilities[0]["district_code"] == "LK-11"
    assert facilities[0]["distance_km"] is not None
