from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Protocol

from app.services.atlas_seed import (
    CaseRow,
    ClimateRow,
    ContactSeed,
    build_seed_cases,
    build_seed_climate,
    build_seed_contacts,
)


@dataclass(frozen=True, slots=True)
class IngestionRunRecord:
    id: str
    dataset_type: str
    source_name: str
    file_sha256: str
    raw_file_key: str
    rows_processed: int
    rows_inserted: int
    rows_updated: int
    rows_skipped: int
    is_dry_run: bool
    actor_id: str | None
    created_at: datetime


class AtlasRepository(Protocol):
    async def list_case_rows(
        self,
        *,
        area_level: str,
        area_code: str | None = None,
        year: int | None = None,
        from_year: int | None = None,
    ) -> list[CaseRow]: ...

    async def upsert_case_rows(
        self, rows: list[CaseRow], *, dry_run: bool = False
    ) -> tuple[int, int]: ...

    async def list_climate_rows(self, district_code: str) -> list[ClimateRow]: ...

    async def list_contacts(self, district_code: str) -> list[ContactSeed]: ...

    async def record_ingestion_run(
        self,
        *,
        dataset_type: str,
        source_name: str,
        file_sha256: str,
        raw_file_key: str,
        rows_processed: int,
        rows_inserted: int,
        rows_updated: int,
        rows_skipped: int,
        is_dry_run: bool,
        actor_id: str | None,
    ) -> IngestionRunRecord: ...


class InMemoryAtlasRepository:
    """Deterministic in-memory Atlas repository seeded with 2010-2026 Sri Lanka epidemiology."""

    def __init__(self) -> None:
        self._cases: dict[tuple[str, str, int, int], CaseRow] = {
            (r.area_level, r.area_code, r.year, r.month): r for r in build_seed_cases()
        }
        self._climate: dict[str, list[ClimateRow]] = {}
        for c in build_seed_climate():
            self._climate.setdefault(c.district_code, []).append(c)
        self._contacts: dict[str, list[ContactSeed]] = {}
        for contact in build_seed_contacts():
            self._contacts.setdefault(contact.district_code, []).append(contact)
        self._runs: list[IngestionRunRecord] = []

    async def list_case_rows(
        self,
        *,
        area_level: str,
        area_code: str | None = None,
        year: int | None = None,
        from_year: int | None = None,
    ) -> list[CaseRow]:
        normalized_code = area_code.upper() if area_code else None
        result: list[CaseRow] = []
        for row in self._cases.values():
            if row.area_level != area_level:
                continue
            if normalized_code is not None and row.area_code != normalized_code:
                continue
            if year is not None and row.year != year:
                continue
            if from_year is not None and row.year < from_year:
                continue
            result.append(row)
        result.sort(key=lambda r: (r.year, r.month, r.area_code))
        return result

    async def upsert_case_rows(
        self, rows: list[CaseRow], *, dry_run: bool = False
    ) -> tuple[int, int]:
        inserted = 0
        updated = 0
        for row in rows:
            key = (row.area_level, row.area_code, row.year, row.month)
            if key in self._cases:
                updated += 1
            else:
                inserted += 1
            if not dry_run:
                self._cases[key] = row
        return inserted, updated

    async def list_climate_rows(self, district_code: str) -> list[ClimateRow]:
        return list(self._climate.get(district_code.upper(), []))

    async def list_contacts(self, district_code: str) -> list[ContactSeed]:
        return list(self._contacts.get(district_code.upper(), []))

    async def record_ingestion_run(
        self,
        *,
        dataset_type: str,
        source_name: str,
        file_sha256: str,
        raw_file_key: str,
        rows_processed: int,
        rows_inserted: int,
        rows_updated: int,
        rows_skipped: int,
        is_dry_run: bool,
        actor_id: str | None,
    ) -> IngestionRunRecord:
        record = IngestionRunRecord(
            id=str(uuid.uuid4()),
            dataset_type=dataset_type,
            source_name=source_name,
            file_sha256=file_sha256,
            raw_file_key=raw_file_key,
            rows_processed=rows_processed,
            rows_inserted=rows_inserted,
            rows_updated=rows_updated,
            rows_skipped=rows_skipped,
            is_dry_run=is_dry_run,
            actor_id=actor_id,
            created_at=datetime.now(UTC),
        )
        self._runs.append(record)
        return record
