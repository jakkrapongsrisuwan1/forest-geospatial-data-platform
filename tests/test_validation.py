"""Unit tests for CRS, Raster Metadata, and Band Data Quality checks."""
import unittest
import numpy as np
from src.validation import validate_raster_metadata, validate_band_quality, run_data_quality_checks


class TestValidation(unittest.TestCase):
    def test_valid_metadata(self):
        profile = {"crs": "EPSG:32647", "height": 100, "width": 100, "transform": (10, 0, 0, 0, -10, 0), "nodata": -9999.0}
        res = validate_raster_metadata(profile)
        self.assertTrue(res["is_valid"])
        self.assertEqual(len(res["errors"]), 0)

    def test_missing_crs_fails(self):
        profile = {"crs": None, "height": 100, "width": 100, "transform": (10, 0, 0, 0, -10, 0)}
        res = validate_raster_metadata(profile)
        self.assertFalse(res["is_valid"])
        self.assertTrue(any("Missing CRS" in e for e in res["errors"]))

    def test_band_shape_mismatch_fails(self):
        red = np.ones((10, 10), dtype=np.float32) * 0.1
        nir = np.ones((10, 12), dtype=np.float32) * 0.4
        res = validate_band_quality(red, nir)
        self.assertFalse(res["is_valid"])

    def test_full_quality_check_passes(self):
        red = np.ones((20, 20), dtype=np.float32) * 0.1
        nir = np.ones((20, 20), dtype=np.float32) * 0.5
        profile = {"crs": "EPSG:32647", "height": 20, "width": 20, "transform": (10, 0, 0, 0, -10, 0), "nodata": -9999.0}
        passed, report = run_data_quality_checks(red, nir, profile)
        self.assertTrue(passed)
        self.assertEqual(report["band_quality_check"]["red_nodata_pct"], 0.0)


if __name__ == "__main__":
    unittest.main()
