"""
Data quality and geospatial metadata validation module.
Checks CRS presence, raster dimensions, NoData ratio, and reflectance value ranges.
"""
from typing import Dict, Any, Tuple
import numpy as np


def validate_raster_metadata(profile: Dict[str, Any]) -> Dict[str, Any]:
    """Validate essential geospatial raster metadata (CRS, dimensions, transform, nodata)."""
    errors = []
    warnings = []

    crs = profile.get("crs")
    if not crs:
        errors.append("Missing CRS in raster profile.")

    height = profile.get("height", 0)
    width = profile.get("width", 0)
    if height <= 0 or width <= 0:
        errors.append(f"Invalid raster dimensions: {width}x{height}.")

    if "transform" not in profile or profile["transform"] is None:
        errors.append("Missing affine transform in raster profile.")

    if profile.get("nodata") is None:
        warnings.append("NoData value is not explicitly defined in profile.")

    return {
        "crs": str(crs) if crs else None,
        "dimensions": f"{width}x{height}",
        "dtype": str(profile.get("dtype", "unknown")),
        "nodata": profile.get("nodata"),
        "is_valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
    }


def validate_band_quality(
    red: np.ndarray,
    nir: np.ndarray,
    max_nodata_pct: float = 30.0,
) -> Dict[str, Any]:
    """Check array shape alignment, NaN/NoData percentage, and surface reflectance range [0, 1]."""
    errors = []
    warnings = []

    if red.shape != nir.shape:
        errors.append(f"Band shape mismatch: RED {red.shape} vs NIR {nir.shape}.")

    total_pixels = int(red.size)
    red_nan_pct = float(np.isnan(red).sum() / total_pixels * 100.0) if total_pixels > 0 else 100.0
    nir_nan_pct = float(np.isnan(nir).sum() / total_pixels * 100.0) if total_pixels > 0 else 100.0

    if red_nan_pct > max_nodata_pct or nir_nan_pct > max_nodata_pct:
        warnings.append(
            f"High NoData/NaN ratio detected (RED: {red_nan_pct:.2f}%, NIR: {nir_nan_pct:.2f}%)."
        )

    red_valid = red[~np.isnan(red)]
    nir_valid = nir[~np.isnan(nir)]

    if red_valid.size > 0 and (float(red_valid.min()) < 0.0 or float(red_valid.max()) > 1.0):
        warnings.append(
            f"RED reflectance out of expected [0, 1] range: [{red_valid.min():.3f}, {red_valid.max():.3f}]."
        )
    if nir_valid.size > 0 and (float(nir_valid.min()) < 0.0 or float(nir_valid.max()) > 1.0):
        warnings.append(
            f"NIR reflectance out of expected [0, 1] range: [{nir_valid.min():.3f}, {nir_valid.max():.3f}]."
        )

    return {
        "total_pixels": total_pixels,
        "red_nodata_pct": round(red_nan_pct, 2),
        "nir_nodata_pct": round(nir_nan_pct, 2),
        "red_min_max": [round(float(red_valid.min()), 4), round(float(red_valid.max()), 4)] if red_valid.size else None,
        "nir_min_max": [round(float(nir_valid.min()), 4), round(float(nir_valid.max()), 4)] if nir_valid.size else None,
        "is_valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
    }


def run_data_quality_checks(
    red: np.ndarray, nir: np.ndarray, profile: Dict[str, Any]
) -> Tuple[bool, Dict[str, Any]]:
    """Run all metadata and band quality checks and return (passed, report)."""
    meta_report = validate_raster_metadata(profile)
    band_report = validate_band_quality(red, nir)
    passed = meta_report["is_valid"] and band_report["is_valid"]

    report = {
        "passed": passed,
        "metadata_check": meta_report,
        "band_quality_check": band_report,
    }
    return passed, report
