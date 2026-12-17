"""Discrete Gaussian curvature evaluation for 3D meshes (via Trimesh)."""
import numpy as np

try:
    import trimesh
except ImportError:
    trimesh = None


def evaluate_mesh_curvature(mesh_path: str) -> dict:
    """Load a 3D mesh (.obj/.stl) and return summary discrete Gaussian curvature metrics.

    Non-zero Gaussian curvature indicates compound curves that typically require relief darts
    when flattening onto EVA foam sheets.
    """
    if trimesh is None:
        raise ImportError("trimesh is required for evaluate_mesh_curvature.")

    mesh = trimesh.load(mesh_path, force="mesh")
    curvature = trimesh.curvature.discrete_gaussian_curvature_measure(
        mesh, mesh.vertices, radius=mesh.scale * 0.05
    )
    high_strain_ratio = float(np.mean(np.abs(curvature) > 0.1))
    return {
        "vertices": int(len(mesh.vertices)),
        "faces": int(len(mesh.faces)),
        "mean_abs_curvature": round(float(np.mean(np.abs(curvature))), 4),
        "max_abs_curvature": round(float(np.max(np.abs(curvature))), 4),
        "high_strain_ratio": round(high_strain_ratio, 4),
        "needs_relief_darts": high_strain_ratio > 0.15,
    }
