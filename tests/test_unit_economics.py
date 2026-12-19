#!/usr/bin/env python3
"""Unit tests for SaaS Unit Economics Engine."""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from unit_economics import (  # noqa: E402
    SaaSModelParams,
    calculate_unit_economics,
    export_reports,
    sensitivity_matrix,
    simulate_growth_24m,
)


class TestUnitEconomicsEngine(unittest.TestCase):
    def test_base_metrics_and_edge_cases(self) -> None:
        base = SaaSModelParams()
        ue = calculate_unit_economics(base)
        self.assertEqual(ue["setup_margin_usd"], 405.0)
        self.assertAlmostEqual(ue["recurring_margin_usd"], 92.5, places=2)
        self.assertGreater(ue["ltv_cac_ratio_18m"], 3.0)
        self.assertEqual(ue["breakeven_clients"], 1)

        # Edge case: 0% churn caps lifetime at 60 months
        zero_churn = calculate_unit_economics(SaaSModelParams(monthly_churn_rate=0.0))
        self.assertEqual(zero_churn["expected_life_months"], 60.0)

        # Edge case: $0 CAC avoids division by zero
        zero_cac = calculate_unit_economics(SaaSModelParams(cac_usd=0.0))
        self.assertIsNone(zero_cac["ltv_cac_ratio_18m"])

    def test_monotonic_sensitivity_and_cumulative_cash(self) -> None:
        params = SaaSModelParams()
        sens = sensitivity_matrix(params)
        ltvs_at_100 = [r["ltv_usd"]["$100"] for r in sens]
        # Higher churn MUST yield lower or equal LTV
        self.assertEqual(ltvs_at_100, sorted(ltvs_at_100, reverse=True))

        sim = simulate_growth_24m(params, new_clients_per_month=2)
        self.assertEqual(len(sim), 24)
        expected_cum = round(sum(r["net_cash_usd"] for r in sim), 2)
        self.assertAlmostEqual(sim[-1]["cumulative_cash_usd"], expected_cum, delta=0.5)
        self.assertTrue(sim[-1]["cash_gate_5_clients"])

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            export_reports(out)
            self.assertTrue((out / "financial_model.json").exists())
            self.assertTrue((out / "financial_report.md").exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
