# saas-unit-economics-engine

[![CI](https://github.com/MAKER117/saas-unit-economics-engine/actions/workflows/ci.yml/badge.svg)](https://github.com/MAKER117/saas-unit-economics-engine/actions/workflows/ci.yml) ![License: MIT](https://img.shields.io/badge/License-MIT-0F6E56.svg)

Quantitative **B2B SaaS Financial Modeling & Cash-Gate Simulation Engine** built in Python (zero external dependencies) to evaluate pricing, churn, upsell transitions, and breakeven thresholds.

![Financial Model & Sensitivity Matrix](docs/assets/dashboard_preview.svg)

## Verified Sample Output (2 new clients/month, 4% churn, Growth upsell M13+)

| Month | Active Clients | ARPU (USD) | MRR (USD) | Net Cash (USD) | Cumulative Cash (USD) |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 6 | 11 | $100.00 | $1,086.21 | $1,796.75 | $8,388.11 |
| 12 | 19 | $100.00 | $1,936.45 | $2,583.22 | $22,014.78 |
| 18 | 26 | $136.00 | $3,538.70 | $4,135.55 | $44,791.77 |
| 24 | 31 | $136.00 | $4,247.19 | $4,804.97 | $72,027.66 |

## What It Computes
- Setup & recurring gross margins (`USD 450` setup + `USD 100/mo` base + `USD 180/mo` growth tier).
- Conservative 18-month LTV (`$2,070`) and exact churn-implied LTV, `LTV/CAC` (`46.0x`), and payback period.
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
