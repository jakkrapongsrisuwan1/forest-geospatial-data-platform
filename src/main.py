"""
Main CLI entry point for Forest Geospatial Data Platform.
Usage:
    python -m src.main --mode demo
    python -m src.main --mode stac --aoi config/aoi_sample.geojson --start 2025-01-01 --end 2025-03-31
"""
import argparse
import json
from pathlib import Path
from src.fetch_data import generate_demo_data, fetch_sentinel2_stac
from src.validation import run_data_quality_checks
from src.carbon_model import compute_forest_carbon
from src.visualize import plot_results
from src.benchmark import track_performance


def parse_args():
    parser = argparse.ArgumentParser(description="Forest AGB & Carbon Monitoring Pipeline (Free Data)")
    parser.add_argument("--mode", choices=["demo", "stac"], default="demo", help="Run mode: demo or stac")
    parser.add_argument("--aoi", default="config/aoi_sample.geojson", help="Path to AOI GeoJSON")
    parser.add_argument("--start", default="2025-01-01", help="Start date (YYYY-MM-DD)")
    parser.add_argument("--end", default="2025-03-31", help="End date (YYYY-MM-DD)")
    parser.add_argument("--max-cloud", type=int, default=20, help="Max cloud cover percentage")
    parser.add_argument("--out", default="outputs", help="Output directory")
    return parser.parse_args()


def main():
    args = parse_args()
    output_dir = Path(args.out)
    output_dir.mkdir(parents=True, exist_ok=True)
    benchmark_metrics = {}

    print("=== Forest Geospatial Data Platform ===")

    # Stage 1: Ingestion
    with track_performance("1_data_ingestion", benchmark_metrics):
        if args.mode == "demo":
            red, nir, profile, scene_id = generate_demo_data(output_dir)
        else:
            red, nir, profile, scene_id = fetch_sentinel2_stac(
                args.aoi, args.start, args.end, max_cloud=args.max_cloud
            )

    # Stage 2: Data Quality & Metadata Validation
    with track_performance("2_data_validation", benchmark_metrics):
        passed, dq_report = run_data_quality_checks(red, nir, profile)
        (output_dir / "data_quality_report.json").write_text(
            json.dumps(dq_report, indent=2), encoding="utf-8"
        )
        if not passed:
            raise ValueError(f"Data quality validation failed: {dq_report}")
        print(f"[INFO] Data Quality Validation PASSED (CRS: {dq_report['metadata_check']['crs']})")

    # Stage 3: NDVI -> AGB -> Carbon Modeling
    with track_performance("3_carbon_modeling", benchmark_metrics):
        arrays, summary = compute_forest_carbon(red, nir, profile, output_dir, scene_id)

    # Stage 4: Visualization
    with track_performance("4_visualization", benchmark_metrics):
        map_path = plot_results(arrays, summary, output_dir)

    # Save Benchmark Report
    total_runtime = round(sum(m["runtime_sec"] for m in benchmark_metrics.values()), 4)
    peak_ram = max(m["peak_ram_mb"] for m in benchmark_metrics.values())
    benchmark_report = {
        "mode": args.mode,
        "scene_id": scene_id,
        "total_runtime_sec": total_runtime,
        "max_peak_ram_mb": peak_ram,
        "stages": benchmark_metrics,
    }
    (output_dir / "benchmark_report.json").write_text(
        json.dumps(benchmark_report, indent=2), encoding="utf-8"
    )

    print("\n--- Carbon Monitoring Summary ---")
    for k, v in summary.items():
        print(f"  {k}: {v}")

    print("\n--- Performance Benchmark ---")
    print(f"  Total Runtime: {total_runtime} s | Max Peak RAM: {peak_ram} MB")
    print(f"\n[DONE] Outputs saved to: {output_dir.resolve()}")
    print(f"       Map preview: {map_path}")


if __name__ == "__main__":
    main()
