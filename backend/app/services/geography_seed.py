from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.services.spatial_math import rect_to_multipolygon


@dataclass(frozen=True, slots=True)
class DistrictSeed:
    code: str
    province_code: str
    province_name_en: str
    province_name_si: str
    province_name_ta: str
    name_en: str
    name_si: str
    name_ta: str
    population: int
    area_km2: float
    urban_share_pct: float
    centroid_lat: float
    centroid_lng: float
    bbox: tuple[float, float, float, float]  # (min_lng, min_lat, max_lng, max_lat)

    @property
    def geometry(self) -> dict[str, Any]:
        return rect_to_multipolygon(*self.bbox)


@dataclass(frozen=True, slots=True)
class MohSeed:
    code: str
    district_code: str
    name_en: str
    name_si: str
    name_ta: str
    is_cmc: bool
    population: int
    centroid_lat: float
    centroid_lng: float
    bbox: tuple[float, float, float, float]

    @property
    def geometry(self) -> dict[str, Any]:
        return rect_to_multipolygon(*self.bbox)


@dataclass(frozen=True, slots=True)
class GnSeed:
    code: str
    moh_code: str
    district_code: str
    name_en: str
    name_si: str
    name_ta: str
    population: int
    centroid_lat: float
    centroid_lng: float
    bbox: tuple[float, float, float, float]

    @property
    def geometry(self) -> dict[str, Any]:
        return rect_to_multipolygon(*self.bbox)


# Canonical 25 Districts of Sri Lanka (ISO 3166-2:LK)
# Approximate non-overlapping bounding polygons for development/testing;
# replace in production via `scripts/seed_geography.py --districts-geojson <SurveyDept.geojson>`.
DISTRICTS_SEED: tuple[DistrictSeed, ...] = (
    # Western Province (LK-1)
    DistrictSeed(
        "LK-11", "LK-1", "Western", "බස්නාහිර", "மேல்",
        "Colombo", "කොළඹ", "கொழும்பு",
        2374461, 699.0, 77.6, 6.9020, 79.9200, (79.82, 6.76, 80.22, 6.98),
    ),
    DistrictSeed(
        "LK-12", "LK-1", "Western", "බස්නාහිර", "மேல்",
        "Gampaha", "ගම්පහ", "கம்பஹா",
        2433685, 1387.0, 15.6, 7.0900, 80.0150, (79.82, 6.98, 80.24, 7.34),
    ),
    DistrictSeed(
        "LK-13", "LK-1", "Western", "බස්නාහිර", "மேல்",
        "Kalutara", "කළුතර", "களுத்துறை",
        1305552, 1598.0, 8.9, 6.5854, 80.1200, (79.90, 6.38, 80.32, 6.76),
    ),
    # Central Province (LK-2)
    DistrictSeed(
        "LK-21", "LK-2", "Central", "මධ්‍යම", "மத்திய",
        "Kandy", "මහනුවර", "கண்டி",
        1461269, 1940.0, 12.4, 7.2906, 80.6337, (80.42, 7.06, 80.98, 7.46),
    ),
    DistrictSeed(
        "LK-22", "LK-2", "Central", "මධ්‍යම", "மத்திய",
        "Matale", "මාතලේ", "மாத்தளை",
        526578, 1993.0, 12.4, 7.4675, 80.6234, (80.45, 7.46, 80.98, 7.96),
    ),
    DistrictSeed(
        "LK-23", "LK-2", "Central", "මධ්‍යම", "மத்திய",
        "Nuwara Eliya", "නුවරඑළිය", "நுவரெலியா",
        724957, 1741.0, 5.6, 6.9497, 80.7891, (80.48, 6.76, 80.96, 7.06),
    ),
    # Southern Province (LK-3)
    DistrictSeed(
        "LK-31", "LK-3", "Southern", "දකුණු", "தென்",
        "Galle", "ගාල්ල", "காலி",
        1096585, 1652.0, 12.6, 6.0535, 80.2210, (79.98, 5.96, 80.45, 6.38),
    ),
    DistrictSeed(
        "LK-32", "LK-3", "Southern", "දකුණු", "தென்",
        "Matara", "මාතර", "மாத்தறை",
        850949, 1283.0, 11.9, 5.9549, 80.5550, (80.45, 5.91, 80.74, 6.34),
    ),
    DistrictSeed(
        "LK-33", "LK-3", "Southern", "දකුණු", "தென்",
        "Hambantota", "හම්බන්තොට", "அம்பாந்தோட்டை",
        671819, 2609.0, 5.3, 6.1429, 81.1212, (80.74, 6.00, 81.55, 6.45),
    ),
    # Northern Province (LK-4)
    DistrictSeed(
        "LK-41", "LK-4", "Northern", "උතුරු", "வடக்கு",
        "Jaffna", "යාපනය", "யாழ்ப்பாணம்",
        594333, 1025.0, 20.1, 9.6615, 80.0255, (79.75, 9.52, 80.32, 9.84),
    ),
    DistrictSeed(
        "LK-42", "LK-4", "Northern", "උතුරු", "வடக்கு",
        "Kilinochchi", "කිලිනොච්චිය", "கிளிநொச்சி",
        136434, 1279.0, 0.0, 9.3803, 80.3770, (79.98, 9.20, 80.60, 9.52),
    ),
    DistrictSeed(
        "LK-43", "LK-4", "Northern", "උතුරු", "வடக்கு",
        "Mannar", "මන්නාරම", "மன்னார்",
        123674, 1996.0, 24.5, 8.9810, 79.9044, (79.72, 8.58, 80.30, 9.20),
    ),
    DistrictSeed(
        "LK-44", "LK-4", "Northern", "උතුරු", "வடக்கு",
        "Vavuniya", "වවුනියාව", "வவுனியா",
        172257, 1967.0, 20.2, 8.7542, 80.4982, (80.30, 8.56, 80.75, 9.04),
    ),
    DistrictSeed(
        "LK-45", "LK-4", "Northern", "උතුරු", "வடக்கு",
        "Mullaitivu", "මුලතිව්", "முல்லைத்தீவு",
        122542, 2617.0, 0.0, 9.2671, 80.8142, (80.60, 8.92, 81.02, 9.48),
    ),
    # Eastern Province (LK-5)
    DistrictSeed(
        "LK-51", "LK-5", "Eastern", "නැගෙනහිර", "கிழக்கு",
        "Batticaloa", "මඩකලපුව", "மட்டக்களப்பு",
        595363, 2854.0, 28.7, 7.7310, 81.6747, (81.32, 7.45, 81.82, 8.15),
    ),
    DistrictSeed(
        "LK-52", "LK-5", "Eastern", "නැගෙනහිර", "கிழக்கு",
        "Ampara", "අම්පාර", "அம்பாறை",
        744150, 4415.0, 23.6, 7.2912, 81.6724, (81.24, 6.45, 81.88, 7.45),
    ),
    DistrictSeed(
        "LK-53", "LK-5", "Eastern", "නැගෙනහිර", "கிழக்கு",
        "Trincomalee", "ත්‍රිකුණාමලය", "திருகோணமலை",
        442465, 2727.0, 22.4, 8.5874, 81.2152, (80.75, 8.15, 81.48, 8.92),
    ),
    # North Western Province (LK-6)
    DistrictSeed(
        "LK-61", "LK-6", "North Western", "වයඹ", "வடமேல்",
        "Kurunegala", "කුරුණෑගල", "குருநாகல்",
        1760829, 4816.0, 1.9, 7.4863, 80.3623, (80.02, 7.34, 80.45, 8.12),
    ),
    DistrictSeed(
        "LK-62", "LK-6", "North Western", "වයඹ", "வடமேல்",
        "Puttalam", "පුත්තලම", "புத்தளம்",
        818137, 3072.0, 8.8, 8.0408, 79.8394, (79.70, 7.34, 80.02, 8.56),
    ),
    # North Central Province (LK-7)
    DistrictSeed(
        "LK-71", "LK-7", "North Central", "උතුරු මැද", "வடமத்திய",
        "Anuradhapura", "අනුරාධපුරය", "அனுராதபுரம்",
        959553, 7179.0, 5.9, 8.3114, 80.4037, (80.02, 8.12, 80.75, 8.56),
    ),
    DistrictSeed(
        "LK-72", "LK-7", "North Central", "උතුරු මැද", "வடமத்திய",
        "Polonnaruwa", "පොළොන්නරුව", "பொலன்னறுவை",
        447338, 3293.0, 0.0, 7.9403, 81.0188, (80.75, 7.72, 81.32, 8.15),
    ),
    # Uva Province (LK-8)
    DistrictSeed(
        "LK-81", "LK-8", "Uva", "ඌව", "ஊவா",
        "Badulla", "බදුල්ල", "பதுளை",
        871764, 2861.0, 8.6, 6.9934, 81.0550, (80.96, 6.72, 81.24, 7.45),
    ),
    DistrictSeed(
        "LK-82", "LK-8", "Uva", "ඌව", "ஊவா",
        "Monaragala", "මොණරාගල", "மொனராகலை",
        527286, 5639.0, 0.0, 6.8728, 81.3507, (80.96, 6.45, 81.24, 6.72),
    ),
    # Sabaragamuwa Province (LK-9)
    DistrictSeed(
        "LK-91", "LK-9", "Sabaragamuwa", "සබරගමුව", "சபரகமுவ",
        "Ratnapura", "රත්නපුර", "இரத்தினபுரி",
        1145138, 3275.0, 9.1, 6.6828, 80.3992, (80.32, 6.34, 80.96, 6.76),
    ),
    DistrictSeed(
        "LK-92", "LK-9", "Sabaragamuwa", "සබරගමුව", "சபரகமுவ",
        "Kegalle", "කෑගල්ල", "கேகாலை",
        870163, 1693.0, 1.9, 7.2513, 80.3464, (80.22, 6.98, 80.45, 7.34),
    ),
)

# High-burden & Pilot MOH Areas (Colombo CMC explicitly modeled under LK-11)
MOH_AREAS_SEED: tuple[MohSeed, ...] = (
    MohSeed(
        "MOH-LK11-CMC", "LK-11",
        "Colombo Municipal Council (CMC)", "කොළඹ මහ නගර සභාව (CMC)", "கொழும்பு மாநகர சபை (CMC)",
        True, 561314, 6.9271, 79.8612, (79.83, 6.87, 79.90, 6.97),
    ),
    MohSeed(
        "MOH-LK11-MAHARAGAMA", "LK-11",
        "Maharagama", "මහරගම", "மகரகம",
        False, 212000, 6.8480, 79.9265, (79.90, 6.81, 79.98, 6.89),
    ),
    MohSeed(
        "MOH-LK11-DEHIWALA", "LK-11",
        "Dehiwala", "දෙහිවල", "தெஹிவளை",
        False, 184468, 6.8402, 79.8650, (79.83, 6.81, 79.90, 6.87),
    ),
    MohSeed(
        "MOH-LK11-KADUWELA", "LK-11",
        "Kaduwela", "කඩුවෙල", "கடுவெல",
        False, 270000, 6.9333, 79.9833, (79.90, 6.89, 80.06, 6.97),
    ),
    MohSeed(
        "MOH-LK12-GAMPAHA", "LK-12",
        "Gampaha", "ගම්පහ", "கம்பஹா",
        False, 198000, 7.0873, 80.0144, (79.95, 7.03, 80.08, 7.15),
    ),
    MohSeed(
        "MOH-LK12-KELANIYA", "LK-12",
        "Kelaniya", "කැලණිය", "களனி",
        False, 134693, 6.9553, 79.9220, (79.86, 6.98, 79.98, 7.03),
    ),
    MohSeed(
        "MOH-LK13-KALUTARA", "LK-13",
        "Kalutara", "කළුතර", "களுத்துறை",
        False, 165000, 6.5854, 79.9607, (79.92, 6.52, 80.06, 6.66),
    ),
    MohSeed(
        "MOH-LK21-KANDY-MC", "LK-21",
        "Kandy Municipal Council", "මහනුවර මහ නගර සභාව", "கண்டி மாநகர சபை",
        False, 125351, 7.2906, 80.6337, (80.58, 7.24, 80.69, 7.34),
    ),
    MohSeed(
        "MOH-LK32-MATARA", "LK-32",
        "Matara", "මාතර", "மாத்தறை",
        False, 120000, 5.9549, 80.5550, (80.50, 5.92, 80.62, 6.02),
    ),
    MohSeed(
        "MOH-LK41-JAFFNA", "LK-41",
        "Jaffna", "යාපනය", "யாழ்ப்பாணம்",
        False, 92000, 9.6615, 80.0255, (79.96, 9.62, 80.09, 9.72),
    ),
)

# Pilot GN Divisions (Maharagama, Colombo CMC, Gampaha)
GN_DIVISIONS_SEED: tuple[GnSeed, ...] = (
    GnSeed(
        "GN-LK11-524A", "MOH-LK11-MAHARAGAMA", "LK-11",
        "Maharagama Central (524A)", "මහරගම මධ්‍යම (524A)", "மகரகம மத்திய (524A)",
        14200, 6.8480, 79.9265, (79.91, 6.83, 79.95, 6.86),
    ),
    GnSeed(
        "GN-LK11-524B", "MOH-LK11-MAHARAGAMA", "LK-11",
        "Nawinna (524B)", "නාවින්න (524B)", "நாவின்ன (524B)",
        11850, 6.8570, 79.9160, (79.90, 6.85, 79.94, 6.88),
    ),
    GnSeed(
        "GN-LK11-CMC-01", "MOH-LK11-CMC", "LK-11",
        "Cinnamon Gardens (CMC-01)", "කුරුඳුවත්ත (CMC-01)", "கறுவாத்தோட்டம் (CMC-01)",
        19500, 6.9120, 79.8640, (79.85, 6.90, 79.88, 6.93),
    ),
    GnSeed(
        "GN-LK11-CMC-02", "MOH-LK11-CMC", "LK-11",
        "Borella North (CMC-02)", "බොරැල්ල උතුර (CMC-02)", "பொரளை வடக்கு (CMC-02)",
        24300, 6.9180, 79.8820, (79.87, 6.91, 79.90, 6.94),
    ),
    GnSeed(
        "GN-LK12-GAM-01", "MOH-LK12-GAMPAHA", "LK-12",
        "Gampaha Town (GAM-01)", "ගම්පහ නගරය (GAM-01)", "கம்பஹா நகரம் (GAM-01)",
        16400, 7.0873, 80.0144, (79.99, 7.07, 80.04, 7.11),
    ),
)
