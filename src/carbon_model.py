"""
Biomass & Carbon estimation module.
Converts Sentinel-2 Red & NIR reflectance into NDVI, AGB (t/ha), Carbon Stock (tC/ha), and tCO2e.

IMPORTANT SCIENTIFIC NOTE:
The empirical AGB equation used here (AGB = max(0, 250 * NDVI - 40)) is strictly a
demonstration/placeholder model for pipeline engineering. For operational forest carbon
accounting, it must be calibrated and validated against field plot inventory data
(e.g., allometric equations, TLS/LiDAR, or regional ML models).
"""
from pathlib import Path
from typing import Dict, Tuple, Any
import numpy as np
import pandas as pd


CARBON_FRACTION = 0.47       # IPCC default carbon fraction of dry biomass
CO2_CONVERSION = 44.0 / 12.0 # Molecular weight ratio of CO2 to C


def calculate_ndvi(red: np.ndarray, nir: np.ndarray) -> np.ndarray:
    """Compute Normalized Difference Vegetation Index: (NIR - RED) / (NIR + RED)."""
    denom = nir + red
    with np.errstate(divide="ignore", invalid="ignore"):
        ndvi = np.where(denom > 0, (nir - red) / denom, np.nan)
    return ndvi.astype(np.float32)


def estimate_agb_demo(ndvi: np.ndarray, ndvi_threshold: float = 0.2) -> np.ndarray:
    """
    Empirical Demo Model for Above-Ground Biomass (tonnes dry matter / ha).
    Non-vegetated pixels (NDVI < threshold) are masked to 0.
    """
    agb = np.where(ndvi >= ndvi_threshold, np.maximum(0.0, 250.0 * ndvi - 40.0), 0.0)
    agb = np.where(np.isnan(ndvi), np.nan, agb)
    return agb.astype(np.float32)


def calculate_carbon_and_co2e(agb: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """Convert AGB (t/ha) into Carbon Stock (tC/ha) and CO2 Equivalent (tCO2e/ha)."""
    carbon = (agb * CARBON_FRACTION).astype(np.float32)
    co2e = (carbon * CO2_CONVERSION).astype(np.float32)
    return carbon, co2e


def compute_forest_carbon(
    red: np.ndarray,
    nir: np.ndarray,
    profile: Dict[str, Any],
    output_dir: Path,
    scene_id: str,
    export_geotiff: bool = True,
) -> Tuple[Dict[str, np.ndarray], Dict[str, Any]]:
    """Run NDVI -> AGB -> Carbon -> tCO2e calculation and export GeoTIFF + CSV summary."""
    output_dir.mkdir(parents=True, exist_ok=True)

    ndvi = calculate_ndvi(red, nir)
    agb = estimate_agb_demo(ndvi)
    carbon, co2e = calculate_carbon_and_co2e(agb)

    if export_geotiff:
        import rasterio
        for name, arr in [("ndvi", ndvi), ("agb_tha", agb), ("carbon_tcha", carbon), ("co2e_tha", co2e)]:
            out_tif = output_dir / f"{name}.tif"
            out_arr = np.where(np.isnan(arr), -9999.0, arr).astype(np.float32)
            with rasterio.open(out_tif, "w", **profile) as dst:
                dst.write(out_arr, 1)

    # Compute pixel area in hectares (e.g., 10m x 10m = 100 m2 = 0.01 ha)
    transform = profile["transform"]
    px_width = abs(transform.a) if hasattr(transform, "a") else abs(transform[0])
    px_height = abs(transform.e) if hasattr(transform, "e") else abs(transform[4])
    pixel_area_ha = (px_width * px_height) / 10000.0

    valid_mask = ~np.isnan(ndvi)
    forest_mask = ndvi >= 0.35

    total_area_ha = float(np.sum(valid_mask) * pixel_area_ha)
    forest_area_ha = float(np.sum(forest_mask) * pixel_area_ha)
    total_agb_tonnes = float(np.nansum(agb) * pixel_area_ha)
    total_carbon_tonnes = float(np.nansum(carbon) * pixel_area_ha)
    total_co2e_tonnes = float(np.nansum(co2e) * pixel_area_ha)

    summary = {
        "scene_id": scene_id,
        "total_area_ha": round(total_area_ha, 2),
        "forest_area_ha": round(forest_area_ha, 2),
        "mean_ndvi": round(float(np.nanmean(ndvi)), 4),
        "mean_agb_t_per_ha": round(float(np.nanmean(agb)), 2),
        "total_agb_tonnes": round(total_agb_tonnes, 2),
        "total_carbon_tC": round(total_carbon_tonnes, 2),
        "total_co2e_tCO2e": round(total_co2e_tonnes, 2),
    }

    df = pd.DataFrame([summary])
    df.to_csv(output_dir / "carbon_summary.csv", index=False, encoding="utf-8-sig")

    return {"ndvi": ndvi, "agb": agb, "carbon": carbon, "co2e": co2e}, summary
