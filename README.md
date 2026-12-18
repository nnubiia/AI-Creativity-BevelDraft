# BevelDraft: EVA Foam Prop & Cosplay Pattern Drafting Prototype

An experimental Python workflow for **FGCT6020 — Artificial Intelligence and Creativity (2026/27)**.
It explores mixed-initiative, material-aware pattern drafting for high-density EVA foam (2mm, 5mm, 10mm) by combining:
- Optional promptable 2D segmentation (`MobileSAM` / OpenCV contour fallback)
- Parametric thickness & bevel-angle seam offsetting (`Shapely`)
- 3D mesh curvature evaluation & relief-dart flagging (`Trimesh`)
- Layered SVG export with registration notches and a 100mm × 100mm calibration square (`svgwrite`)

## Repository Structure
```
beveldraft-eva-foam/
├── configs/
│   └── default.yaml          # Reproducible parameters (seeds, foam thickness, bevel angles)
├── src/
│   ├── __init__.py
│   ├── segmentation/
│   │   ├── __init__.py
│   │   └── contour_extract.py # Mask/contour extraction (OpenCV baseline + MobileSAM hook)
│   ├── geometry/
│   │   ├── __init__.py
│   │   ├── foam_offset.py     # Thickness & bevel-angle compensation + registration notches
│   │   └── mesh_curvature.py  # Discrete Gaussian curvature check via Trimesh
│   └── export/
│       ├── __init__.py
│       └── svg_exporter.py    # Layered SVG output with 100mm calibration box
├── run_prototype.py           # CLI entry point to run a reproducible test build
├── run_advanced_draft.py      # Standalone interactive experiment script
├── pyproject.toml             # Project metadata & dependencies
├── requirements.txt           # Pip-friendly dependency list
└── .gitignore
```

## Quick Start
```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt

python run_prototype.py --config configs/default.yaml
```
Output SVGs will be saved to `outputs/` with:
- **Red stroke**: Outer cut path (thickness-compensated)
- **Blue dashed stroke**: Inner seam / fold / score guide
- **Green stroke**: Matching registration notches & labels
- **Black square**: Mandatory `100mm × 100mm` print-scale calibration box

## Reproducibility
Random seeds (`seed=42` by default) are set across `random`, `numpy`, and `torch` (if installed) in `run_prototype.py`.
