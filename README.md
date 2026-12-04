# 🌲 Forest Geospatial Data Platform

**Open-Source Forest Above-Ground Biomass (AGB) & Carbon Monitoring Pipeline using 100% Free Satellite Data**  
*(ระบบข้อมูลป่าไม้ AGB และ Carbon Monitoring โดยใช้ข้อมูลดาวเทียมฟรีทั้งหมด)*

An engineering-oriented geospatial data pipeline that ingests free **Sentinel-2 L2A** imagery via the **Microsoft Planetary Computer STAC API** (no API key required), validates geospatial metadata and band quality, computes vegetation indices, estimates AGB & Carbon Stock ($tC$, $tCO_2e$), and exports analysis-ready **GeoTIFF**, **CSV**, **JSON**, and **PNG** outputs.

---

## 🏗️ System Architecture

```mermaid
flowchart LR
    A[AOI GeoJSON] --> B{Ingestion Mode}
    B -->|--mode stac| C[Microsoft Planetary Computer<br/>Sentinel-2 L2A STAC API]
    B -->|--mode demo| D[Synthetic Sentinel-2<br/>Demo Generator]
    C --> E[Data Quality & Validation<br/>CRS · Dimensions · NoData · Range]
    D --> E
    E --> F[Processing & Modeling<br/>NDVI → AGB → Carbon → tCO2e]
    F --> G[GeoTIFF Maps<br/>ndvi / agb / carbon / co2e]
    F --> H[Reports & Metrics<br/>CSV Summary · DQ JSON · Benchmark JSON]
    F --> I[Visualization<br/>3-Panel PNG Map]
```

---

## 🗺️ Sample Output (Demo Mode — 400 ha)

![Forest Carbon Monitoring Sample Map](docs/images/forest_carbon_map.png)

| Metric | Sample Value |
| :--- | :--- |
| **Scene ID** | `DEMO_SYNTHETIC_S2` |
| **Total Analyzed Area** | 400.00 ha |
| **Total Carbon Stock** | 16,393.45 tC |
| **Total $\text{CO}_2$ Equivalent** | 60,109.33 $tCO_2e$ |

---

## ✨ Key Engineering Features

* **100% Free & Cloud-Native Data**: Queries Cloud-Optimized GeoTIFFs (COG) from Sentinel-2 L2A via STAC API using windowed reads (`rasterio.windows`) to minimize memory footprint.
* **Automated Data Quality Checks (`src/validation.py`)**: Verifies CRS presence, raster dimensions, affine transform, band shape alignment, NoData/NaN percentage, and surface reflectance bounds `[0, 1]` before modeling—exporting `data_quality_report.json`.
* **Built-in Performance Benchmarking (`src/benchmark.py`)**: Tracks per-stage execution time (seconds) and Peak RAM (MB) via `tracemalloc`—exporting `benchmark_report.json`.
* **Unit Tested (`tests/`)**: Automated unit tests covering NDVI edge cases (zero-division), AGB masking, IPCC carbon conversion, and metadata/band validation.
* **Dual Execution Mode**: Run offline with `--mode demo` or fetch real satellite imagery with `--mode stac`.

---

## 📁 Project Structure

```text
forest-geospatial-data-platform/
├── config/
│   └── aoi_sample.geojson        # Sample Area of Interest (Chiang Mai, Thailand)
├── docs/
│   └── images/
│       └── forest_carbon_map.png # Sample 3-panel output map
├── src/
│   ├── fetch_data.py             # STAC API ingestion & synthetic demo generator
│   ├── validation.py             # CRS, raster metadata, NoData & reflectance QA/QC
│   ├── carbon_model.py           # NDVI, AGB (demo), Carbon Stock & tCO2e engine
│   ├── benchmark.py              # Runtime & Peak RAM profiler
│   ├── visualize.py              # 3-panel PNG map generator
│   └── main.py                   # CLI entry point
├── tests/
│   ├── test_carbon_model.py      # Unit tests for NDVI & Carbon math
│   └── test_validation.py        # Unit tests for CRS & Data Quality checks
├── outputs/                      # Generated GeoTIFFs, CSV, JSON & PNGs
├── requirements.txt
└── README.md
```

---

## 🚀 Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Run Offline Demo Mode
```bash
python -m src.main --mode demo
```

### 3. Run with Live Free Sentinel-2 Data (STAC API)
```bash
python -m src.main --mode stac --aoi config/aoi_sample.geojson --start 2025-01-01 --end 2025-03-31
```

---

## 🧪 Unit Tests & Verification

Run the test suite using Python's built-in `unittest` (or `pytest`):

```bash
python -m unittest discover -s tests -v
```

**Test Results (8/8 Passed):**
```text
test_calculate_carbon_and_co2e (test_carbon_model.TestCarbonModel) ... ok
test_calculate_ndvi_standard (test_carbon_model.TestCarbonModel) ... ok
test_calculate_ndvi_zero_denominator (test_carbon_model.TestCarbonModel) ... ok
test_estimate_agb_demo_masking (test_carbon_model.TestCarbonModel) ... ok
test_band_shape_mismatch_fails (test_validation.TestValidation) ... ok
test_full_quality_check_passes (test_validation.TestValidation) ... ok
test_missing_crs_fails (test_validation.TestValidation) ... ok
test_valid_metadata (test_validation.TestValidation) ... ok
----------------------------------------------------------------------
Ran 8 tests in 0.003s — OK
```

---

## ⚡ Performance Benchmark

Measured on Demo Mode (`200 × 200 px`, 10m resolution, 400 ha) using `src/benchmark.py`:

| Pipeline Stage | Runtime (s) | Peak RAM (MB) |
| :--- | :---: | :---: |
| 1. Data Ingestion | ~0.01 s | ~2.5 MB |
| 2. Data Quality Validation | ~0.005 s | ~0.8 MB |
| 3. NDVI → AGB → Carbon Modeling | ~0.02 s | ~3.2 MB |
| 4. Visualization (3-Panel PNG) | ~0.45 s | ~18.0 MB |
| **Total Pipeline** | **< 0.60 s** | **< 20 MB** |

*(Note: Actual runtime and RAM in `--mode stac` depend on AOI size and network bandwidth; full metrics are saved automatically to `outputs/benchmark_report.json` on every run.)*

---

## ⚠️ Scientific Methodology & Disclaimer

1. **NDVI**:
   $$\text{NDVI} = \frac{\text{NIR (B08)} - \text{RED (B04)}}{\text{NIR (B08)} + \text{RED (B04)}}$$
2. **AGB Estimation (Empirical Demo Model)**:
   $$\text{AGB (t/ha)} = \max(0, 250 \times \text{NDVI} - 40)$$
   > **⚠️ Scientific Disclaimer:** This linear NDVI-to-AGB equation is strictly an **Empirical Demo Model** designed to demonstrate end-to-end geospatial data engineering. It is **not calibrated or validated** for operational carbon credit accounting. For real-world forest carbon assessments, replace `estimate_agb_demo()` in `src/carbon_model.py` with regionally calibrated allometric equations, LiDAR/TLS-derived models, or field-validated Machine Learning models (e.g., Random Forest / Deep Learning).
3. **Carbon Stock & $\text{CO}_2$ Equivalent (IPCC Guidelines)**:
   * $\text{Carbon Stock (tC/ha)} = \text{AGB} \times 0.47$
   * $\text{CO}_2\text{ Equivalent (tCO}_2\text{e/ha)} = \text{Carbon Stock} \times \frac{44}{12}$

---

## 📄 License
MIT License — free to use, modify, and extend.
