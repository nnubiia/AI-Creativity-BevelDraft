"""Layered SVG pattern exporter with mandatory 100mm x 100mm calibration box."""
from typing import List, Tuple
import svgwrite


def export_pattern_svg(
    output_path: str,
    inner_pts: List[Tuple[float, float]],
    outer_pts: List[Tuple[float, float]],
    notches: List[Tuple[float, float]],
    calibration_mm: float = 100.0,
    label: str = "Pattern Piece A1",
) -> str:
    """Export a layered SVG in millimetre units for cutting and scale verification."""
    all_x = [p[0] for p in outer_pts] + [0, calibration_mm]
    all_y = [p[1] for p in outer_pts] + [0, calibration_mm]
    margin = 20.0
    width = max(all_x) - min(all_x) + margin * 2 + calibration_mm + 20.0
    height = max(all_y) - min(all_y) + margin * 2

    dwg = svgwrite.Drawing(
        output_path,
        size=(f"{width:.1f}mm", f"{height:.1f}mm"),
        viewBox=f"0 0 {width:.1f} {height:.1f}",
    )

    cut_layer = dwg.g(id="cut_lines", stroke="red", fill="none", stroke_width=0.5)
    score_layer = dwg.g(id="score_lines", stroke="blue", fill="none", stroke_width=0.35, stroke_dasharray="3,2")
    notch_layer = dwg.g(id="registration_notches", stroke="green", fill="green")
    cal_layer = dwg.g(id="calibration_box", stroke="black", fill="none", stroke_width=0.4)

    tx = margin - min(p[0] for p in outer_pts)
    ty = margin - min(p[1] for p in outer_pts)

    cut_layer.add(dwg.polygon(points=[(x + tx, y + ty) for x, y in outer_pts]))
    score_layer.add(dwg.polygon(points=[(x + tx, y + ty) for x, y in inner_pts]))

    for idx, (nx, ny) in enumerate(notches, start=1):
        notch_layer.add(dwg.circle(center=(nx + tx, ny + ty), r=1.0))
        notch_layer.add(
            dwg.text(f"N{idx}", insert=(nx + tx + 2, ny + ty - 2), font_size="3.5px", stroke="none")
        )

    # Mandatory 100mm x 100mm scale calibration square
    cal_x = max(p[0] + tx for p in outer_pts) + 15.0
    cal_y = margin
    cal_layer.add(dwg.rect(insert=(cal_x, cal_y), size=(calibration_mm, calibration_mm)))
    cal_layer.add(
        dwg.text(
            f"{int(calibration_mm)}mm x {int(calibration_mm)}mm SCALE CHECK",
            insert=(cal_x + 4, cal_y + calibration_mm / 2),
            font_size="4.5px",
            fill="black",
            stroke="none",
        )
    )
    cal_layer.add(
        dwg.text(label, insert=(margin, margin - 6), font_size="5px", fill="black", stroke="none")
    )

    dwg.add(cut_layer)
    dwg.add(score_layer)
    dwg.add(notch_layer)
    dwg.add(cal_layer)
    dwg.save()
    return output_path
