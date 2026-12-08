# Salary Tax Comparator

> **Superseded by [salary-compare-v2](https://github.com/lbonherbe/salary-compare-v2)** ([live demo](https://salary-compare-v2.streamlit.app/)). Version 2 adds Geneva residents and cross-border workers living in France, shows the total cost to the employer on every card, and is the one that gets updated. This repository stays as it is, for reference.

Interactive web app comparing **gross-to-net salary** across **Austria, Hungary, Poland & France**, including full employer cost and age-aware family benefits.

Built with Streamlit + Plotly. Tax rules modeled on 2025 legislation.

![screenshot](https://img.shields.io/badge/status-demo-blue)

## Features

### Tax Calculations (Employee Side)
- **France**: 22.5% social charges, progressive income tax with *quotient familial*, allocations familiales (age-dependent), ARS school allowance (6-18)
- **Austria**: 14-month salary model (13th/14th month taxed at 6% flat), progressive brackets, Familienbonus Plus (under 18 / 18+), Familienbeihilfe (age-bracketed)
- **Hungary**: Flat 15% SZJA + 18.5% TB, családi adókedvezmény (family tax credit scaling with number of dependents), családi pótlék, under-25 exemption
- **Poland**: 12%/32% progressive + 13.71% ZUS + 9% health, 800+ child benefit (under 18 only), child tax credit, under-26 exemption

### Employer Cost
Full employer social charges modeled per country:
| Country | Employer Rate | What's Included |
|---------|--------------|-----------------|
| France | ~43% | Health, pension, unemployment, family fund, formation, transport |
| Austria | ~30% | Pension, health, unemployment, FLAF, Kommunalsteuer |
| Poland | ~20.5% | ZUS employer share, labor fund, FGSP |
| Hungary | ~13% | Szociális hozzájárulási adó (szocho) |

### Per-Child Age Inputs
Benefits are computed based on **each child's actual age**, not just a count:
- Austria Familienbeihilfe: different monthly amounts for ages 0-2, 3-9, 10-18, 19+
- Austria Familienbonus Plus: drops from 2,000 to 650 at age 18
- Poland 800+: stops at age 18
- France allocations: supplement at age 14+, ARS brackets for 6-10, 11-14, 15-18
- Hungary családi pótlék: eligible under 20; tax dependents counted up to 25

### Visualizations
- Net salary comparison cards with effective tax rates
- Employer total cost cards
- Stacked bar chart (net + income tax + social security)
- Purchasing power adjusted for cost of living
- Effective tax rate comparison
- Employer cost stacked chart
- Ranked verdict across 4 dimensions with personalized recommendation

## Quick Start

```bash
cd salary-compare
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Opens at http://localhost:8501

## Tech Stack

- **Python 3.10+**
- **Streamlit** — interactive UI with sidebar controls
- **Plotly** — charts and visualizations

## Sidebar Controls

| Control | Range | Default |
|---------|-------|---------|
| Gross annual salary | 15,000 - 200,000 EUR | 55,000 |
| Married / civil partnership | toggle | off |
| Number of children | 0 - 5 | 0 |
| Age of each child | 0 - 25 | auto |
| Your age | 18 - 65 | 35 |
| EUR/HUF rate | adjustable | 400 |
| EUR/PLN rate | adjustable | 4.20 |

## Disclaimer

This is a **simplified comparison tool** for demonstration purposes. Real tax situations involve additional deductions, local taxes, employer-specific benefits, and edge cases not captured here. Not financial or legal advice.

## License

MIT
