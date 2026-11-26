from __future__ import annotations

from fastapi import APIRouter

from app.api.v1.atlas import router as atlas_router
from app.api.v1.auth import router as auth_router
from app.api.v1.education import router as education_router
from app.api.v1.geography import router as geography_router
from app.api.v1.system import router as system_router

api_v1_router = APIRouter()
api_v1_router.include_router(system_router)
api_v1_router.include_router(geography_router)
api_v1_router.include_router(auth_router)
api_v1_router.include_router(atlas_router)
api_v1_router.include_router(education_router)
