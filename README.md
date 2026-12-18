# BevelDraft (`beveldraft-eva-foam`)

A modular Python CLI prototype for drafting EVA foam cosplay and prop patterns with thickness-aware bevel offsets, colour-coded SVG layers, registration notches, and a `100 mm × 100 mm` calibration square.

## Repository Structure

```text
beveldraft-eva-foam/
├── configs/
│   └── default.yaml          # Default reproducible config (seed, foam thickness, bevel angle)
├── src/
│   ├── segmentation/
│   │   └── contour_extract.py
│   ├── geometry/
│   │   ├── foam_offset.py
│   │   └── mesh_curvature.py
│   └── export/
│       └── svg_exporter.py
├── run_prototype.py          # Baseline reproducible pauldron demo
├── run_advanced_draft.py     # Standalone interactive experiment script
├── requirements.txt
├── pyproject.toml
└── README.md
```

## Setup

```bash
pip install -r requirements.txt
```

Key dependencies: `OpenCV`, `Shapely`, `Trimesh`, `svgwrite`, `NumPy`, and `PyYAML` (with an optional `MobileSAM` hook for point-prompted segmentation).

## Usage

### 1. Baseline Prototype (`run_prototype.py`)

Runs the default reproducible curved pauldron demo configured via `configs/default.yaml`:

```bash
python run_prototype.py
```

* **Default config:** `5.0 mm` EVA foam, `45.0°` bevel angle, `seed: 42`, `100 mm × 100 mm` calibration square.
* **Output:** `outputs/pauldron_5mm_seed42.svg`
  * Offset applied: `2.071 mm`
  * Inner area: `13,635.0 mm²`
  * Outer area: `14,526.63 mm²`
  * Registration notches: `10`

### 2. Advanced Interactive Script (`run_advanced_draft.py`)

A standalone experiment script for testing custom shapes and measurements without altering the baseline `run_prototype.py` pipeline:

```bash
python run_advanced_draft.py
```

Features:
* Interactive shape selection: `pauldron`, `cowl_arch`, `bracer`, or `custom_polygon`
* Direct millimetre inputs for width, height, taper, foam thickness, bevel angle, extra seam allowance, and notch spacing
* Optional foam density/stretch presets (`45 kg/m³`, `85 kg/m³`, `100 kg/m³`, or `none (1.0x)`)
* Custom output base name saved to `outputs_advanced/`

**Example run (Tapered Bracer):**
* Inputs: `140 mm × 130 mm`, `25 mm` taper, `10 mm` foam, `45°` bevel, `+2 mm` seam allowance, `40 mm` notch spacing, `85 kg/m³` (`1.02x`) preset
* Output: `outputs_advanced/test_bracer.svg`
  * Offset applied: `6.265 mm`
  * Inner area: `16,575.0 mm²`
  * Outer area: `19,966.7 mm²`
  * Alignment notches: `14`

## SVG Layer Key

* **Red solid line:** Outer cut perimeter (thickness-aware bevel offset applied)
* **Blue dashed line:** Inner score/fold reference
* **Green markers:** Registration/alignment notches
* **Black square:** `100 mm × 100 mm` scale check box (verify after printing to catch auto-scaling)

## Notes & Limitations

* Pattern geometry is generated using deterministic Python calculations (`Shapely` and `svgwrite`), not an LLM.
* Current calculations treat EVA foam uniformly; real foam has grain and responds unevenly to heat-shaping. Always verify print scale with the `100 mm × 100 mm` calibration square and test-cut on scrap or cardstock first.
