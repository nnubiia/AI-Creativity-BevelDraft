import argparse
import json
import math
from pathlib import Path
import numpy as np
from shapely.geometry import Polygon
import svgwrite


DENSITY_PRESETS = {
    "45": {"label": "45 kg/m3 soft/craft EVA", "stretch_factor": 1.04},
    "85": {"label": "85 kg/m3 high-density EVA", "stretch_factor": 1.02},
    "100": {"label": "100 kg/m3 firm/hd EVA", "stretch_factor": 1.01},
}


def compute_bevel_offset_mm(
    thickness_mm: float,
    bevel_angle_deg: float,
    seam_allowance_mm: float = 0.0,
    stretch_factor: float = 1.0,
) -> float:
    """Calculate mitred offset in mm for thick foam joinery."""
    half_rad = math.radians(max(0.0, min(89.0, bevel_angle_deg)) / 2.0)
    mitre_offset = thickness_mm * math.tan(half_rad)
    return (mitre_offset + seam_allowance_mm) * stretch_factor


def build_shape_polygon(shape_type: str, dims: dict) -> list[tuple[float, float]]:
    """Generate a closed 2D mm polygon from shape presets and user measurements."""
    w = float(dims.get("width_mm", 140.0))
    h = float(dims.get("height_mm", 130.0))
    taper = float(dims.get("taper_mm", 25.0))
    arch_depth = float(dims.get("arch_depth_mm", 28.0))
    segments = int(dims.get("segments", 24))

    if shape_type == "pauldron":
        # Curved shoulder shell profile with top crown curve and flared bottom edge
        top_pts = []
        for i in range(segments + 1):
            t = i / segments
            x = t * w
            # Gentle dome arch across top edge
            y = arch_depth * math.sin(math.pi * t)
            top_pts.append((x, y))

        bottom_pts = [
            (w + taper, h),
            (w * 0.5, h + arch_depth * 0.35),
            (-taper, h),
        ]
        return top_pts + bottom_pts

    if shape_type == "cowl_arch":
        # Domed hood/cowl panel with curved crown and side return
        pts = []
        for i in range(segments + 1):
            t = i / segments
            angle = math.pi * t
            x = (w * 0.5) * (1.0 - math.cos(angle))
            y = h - (h - arch_depth) * math.sin(angle)
            pts.append((x, y))
        pts.append((w, h))
        pts.append((0.0, h))
        return pts

    if shape_type == "bracer":
        # Tapered forearm cuff profile (narrower at wrist, wider at elbow/forearm)
        narrow = max(20.0, w - taper)
        offset_x = (w - narrow) / 2.0
        return [
            (offset_x, 0.0),
            (offset_x + narrow, 0.0),
            (w, h),
            (0.0, h),
        ]

    if shape_type == "custom_polygon":
        raw_pts = dims.get("points_mm", [])
        if len(raw_pts) < 3:
            raise ValueError("custom_polygon requires at least 3 (x, y) points in mm.")
        return [(float(x), float(y)) for x, y in raw_pts]

    raise ValueError(f"Unsupported shape_type: {shape_type}")


def sample_notches(outer_coords: list[tuple[float, float]], spacing_mm: float) -> list[tuple[float, float]]:
    """Place evenly spaced alignment points along the outer perimeter."""
    if spacing_mm <= 0 or len(outer_coords) < 2:
        return []

    pts = [np.array(p, dtype=float) for p in outer_coords]
    if not np.allclose(pts[0], pts[-1]):
        pts.append(pts[0])

    seg_lengths = [float(np.linalg.norm(pts[i + 1] - pts[i])) for i in range(len(pts) - 1)]
    total_len = sum(seg_lengths)
    count = max(2, int(total_len // spacing_mm))
    step = total_len / count

    notches = []
    target_dist = step * 0.5
    accum = 0.0
    seg_idx = 0

    while len(notches) < count and seg_idx < len(seg_lengths):
        seg_len = seg_lengths[seg_idx]
        if accum + seg_len >= target_dist:
            ratio = (target_dist - accum) / seg_len if seg_len > 0 else 0.0
            p = pts[seg_idx] + ratio * (pts[seg_idx + 1] - pts[seg_idx])
            notches.append((float(p[0]), float(p[1])))
            target_dist += step
        else:
            accum += seg_len
            seg_idx += 1

    return notches


def export_pattern_svg(
    out_path: Path,
    base_pts: list[tuple[float, float]],
    offset_mm: float,
    notch_spacing_mm: float,
    calibration_box_mm: float = 100.0,
) -> dict:
    """Export layered SVG with cut, score, notches, and physical mm scale box."""
    poly = Polygon(base_pts)
    if not poly.is_valid:
        poly = poly.buffer(0)

    outer_poly = poly.buffer(offset_mm, join_style=2)  # mitre join
    outer_coords = list(outer_poly.exterior.coords)
    inner_coords = list(poly.exterior.coords)

    notches = sample_notches(outer_coords, notch_spacing_mm)

    all_x = [p[0] for p in outer_coords] + [0.0]
    all_y = [p[1] for p in outer_coords] + [0.0]
    min_x, min_y = min(all_x), min(all_y)

    # Shift coordinates so everything sits cleanly inside positive mm canvas space
    margin = 15.0
    shift_x = -min_x + margin
    shift_y = -min_y + margin

    shifted_inner = [(x + shift_x, y + shift_y) for x, y in inner_coords]
    shifted_outer = [(x + shift_x, y + shift_y) for x, y in outer_coords]
    shifted_notches = [(x + shift_x, y + shift_y) for x, y in notches]

    max_outer_x = max(p[0] for p in shifted_outer)
    max_outer_y = max(p[1] for p in shifted_outer)

    cal_x = max_outer_x + 20.0
    cal_y = margin
    canvas_w = cal_x + calibration_box_mm + margin
    canvas_h = max(max_outer_y + margin, cal_y + calibration_box_mm + margin)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    dwg = svgwrite.Drawing(
        filename=str(out_path),
        size=(f"{canvas_w:.2f}mm", f"{canvas_h:.2f}mm"),
        viewBox=f"0 0 {canvas_w:.2f} {canvas_h:.2f}",
    )

    cut_group = dwg.g(id="cut_lines", stroke="#E53E3E", fill="none", stroke_width="0.6")
    score_group = dwg.g(
        id="score_lines",
        stroke="#3182CE",
        fill="none",
        stroke_width="0.5",
        stroke_dasharray="3,2",
    )
    notch_group = dwg.g(id="registration_notches", stroke="#38A169", fill="#38A169", stroke_width="0.4")
    guide_group = dwg.g(id="calibration_guide", stroke="#111111", fill="none", stroke_width="0.5")

    cut_group.add(dwg.polygon(points=shifted_outer))
    score_group.add(dwg.polygon(points=shifted_inner))

    for idx, (nx, ny) in enumerate(shifted_notches, start=1):
        notch_group.add(dwg.circle(center=(nx, ny), r=1.2))
        notch_group.add(dwg.text(f"N{idx}", insert=(nx + 1.8, ny - 1.5), font_size="3.5px"))

    guide_group.add(dwg.rect(insert=(cal_x, cal_y), size=(calibration_box_mm, calibration_box_mm)))
    guide_group.add(
        dwg.text(
            f"{int(calibration_box_mm)}mm x {int(calibration_box_mm)}mm SCALE",
            insert=(cal_x, cal_y - 3.0),
            fill="#111111",
            stroke="none",
            font_size="4.0px",
        )
    )

    dwg.add(cut_group)
    dwg.add(score_group)
    dwg.add(notch_group)
    dwg.add(guide_group)
    dwg.save()

    return {
        "svg_path": str(out_path),
        "offset_mm": round(offset_mm, 3),
        "inner_area_mm2": round(poly.area, 2),
        "outer_area_mm2": round(outer_poly.area, 2),
        "notch_count": len(shifted_notches),
    }


def prompt_interactive() -> dict:
    """Collect shape and measurement inputs directly from the terminal."""
    print("\n--- BevelDraft Advanced Pattern Generator ---")
    print("Shapes: 1) pauldron   2) cowl_arch   3) bracer   4) custom_polygon")
    choice = input("Select shape [1-4, default 1]: ").strip() or "1"
    shape_map = {
        "1": "pauldron",
        "2": "cowl_arch",
        "3": "bracer",
        "4": "custom_polygon",
    }
    shape_type = shape_map.get(choice, "pauldron")

    dims = {}
    if shape_type == "custom_polygon":
        raw = input("Enter points in mm as 'x1,y1; x2,y2; x3,y3; ...': ").strip()
        pts = []
        for pair in raw.split(";"):
            if "," in pair:
                x_str, y_str = pair.split(",", 1)
                pts.append((float(x_str.strip()), float(y_str.strip())))
        dims["points_mm"] = pts
    else:
        dims["width_mm"] = float(input("Width in mm [default 140]: ").strip() or "140")
        dims["height_mm"] = float(input("Height in mm [default 130]: ").strip() or "130")
        if shape_type in ("pauldron", "bracer"):
            dims["taper_mm"] = float(input("Taper in mm [default 25]: ").strip() or "25")
        if shape_type in ("pauldron", "cowl_arch"):
            dims["arch_depth_mm"] = float(input("Arch depth in mm [default 28]: ").strip() or "28")

    thickness_mm = float(input("Foam thickness in mm [default 5.0]: ").strip() or "5.0")
    bevel_angle_deg = float(input("Bevel angle in degrees [default 45.0]: ").strip() or "45.0")
    seam_allowance_mm = float(input("Extra seam allowance in mm [default 0.0]: ").strip() or "0.0")
    notch_spacing_mm = float(input("Notch spacing in mm [default 40.0]: ").strip() or "40.0")

    print("Foam density preset: 1) 45 kg/m3   2) 85 kg/m3   3) 100 kg/m3   4) none (1.0x)")
    d_choice = input("Select density preset [default 4]: ").strip() or "4"
    density_map = {"1": "45", "2": "85", "3": "100"}
    density_key = density_map.get(d_choice)

    name = input("Output base name [default custom_piece]: ").strip() or "custom_piece"

    return {
        "name": name,
        "shape_type": shape_type,
        "dims": dims,
        "thickness_mm": thickness_mm,
        "bevel_angle_deg": bevel_angle_deg,
        "seam_allowance_mm": seam_allowance_mm,
        "notch_spacing_mm": notch_spacing_mm,
        "density_key": density_key,
    }


def main():
    parser = argparse.ArgumentParser(description="Standalone advanced BevelDraft pattern generator.")
    parser.add_argument("--from-json", type=str, help="Path to JSON file with shape and measurement settings.")
    parser.add_argument("--out-dir", type=str, default="outputs_advanced", help="Output folder for generated SVGs.")
    args = parser.parse_args()

    if args.from_json:
        cfg = json.loads(Path(args.from_json).read_text(encoding="utf-8"))
    else:
        cfg = prompt_interactive()

    stretch_factor = 1.0
    if cfg.get("density_key") in DENSITY_PRESETS:
        stretch_factor = DENSITY_PRESETS[cfg["density_key"]]["stretch_factor"]

    offset_mm = compute_bevel_offset_mm(
        thickness_mm=float(cfg.get("thickness_mm", 5.0)),
        bevel_angle_deg=float(cfg.get("bevel_angle_deg", 45.0)),
        seam_allowance_mm=float(cfg.get("seam_allowance_mm", 0.0)),
        stretch_factor=stretch_factor,
    )

    base_pts = build_shape_polygon(cfg.get("shape_type", "pauldron"), cfg.get("dims", {}))
    out_file = Path(args.out_dir) / f"{cfg.get('name', 'piece')}_{cfg.get('shape_type', 'pauldron')}.svg"

    summary = export_pattern_svg(
        out_path=out_file,
        base_pts=base_pts,
        offset_mm=offset_mm,
        notch_spacing_mm=float(cfg.get("notch_spacing_mm", 40.0)),
    )
    print("\nGenerated pattern summary:")
    for k, v in summary.items():
        print(f"  {k}: {v}")


if __name__ == "__main__":
    main()