"""CLI runner for the BevelDraft EVA foam pattern drafting prototype."""
import argparse
import os
import random
import yaml
import numpy as np

from src.geometry.foam_offset import apply_foam_compensation, generate_registration_notches
from src.export.svg_exporter import export_pattern_svg


def set_seeds(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)


def demo_pauldron_points() -> list:
    """Simple curved shoulder pauldron silhouette (in mm) for reproducible testing."""
    return [
        (0, 60), (20, 18), (65, 0), (115, 18),
        (135, 60), (125, 110), (95, 130), (40, 130), (10, 110)
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description="Run BevelDraft EVA foam pattern prototype.")
    parser.add_argument("--config", default="configs/default.yaml", help="Path to YAML config file.")
    args = parser.parse_args()

    with open(args.config, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)

    seed = cfg.get("seed", 42)
    set_seeds(seed)

    foam_cfg = cfg["foam"]
    out_cfg = cfg["output"]
    os.makedirs(out_cfg["directory"], exist_ok=True)

    pts = demo_pauldron_points()
    result = apply_foam_compensation(
        pts,
        thickness_mm=foam_cfg["thickness_mm"],
        bevel_angle_deg=foam_cfg["bevel_angle_deg"],
        seam_allowance_mm=foam_cfg["seam_allowance_mm"],
    )

    inner_pts = list(result["inner_polygon"].exterior.coords)
    outer_pts = list(result["outer_polygon"].exterior.coords)
    notches = (
        generate_registration_notches(result["outer_polygon"], out_cfg["notch_spacing_mm"])
        if out_cfg.get("include_notches", True)
        else []
    )

    svg_path = os.path.join(out_cfg["directory"], f"pauldron_{int(foam_cfg['thickness_mm'])}mm_seed{seed}.svg")
    export_pattern_svg(
        output_path=svg_path,
        inner_pts=inner_pts,
        outer_pts=outer_pts,
        notches=notches,
        calibration_mm=out_cfg.get("calibration_box_mm", 100.0),
        label=f"Pauldron A1 | {foam_cfg['thickness_mm']}mm EVA | bevel {foam_cfg['bevel_angle_deg']} deg | seed {seed}",
    )

    print(f"[OK] Saved SVG pattern: {svg_path}")
    print(f"     Offset applied:    {result['offset_mm']} mm")
    print(f"     Inner area:        {result['area_inner_mm2']} mm^2")
    print(f"     Outer area:        {result['area_outer_mm2']} mm^2")
    print(f"     Notches placed:    {len(notches)}")


if __name__ == "__main__":
    main()
