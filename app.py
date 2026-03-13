"""
Gross-to-Net Salary Comparator: Austria, Hungary, Poland, France
Tax rules modeled on 2025 legislation. Simplified for comparison purposes.
"""

import streamlit as st
import plotly.graph_objects as go

# ── Exchange rates (approximate 2025) ──────────────────────────────────────
EUR_HUF = 400.0
EUR_PLN = 4.20

# ── Cost-of-living indices (EU average = 100, rough Numbeo/Eurostat 2025) ──
COL_INDEX = {"France": 100, "Austria": 95, "Hungary": 55, "Poland": 53}

# ── Country colors ─────────────────────────────────────────────────────────
COLORS = {
    "France": "#002395",
    "Austria": "#ED2939",
    "Hungary": "#477050",
    "Poland": "#DC143C",
}

# ════════════════════════════════════════════════════════════════════════════
#  TAX CALCULATORS
# ════════════════════════════════════════════════════════════════════════════

def calc_france(gross_eur: float, married: bool, child_ages: list[int], age: int) -> dict:
    """France 2025: ~22% social charges + progressive IR with quotient familial."""
    gross = gross_eur
    children = len(child_ages)

    # ── Employee social contributions (~22.5%) ──
    social_rate = 0.225
    social = gross * social_rate

    # ── Employer social contributions (~43% of gross) ──
    # Health 13%, Family 5.25%, Pension 10.45%, Unemployment 4.05%,
    # Complementary pension ~6.5%, AT/MP ~2%, Formation/transport ~2%
    employer_rate = 0.43
    employer_cost = gross * employer_rate
    total_cost = gross + employer_cost

    # ── Taxable income ──
    non_deductible = gross * 0.9825 * 0.029
    deductible_charges = social - non_deductible
    net_imposable = gross - deductible_charges

    # 10% professional expense deduction (capped 14,171 €, floor 495 €)
    deduction_10 = min(max(net_imposable * 0.10, 495), 14_171)
    revenu_fiscal = max(net_imposable - deduction_10, 0)

    # ── Quotient familial ──
    parts = 1.0
    if married:
        parts = 2.0
    if children >= 1:
        parts += 0.5
    if children >= 2:
        parts += 0.5
    if children >= 3:
        parts += (children - 2) * 1.0
    if not married and children >= 1:
        parts += 0.5

    # ── Tax brackets (per part) ──
    brackets = [
        (11_294, 0.00),
        (28_797 - 11_294, 0.11),
        (82_341 - 28_797, 0.30),
        (177_106 - 82_341, 0.41),
        (float("inf"), 0.45),
    ]

    per_part = revenu_fiscal / parts
    tax_per_part = 0
    remaining = per_part
    for width, rate in brackets:
        taxable_in_bracket = min(remaining, width)
        tax_per_part += taxable_in_bracket * rate
        remaining -= taxable_in_bracket
        if remaining <= 0:
            break
    raw_tax = tax_per_part * parts

    # ── QF cap: 1,759 € per half-part beyond base ──
    base_parts = 2.0 if married else 1.0
    extra_half_parts = (parts - base_parts) / 0.5
    if extra_half_parts > 0:
        per_part_no_kids = revenu_fiscal / base_parts
        tax_no_kids_pp = 0
        remaining = per_part_no_kids
        for width, rate in brackets:
            taxable_in_bracket = min(remaining, width)
            tax_no_kids_pp += taxable_in_bracket * rate
            remaining -= taxable_in_bracket
            if remaining <= 0:
                break
        tax_no_kids = tax_no_kids_pp * base_parts
        max_advantage = extra_half_parts * 1_759
        actual_advantage = tax_no_kids - raw_tax
        if actual_advantage > max_advantage:
            raw_tax = tax_no_kids - max_advantage

    income_tax = max(raw_tax, 0)

    # ── Allocations familiales (age-aware) ──
    # Base: 2+ children, supplement for children aged 14+
    family_allowance = 0
    if children >= 2:
        family_allowance = 141 * 12  # ~141€/mo base for 2 children
        if children >= 3:
            family_allowance += (children - 2) * 181 * 12  # ~181€/mo per extra child
        # Age supplement: +~70€/month per child aged 14+
        kids_over_14 = sum(1 for a in child_ages if a >= 14)
        family_allowance += kids_over_14 * 70 * 12

    # ── ARS (allocation de rentrée scolaire, once/year per child 6-18) ──
    ars = 0
    for ca in child_ages:
        if 6 <= ca <= 10:
            ars += 416
        elif 11 <= ca <= 14:
            ars += 439
        elif 15 <= ca <= 18:
            ars += 454
    family_allowance += ars

    net = gross - social - income_tax
    net_with_allowances = net + family_allowance

    return {
        "country": "France", "flag": "\U0001F1EB\U0001F1F7", "currency": "EUR",
        "gross_local": gross, "gross_eur": gross,
        "employer_cost_eur": employer_cost, "total_cost_eur": total_cost,
        "employer_rate": employer_rate,
        "social_security": social, "social_security_eur": social,
        "taxable_income": revenu_fiscal,
        "income_tax": income_tax, "income_tax_eur": income_tax,
        "family_credits": family_allowance, "family_credits_eur": family_allowance,
        "net_local": net, "net_eur": net,
        "net_with_benefits": net_with_allowances,
        "net_with_benefits_eur": net_with_allowances,
        "effective_rate": (social + income_tax) / gross * 100 if gross else 0,
        "monthly_net_eur": net / 12,
        "parts": parts,
        "breakdown": {
            "Gross salary": f"\u20ac{gross:,.0f}",
            "Employee social (22.5%)": f"-\u20ac{social:,.0f}",
            "10% professional deduction": f"-\u20ac{deduction_10:,.0f}",
            f"Taxable income ({parts:.1f} parts)": f"\u20ac{revenu_fiscal:,.0f}",
            "Income tax": f"-\u20ac{income_tax:,.0f}",
            "Alloc. familiales + ARS": f"+\u20ac{family_allowance:,.0f}" if family_allowance else "N/A",
            "\u2500" * 20: "\u2500" * 15,
            "Net salary": f"\u20ac{net:,.0f}",
            "Net + benefits": f"\u20ac{net_with_allowances:,.0f}",
            "\u2500\u2500 Employer side \u2500\u2500": "",
            "Employer charges (43%)": f"+\u20ac{employer_cost:,.0f}",
            "Total cost to employer": f"\u20ac{total_cost:,.0f}",
        },
    }


def calc_austria(gross_eur: float, married: bool, child_ages: list[int], age: int) -> dict:
    """Austria 2025: 14-month model, progressive tax, Familienbonus Plus."""
    gross = gross_eur
    children = len(child_ages)

    # ── Employee social security (18.12% up to cap) ──
    ss_cap = 72_720
    ss_rate = 0.1812
    ss_base = min(gross, ss_cap)
    social = ss_base * ss_rate

    # ── Employer social contributions (~30.28% of gross) ──
    # Pension 12.55%, Health 3.78%, Unemployment 3%, FLAF 3.90%,
    # Kommunalsteuer 3%, IESG 0.20%, Chamber ~0.4%, Other ~1%
    employer_rate = 0.3028
    employer_cost = gross * employer_rate
    total_cost = gross + employer_cost

    # ── 14-month model ──
    monthly_gross = gross / 14
    regular_annual = monthly_gross * 12
    bonus_annual = monthly_gross * 2

    regular_taxable = regular_annual - (social * 12 / 14)
    bonus_taxable = bonus_annual - (social * 2 / 14)

    # ── Progressive tax on regular salary ──
    brackets = [
        (12_816, 0.00),
        (20_818 - 12_816, 0.20),
        (34_513 - 20_818, 0.30),
        (66_612 - 34_513, 0.40),
        (99_266 - 66_612, 0.48),
        (1_000_000 - 99_266, 0.50),
        (float("inf"), 0.55),
    ]

    remaining = max(regular_taxable, 0)
    regular_tax = 0
    for width, rate in brackets:
        chunk = min(remaining, width)
        regular_tax += chunk * rate
        remaining -= chunk
        if remaining <= 0:
            break

    # ── Flat tax on 13th/14th month ──
    bonus_exempt = 620
    bonus_tax = max(bonus_taxable - bonus_exempt, 0) * 0.06

    income_tax = regular_tax + bonus_tax

    # ── Familienbonus Plus (age-aware) ──
    # Under 18: €2,000/child/year | 18+ (studying): €650/child/year
    family_bonus = 0
    for ca in child_ages:
        family_bonus += 2_000 if ca < 18 else 650
    income_tax = max(income_tax - family_bonus, 0)

    # ── Alleinverdienerabsetzbetrag (sole earner credit) ──
    sole_earner_credit = 0
    if married and children >= 1:
        sole_earner_credit = 520 + children * 220
        income_tax = max(income_tax - sole_earner_credit, 0)

    # ── Familienbeihilfe (age-dependent monthly benefit) ──
    familienbeihilfe = 0
    for ca in child_ages:
        if ca <= 2:
            familienbeihilfe += 120.60 * 12
        elif ca <= 9:
            familienbeihilfe += 128.20 * 12
        elif ca <= 18:
            familienbeihilfe += 148.90 * 12
        else:  # 19+ (if studying)
            familienbeihilfe += 174.70 * 12
    # Sibling supplement: +€7.30/mo each for 2 children, more for 3+
    if children >= 2:
        familienbeihilfe += children * 7.30 * 12
    if children >= 3:
        familienbeihilfe += children * 17.40 * 12  # additional per child

    net = gross - social - income_tax
    net_with_benefits = net + familienbeihilfe

    return {
        "country": "Austria", "flag": "\U0001F1E6\U0001F1F9", "currency": "EUR",
        "gross_local": gross, "gross_eur": gross,
        "employer_cost_eur": employer_cost, "total_cost_eur": total_cost,
        "employer_rate": employer_rate,
        "social_security": social, "social_security_eur": social,
        "taxable_income": regular_taxable + bonus_taxable,
        "income_tax": income_tax, "income_tax_eur": income_tax,
        "family_credits": familienbeihilfe + family_bonus,
        "family_credits_eur": familienbeihilfe + family_bonus,
        "net_local": net, "net_eur": net,
        "net_with_benefits": net_with_benefits,
        "net_with_benefits_eur": net_with_benefits,
        "effective_rate": (social + income_tax) / gross * 100 if gross else 0,
        "monthly_net_eur": net / 12,
        "breakdown": {
            "Gross salary (14 months)": f"\u20ac{gross:,.0f}",
            f"Employee SS ({ss_rate*100:.1f}%, cap \u20ac{ss_cap:,})": f"-\u20ac{social:,.0f}",
            "Regular salary tax (progressive)": f"-\u20ac{regular_tax:,.0f}",
            "13th/14th month tax (6% flat)": f"-\u20ac{bonus_tax:,.0f}",
            f"Familienbonus Plus ({children} child.)": f"-\u20ac{family_bonus:,.0f}" if family_bonus else "N/A",
            "Income tax (final)": f"-\u20ac{income_tax:,.0f}",
            "Familienbeihilfe (benefit)": f"+\u20ac{familienbeihilfe:,.0f}" if familienbeihilfe else "N/A",
            "\u2500" * 20: "\u2500" * 15,
            "Net salary": f"\u20ac{net:,.0f}",
            "Net + benefits": f"\u20ac{net_with_benefits:,.0f}",
            "\u2500\u2500 Employer side \u2500\u2500": "",
            "Employer charges (30.3%)": f"+\u20ac{employer_cost:,.0f}",
            "Total cost to employer": f"\u20ac{total_cost:,.0f}",
        },
    }


def calc_hungary(gross_eur: float, married: bool, child_ages: list[int], age: int) -> dict:
    """Hungary 2025: flat 15% SZJA + 18.5% TB, family tax credit."""
    gross_huf = gross_eur * EUR_HUF
    children = len(child_ages)

    # ── Employee social security (TB járulék): 18.5% ──
    ss_rate = 0.185
    social = gross_huf * ss_rate

    # ── Employer social contribution tax (szociális hozzájárulási adó): 13% ──
    employer_rate = 0.13
    employer_cost_huf = gross_huf * employer_rate
    employer_cost_eur = employer_cost_huf / EUR_HUF
    total_cost_eur = gross_eur + employer_cost_eur

    # ── Income tax: flat 15% ──
    szja_rate = 0.15

    # ── Family tax credit (családi adókedvezmény) ──
    # Only children under 25 (or under 20 if not in higher education) count as dependents
    dependents = sum(1 for ca in child_ages if ca < 25)

    if dependents == 0:
        monthly_deduction = 0
    elif dependents == 1:
        monthly_deduction = 66_670 * dependents
    elif dependents == 2:
        monthly_deduction = 133_330 * dependents
    else:  # 3+
        monthly_deduction = 220_000 * dependents

    annual_deduction = monthly_deduction * 12
    szja_before_credit = gross_huf * szja_rate
    family_szja_saving = min(annual_deduction * szja_rate, szja_before_credit)

    remaining_deduction = annual_deduction - (family_szja_saving / szja_rate)
    family_tb_saving = 0
    if remaining_deduction > 0:
        family_tb_saving = min(remaining_deduction * ss_rate, social)

    income_tax = szja_before_credit - family_szja_saving
    social_final = social - family_tb_saving

    # ── Under 25 exemption ──
    under25_saving = 0
    if age < 25:
        exempt_limit = 7_900_000
        exempt_base = min(gross_huf, exempt_limit)
        under25_saving = exempt_base * szja_rate
        income_tax = max(income_tax - under25_saving, 0)

    total_family_credit = family_szja_saving + family_tb_saving
    net_huf = gross_huf - social_final - income_tax
    net_eur = net_huf / EUR_HUF

    # ── Családi pótlék (age-aware family allowance) ──
    # Amounts depend on number of children, not individual age
    # 1 child: 12,200 HUF/mo | 2 children: 13,300 each | 3+: 16,000 each
    # Only for children under 18 (or 20 if in school)
    eligible_kids = [ca for ca in child_ages if ca < 20]
    n_eligible = len(eligible_kids)
    if n_eligible == 1:
        potlek_per = 12_200
    elif n_eligible == 2:
        potlek_per = 13_300
    else:
        potlek_per = 16_000
    family_allowance_huf = n_eligible * potlek_per * 12
    family_allowance_eur = family_allowance_huf / EUR_HUF
    net_with_benefits_huf = net_huf + family_allowance_huf

    return {
        "country": "Hungary", "flag": "\U0001F1ED\U0001F1FA", "currency": "HUF",
        "gross_local": gross_huf, "gross_eur": gross_eur,
        "employer_cost_eur": employer_cost_eur, "total_cost_eur": total_cost_eur,
        "employer_rate": employer_rate,
        "social_security": social_final, "social_security_eur": social_final / EUR_HUF,
        "taxable_income": gross_huf,
        "income_tax": income_tax, "income_tax_eur": income_tax / EUR_HUF,
        "family_credits": total_family_credit + family_allowance_huf,
        "family_credits_eur": (total_family_credit + family_allowance_huf) / EUR_HUF,
        "net_local": net_huf, "net_eur": net_eur,
        "net_with_benefits": net_with_benefits_huf,
        "net_with_benefits_eur": net_with_benefits_huf / EUR_HUF,
        "effective_rate": (social_final + income_tax) / gross_huf * 100 if gross_huf else 0,
        "monthly_net_eur": net_eur / 12,
        "breakdown": {
            "Gross salary": f"{gross_huf:,.0f} HUF (\u20ac{gross_eur:,.0f})",
            "Employee SS (18.5%)": f"-{social:,.0f} HUF",
            f"Family tax credit ({dependents} dep.)": f"-{total_family_credit:,.0f} HUF" if total_family_credit else "N/A",
            "SS after credits": f"-{social_final:,.0f} HUF" if family_tb_saving else f"-{social:,.0f} HUF",
            "Income tax (15% flat)": f"-{income_tax:,.0f} HUF",
            "Under-25 exemption": f"-{under25_saving:,.0f} HUF" if under25_saving else "N/A",
            f"Családi pótlék ({n_eligible} elig.)": f"+{family_allowance_huf:,.0f} HUF" if family_allowance_huf else "N/A",
            "\u2500" * 20: "\u2500" * 15,
            "Net salary": f"{net_huf:,.0f} HUF (\u20ac{net_eur:,.0f})",
            "Net + benefits": f"{net_with_benefits_huf:,.0f} HUF (\u20ac{net_with_benefits_huf/EUR_HUF:,.0f})",
            "\u2500\u2500 Employer side \u2500\u2500": "",
            "Szocho (13%)": f"+{employer_cost_huf:,.0f} HUF",
            "Total cost to employer": f"{gross_huf + employer_cost_huf:,.0f} HUF (\u20ac{total_cost_eur:,.0f})",
        },
    }


def calc_poland(gross_eur: float, married: bool, child_ages: list[int], age: int) -> dict:
    """Poland 2025: 12%/32% progressive + 13.71% ZUS + 9% health."""
    gross_pln = gross_eur * EUR_PLN
    children = len(child_ages)

    # ── Employee social security (ZUS) ──
    zus_cap = 234_720
    capped_base = min(gross_pln, zus_cap)
    pension = capped_base * 0.0976
    disability = capped_base * 0.015
    sickness = gross_pln * 0.0245
    social = pension + disability + sickness

    # ── Health insurance: 9% of (gross - ZUS) ──
    health_base = gross_pln - social
    health = health_base * 0.09

    # ── Employer social contributions (~20.5%) ──
    # Pension 9.76%, Disability 6.50%, Accident ~1.67%, Labor fund 2.45%, FGSP 0.10%
    employer_rate = 0.2048
    employer_cost_pln = gross_pln * employer_rate
    employer_cost_eur = employer_cost_pln / EUR_PLN
    total_cost_eur = gross_eur + employer_cost_eur

    # ── Taxable income ──
    kup = 250 * 12
    taxable = max(gross_pln - social - kup, 0)

    # ── Income tax ──
    if taxable <= 120_000:
        raw_tax = taxable * 0.12
    else:
        raw_tax = 120_000 * 0.12 + (taxable - 120_000) * 0.32

    tax_free_credit = 3_600
    income_tax = max(raw_tax - tax_free_credit, 0)

    # ── Under-26 exemption ──
    under26_saving = 0
    if age < 26:
        exempt_limit = 85_528
        exempt_taxable = min(taxable, exempt_limit)
        if exempt_taxable <= 120_000:
            exempt_tax = exempt_taxable * 0.12
        else:
            exempt_tax = 120_000 * 0.12 + (exempt_taxable - 120_000) * 0.32
        under26_saving = min(exempt_tax, income_tax)
        income_tax = max(income_tax - under26_saving, 0)

    # ── Child tax credit (ulga na dzieci) ──
    # Only for children under 25 (if studying) or under 18
    eligible_kids = sorted([ca for ca in child_ages if ca < 25], reverse=False)
    child_credit = 0
    for idx, ca in enumerate(eligible_kids):
        if idx == 0:
            child_credit += 1_112.04
        elif idx == 1:
            child_credit += 1_112.04
        elif idx == 2:
            child_credit += 2_000.04
        else:
            child_credit += 2_700
    income_tax = max(income_tax - child_credit, 0)

    # ── 800+ benefit: 800 PLN/child/month for children under 18 ──
    kids_under_18 = sum(1 for ca in child_ages if ca < 18)
    family_800 = kids_under_18 * 800 * 12

    net_pln = gross_pln - social - health - income_tax
    net_eur = net_pln / EUR_PLN
    net_with_benefits_pln = net_pln + family_800

    return {
        "country": "Poland", "flag": "\U0001F1F5\U0001F1F1", "currency": "PLN",
        "gross_local": gross_pln, "gross_eur": gross_eur,
        "employer_cost_eur": employer_cost_eur, "total_cost_eur": total_cost_eur,
        "employer_rate": employer_rate,
        "social_security": social + health, "social_security_eur": (social + health) / EUR_PLN,
        "taxable_income": taxable,
        "income_tax": income_tax, "income_tax_eur": income_tax / EUR_PLN,
        "family_credits": (child_credit + family_800) / EUR_PLN,
        "family_credits_eur": (child_credit + family_800) / EUR_PLN,
        "net_local": net_pln, "net_eur": net_eur,
        "net_with_benefits": net_with_benefits_pln,
        "net_with_benefits_eur": net_with_benefits_pln / EUR_PLN,
        "effective_rate": (social + health + income_tax) / gross_pln * 100 if gross_pln else 0,
        "monthly_net_eur": net_eur / 12,
        "breakdown": {
            "Gross salary": f"{gross_pln:,.0f} PLN (\u20ac{gross_eur:,.0f})",
            "ZUS pension+disab. (capped)": f"-{pension + disability:,.0f} PLN",
            "ZUS sickness (2.45%)": f"-{sickness:,.0f} PLN",
            "Health insurance (9%)": f"-{health:,.0f} PLN",
            "Taxable income": f"{taxable:,.0f} PLN",
            "Income tax (12%/32%)": f"-{income_tax + child_credit + under26_saving:,.0f} PLN",
            "Tax-free credit": f"-3,600 PLN",
            f"Child credit ({len(eligible_kids)} elig.)": f"-{child_credit:,.0f} PLN" if child_credit else "N/A",
            "Under-26 exemption": f"-{under26_saving:,.0f} PLN" if under26_saving else "N/A",
            "Income tax (final)": f"-{income_tax:,.0f} PLN",
            f"800+ ({kids_under_18} child. <18)": f"+{family_800:,.0f} PLN" if family_800 else "N/A",
            "\u2500" * 20: "\u2500" * 15,
            "Net salary": f"{net_pln:,.0f} PLN (\u20ac{net_eur:,.0f})",
            "Net + benefits": f"{net_with_benefits_pln:,.0f} PLN (\u20ac{net_with_benefits_pln/EUR_PLN:,.0f})",
            "\u2500\u2500 Employer side \u2500\u2500": "",
            "Employer ZUS (20.5%)": f"+{employer_cost_pln:,.0f} PLN",
            "Total cost to employer": f"{gross_pln + employer_cost_pln:,.0f} PLN (\u20ac{total_cost_eur:,.0f})",
        },
    }


# ════════════════════════════════════════════════════════════════════════════
#  STREAMLIT UI
# ════════════════════════════════════════════════════════════════════════════

st.set_page_config(
    page_title="Salary Tax Comparator",
    page_icon="\U0001F4B0",
    layout="wide",
)

st.markdown("""
<style>
    .block-container { padding-top: 1.5rem; }
    div[data-testid="stMetric"] {
        background: linear-gradient(135deg, #1e1e2e 0%, #2d2d44 100%);
        border-radius: 12px;
        padding: 16px 20px;
        border: 1px solid #3d3d5c;
    }
    div[data-testid="stMetric"] label { font-size: 0.85rem !important; }
    div[data-testid="stMetric"] [data-testid="stMetricValue"] {
        font-size: 1.6rem !important; font-weight: 700 !important;
    }
    .stExpander { border: 1px solid #3d3d5c; border-radius: 8px; }
    h1 { text-align: center; }
</style>
""", unsafe_allow_html=True)

st.title("\U0001F1E6\U0001F1F9 \U0001F1ED\U0001F1FA \U0001F1F5\U0001F1F1 \U0001F1EB\U0001F1F7  Salary Tax Comparator")
st.caption("Compare gross-to-net salary across Austria, Hungary, Poland & France \u2014 2025 tax rules")

# ── Sidebar ──
with st.sidebar:
    st.header("\U0001F4CB Your Profile")

    gross = st.slider(
        "Gross annual salary (\u20ac)", 15_000, 200_000, 55_000, step=1_000,
        help="Total annual gross salary in EUR (before any deductions)"
    )

    st.divider()

    married = st.toggle("Married / civil partnership", value=False)
    num_children = st.slider("Number of children", 0, 5, 0)

    # ── Per-child age inputs ──
    child_ages = []
    if num_children > 0:
        st.caption("Age of each child")
        child_cols = st.columns(min(num_children, 3))
        for i in range(num_children):
            with child_cols[i % min(num_children, 3)]:
                ca = st.number_input(
                    f"Child {i+1}",
                    min_value=0, max_value=25, value=min(5 + i * 3, 18),
                    key=f"child_age_{i}",
                )
                child_ages.append(ca)

    age = st.slider("Your age", 18, 65, 35)

    st.divider()
    st.subheader("\U0001F4B1 Exchange Rates")
    st.caption("Adjust if needed")
    col_fx1, col_fx2 = st.columns(2)
    with col_fx1:
        eur_huf = st.number_input("EUR/HUF", value=400.0, step=5.0)
    with col_fx2:
        eur_pln = st.number_input("EUR/PLN", value=4.20, step=0.05)

    EUR_HUF_LOCAL = eur_huf
    EUR_PLN_LOCAL = eur_pln

# Apply user FX rates
import sys
this = sys.modules[__name__]
this.EUR_HUF = EUR_HUF_LOCAL
this.EUR_PLN = EUR_PLN_LOCAL

# ── Compute ──
results = [
    calc_france(gross, married, child_ages, age),
    calc_austria(gross, married, child_ages, age),
    calc_hungary(gross, married, child_ages, age),
    calc_poland(gross, married, child_ages, age),
]

# ══════════════════════════════════════════════════════════════════════
#  DISPLAY
# ══════════════════════════════════════════════════════════════════════

st.markdown("---")
st.subheader("\U0001F4CA Net Salary Comparison")

cols = st.columns(4)
best_net = max(r["net_eur"] for r in results)
for i, r in enumerate(results):
    with cols[i]:
        delta = f"{r['effective_rate']:.1f}% total tax"
        is_best = r["net_eur"] == best_net
        label = f"{r['flag']} {r['country']}"
        if is_best:
            label += " \u2b50"
        st.metric(
            label=label,
            value=f"\u20ac{r['net_eur']:,.0f}",
            delta=delta,
            delta_color="inverse",
        )
        st.caption(f"\u20ac{r['monthly_net_eur']:,.0f}/month")

# ── Employer cost indicator ──
st.markdown("---")
st.subheader("\U0001F3E2 Total Employer Cost")
st.caption("What the employer actually pays (gross + employer social charges)")

ecols = st.columns(4)
cheapest = min(r["total_cost_eur"] for r in results)
for i, r in enumerate(results):
    with ecols[i]:
        is_cheapest = r["total_cost_eur"] == cheapest
        label = f"{r['flag']} {r['country']}"
        if is_cheapest:
            label += " \u2b50"
        st.metric(
            label=label,
            value=f"\u20ac{r['total_cost_eur']:,.0f}",
            delta=f"+{r['employer_rate']*100:.0f}% employer charges",
            delta_color="inverse",
        )
        st.caption(f"Employer pays \u20ac{r['employer_cost_eur']:,.0f} on top of gross")

# ── Charts ──
st.markdown("---")
st.subheader("\U0001F4CA Gross to Net Breakdown")

tab1, tab2, tab3, tab4 = st.tabs([
    "\U0001F4CA Comparison Chart",
    "\U0001F4B0 Purchasing Power",
    "\U0001F4CB Effective Tax Rates",
    "\U0001F3E2 Employer Cost Chart",
])

with tab1:
    fig = go.Figure()
    countries = [r["country"] for r in results]
    fig.add_trace(go.Bar(
        name="Net Salary",
        x=countries,
        y=[r["net_eur"] for r in results],
        marker_color=[COLORS[r["country"]] for r in results],
        text=[f"\u20ac{r['net_eur']:,.0f}" for r in results],
        textposition="inside",
        textfont=dict(size=16, color="white"),
    ))
    fig.add_trace(go.Bar(
        name="Income Tax",
        x=countries,
        y=[r["income_tax_eur"] for r in results],
        marker_color="rgba(255,165,0,0.7)",
        text=[f"\u20ac{r['income_tax_eur']:,.0f}" for r in results],
        textposition="inside",
        textfont=dict(size=13, color="white"),
    ))
    fig.add_trace(go.Bar(
        name="Social Security",
        x=countries,
        y=[r["social_security_eur"] for r in results],
        marker_color="rgba(255,99,71,0.7)",
        text=[f"\u20ac{r['social_security_eur']:,.0f}" for r in results],
        textposition="inside",
        textfont=dict(size=13, color="white"),
    ))
    fig.update_layout(
        barmode="stack",
        height=450,
        yaxis_title="EUR",
        legend=dict(orientation="h", yanchor="bottom", y=1.02),
        template="plotly_dark",
        margin=dict(t=60, b=40),
    )
    fig.add_hline(y=gross, line_dash="dot", line_color="gray",
                  annotation_text=f"Gross: \u20ac{gross:,}", annotation_position="top left")
    st.plotly_chart(fig, use_container_width=True)

with tab2:
    pp = {r["country"]: r["net_eur"] / COL_INDEX[r["country"]] * 100 for r in results}
    pp_benefits = {r["country"]: r["net_with_benefits_eur"] / COL_INDEX[r["country"]] * 100 for r in results}

    fig2 = go.Figure()
    fig2.add_trace(go.Bar(
        name="Purchasing Power (net only)",
        x=list(pp.keys()),
        y=list(pp.values()),
        marker_color=[COLORS[c] for c in pp.keys()],
        text=[f"\u20ac{v:,.0f}" for v in pp.values()],
        textposition="outside",
        textfont=dict(size=14),
    ))
    fig2.add_trace(go.Bar(
        name="With family benefits",
        x=list(pp_benefits.keys()),
        y=list(pp_benefits.values()),
        marker_color=[COLORS[c] for c in pp_benefits.keys()],
        marker_pattern_shape="/",
        opacity=0.6,
        text=[f"\u20ac{v:,.0f}" for v in pp_benefits.values()],
        textposition="outside",
        textfont=dict(size=12),
    ))
    fig2.update_layout(
        barmode="group",
        height=400,
        yaxis_title="EUR (cost-of-living adjusted)",
        template="plotly_dark",
        legend=dict(orientation="h", yanchor="bottom", y=1.02),
        margin=dict(t=60, b=40),
    )
    st.plotly_chart(fig2, use_container_width=True)
    st.caption(
        f"Cost-of-living indices (EU avg=100): "
        f"France={COL_INDEX['France']}, Austria={COL_INDEX['Austria']}, "
        f"Hungary={COL_INDEX['Hungary']}, Poland={COL_INDEX['Poland']}"
    )

with tab3:
    fig3 = go.Figure()
    for r in results:
        ss_pct = r["social_security_eur"] / r["gross_eur"] * 100
        tax_pct = r["income_tax_eur"] / r["gross_eur"] * 100
        fig3.add_trace(go.Bar(
            name=r["country"],
            x=[f"{r['flag']} {r['country']}"],
            y=[ss_pct + tax_pct],
            marker_color=COLORS[r["country"]],
            text=[f"{ss_pct + tax_pct:.1f}%"],
            textposition="outside",
            textfont=dict(size=16),
            showlegend=False,
        ))
    fig3.update_layout(
        height=350,
        yaxis_title="% of Gross Salary",
        yaxis_range=[0, 60],
        template="plotly_dark",
        margin=dict(t=40, b=40),
    )
    st.plotly_chart(fig3, use_container_width=True)

with tab4:
    fig4 = go.Figure()
    countries = [r["country"] for r in results]
    fig4.add_trace(go.Bar(
        name="Gross Salary",
        x=countries,
        y=[r["gross_eur"] for r in results],
        marker_color=[COLORS[c] for c in countries],
        text=[f"\u20ac{r['gross_eur']:,.0f}" for r in results],
        textposition="inside",
        textfont=dict(size=14, color="white"),
    ))
    fig4.add_trace(go.Bar(
        name="Employer Charges",
        x=countries,
        y=[r["employer_cost_eur"] for r in results],
        marker_color="rgba(147,112,219,0.8)",
        text=[f"\u20ac{r['employer_cost_eur']:,.0f}" for r in results],
        textposition="inside",
        textfont=dict(size=14, color="white"),
    ))
    fig4.update_layout(
        barmode="stack",
        height=400,
        yaxis_title="EUR",
        template="plotly_dark",
        legend=dict(orientation="h", yanchor="bottom", y=1.02),
        margin=dict(t=60, b=40),
    )
    st.plotly_chart(fig4, use_container_width=True)
    st.caption("France has the highest employer cost (~43%), Hungary the lowest (~13%). "
               "This matters for hiring competitiveness and salary negotiation room.")

# ── Detailed breakdown ──
st.markdown("---")
st.subheader("\U0001F50D Detailed Breakdown by Country")

cols2 = st.columns(2)
for i, r in enumerate(results):
    with cols2[i % 2]:
        with st.expander(f"{r['flag']} {r['country']} \u2014 Net: \u20ac{r['net_eur']:,.0f}", expanded=(i < 2)):
            for label, value in r["breakdown"].items():
                # Section dividers
                if "\u2500\u2500" in label and value == "":
                    st.markdown(f"**{label}**")
                    continue
                if set(value) <= {"\u2500"}:
                    st.divider()
                    continue
                col_l, col_r = st.columns([3, 2])
                with col_l:
                    st.markdown(f"**{label}**")
                with col_r:
                    if value.startswith("-"):
                        st.markdown(f":red[{value}]")
                    elif value.startswith("+"):
                        st.markdown(f":green[{value}]")
                    else:
                        st.markdown(f"**{value}**")

# ── Verdict ──
st.markdown("---")
st.subheader("\U0001F3C6 Verdict: Where Should You Move?")

ranked_net = sorted(results, key=lambda r: r["net_eur"], reverse=True)
ranked_pp = sorted(results, key=lambda r: r["net_eur"] / COL_INDEX[r["country"]], reverse=True)
ranked_benefits = sorted(results, key=lambda r: r["net_with_benefits_eur"] / COL_INDEX[r["country"]], reverse=True)
ranked_employer = sorted(results, key=lambda r: r["total_cost_eur"])

col_v1, col_v2, col_v3, col_v4 = st.columns(4)

with col_v1:
    st.markdown("**Highest Net Salary**")
    for i, r in enumerate(ranked_net):
        medal = ["\U0001F947", "\U0001F948", "\U0001F949", "4\ufe0f\u20e3"][i]
        st.markdown(f"{medal} {r['flag']} {r['country']}: **\u20ac{r['net_eur']:,.0f}**")

with col_v2:
    st.markdown("**Best Purchasing Power**")
    for i, r in enumerate(ranked_pp):
        medal = ["\U0001F947", "\U0001F948", "\U0001F949", "4\ufe0f\u20e3"][i]
        pp_val = r["net_eur"] / COL_INDEX[r["country"]] * 100
        st.markdown(f"{medal} {r['flag']} {r['country']}: **\u20ac{pp_val:,.0f}**")

with col_v3:
    st.markdown("**Best w/ Family Benefits**")
    for i, r in enumerate(ranked_benefits):
        medal = ["\U0001F947", "\U0001F948", "\U0001F949", "4\ufe0f\u20e3"][i]
        pp_val = r["net_with_benefits_eur"] / COL_INDEX[r["country"]] * 100
        st.markdown(f"{medal} {r['flag']} {r['country']}: **\u20ac{pp_val:,.0f}**")

with col_v4:
    st.markdown("**Cheapest for Employer**")
    for i, r in enumerate(ranked_employer):
        medal = ["\U0001F947", "\U0001F948", "\U0001F949", "4\ufe0f\u20e3"][i]
        st.markdown(f"{medal} {r['flag']} {r['country']}: **\u20ac{r['total_cost_eur']:,.0f}**")

# ── Smart recommendation ──
children = len(child_ages)
st.markdown("---")

if children == 0:
    focus = ranked_pp[0]
    reason = "purchasing power"
else:
    focus = ranked_benefits[0]
    reason = "purchasing power + family benefits"

france = results[0]

kids_str = ""
if child_ages:
    kids_str = f" (ages {', '.join(str(a) for a in child_ages)})"

recommendation = f"""
### Recommendation for your profile
**Gross \u20ac{gross:,} | {'Married' if married else 'Single'} | {children} child{'ren' if children != 1 else ''}{kids_str} | Age {age}**

#### \U0001F947 Best overall: {focus['flag']} **{focus['country']}**
Based on {reason}, **{focus['country']}** gives you the most value for your salary.

| Metric | {focus['flag']} {focus['country']} | \U0001F1EB\U0001F1F7 France |
|--------|---------|---------|
| Net salary | **\u20ac{focus['net_eur']:,.0f}**/year | \u20ac{france['net_eur']:,.0f}/year |
| Monthly net | **\u20ac{focus['net_eur']/12:,.0f}** | \u20ac{france['net_eur']/12:,.0f} |
| Effective tax | **{focus['effective_rate']:.1f}%** | {france['effective_rate']:.1f}% |
| Net + benefits | **\u20ac{focus['net_with_benefits_eur']:,.0f}** | \u20ac{france['net_with_benefits_eur']:,.0f} |
| Employer total cost | **\u20ac{focus['total_cost_eur']:,.0f}** | \u20ac{france['total_cost_eur']:,.0f} |

"""

if focus["country"] != "France":
    pp_gain = (focus["net_eur"] / COL_INDEX[focus["country"]] * 100) - (france["net_eur"] / COL_INDEX["France"] * 100)
    employer_saving = france["total_cost_eur"] - focus["total_cost_eur"]
    recommendation += f"""
**Moving to {focus['country']} from France** would give you **\u20ac{pp_gain:,.0f} more purchasing power** per year (adjusted for cost of living).

**Your employer would save \u20ac{employer_saving:,.0f}/year** in total labor cost \u2014 room for salary negotiation!
"""

st.markdown(recommendation)

# ── Caveats ──
with st.expander("\u26a0\ufe0f Important caveats"):
    st.markdown("""
- **Simplified model**: Real tax situations are more complex (deductions, local taxes, employer benefits).
- **Exchange rates**: HUF and PLN rates fluctuate significantly. Adjust in the sidebar.
- **Cost of living**: Indices are national averages. City vs rural can vary 30-50%.
- **Child ages matter**: Benefits like Poland 800+ stop at 18, Austria Familienbonus changes at 18, Hungary dependents count up to 25.
- **Austria 13th/14th month**: Included in gross, taxed at preferential 6% flat rate.
- **Hungary flat tax**: Very family-friendly for 3+ children due to generous credits.
- **Poland 800+**: Universal child benefit of 800 PLN/child/month (under 18 only).
- **France quotient familial**: Unique system that reduces marginal tax rate for families.
- **Employer costs**: France ~43% vs Hungary ~13% \u2014 massive difference in hiring competitiveness.
- **Career growth, language, quality of life** are not captured in tax numbers alone.
""")

st.markdown("---")
st.caption("Built for demo purposes \u2022 Tax rules approximate 2025 legislation \u2022 Not financial advice")
