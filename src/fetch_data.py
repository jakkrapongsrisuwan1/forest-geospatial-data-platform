"""
Data ingestion module:
1. Demo mode: generates realistic synthetic Sentinel-2 Red (B04) and NIR (B08) arrays.
2. STAC mode: fetches free Sentinel-2 L2A bands from Microsoft Planetary Computer.
"""
import json
from pathlib import Path
from typing import Tuple, Dict, Any, List
import numpy as np


def load_aoi_bounds(geojson_path: str) -> List[float]:
    """Extract [minx, miny, maxx, maxy] in EPSG:4326 from a GeoJSON file."""
    with open(geojson_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    coords = data["features"][0]["geometry"]["coordinates"][0]
    lons = [c[0] for c in coords]
    lats = [c[1] for c in coords]
    return [min(lons), min(lats), max(lons), max(lats)]


def generate_demo_data(output_dir: Path, size: int = 200) -> Tuple[np.ndarray, np.ndarray, Dict[str, Any], str]:
    """Generate synthetic Sentinel-2 B04 (Red) and B08 (NIR) data for quick testing."""
    np.random.seed(42)
    y, x = np.mgrid[0:size, 0:size]

    canopy_pattern = (
        0.5
        + 0.25 * np.sin(x / 20.0) * np.cos(y / 20.0)
        + 0.15 * np.sin((x + y) / 15.0)
        + np.random.normal(0, 0.05, (size, size))
    )
    canopy_pattern = np.clip(canopy_pattern, 0.1, 0.95)

    red = np.clip(0.18 - 0.14 * canopy_pattern, 0.02, 0.30).astype(np.float32)
    nir = np.clip(0.15 + 0.40 * canopy_pattern, 0.10, 0.65).astype(np.float32)

    try:
        from rasterio.transform import from_bounds
        transform = from_bounds(487000, 2076000, 487000 + size * 10, 2076000 + size * 10, size, size)
    except ImportError:
        # Fallback affine tuple (a, b, c, d, e, f) if rasterio is not installed
        transform = (10.0, 0.0, 487000.0, 0.0, -10.0, 2076000.0 + size * 10)

    profile = {
        "driver": "GTiff",
        "height": size,
        "width": size,
        "count": 1,
        "dtype": "float32",
        "crs": "EPSG:32647",
        "transform": transform,
        "nodata": -9999.0,
    }
    print(f"[INFO] Generated synthetic Sentinel-2 demo dataset ({size}x{size} px, 10m resolution).")
    return red, nir, profile, "DEMO_SYNTHETIC_S2"


def fetch_sentinel2_stac(
    geojson_path: str, start_date: str, end_date: str, max_cloud: int = 20
) -> Tuple[np.ndarray, np.ndarray, Dict[str, Any], str]:
    """Fetch least-cloudy Sentinel-2 L2A B04 & B08 from Microsoft Planetary Computer (Free)."""
    import pystac_client
    import planetary_computer
    import rasterio
    from rasterio.windows import from_bounds as window_from_bounds
    from pyproj import Transformer

    bbox = load_aoi_bounds(geojson_path)
    print(f"[INFO] Searching free Sentinel-2 L2A imagery for bbox={bbox} ({start_date} to {end_date})...")

    catalog = pystac_client.Client.open(
        "https://planetarycomputer.microsoft.com/api/stac/v1",
        modifier=planetary_computer.sign_inplace,
    )

    search = catalog.search(
        collections=["sentinel-2-l2a"],
        bbox=bbox,
        datetime=f"{start_date}/{end_date}",
        query={"eo:cloud_cover": {"lt": max_cloud}},
    )

    items = list(search.items())
    if not items:
        raise RuntimeError("No cloud-free Sentinel-2 scenes found. Try widening the date range or cloud limit.")

    best_item = sorted(items, key=lambda x: x.properties.get("eo:cloud_cover", 100))[0]
    scene_id = best_item.id
    cloud = best_item.properties.get("eo:cloud_cover", "N/A")
    print(f"[INFO] Selected scene: {scene_id} (Cloud cover: {cloud}%)")

    red_href = best_item.assets["B04"].href
    nir_href = best_item.assets["B08"].href

    with rasterio.open(red_href) as src_red, rasterio.open(nir_href) as src_nir:
        transformer = Transformer.from_crs("EPSG:4326", src_red.crs, always_xy=True)
        minx, miny = transformer.transform(bbox[0], bbox[1])
        maxx, maxy = transformer.transform(bbox[2], bbox[3])

        window = window_from_bounds(minx, miny, maxx, maxy, transform=src_red.transform)
        red = src_red.read(1, window=window).astype(np.float32) / 10000.0
        nir = src_nir.read(1, window=window).astype(np.float32) / 10000.0

        profile = src_red.profile.copy()
        profile.update(
            height=red.shape[0],
            width=red.shape[1],
            transform=src_red.window_transform(window),
            dtype="float32",
            count=1,
            nodata=-9999.0,
        )

    return red, nir, profile, scene_id
