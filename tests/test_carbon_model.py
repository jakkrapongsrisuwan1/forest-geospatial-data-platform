"""Unit tests for NDVI, AGB, Carbon Stock, and tCO2e calculations."""
import unittest
import numpy as np
from src.carbon_model import (
    calculate_ndvi,
    estimate_agb_demo,
    calculate_carbon_and_co2e,
    CARBON_FRACTION,
    CO2_CONVERSION,
)


class TestCarbonModel(unittest.TestCase):
    def test_calculate_ndvi_standard(self):
        red = np.array([[0.1, 0.2]], dtype=np.float32)
        nir = np.array([[0.5, 0.2]], dtype=np.float32)
        ndvi = calculate_ndvi(red, nir)
        self.assertAlmostEqual(float(ndvi[0, 0]), 0.6666667, places=5)
        self.assertAlmostEqual(float(ndvi[0, 1]), 0.0, places=5)

    def test_calculate_ndvi_zero_denominator(self):
        red = np.array([[0.0]], dtype=np.float32)
        nir = np.array([[0.0]], dtype=np.float32)
        ndvi = calculate_ndvi(red, nir)
        self.assertTrue(np.isnan(ndvi[0, 0]))

    def test_estimate_agb_demo_masking(self):
        ndvi = np.array([[0.1, 0.5, 0.8]], dtype=np.float32)
        agb = estimate_agb_demo(ndvi, ndvi_threshold=0.2)
        self.assertEqual(float(agb[0, 0]), 0.0)
        self.assertAlmostEqual(float(agb[0, 1]), 250.0 * 0.5 - 40.0, places=4)
        self.assertAlmostEqual(float(agb[0, 2]), 250.0 * 0.8 - 40.0, places=4)

    def test_calculate_carbon_and_co2e(self):
        agb = np.array([[100.0]], dtype=np.float32)
        carbon, co2e = calculate_carbon_and_co2e(agb)
        expected_c = 100.0 * CARBON_FRACTION
        expected_co2e = expected_c * CO2_CONVERSION
        self.assertAlmostEqual(float(carbon[0, 0]), expected_c, places=4)
        self.assertAlmostEqual(float(co2e[0, 0]), expected_co2e, places=4)


if __name__ == "__main__":
    unittest.main()
