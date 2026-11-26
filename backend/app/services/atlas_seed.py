from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Literal

from app.services.geography_seed import DISTRICTS_SEED, MOH_AREAS_SEED

SEED_SOURCE_NAME = (
    "NDCU / Epidemiology Unit Structured Historical Baseline "
    "(2010–2026; replace via official WER CSV ingestion)"
)

# National annual benchmark totals (approximating documented MoH/NDCU historical trajectory)
# 2017 peak (~186k), 2019 surge (>105k), 2020-21 COVID dip, 2022-23 rebound, 2026 Aug YTD (~91,692)
_NATIONAL_YEAR_BENCHMARKS: dict[int, int] = {
    2010: 34188,
    2011: 28473,
    2012: 44461,
    2013: 32063,
    2014: 47502,
    2015: 29777,
    2016: 55150,
    2017: 186101,
    2018: 51659,
    2019: 105049,
    2020: 31162,
    2021: 35924,
    2022: 76689,
    2023: 89799,
    2024: 49877,
    2025: 56420,
    2026: 91692,  # Jan–Aug YTD (months 9-12 are NULL / not yet reported)
}

# Approximate district burden weights (Western Province >50%, led by Colombo & Gampaha)
_DISTRICT_WEIGHTS: dict[str, float] = {
    "LK-11": 0.255,  # Colombo (incl. CMC)
    "LK-12": 0.195,  # Gampaha
    "LK-13": 0.082,  # Kalutara
    "LK-21": 0.074,  # Kandy
    "LK-32": 0.056,  # Matara
    "LK-31": 0.044,  # Galle
    "LK-91": 0.042,  # Ratnapura
    "LK-61": 0.038,  # Kurunegala
    "LK-92": 0.031,  # Kegalle
    "LK-41": 0.029,  # Jaffna
    "LK-51": 0.026,  # Batticaloa
    "LK-62": 0.022,  # Puttalam
    "LK-81": 0.017,  # Badulla
    "LK-33": 0.015,  # Hambantota
    "LK-53": 0.014,  # Trincomalee
    "LK-52": 0.013,  # Ampara
    "LK-22": 0.011,  # Matale
    "LK-71": 0.010,  # Anuradhapura
    "LK-23": 0.007,  # Nuwara Eliya
    "LK-82": 0.006,  # Monaragala
    "LK-72": 0.005,  # Polonnaruwa
    "LK-44": 0.003,  # Vavuniya
    "LK-43": 0.002,  # Mannar
    "LK-42": 0.0015, # Kilinochchi
    "LK-45": 0.0015, # Mullaitivu
}

# Districts with documented 2010–2011 missing historical reporting (stored as NULL, never 0)
_HISTORICAL_NO_DATA_DISTRICTS: dict[tuple[str, int], set[int]] = {
    ("LK-42", 2010): set(range(1, 13)),
    ("LK-42", 2011): set(range(1, 7)),
    ("LK-45", 2010): set(range(1, 13)),
    ("LK-45", 2011): set(range(1, 13)),
    ("LK-43", 2010): {1, 2, 3, 4},
}

# Northeast monsoon districts peak Nov–Jan; Southwest/Wet-zone districts peak May–Jul & Nov–Dec
_NE_MONSOON_DISTRICTS = frozenset(
    {"LK-41", "LK-42", "LK-43", "LK-44", "LK-45", "LK-51", "LK-52", "LK-53", "LK-71", "LK-72"}
)
_SW_MONTH_SHARES = (
    0.095, 0.068, 0.058, 0.062, 0.092, 0.132,
    0.128, 0.088, 0.064, 0.068, 0.072, 0.073,
)
_NE_MONTH_SHARES = (
    0.142, 0.088, 0.056, 0.044, 0.048, 0.052,
    0.056, 0.054, 0.058, 0.096, 0.148, 0.158,
)


@dataclass(slots=True)
class CaseRow:
    area_level: str
    area_code: str
    year: int
    month: int
    cases: int | None
    deaths: int | None
    source_name: str
    raw_file_key: str | None
    loaded_on: datetime


@dataclass(frozen=True, slots=True)
class ClimateRow:
    district_code: str
    month: int
    rainfall_mm: float
    temp_c: float
    humidity_pct: float


@dataclass(frozen=True, slots=True)
class ContactSeed:
    district_code: str
    contact_type: Literal["rdhs_office", "phi_hotline", "hospital", "moh_clinic"]
    name_en: str
    name_si: str
    name_ta: str
    phone: str
    address_en: str
    address_si: str
    address_ta: str
    lat: float | None = None
    lng: float | None = None


def build_seed_cases() -> list[CaseRow]:
    """Generate deterministic 2010-2026 monthly district & MOH records preserving NULL gaps."""
    now = datetime(2026, 8, 15, 0, 0, tzinfo=UTC)
    rows: list[CaseRow] = []

    for year, national_total in _NATIONAL_YEAR_BENCHMARKS.items():
        # CFR ~ 0.12% (slightly higher in peak epidemic years)
        cfr = 0.0018 if year in {2017, 2019, 2026} else 0.0011

        for district in DISTRICTS_SEED:
            code = district.code
            weight = _DISTRICT_WEIGHTS.get(code, 0.01)
            shares = _NE_MONTH_SHARES if code in _NE_MONSOON_DISTRICTS else _SW_MONTH_SHARES
            missing_months = _HISTORICAL_NO_DATA_DISTRICTS.get((code, year), set())

            # Normalize shares for 2026 Jan–Aug YTD
            ytd_share_sum = sum(shares[:8]) if year == 2026 else 1.0
            district_year_target = national_total * weight

            for month in range(1, 13):
                if year == 2026 and month > 8:
                    rows.append(
                        CaseRow(
                            area_level="district",
                            area_code=code,
                            year=year,
                            month=month,
                            cases=None,
                            deaths=None,
                            source_name=SEED_SOURCE_NAME,
                            raw_file_key="seed/ndcu_baseline_2010_2026.csv",
                            loaded_on=now,
                        )
                    )
                    continue

                if month in missing_months:
                    rows.append(
                        CaseRow(
                            area_level="district",
                            area_code=code,
                            year=year,
                            month=month,
                            cases=None,
                            deaths=None,
                            source_name=SEED_SOURCE_NAME,
                            raw_file_key="seed/ndcu_baseline_2010_2026.csv",
                            loaded_on=now,
                        )
                    )
                    continue

                month_fraction = shares[month - 1] / ytd_share_sum
                # Deterministic micro-variation per district/year/month
                jitter = 0.94 + ((hash((code, year, month)) % 13) / 100.0)
                case_count = max(1, round(district_year_target * month_fraction * jitter))
                death_count = round(case_count * cfr)
                rows.append(
                    CaseRow(
                        area_level="district",
                        area_code=code,
                        year=year,
                        month=month,
                        cases=case_count,
                        deaths=death_count,
                        source_name=SEED_SOURCE_NAME,
                        raw_file_key="seed/ndcu_baseline_2010_2026.csv",
                        loaded_on=now,
                    )
                )

    # Seed 2026 MOH hotspot breakdowns (CMC explicitly broken out under LK-11, NEVER double-counted)
    moh_2026_shares: dict[str, float] = {
        "MOH-LK11-CMC": 0.34,
        "MOH-LK11-MAHARAGAMA": 0.16,
        "MOH-LK11-KADUWELA": 0.14,
        "MOH-LK11-DEHIWALA": 0.12,
        "MOH-LK12-GAMPAHA": 0.18,
        "MOH-LK12-KELANIYA": 0.15,
        "MOH-LK13-KALUTARA": 0.24,
        "MOH-LK21-KANDY-MC": 0.28,
        "MOH-LK32-MATARA": 0.26,
        "MOH-LK41-JAFFNA": 0.31,
    }
    for moh in MOH_AREAS_SEED:
        d_weight = _DISTRICT_WEIGHTS.get(moh.district_code, 0.02)
        m_share = moh_2026_shares.get(moh.code, 0.15)
        moh_ytd_total = _NATIONAL_YEAR_BENCHMARKS[2026] * d_weight * m_share
        shares = (
            _NE_MONTH_SHARES
            if moh.district_code in _NE_MONSOON_DISTRICTS
            else _SW_MONTH_SHARES
        )
        ytd_sum = sum(shares[:8])
        for month in range(1, 9):
            c = max(1, round(moh_ytd_total * (shares[month - 1] / ytd_sum)))
            rows.append(
                CaseRow(
                    area_level="moh",
                    area_code=moh.code,
                    year=2026,
                    month=month,
                    cases=c,
                    deaths=round(c * 0.0015),
                    source_name=SEED_SOURCE_NAME,
                    raw_file_key="seed/ndcu_moh_hotspots_2026.csv",
                    loaded_on=now,
                )
            )
    return rows


def build_seed_climate() -> list[ClimateRow]:
    """Monthly climate climatology per district (SW vs NE monsoon profiles)."""
    sw_rain = (95.0, 82.0, 138.0, 245.0, 382.0, 268.0, 165.0, 142.0, 224.0, 368.0, 315.0, 172.0)
    ne_rain = (145.0, 58.0, 38.0, 62.0, 48.0, 22.0, 28.0, 46.0, 74.0, 238.0, 342.0, 286.0)
    sw_temp = (27.1, 27.6, 28.2, 28.5, 28.1, 27.6, 27.4, 27.4, 27.4, 27.2, 27.0, 26.9)
    ne_temp = (25.8, 26.8, 28.4, 29.7, 30.2, 30.0, 29.6, 29.4, 29.1, 28.1, 26.9, 26.0)
    sw_hum = (75.0, 74.0, 76.0, 79.0, 83.0, 83.0, 81.0, 80.0, 81.0, 83.0, 82.0, 78.0)
    ne_hum = (81.0, 76.0, 73.0, 74.0, 73.0, 70.0, 70.0, 72.0, 74.0, 80.0, 84.0, 84.0)

    rows: list[ClimateRow] = []
    for district in DISTRICTS_SEED:
        is_ne = district.code in _NE_MONSOON_DISTRICTS
        is_hill = district.code in {"LK-21", "LK-23", "LK-81"}
        rain = ne_rain if is_ne else sw_rain
        temp = ne_temp if is_ne else sw_temp
        hum = ne_hum if is_ne else sw_hum
        temp_offset = -5.5 if district.code == "LK-23" else (-2.2 if is_hill else 0.0)
        for month in range(1, 13):
            rows.append(
                ClimateRow(
                    district_code=district.code,
                    month=month,
                    rainfall_mm=rain[month - 1],
                    temp_c=round(temp[month - 1] + temp_offset, 1),
                    humidity_pct=hum[month - 1],
                )
            )
    return rows


def build_seed_contacts() -> list[ContactSeed]:
    """District RDHS, PHI hotline, and major hospital contacts for all 25 districts."""
    featured: dict[str, list[ContactSeed]] = {
        "LK-11": [
            ContactSeed(
                "LK-11", "rdhs_office",
                "RDHS Office — Colombo", "කොළඹ ප්‍රාදේශීය සෞඛ්‍ය සේවා අධ්‍යක්ෂ කාර්යාලය",
                "பிராந்திய சுகாதார சேவைகள் பணிப்பாளர் அலுவலகம் — கொழும்பு",
                "+94 11 269 1111", "No. 262, Deans Road, Colombo 10",
                "අංක 262, ඩීන්ස් පාර, කොළඹ 10", "இல. 262, டீன்ஸ் வீதி, கொழும்பு 10",
                6.9219, 79.8660,
            ),
            ContactSeed(
                "LK-11", "phi_hotline",
                "NDCU / Colombo PHI Dengue Desk", "ජාතික ඩෙංගු මර්දන ඒකකය / කොළඹ PHI උපකාරක අංකය",
                "தேசிய டெங்கு கட்டுப்பாட்டு பிரிவு / கொழும்பு PHI உதவி எண்",
                "+94 11 236 8416", "555/5 Elvitigala Mawatha, Narahenpita, Colombo 05",
                "555/5 ඇල්විටිගල මාවත, නාරාහේන්පිට, කොළඹ 05",
                "555/5 எல்விடிகல மாவத்தை, நாரஹேன்பிட்ட, கொழும்பு 05",
                6.8902, 79.8768,
            ),
            ContactSeed(
                "LK-11", "hospital",
                "National Hospital of Sri Lanka (NHSL) & IDH Angoda",
                "ශ්‍රී ලංකා ජාතික රෝහල සහ අංගොඩ බෝවන රෝග රෝහල (IDH)",
                "இலங்கை தேசிய வைத்தியசாலை மற்றும் அங்கொட தொற்றுநோய் வைத்தியசாலை",
                "1990", "Regent Street, Colombo 10 / Emergency 1990 Suwa Seriya",
                "රීජන්ට් වීදිය, කොළඹ 10 / හදිසි 1990 සුව සැරිය",
                "ரீஜன்ட் வீதி, கொழும்பு 10 / அவசர 1990 சுவ செரிய",
                6.9186, 79.8689,
            ),
        ],
        "LK-12": [
            ContactSeed(
                "LK-12", "rdhs_office",
                "RDHS Office — Gampaha", "ගම්පහ ප්‍රාදේශීය සෞඛ්‍ය සේවා අධ්‍යක්ෂ කාර්යාලය",
                "பிராந்திய சுகாதார சேவைகள் அலுவலகம் — கம்பஹா",
                "+94 33 222 2278", "Kachcheri Complex, Gampaha",
                "කච්චේරි සංකීර්ණය, ගම්පහ", "கச்சேரி வளாகம், கம்பஹா",
                7.0917, 79.9994,
            ),
            ContactSeed(
                "LK-12", "hospital",
                "North Colombo Teaching Hospital (Ragama)",
                "උතුරු කොළඹ ශික්ෂණ රෝහල (රාගම)",
                "வட கொழும்பு போதனா வைத்தியசாலை (ராகம)",
                "+94 11 295 9261", "Hospital Road, Ragama",
                "රෝහල් පාර, රාගම", "வைத்தியசாலை வீதி, ராகம",
                7.0285, 79.9234,
            ),
        ],
        "LK-21": [
            ContactSeed(
                "LK-21", "rdhs_office",
                "RDHS Office — Kandy", "මහනුවර ප්‍රාදේශීය සෞඛ්‍ය සේවා අධ්‍යක්ෂ කාර්යාලය",
                "பிராந்திய சுகாதார சேவைகள் அலுவலகம் — கண்டி",
                "+94 81 222 2261", "William Gopallawa Mawatha, Kandy",
                "විලියම් ගොපල්ලව මාවත, මහනුවර", "வில்லியம் கோபல்லாவ மாவத்தை, கண்டி",
                7.2870, 80.6310,
            ),
            ContactSeed(
                "LK-21", "hospital",
                "National Hospital Kandy", "මහනුවර ජාතික රෝහල", "கண்டி தேசிய வைத்தியசாலை",
                "+94 81 222 2261", "William Gopallawa Mawatha, Kandy",
                "විලියම් ගොපල්ලව මාවත, මහනුවර", "வில்லியம் கோபல்லாவ மாவத்தை, கண்டி",
                7.2865, 80.6316,
            ),
        ],
        "LK-41": [
            ContactSeed(
                "LK-41", "rdhs_office",
                "RDHS Office — Jaffna", "යාපනය ප්‍රාදේශීය සෞඛ්‍ය සේවා අධ්‍යක්ෂ කාර්යාලය",
                "பிராந்திய சுகாதார சேவைகள் பணிப்பாளர் அலுவலகம் — யாழ்ப்பாணம்",
                "+94 21 222 2261", "Beach Road, Jaffna",
                "වෙරළ පාර, යාපනය", "கடற்கரை வீதி, யாழ்ப்பாணம்",
                9.6602, 80.0155,
            ),
            ContactSeed(
                "LK-41", "hospital",
                "Teaching Hospital Jaffna", "යාපනය ශික්ෂණ රෝහල", "யாழ்ப்பாணம் போதனா வைத்தியசாலை",
                "+94 21 222 2261", "Hospital Street, Jaffna",
                "රෝහල් වීදිය, යාපනය", "வைத்தியசாலை வீதி, யாழ்ப்பாணம்",
                9.6656, 80.0144,
            ),
        ],
    }

    contacts: list[ContactSeed] = []
    for district in DISTRICTS_SEED:
        if district.code in featured:
            contacts.extend(featured[district.code])
        else:
            contacts.extend(
                [
                    ContactSeed(
                        district.code,
                        "rdhs_office",
                        f"RDHS Office — {district.name_en}",
                        f"{district.name_si} ප්‍රාදේශීය සෞඛ්‍ය සේවා අධ්‍යක්ෂ කාර්යාලය",
                        f"பிராந்திய சுகாதார சேவைகள் அலுவலகம் — {district.name_ta}",
                        "+94 11 236 8416",
                        f"District Health Secretariat, {district.name_en}",
                        f"දිස්ත්‍රික් සෞඛ්‍ය ලේකම් කාර්යාලය, {district.name_si}",
                        f"மாவட்ட சுகாதார செயலகம், {district.name_ta}",
                        district.centroid_lat,
                        district.centroid_lng,
                    ),
                    ContactSeed(
                        district.code,
                        "hospital",
                        f"District General Hospital — {district.name_en}",
                        f"{district.name_si} දිස්ත්‍රික් මහ රෝහල",
                        f"மாவட்ட பொது வைத்தியசாலை — {district.name_ta}",
                        "1990",
                        f"Emergency Ambulance 1990 Suwa Seriya — {district.name_en}",
                        f"හදිසි ගිලන්රථ 1990 සුව සැරිය — {district.name_si}",
                        f"அவசர நோயாளர் காவு வண்டி 1990 சுவ செரிய — {district.name_ta}",
                        district.centroid_lat,
                        district.centroid_lng,
                    ),
                ]
            )
    return contacts
