from __future__ import annotations

import time

import boto3
import httpx
from botocore.config import Config
from botocore.exceptions import ClientError

from app.core.config import get_settings


def wait_for_endpoint(endpoint_url: str, timeout_seconds: int = 45) -> None:
    health_url = f"{endpoint_url.rstrip('/')}/minio/health/live"
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        try:
            response = httpx.get(health_url, timeout=2.0)
            if response.status_code == 200:
                return
        except httpx.HTTPError:
            pass
        time.sleep(1.0)
    raise RuntimeError(
        f"S3 storage endpoint {health_url} did not become ready in {timeout_seconds}s"
    )


def ensure_private_buckets() -> None:
    settings = get_settings()
    if settings.s3_endpoint_url:
        wait_for_endpoint(settings.s3_endpoint_url)

    client = boto3.client(
        "s3",
        endpoint_url=settings.s3_endpoint_url,
        region_name=settings.s3_region,
        aws_access_key_id=settings.s3_access_key_id,
        aws_secret_access_key=settings.s3_secret_access_key,
        config=Config(signature_version="s3v4"),
    )

    for bucket in (settings.s3_bucket_media, settings.s3_bucket_audit):
        try:
            client.head_bucket(Bucket=bucket)
            print(f"Private bucket already exists: {bucket}")
        except ClientError:
            client.create_bucket(Bucket=bucket)
            print(f"Created private bucket: {bucket}")


if __name__ == "__main__":
    ensure_private_buckets()
