#!/usr/bin/env python3
"""
SaaS Unit Economics & 24-Month Cash-Gate Simulation Engine.
Zero external dependencies (Python 3.10+ stdlib).
"""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class SaaSModelParams:
    setup_fee_usd: float = 450.0
    mrr_base_usd: float = 100.0
    mrr_growth_usd: float = 180.0
    variable_cost_per_client_usd: float = 7.5
    fixed_cost_monthly_usd: float = 18.0
    cac_usd: float = 45.0
    monthly_churn_rate: float = 0.04
    target_net_income_usd: float = 750.0
    horizon_months_ltv: int = 18


def calculate_unit_economics(p: SaaSModelParams) -> dict[str, Any]:
    setup_margin_usd = p.setup_fee_usd - p.cac_usd
    setup_margin_pct = setup_margin_usd / p.setup_fee_usd if p.setup_fee_usd > 0 else 0.0

    rec_margin_usd = p.mrr_base_usd - p.variable_cost_per_client_usd
    rec_margin_pct = rec_margin_usd / p.mrr_base_usd if p.mrr_base_usd > 0 else 0.0

    # Exact churn-implied LTV (capped at 60 months when churn == 0 for prudence)
    expected_life_months = min(60.0, (1.0 / p.monthly_churn_rate) if p.monthly_churn_rate > 0 else 60.0)
    ltv_churn_usd = setup_margin_usd + (rec_margin_usd * expected_life_months)
    ltv_18m_usd = setup_margin_usd + (rec_margin_usd * p.horizon_months_ltv)

    ltv_cac_ratio = (ltv_18m_usd / p.cac_usd) if p.cac_usd > 0 else float("inf")
    payback_no_setup_months = (p.cac_usd / rec_margin_usd) if rec_margin_usd > 0 else float("inf")
    payback_with_setup_months = 0.0 if setup_margin_usd >= 0 else abs(setup_margin_usd) / max(rec_margin_usd, 1e-6)

    breakeven_clients = math.ceil(p.fixed_cost_monthly_usd / rec_margin_usd) if rec_margin_usd > 0 else 0
    clients_to_match_income = (
        math.ceil((p.target_net_income_usd + p.fixed_cost_monthly_usd) / rec_margin_usd)
        if rec_margin_usd > 0 else 0
    )

    return {
        "params": asdict(p),
        "setup_margin_usd": round(setup_margin_usd, 2),
        "setup_margin_pct": round(setup_margin_pct, 4),
        "recurring_margin_usd": round(rec_margin_usd, 2),
        "recurring_margin_pct": round(rec_margin_pct, 4),
        "expected_life_months": round(expected_life_months, 1),
        "ltv_18m_usd": round(ltv_18m_usd, 2),
        "ltv_churn_implied_usd": round(ltv_churn_usd, 2),
        "ltv_cac_ratio_18m": round(ltv_cac_ratio, 2) if math.isfinite(ltv_cac_ratio) else None,
        "payback_without_setup_months": round(payback_no_setup_months, 2) if math.isfinite(payback_no_setup_months) else None,
        "payback_with_setup_months": round(payback_with_setup_months, 2),
        "breakeven_clients": breakeven_clients,
        "clients_to_match_target_income": clients_to_match_income,
    }


def simulate_growth_24m(
    p: SaaSModelParams,
    new_clients_per_month: int = 2,
    upsell_start_month: int = 13,
    upsell_share: float = 0.45,
) -> list[dict[str, Any]]:
    active_clients = 0.0
    cumulative_cash = 0.0
    rows: list[dict[str, Any]] = []

    for month in range(1, 25):
        churned = active_clients * p.monthly_churn_rate
        active_clients = max(0.0, active_clients - churned + new_clients_per_month)
        rounded_clients = round(active_clients)

        share_growth = upsell_share if month >= upsell_start_month else 0.0
        arpu = (p.mrr_base_usd * (1.0 - share_growth)) + (p.mrr_growth_usd * share_growth)

        mrr = active_clients * arpu
        setup_rev = new_clients_per_month * p.setup_fee_usd
        total_rev = mrr + setup_rev
        total_cost = (active_clients * p.variable_cost_per_client_usd) + p.fixed_cost_monthly_usd + (new_clients_per_month * p.cac_usd)
        net_cash = total_rev - total_cost
        cumulative_cash += net_cash

        rows.append({
            "month": month,
            "active_clients": rounded_clients,
            "arpu_usd": round(arpu, 2),
            "mrr_usd": round(mrr, 2),
            "setup_rev_usd": round(setup_rev, 2),
            "net_cash_usd": round(net_cash, 2),
            "cumulative_cash_usd": round(cumulative_cash, 2),
            "cash_gate_5_clients": rounded_clients >= 5,
        })
    return rows


def sensitivity_matrix(
    p: SaaSModelParams,
    churn_rates: tuple[float, ...] = (0.02, 0.04, 0.06, 0.08),
    arpu_values: tuple[float, ...] = (80.0, 100.0, 140.0, 180.0),
) -> list[dict[str, Any]]:
    matrix: list[dict[str, Any]] = []
    for churn in churn_rates:
        row_values: dict[str, float] = {}
        life = 1.0 / churn if churn > 0 else 60.0
        for arpu in arpu_values:
            margin = arpu - p.variable_cost_per_client_usd
            ltv = (p.setup_fee_usd - p.cac_usd) + (margin * min(60.0, life))
            row_values[f"${int(arpu)}"] = round(ltv, 0)
        matrix.append({"monthly_churn_pct": round(churn * 100, 1), "ltv_usd": row_values})
    return matrix


def export_reports(output_dir: Path) -> dict[str, Any]:
    output_dir.mkdir(parents=True, exist_ok=True)
    params = SaaSModelParams()
    ue = calculate_unit_economics(params)
    sim = simulate_growth_24m(params)
    sens = sensitivity_matrix(params)

    payload = {"unit_economics": ue, "simulation_24m": sim, "sensitivity_matrix": sens}
    (output_dir / "financial_model.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    m12 = sim[11]
    m24 = sim[23]
    md_lines = [
        "# SaaS Unit Economics Report (Generated Automatically)",
        "",
        f"- **Setup Margin:** USD {ue['setup_margin_usd']:.2f} ({ue['setup_margin_pct']*100:.1f}%)",
        f"- **Recurring Margin (Base MRR):** USD {ue['recurring_margin_usd']:.2f}/mo ({ue['recurring_margin_pct']*100:.1f}%)",
        f"- **LTV (18m conservative):** USD {ue['ltv_18m_usd']:,.2f} · **LTV/CAC:** {ue['ltv_cac_ratio_18m']}x",
        f"- **Breakeven Clients:** {ue['breakeven_clients']} · **Clients to match USD {params.target_net_income_usd:.0f}/mo:** {ue['clients_to_match_target_income']}",
        "",
        "## 24-Month Milestones (2 new clients/month, 4% churn, Growth upsell M13+)",
        "",
        "| Month | Active Clients | ARPU (USD) | MRR (USD) | Net Cash (USD) | Cumulative Cash (USD) |",
        "| ---: | ---: | ---: | ---: | ---: | ---: |",
        f"| 6 | {sim[5]['active_clients']} | {sim[5]['arpu_usd']:,.2f} | {sim[5]['mrr_usd']:,.2f} | {sim[5]['net_cash_usd']:,.2f} | {sim[5]['cumulative_cash_usd']:,.2f} |",
        f"| 12 | {m12['active_clients']} | {m12['arpu_usd']:,.2f} | {m12['mrr_usd']:,.2f} | {m12['net_cash_usd']:,.2f} | {m12['cumulative_cash_usd']:,.2f} |",
        f"| 18 | {sim[17]['active_clients']} | {sim[17]['arpu_usd']:,.2f} | {sim[17]['mrr_usd']:,.2f} | {sim[17]['net_cash_usd']:,.2f} | {sim[17]['cumulative_cash_usd']:,.2f} |",
        f"| 24 | {m24['active_clients']} | {m24['arpu_usd']:,.2f} | {m24['mrr_usd']:,.2f} | {m24['net_cash_usd']:,.2f} | {m24['cumulative_cash_usd']:,.2f} |",
        "",
        "## Churn × ARPU LTV Sensitivity (USD)",
        "",
        "| Monthly Churn | $80 | $100 | $140 | $180 |",
        "| ---: | ---: | ---: | ---: | ---: |",
    ]
    for r in sens:
        v = r["ltv_usd"]
        md_lines.append(
            f"| {r['monthly_churn_pct']:.1f}% | {v['$80']:,.0f} | {v['$100']:,.0f} | {v['$140']:,.0f} | {v['$180']:,.0f} |"
        )
    (output_dir / "financial_report.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    return payload


def main() -> int:
    parser = argparse.ArgumentParser(description="Run SaaS Unit Economics Engine")
    parser.add_argument("--output-dir", default="output", help="Output folder")
    args = parser.parse_args()
    res = export_reports(Path(args.output_dir))
    ue = res["unit_economics"]
    print(
        f"OK: LTV(18m)=${ue['ltv_18m_usd']:,.2f} | LTV/CAC={ue['ltv_cac_ratio_18m']}x | "
        f"Breakeven={ue['breakeven_clients']} | MatchTarget={ue['clients_to_match_target_income']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
