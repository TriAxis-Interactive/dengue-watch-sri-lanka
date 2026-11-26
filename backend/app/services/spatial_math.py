from __future__ import annotations

import hashlib
import json
from typing import Any

# Conservative Sri Lanka national maritime/land bounding box (WGS 84)
SRI_LANKA_MIN_LAT = 5.85
SRI_LANKA_MAX_LAT = 9.95
SRI_LANKA_MIN_LNG = 79.45
SRI_LANKA_MAX_LNG = 81.95


def is_in_sri_lanka_bbox(lat: float, lng: float) -> bool:
    return (
        SRI_LANKA_MIN_LAT <= lat <= SRI_LANKA_MAX_LAT
        and SRI_LANKA_MIN_LNG <= lng <= SRI_LANKA_MAX_LNG
    )


def rect_to_multipolygon(
    min_lng: float,
    min_lat: float,
    max_lng: float,
    max_lat: float,
) -> dict[str, Any]:
    """Create a valid counter-clockwise WGS-84 GeoJSON MultiPolygon from bounds."""
    ring = [
        [round(min_lng, 5), round(min_lat, 5)],
        [round(max_lng, 5), round(min_lat, 5)],
        [round(max_lng, 5), round(max_lat, 5)],
        [round(min_lng, 5), round(max_lat, 5)],
        [round(min_lng, 5), round(min_lat, 5)],
    ]
    return {"type": "MultiPolygon", "coordinates": [[ring]]}


def validate_multipolygon(geometry: dict[str, Any]) -> bool:
    """Validate GeoJSON MultiPolygon structural integrity (closed rings, valid WGS-84 bounds)."""
    if geometry.get("type") != "MultiPolygon":
        return False
    coords = geometry.get("coordinates")
    if not isinstance(coords, list) or not coords:
        return False
    for polygon in coords:
        if not isinstance(polygon, list) or not polygon:
            return False
        for ring in polygon:
            if not isinstance(ring, list) or len(ring) < 4:
                return False
            if ring[0] != ring[-1]:
                return False
            for pt in ring:
                if not isinstance(pt, list) or len(pt) < 2:
                    return False
                lng, lat = pt[0], pt[1]
                if not (-180.0 <= lng <= 180.0 and -90.0 <= lat <= 90.0):
                    return False
    return True


def _point_in_ring(lng: float, lat: float, ring: list[list[float]]) -> bool:
    """Ray-casting point-in-ring test including boundary edges."""
    inside = False
    n = len(ring)
    for i in range(n - 1):
        x1, y1 = ring[i][0], ring[i][1]
        x2, y2 = ring[i + 1][0], ring[i + 1][1]

        # Exact boundary check on axis-aligned or collinear segment
        if (
            min(x1, x2) <= lng <= max(x1, x2)
            and min(y1, y2) <= lat <= max(y1, y2)
            and abs((x2 - x1) * (lat - y1) - (y2 - y1) * (lng - x1)) < 1e-12
        ):
            return True

        intersects = (y1 > lat) != (y2 > lat)
        if intersects:
            x_intersect = (x2 - x1) * (lat - y1) / (y2 - y1) + x1
            if lng <= x_intersect:
                inside = not inside
    return inside


def point_in_multipolygon(lat: float, lng: float, geometry: dict[str, Any]) -> bool:
    """Return True if (lat, lng) lies inside or on the boundary of a GeoJSON MultiPolygon."""
    if geometry.get("type") != "MultiPolygon":
        return False
    for polygon in geometry["coordinates"]:
        exterior = polygon[0]
        if not _point_in_ring(lng, lat, exterior):
            continue
        in_hole = any(_point_in_ring(lng, lat, hole) for hole in polygon[1:])
        if not in_hole:
            return True
    return False


def multipolygon_to_wkt(geometry: dict[str, Any]) -> str:
    """Serialize GeoJSON MultiPolygon into EWKT with SRID=4326 for PostGIS."""
    polygons_wkt: list[str] = []
    for polygon in geometry["coordinates"]:
        rings_wkt: list[str] = []
        for ring in polygon:
            pts = ", ".join(f"{pt[0]} {pt[1]}" for pt in ring)
            rings_wkt.append(f"({pts})")
        polygons_wkt.append(f"({', '.join(rings_wkt)})")
    return f"SRID=4326;MULTIPOLYGON({', '.join(polygons_wkt)})"


def compute_etag(payload: dict[str, Any]) -> str:
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:24]
    return f'"{digest}"'
