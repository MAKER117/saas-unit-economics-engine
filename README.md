# saas-unit-economics-engine

Quantitative **B2B SaaS Financial Modeling & Cash-Gate Simulation Engine** built in Python (zero external dependencies) to evaluate pricing, churn, upsell transitions, and breakeven thresholds.

## What It Computes
- Setup & recurring gross margins (`USD 450` setup + `USD 100/mo` base + `USD 180/mo` growth tier).
- Conservative 18-month LTV and exact churn-implied LTV, `LTV/CAC`, and payback period.
- 24-month compounding growth & cumulative cash simulation with a 5-client cash gate.
- 2D **Churn × ARPU** sensitivity matrix exported as JSON and Markdown.

## Quickstart & Tests

```bash
python3 src/unit_economics.py --output-dir output
python3 -m unittest discover -s tests -v
```

---

## Resumen en Español
Motor financiero reproducible para negocios digitales B2B (respaldo cuantitativo de la carrera en Negocios Digitales — UEES): márgenes brutos, LTV/CAC, punto de equilibrio, simulación de caja a 24 meses y matriz de sensibilidad *churn × tarifa*.
