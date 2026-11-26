from __future__ import annotations

import asyncio
from typing import Any

import boto3
from botocore.config import Config

from app.core.config import get_settings


def _build_s3_client() -> Any:
    settings = get_settings()
    return boto3.client(
        "s3",
        endpoint_url=settings.s3_endpoint_url,
        region_name=settings.s3_region,
        aws_access_key_id=settings.s3_access_key_id,
        aws_secret_access_key=settings.s3_secret_access_key,
        config=Config(
            signature_version="s3v4",
            connect_timeout=2,
            read_timeout=2,
            retries={"max_attempts": 1},
        ),
    )


def _check_s3_sync() -> tuple[bool, str]:
    settings = get_settings()
    try:
        client = _build_s3_client()
        client.head_bucket(Bucket=settings.s3_bucket_media)
        return True, f"bucket:{settings.s3_bucket_media}"
    except Exception as exc:
        return False, f"unreachable:{type(exc).__name__}"


async def check_storage_health() -> tuple[bool, str]:
    return await asyncio.to_thread(_check_s3_sync)
