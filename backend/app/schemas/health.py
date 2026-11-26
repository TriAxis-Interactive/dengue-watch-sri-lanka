from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict


class LivenessResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["ok"]
    service: str
    version: str


class DependencyCheck(BaseModel):
    model_config = ConfigDict(extra="forbid")

    healthy: bool
    detail: str


class ReadinessResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["ready", "degraded"]
    checks: dict[str, DependencyCheck]


class FeatureFlagsDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ai_breeding_finder: bool
    forecasting: bool


class PlatformInfoResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    version: str
    environment: str
    timezone: str
    supported_locales: list[Literal["si", "ta", "en"]]
    features: FeatureFlagsDTO
