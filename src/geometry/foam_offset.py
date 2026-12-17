"""Parametric EVA foam thickness & bevel-angle offsetting."""
import math
from typing import List, Tuple
from shapely.geometry import Polygon, Point


def compute_bevel_offset_mm(thickness_mm: float, bevel_angle_deg: float) -> float:
    """Calculate radial edge offset needed to compensate for foam thickness and bevel angle.

    For a straight butt joint (0 deg), half-thickness compensation keeps inner/outer seams aligned.
    For a 45 deg mitred bevel, offset = thickness * tan(angle / 2) as an approximation.
    """
    if thickness_mm <= 0:
        return 0.0
    angle_rad = math.radians(max(0.0, min(bevel_angle_deg, 80.0)))
    return round(thickness_mm * math.tan(angle_rad / 2.0), 3)


def apply_foam_compensation(
    points: List[Tuple[float, float]],
    thickness_mm: float = 5.0,
    bevel_angle_deg: float = 45.0,
    seam_allowance_mm: float = 0.0,
) -> dict:
    """Return original inner contour, compensated outer cut contour, and metadata."""
    inner_poly = Polygon(points)
    if not inner_poly.is_valid:
        inner_poly = inner_poly.buffer(0)

    offset = compute_bevel_offset_mm(thickness_mm, bevel_angle_deg) + seam_allowance_mm
    outer_poly = inner_poly.buffer(offset, join_style=2)  # mitre join

    return {
        "inner_polygon": inner_poly,
        "outer_polygon": outer_poly,
        "offset_mm": round(offset, 3),
        "area_inner_mm2": round(inner_poly.area, 2),
        "area_outer_mm2": round(outer_poly.area, 2),
    }


def generate_registration_notches(poly: Polygon, spacing_mm: float = 40.0) -> List[Tuple[float, float]]:
    """Generate evenly spaced registration notch coordinates along the polygon perimeter."""
    boundary = poly.exterior
    length = boundary.length
    if length <= 0 or spacing_mm <= 0:
        return []

    num_notches = max(2, int(length // spacing_mm))
    notches = []
    for i in range(num_notches):
        dist = (i / num_notches) * length
        pt: Point = boundary.interpolate(dist)
        notches.append((round(pt.x, 2), round(pt.y, 2)))
    return notches
