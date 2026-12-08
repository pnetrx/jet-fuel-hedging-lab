"""Jet Fuel Hedging Lab — Streamlit UI. Run with: streamlit run app.py

All math lives in data.py / pricing.py / proxy.py / risk.py; this file is UI only.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import education
import pricing
import proxy
import risk
from data import (CONTRACT_GAL, EPISODES, GAL_PER_BBL, LABELS, NATIVE_UNITS, load_prices, log_returns,
                  non_positive_prices, per_gallon_factor, to_per_gallon)

st.set_page_config(page_title="Jet Fuel Hedging Lab", page_icon="✈️", layout="wide",
                   initial_sidebar_state="expanded")

MIN_STREAMLIT = (1, 52)
if tuple(int(p) for p in st.__version__.split(".")[:2]) < MIN_STREAMLIT:
    import sys

    st.error(f"This app needs Streamlit {'.'.join(map(str, MIN_STREAMLIT))} or newer, but it was started with "
             f"Streamlit {st.__version__} from `{sys.executable}`. Start it with `bash run.sh` (Mac/Linux) or "
             "`run.bat` (Windows) from the app folder, which installs and uses the right version.")
    st.stop()

# Fixed entity colours (validated categorical order: blue, orange, aqua, yellow).
COLORS = {"jet": "#2a78d6", "brent": "#eb6834", "wti": "#1baf7a", "heating_oil": "#eda100"}
MUTED = "#8a8985"
ACCENT = "#6250d6"  # secondary line (violet slot)
CRIT = "#d03b3b"
PROXIES = ["brent", "wti", "heating_oil"]
RAG_ICON = {"Green": "🟢 Green", "Amber": "🟡 Amber", "Red": "🔴 Red"}
NO_TOOLBAR = {"displayModeBar": False}
STRUCTURE_HELP = {
    "Swap": "Locks in one fixed price. No upfront cost, but no benefit if fuel gets cheaper.",
    "Call (cap)": "Insurance: pay a premium, never pay more than the cap, keep the savings if fuel gets cheaper.",
    "Collar": "Buy a cap and sell a floor to pay for it. Your fuel price stays inside a band.",
    "Three-way collar": "A collar plus a sold upper call. Cheaper, but protection stops above the top strike.",
}
EFFECT_COL = "80–125% test (1:1 hedge)"

CSS = """
<style>
[data-testid="stMetricValue"] { font-size: 1.5rem; }
[data-testid="stMetricLabel"] p { font-size: 0.85rem; font-weight: 600; }
button[data-baseweb="tab"] p { font-size: 1.02rem; font-weight: 600; }
.hero { background: linear-gradient(120deg, #143a75 0%, #2a78d6 100%); color: #fff;
        padding: 1.1rem 1.5rem; border-radius: 0.8rem; margin: 0 0 1rem 0; }
.hero .title { font-size: 1.85rem; font-weight: 700; line-height: 1.2; margin-bottom: 0.3rem; }
.hero .sub { font-size: 0.98rem; color: rgba(255,255,255,0.9); }
.step { font-size: 0.75rem; font-weight: 700; letter-spacing: 0.06em; text-transform: uppercase;
        color: #2a78d6; margin: 0.6rem 0 -0.6rem 0; }
.chart-title { font-weight: 600; font-size: 1rem; margin: 0.4rem 0 -0.4rem 0; }
</style>
"""


# ----------------------------------------------------------------- helpers
def money(x: float) -> str:
    sign = "-" if x < 0 else ""
    x = abs(x)
    if x >= 1e9:
        return f"{sign}${x / 1e9:,.2f}B"
    if x >= 1e6:
        return f"{sign}${x / 1e6:,.2f}M"
    if x >= 1e3:
        return f"{sign}${x / 1e3:,.0f}K"
    return f"{sign}${x:,.0f}"


def card(container, label, value, note=None, help=None):
    """Bordered metric card; `note` is a grey sub-line (not a gain/loss)."""
    container.metric(label, value, note, delta_color="off", delta_arrow="off", help=help, border=True)


def style(fig: go.Figure, height: int = 380, ytitle=None, xtitle=None, unified=True):
    """Shared Plotly look. Titles are drawn by Streamlit above the chart, so the legend never collides with them."""
    fig.update_layout(
        height=height,
        margin=dict(l=10, r=10, t=36, b=10),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, title=None, font=dict(size=12)),
        hovermode="x unified" if unified else "closest",
        font=dict(size=13),
    )
    fig.update_xaxes(showgrid=False, title=xtitle)
    fig.update_yaxes(gridcolor="rgba(128,128,128,0.18)", zeroline=False, title=ytitle)
    return fig


def chart(container, fig: go.Figure, title: str, caption: str | None = None):
    container.markdown(f'<div class="chart-title">{title}</div>', unsafe_allow_html=True)
    container.plotly_chart(fig, width="stretch", config=NO_TOOLBAR)
    if caption:
        container.caption(caption)


def shade_episodes(fig: go.Figure, index: pd.DatetimeIndex):
    if len(index) == 0:  # e.g. a sample shorter than the rolling window
        return
    for name, (start, end) in EPISODES.items():
        if pd.Timestamp(end) < index[0] or pd.Timestamp(start) > index[-1]:
            continue
        fig.add_vrect(x0=start, x1=end, fillcolor="rgba(128,128,128,0.18)", line_width=0,
                      annotation_text=name.split(" ", 1)[0], annotation_position="top left",
                      annotation_font_size=11)


def step(where, n: int, text: str):
    where.markdown(f'<div class="step">Step {n}</div>', unsafe_allow_html=True)
    where.subheader(text)


@st.cache_data(ttl=6 * 3600, show_spinner="Loading price history…")
def get_prices(prefer_live: bool):
    return load_prices(prefer_live)


def native_round(value: float, unit: str) -> float:
    step_size = 0.5 if unit == "$/bbl" else 0.05
    return float(round(value / step_size) * step_size)


st.markdown(CSS, unsafe_allow_html=True)

# ------------------------------------------------------------------ data
sb = st.sidebar
sb.markdown("## ✈️ Hedge setup")
prefer_live = sb.toggle("Download live data", value=False,
                        help="Off (default) = the bundled, dated CSV snapshot, so the numbers are reproducible. "
                             "On = latest U.S. EIA spot prices from FRED; numbers change daily.")
prices_native, source = get_prices(prefer_live)
prices_gal = to_per_gallon(prices_native)
sb.caption(f"**Data:** {source}  \n{prices_native.index[0]:%b %Y} – {prices_native.index[-1]:%d %b %Y}, "
           f"{len(prices_native):,} days")

# ---------------------------------------------------- step 1: exposure
step(sb, 1, "Your fuel exposure")
exposure_m = sb.number_input("Fuel to buy over the hedge period (million gal)", 1.0, 2000.0, 30.0, step=5.0,
                             format="%.1f", help="A large US airline burns roughly 300 million gallons a month.")
exposure_gal = exposure_m * 1e6
tenor_m = sb.slider("Hedge period / option expiry (months)", 1, 24, 6)
T = tenor_m / 12

# ---------------------------------------------------- step 2: the hedge
step(sb, 2, "Choose the hedge")
und_options = ["heating_oil", "brent", "wti", "jet"]
underlying = sb.selectbox(
    "Hedge with", und_options,
    format_func=lambda c: "Jet fuel itself (OTC, no basis risk)" if c == "jet" else f"{LABELS[c]} futures ({NATIVE_UNITS[c]})",
    help="Jet fuel futures are thin, so airlines usually hedge with a proxy. Tab 2 shows how well each one tracks jet.")
unit = NATIVE_UNITS[underlying]
to_gal = per_gallon_factor(underlying)
und_native0 = float(prices_native[underlying].iloc[-1])
und0 = float(prices_gal[underlying].iloc[-1])
jet0 = float(prices_gal["jet"].iloc[-1])

structure = sb.selectbox("Structure", pricing.STRUCTURES, index=2)
sb.caption(STRUCTURE_HELP[structure])
hedge_ratio = sb.slider("Share of fuel hedged (%)", 0, 100, 50, step=5,
                        help="Most airline hedging policies sit between 30% and 70%.") / 100
hedge_gal = exposure_gal * hedge_ratio

sb.markdown(f"**Strikes** in {unit} · today's {LABELS[underlying]}: **{und_native0:,.2f}**")
k = f"{underlying}-{structure}"  # reset defaults when the underlying/structure changes
num_step = 0.5 if unit == "$/bbl" else 0.01
fmt = "%.2f"
if structure == "Swap":
    strikes = [sb.number_input("Swap fixed price", value=native_round(und_native0, unit), min_value=num_step, step=num_step, format=fmt, key=k + "s")]
elif structure == "Call (cap)":
    strikes = [sb.number_input("Call strike (your cap)", value=native_round(und_native0 * 1.10, unit), min_value=num_step, step=num_step, format=fmt, key=k + "c")]
elif structure == "Collar":
    strikes = [sb.number_input("Put strike (sold floor)", value=native_round(und_native0 * 0.85, unit), min_value=num_step, step=num_step, format=fmt, key=k + "p"),
               sb.number_input("Call strike (bought cap)", value=native_round(und_native0 * 1.10, unit), min_value=num_step, step=num_step, format=fmt, key=k + "c")]
else:
    strikes = [sb.number_input("Put strike (sold floor)", value=native_round(und_native0 * 0.85, unit), min_value=num_step, step=num_step, format=fmt, key=k + "p"),
               sb.number_input("Call strike (bought cap)", value=native_round(und_native0 * 1.05, unit), min_value=num_step, step=num_step, format=fmt, key=k + "c"),
               sb.number_input("Upper call strike (sold)", value=native_round(und_native0 * 1.30, unit), min_value=num_step, step=num_step, format=fmt, key=k + "u")]

# ---------------------------------------------------- step 3: advanced
step(sb, 3, "Fine-tune (optional)")
hist_vol = float(log_returns(prices_native[[underlying]].iloc[-253:]).std().iloc[0] * np.sqrt(252))
exp_px = sb.expander("Option pricing")
price_mode = exp_px.radio("Option premiums", ["Black-76", "Manual"], horizontal=True)
sigma = exp_px.number_input("Implied vol (%)", 5.0, 200.0, round(hist_vol * 100, 1), step=1.0,
                            help=f"Default = trailing 1-year realised vol ({hist_vol:.1%})") / 100
rate = exp_px.number_input("Risk-free rate (%)", 0.0, 15.0, 4.0, step=0.25) / 100

try:
    legs = pricing.build_structure(structure, *[s * to_gal for s in strikes])
except ValueError as e:
    st.error(f"Invalid strikes: {e}. Adjust the strikes in the sidebar.")
    st.stop()

b76_premium = pricing.upfront_premium(legs, und0, T, sigma, rate)
if price_mode == "Manual" and structure != "Swap":
    premium = exp_px.number_input("Net premium ($/gal, + = paid)", value=round(b76_premium, 4), step=0.005, format="%.4f")
else:
    premium = b76_premium

exp_risk = sb.expander("Risk settings")
alpha = exp_risk.select_slider("Confidence", [0.95, 0.99], value=0.95, format_func=lambda a: f"{a:.0%}")
horizon_label = exp_risk.radio("Horizon", ["1d", "10d", "1m"], index=1, horizontal=True)
horizon = {"1d": 1, "10d": 10, "1m": 21}[horizon_label]
lookback = exp_risk.selectbox("Lookback for VaR estimation", ["1y", "3y", "5y", "10y", "All"], index=1)
n_sims = exp_risk.select_slider("Monte Carlo paths", [5_000, 10_000, 20_000, 50_000], value=20_000)

exp_lim = sb.expander("Limits & liquidity")
var_limit = exp_lim.number_input("Net VaR limit ($M)", 0.0, 10_000.0, 15.0, step=0.5) * 1e6
stress_limit = exp_lim.number_input("Stress loss limit ($M)", 0.0, 10_000.0, 60.0, step=1.0) * 1e6
liquidity = exp_lim.number_input("Cash available for margin ($M)", 0.0, 10_000.0, 25.0, step=1.0) * 1e6
csa_threshold = exp_lim.number_input("CSA threshold ($M)", 0.0, 10_000.0, 5.0, step=0.5,
                                     help="Hedge-book loss above this is called as variation margin.") * 1e6
im_pct = exp_lim.number_input("Initial margin (% of hedge notional)", 0.0, 50.0, 5.0, step=0.5) / 100
policy_band = exp_lim.slider("Hedge-ratio policy band (%)", 0, 100, (30, 70), step=5)

# ------------------------------------------------------------- header
st.markdown(
    '<div class="hero"><div class="title">✈️ Jet Fuel Hedging Lab</div>'
    '<div class="sub">Design an airline fuel hedge, check how well it tracks jet fuel, and measure the risk that is '
    'left. Set up the hedge in the sidebar; every tab updates live.</div></div>', unsafe_allow_html=True)

basis = jet0 - und0
jet_chg = float(prices_gal["jet"].iloc[-1] / prices_gal["jet"].iloc[-2] - 1)
h1, h2, h3, h4 = st.columns(4)
h1.metric("Jet fuel (US Gulf Coast)", f"${jet0:.3f}/gal", f"{jet_chg:+.1%} on the day", delta_color="inverse",
          border=True, help=f"= ${jet0 * GAL_PER_BBL:,.2f}/bbl · as of {prices_native.index[-1]:%d %b %Y}. "
                            "Red = fuel got more expensive (bad for an airline).")
card(h2, "Hedge instrument", "Jet fuel" if underlying == "jet" else f"{und_native0:,.2f} {unit}",
     "direct hedge" if underlying == "jet" else LABELS[underlying])
card(h3, "Basis: jet − hedge", f"{basis * GAL_PER_BBL:+.2f} $/bbl", "no basis risk" if underlying == "jet" else "can move: basis risk",
     help="The gap between what you buy (jet) and what you hedge with. Tab 2 shows how unstable it is.")
card(h4, "Your hedge", f"{hedge_ratio:.0%} hedged", f"{structure} · {tenor_m} months")

with st.expander("👋 New here? How to use this app in 60 seconds"):
    st.markdown(education.HOW_TO_USE)

tab1, tab2, tab3, tab4 = st.tabs(["📈 Payoff Builder", "🔗 Proxy Analyzer", "🛡️ Risk & VaR", "🎓 Learn"])

# ====================================================================== TAB 1
with tab1:
    st.info(education.describe_hedge(structure, [l.strike for l in legs], premium, hedge_ratio,
                                     "Jet fuel" if underlying == "jet" else LABELS[underlying],
                                     0.0 if underlying == "jet" else basis))
    st.caption("What you end up paying for fuel at expiry with this hedge, per gallon of hedged volume.")
    m = pricing.profile_metrics(legs, premium, basis)
    be = ", ".join(f"${lo:.2f}" if abs(hi - lo) < 1e-9 else f"${lo:.2f}–{hi:.2f}" for lo, hi in m["breakevens"]) or "—"

    c1, c2, c3, c4 = st.columns(4)
    card(c1, "Upfront premium", f"{'-' if premium < 0 else ''}${abs(premium):.3f}/gal",
         f"{money(abs(premium) * hedge_gal)} total " + ("received" if premium < 0 else "paid"),
         help="Net option premium; negative = credit received. Swaps have none.")
    card(c2, "Highest price you pay", f"${m['cap']:.2f}/gal" if m["cap"] is not None else "No cap",
         "effective cap (jet)" if m["cap"] is not None else
         (f"payout maxes out at ${m['max_payoff']:.2f}/gal" if m["max_payoff"] is not None else "unlimited upside risk"))
    card(c3, "Lowest price you pay", f"${m['floor']:.2f}/gal" if m["floor"] is not None else "No floor",
         "effective floor (jet)" if m["floor"] is not None else "keep all the savings if fuel falls")
    card(c4, "Hedge breakeven", be, "jet spot where payoff = premium",
         help="Jet price at expiry where the hedge payoff exactly repays the premium.")

    x = np.linspace(max(0.2, jet0 * 0.3), jet0 * 2.0, 400)
    hedged = pricing.net_cost(legs, x, premium, basis, 1.0)
    blended = pricing.net_cost(legs, x, premium, basis, hedge_ratio)
    hedge_pnl = pricing.book_payoff(legs, x - basis) - premium

    left, right = st.columns(2)
    fig = go.Figure()
    fig.add_scatter(x=x, y=x, name="Unhedged", line=dict(color=MUTED, width=2, dash="dash"))
    fig.add_scatter(x=x, y=hedged, name="Hedged gallons", line=dict(color=COLORS["jet"], width=2.5))
    fig.add_scatter(x=x, y=blended, name=f"Whole book ({hedge_ratio:.0%} hedged)", line=dict(color=ACCENT, width=2.5))
    fig.add_vline(x=jet0, line=dict(color=MUTED, width=1, dash="dot"), annotation_text="today", annotation_position="bottom right")
    style(fig, ytitle="Net cost ($/gal)", xtitle="Jet fuel spot at expiry ($/gal)")
    fig.update_traces(hovertemplate="$%{y:.3f}")
    chart(left, fig, "Net fuel cost vs jet price",
          "Flat line = protected. Below the dashed line = the hedge is saving money.")

    fig = go.Figure()
    fig.add_scatter(x=x, y=hedge_pnl, name="Hedge P&L (net of premium)", line=dict(color=COLORS["jet"], width=2.5),
                    fill="tozeroy", fillcolor="rgba(42,120,214,0.10)", hovertemplate="$%{y:.3f}/gal", showlegend=False)
    fig.add_hline(y=0, line=dict(color=MUTED, width=1))
    fig.add_vline(x=jet0, line=dict(color=MUTED, width=1, dash="dot"), annotation_text="today", annotation_position="bottom right")
    for leg in legs:
        fig.add_vline(x=leg.strike + basis, line=dict(color=MUTED, width=1, dash="dash"))
    style(fig, ytitle="P&L ($/gal)", xtitle="Jet fuel spot at expiry ($/gal)")
    chart(right, fig, "Hedge payoff per gallon (after premium)",
          f"Dashed lines = strikes in jet terms (strike {basis * GAL_PER_BBL:+.1f} $/bbl basis). "
          "Above zero the hedge pays you; below zero you pay.")

    with st.expander("Option pricing details: Black-76 premiums and Greeks"):
        st.caption("How each option leg is priced today and how the hedge's value reacts to the market.")
        rows = []
        for leg, k_native in zip(legs, strikes):
            g = pricing.leg_greeks(leg, und0, T, sigma, rate)
            rows.append({
                "Leg": leg.label, f"Strike ({unit})": k_native, "Strike ($/gal)": leg.strike,
                "Value ($/gal)": float(pricing.leg_value(leg, und0, T, sigma, rate)),
                "Delta": float(g["delta"]), "Gamma": float(g["gamma"]), "Vega (per vol pt)": float(g["vega"]),
            })
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch",
                     column_config={c: st.column_config.NumberColumn(format="%.4f") for c in
                                    ["Strike ($/gal)", "Value ($/gal)", "Delta", "Gamma", "Vega (per vol pt)"]})
        bg = pricing.book_greeks(legs, und0, T, sigma, rate)
        delta_gal = float(bg["delta"]) * hedge_gal
        g1, g2, g3, g4 = st.columns(4)
        card(g1, "Hedged volume", f"{hedge_gal / 1e6:,.1f}M gal", f"{hedge_gal / GAL_PER_BBL / 1e3:,.0f}K bbl")
        card(g2, "Delta-hedged today", f"{delta_gal / exposure_gal:.0%}",
             f"{delta_gal / 1e6:,.2f}M gal ≈ {delta_gal / CONTRACT_GAL[underlying]:,.0f} contracts",
             help="Options only act like a full hedge deep in the money, so the protection you really have today "
                  "is the delta, not the headline hedge ratio.")
        card(g3, "Gamma", f"{float(bg['gamma']) * hedge_gal / 1e6:,.2f}M gal", "change in delta per $1/gal",
             help="How fast the delta-hedged amount changes as prices move.")
        card(g4, "Vega", money(float(bg["vega"]) * hedge_gal), "value change per 1 vol point",
             help="Gain or loss on the hedge book if implied volatility rises by one point.")
        if price_mode == "Manual" and structure != "Swap":
            st.caption(f"Manual premium in use; Black-76 would give ${b76_premium:.4f}/gal "
                       f"(σ = {sigma:.1%}, T = {T:.2f}y, F = ${und0:.3f}/gal).")

# ====================================================================== TAB 2
with tab2:
    st.caption("How closely do Brent, WTI and heating oil track jet fuel? The gap is basis risk.")
    ctl = st.container(border=True)
    c1, c2, c3 = ctl.columns([1, 1, 2])
    freq = c1.radio("Frequency", list(proxy.FREQ_RULES), index=1, horizontal=True,
                    help="Weekly avoids timing mismatch between spot assessments and futures settlements.")
    default_win = {"Daily": 250, "Weekly": 52, "Monthly": 24}[freq]
    window = c2.number_input("Rolling window (obs)", 10, 1000, default_win, key=f"win-{freq}",
                             help="Number of observations in each rolling estimate.")
    years = sorted(set(prices_gal.index.year))
    y0, y1 = c3.select_slider("Sample period", years, value=(years[0], years[-1]))
    sample = proxy.resample(prices_gal.loc[str(y0):str(y1)], freq)

    table = proxy.hedge_table(sample, PROXIES, hedge_gal)
    best = table["R² (hedge effectiveness)"].idxmax()
    n_pass = int(table[EFFECT_COL].eq("Pass").sum())
    b1, b2, b3, b4 = st.columns(4)
    card(b1, "Best proxy", LABELS[best].split(" (")[0], f"{y0}–{y1}, {freq.lower()} data")
    card(b2, "Jet risk it removes (R²)", f"{table.loc[best, 'R² (hedge effectiveness)']:.0%}",
         f"{1 - table.loc[best, 'R² (hedge effectiveness)']:.0%} left as basis risk")
    card(b3, "Optimal hedge ratio h*", f"{table.loc[best, 'Hedge ratio h*']:.2f}",
         "gal of proxy per gal of jet", help="h* = ρ · σ_jet / σ_proxy")
    card(b4, "Contracts needed", f"{table.loc[best, 'Contracts needed']:,.0f}",
         f"for {hedge_gal / 1e6:,.1f}M gal hedged", help="h* × gallons hedged ÷ 42,000 gal per contract")

    fig = go.Figure()
    for col in ["jet"] + PROXIES:
        fig.add_scatter(x=sample.index, y=sample[col], name=LABELS[col], line=dict(color=COLORS[col], width=2))
    shade_episodes(fig, sample.index)
    style(fig, ytitle="$/gal")
    fig.update_traces(hovertemplate="$%{y:.3f}")
    chart(st, fig, "Prices, all converted to $/gal", "Shaded: 2008 crash, 2020 COVID crash, 2022 jet spike.")

    st.subheader("Minimum-variance hedge ratios")
    st.caption(f"Regression of Δ jet on Δ proxy ({freq.lower()} $/gal changes). The 80–125% test is the classic "
               "hedge-accounting rule: R² ≥ 0.80 and slope between 0.80 and 1.25 for a 1:1 hedge.")
    view_tbl = table.copy()
    view_tbl[EFFECT_COL] = view_tbl[EFFECT_COL].map(lambda s: "✅ Pass" if s == "Pass" else "❌ " + s.replace("Fail: ", ""))
    st.dataframe(view_tbl, hide_index=True, width="stretch",
                 column_order=["Proxy", "R² (hedge effectiveness)", "Correlation ρ", "Hedge ratio h*", "Contracts needed",
                               EFFECT_COL, "σ jet ($/gal)", "σ proxy ($/gal)", "Obs"],
                 column_config={
                     "Correlation ρ": st.column_config.NumberColumn(format="%.3f"),
                     "R² (hedge effectiveness)": st.column_config.ProgressColumn(format="%.2f", min_value=0, max_value=1),
                     "σ jet ($/gal)": st.column_config.NumberColumn(format="%.4f"),
                     "σ proxy ($/gal)": st.column_config.NumberColumn(format="%.4f"),
                     "Hedge ratio h*": st.column_config.NumberColumn(format="%.3f"),
                     "Contracts needed": st.column_config.NumberColumn(format="%.0f"),
                 })
    msg = (f"**{n_pass} of {len(table)}** proxies pass the 80–125% test over {y0}–{y1}. "
           f"Even the best one, {LABELS[best]}, leaves {1 - table.loc[best, 'R² (hedge effectiveness)']:.0%} "
           "of jet price variance unhedged: that is basis risk.")
    (st.success if n_pass else st.warning)(msg)

    left, right = st.columns(2)
    rc = proxy.rolling_correlation(sample, PROXIES, int(window))
    fig = go.Figure()
    for p in PROXIES:
        fig.add_scatter(x=rc.index, y=rc[p], name=LABELS[p], line=dict(color=COLORS[p], width=2))
    shade_episodes(fig, rc.index)
    style(fig, ytitle="ρ")
    fig.update_traces(hovertemplate="%{y:.2f}")
    chart(left, fig, f"Rolling {window}-obs correlation with jet", "Dips = periods when the proxy stopped tracking jet.")

    bs = proxy.basis_bbl(sample, PROXIES)
    fig = go.Figure()
    for p in PROXIES:
        fig.add_scatter(x=bs.index, y=bs[p], name=f"Jet − {LABELS[p]}", line=dict(color=COLORS[p], width=2))
    fig.add_hline(y=0, line=dict(color=MUTED, width=1))
    shade_episodes(fig, bs.index)
    style(fig, ytitle="$/bbl")
    fig.update_traces(hovertemplate="%{y:+.2f} $/bbl")
    chart(right, fig, "Basis / crack spread: jet minus proxy", "Spikes = jet got expensive relative to the hedge.")

    with st.expander("Zoom in on one proxy: scatter plot and rolling hedge ratio"):
        pick_col, _ = st.columns([1, 3])
        pick = pick_col.selectbox("Proxy to inspect", PROXIES, index=PROXIES.index(best), format_func=LABELS.get)
        left, right = st.columns(2)
        ch = proxy.price_changes(sample)
        st_pick = proxy.min_variance_hedge(ch["jet"], ch[pick])
        xs = np.linspace(ch[pick].min(), ch[pick].max(), 50)
        fig = go.Figure()
        fig.add_scatter(x=ch[pick], y=ch["jet"], mode="markers", name="Observations",
                        marker=dict(color=COLORS[pick], size=8, opacity=0.45, line=dict(width=1, color="white")),
                        customdata=ch.index.strftime("%Y-%m-%d"),
                        hovertemplate="%{customdata}<br>Δproxy %{x:.3f}<br>Δjet %{y:.3f}<extra></extra>")
        fig.add_scatter(x=xs, y=st_pick["alpha_ols"] + st_pick["beta_ols"] * xs,
                        name=f"OLS fit: slope {st_pick['beta_ols']:.2f}, intercept {st_pick['alpha_ols']:+.4f}, "
                             f"R² {st_pick['r2']:.2f}",
                        line=dict(color=MUTED, width=2), hoverinfo="skip")
        style(fig, height=420, unified=False, xtitle=f"Δ {LABELS[pick]} ($/gal)", ytitle="Δ jet ($/gal)")
        chart(left, fig, f"Δ jet vs Δ {LABELS[pick]} ({freq.lower()}, $/gal)")

        rh = proxy.rolling_hedge_ratio(sample, pick, int(window))
        fig = go.Figure()
        fig.add_scatter(x=rh.index, y=rh, name="Rolling h*", line=dict(color=COLORS[pick], width=2), hovertemplate="%{y:.2f}",
                        showlegend=False)
        fig.add_hline(y=st_pick["h_star"], line=dict(color=MUTED, width=1, dash="dash"),
                      annotation_text=f"full-sample h* {st_pick['h_star']:.2f}", annotation_position="bottom right")
        shade_episodes(fig, rh.index)
        style(fig, height=420, ytitle="h*")
        chart(right, fig, f"Rolling minimum-variance hedge ratio: {LABELS[pick]}",
              "A hedge ratio that drifts means the hedge must be resized over time.")

# ====================================================================== TAB 3
with tab3:
    st.caption("How much could the airline lose, what would a crisis do, and can it fund the margin calls?")
    lb_days = {"1y": 252, "3y": 756, "5y": 1260, "10y": 2520, "All": None}[lookback]
    window_px = prices_gal if lb_days is None else prices_gal.iloc[-lb_days - horizon:]
    pos = risk.Position(legs=legs, underlying=underlying, hedge_gal=hedge_gal, exposure_gal=exposure_gal,
                        T=T, sigma=sigma, r=rate, jet0=jet0, und0=und0)

    var_table, samples = risk.compute_var(pos, window_px, alpha, horizon, n_sims)
    vt = var_table.set_index(["View", "Method"])
    net_var, net_es = vt.loc[("Net position", "Monte Carlo"), ["VaR", "ES"]]
    unh_var = vt.loc[("Unhedged exposure", "Monte Carlo"), "VaR"]
    mtm = pos.mtm()
    im = risk.initial_margin(pos, im_pct)
    lar = risk.liquidity_at_risk(samples["Monte Carlo"]["Hedge book"], csa_threshold, alpha, mtm)
    headroom = liquidity - im - lar

    custom = [
        {"name": "Custom: proxy −40%", "proxy_shock": -0.40, "crack_shock_bbl": 0.0},
        {"name": "Custom: crack +$20/bbl", "proxy_shock": 0.0, "crack_shock_bbl": 20.0},
        {"name": "Custom: proxy +50%, crack +$20", "proxy_shock": 0.50, "crack_shock_bbl": 20.0},
    ]

    hz = {"1d": "1-day", "10d": "10-day", "1m": "1-month"}[horizon_label]
    c1, c2, c3, c4 = st.columns(4)
    card(c1, f"Net VaR ({alpha:.0%}, {hz})", money(net_var),
         (f"{1 - net_var / unh_var:.0%} lower than unhedged" if net_var <= unh_var
          else f"{net_var / unh_var - 1:.0%} higher than unhedged") if unh_var > 0 else None,
         help="Monte Carlo VaR of the net position: loss not exceeded on all but the worst "
              f"{1 - alpha:.0%} of {hz} periods.")
    card(c2, "Expected Shortfall", money(net_es), f"average loss in the worst {1 - alpha:.0%}")
    card(c3, "Hedge book value (MTM)", money(mtm), "asset" if mtm >= 0 else "liability",
         help="Current value of the hedge book (positive = the airline is owed money).")
    card(c4, "Margin headroom", money(headroom), f"IM {money(im)} + LaR {money(lar)}",
         help="Cash available minus initial margin minus liquidity-at-risk. Negative = a funding problem.")
    if headroom < 0:
        st.error("Margin headroom is negative: in a price fall the airline may not have the cash to post collateral.")

    left, right = st.columns([1.1, 1])
    with left:
        st.subheader("VaR & Expected Shortfall by method")
        piv = var_table.pivot(index="View", columns="Method", values=["VaR", "ES"]).reindex(risk.VIEWS)
        piv.columns = [f"{a} · {b}" for a, b in piv.columns]
        order = [f"{m} · {meth}" for meth in ["Historical", "Parametric", "Monte Carlo"] for m in ["VaR", "ES"]]
        st.dataframe(piv[order].map(money), width="stretch")
        dropped = [(d, c, v) for d, c, v in non_positive_prices(window_px[["jet"] + PROXIES])]
        if dropped:
            st.warning("Left out of the return calculations: " + "; ".join(
                f"{LABELS[c]} {v:,.2f} \\$/gal ({v * 42:,.2f} \\$/bbl) on {d:%d %b %Y}" for d, c, v in dropped) +
                ". Log returns cannot use a price at or below zero, so that day and the next are skipped "
                "in VaR and the correlation heatmap"
                + (" for this hedge." if any(c in pos.factors for _, c, _ in dropped) else
                   " (heatmap only; this hedge's VaR is unaffected)."))
        st.caption("Historical & Monte Carlo use full Black-76 revaluation; Parametric is delta-normal. "
                   f"Lookback: {lookback}. MC: {n_sims:,} correlated paths via Cholesky. "
                   "Big gaps between methods usually mean fat tails or option curvature.")
    with right:
        hc1, hc2 = st.columns(2)
        view = hc1.selectbox("Distribution view", risk.VIEWS, index=2)
        meth = hc2.selectbox("Method", ["Monte Carlo", "Historical"])
        pnl = np.asarray(samples[meth][view])
        v, es = risk.var_es(pnl, alpha)
        fig = go.Figure()
        fig.add_histogram(x=-pnl / 1e6, nbinsx=80, marker=dict(color=COLORS["jet"], line=dict(width=1, color="white")),
                          name="Loss", hovertemplate="Loss $%{x:.1f}M<br>%{y} scenarios<extra></extra>")
        fig.add_vline(x=v / 1e6, line=dict(color=CRIT, width=2), annotation_text=f"VaR {money(v)}", annotation_position="top right")
        fig.add_vline(x=es / 1e6, line=dict(color=CRIT, width=2, dash="dash"), annotation_text=f"ES {money(es)}",
                      annotation_position="bottom right")
        style(fig, height=330, xtitle="Loss ($M, positive = loss)", ytitle="Scenarios", unified=False)
        fig.update_layout(showlegend=False, bargap=0.02)
        chart(st, fig, f"Loss distribution: {view}")

    st.subheader("Stress tests")
    exp_shock = st.expander("➕ Add your own shock", expanded=False)
    cc1, cc2 = exp_shock.columns(2)
    u_shock = cc1.slider("Hedge underlying shock (%)", -80, 100, -25, step=5)
    c_shock = cc2.slider("Jet crack shock ($/bbl)", -30, 60, 10, step=5)
    custom.append({"name": f"Yours: underlying {u_shock:+d}%, crack {c_shock:+d} $/bbl",
                   "proxy_shock": u_shock / 100, "crack_shock_bbl": float(c_shock)})
    stress = risk.stress_table(pos, prices_gal, custom, csa_threshold)
    worst_stress = float(-stress["Net P&L"].min())
    worst_call = stress.loc[stress["Collateral call"].idxmax()]
    if worst_call["Collateral call"] + im > liquidity:
        st.error(f"Cash shortfall in a crisis: in **{worst_call['Scenario']}** the counterparty calls "
                 f"{money(worst_call['Collateral call'])} of collateral, plus {money(im)} initial margin, more than the "
                 f"{money(liquidity)} cash available. The margin headroom card above only covers a {hz} move at "
                 f"{alpha:.0%} confidence.")
    st.caption("Instantaneous shocks to today's position. Historical windows replay the actual jet and hedge-underlying "
               "moves over each episode; custom shocks move the underlying and keep today's basis plus the crack shock.")
    money_cols = ["Unhedged P&L", "Hedge P&L", "Net P&L", "Collateral call"]
    stress_view = stress.copy()
    stress_view[money_cols] = stress_view[money_cols] / 1e6
    stress_view[["Jet move", "Hedge underlying move"]] *= 100
    st.dataframe(stress_view, hide_index=True, width="stretch", column_config={
        "Jet move": st.column_config.NumberColumn(format="%+.1f%%"),
        "Hedge underlying move": st.column_config.NumberColumn(format="%+.1f%%"),
        **{c: st.column_config.NumberColumn(f"{c} ($M)", format="%+.1f") for c in money_cols[:3]},
        "Collateral call": st.column_config.NumberColumn("Collateral call ($M)", format="%.1f"),
    })

    with st.expander("Advanced: margin and liquidity, limit monitor, correlations, VaR backtest"):
        left, right = st.columns(2)
        with left:
            st.subheader("Margin / liquidity-at-risk")
            mc = risk.margin_curve(pos, csa_threshold)
            fig = go.Figure()
            fig.add_scatter(x=mc["move"], y=mc["collateral_call"] / 1e6, name="Collateral call",
                            line=dict(color=CRIT, width=2), fill="tozeroy", fillcolor="rgba(208,59,59,0.10)",
                            hovertemplate="$%{y:.1f}M")
            fig.add_scatter(x=mc["move"], y=(mc["collateral_call"] + im) / 1e6, name="Call + initial margin",
                            line=dict(color=MUTED, width=2, dash="dash"), hovertemplate="$%{y:.1f}M")
            fig.add_hline(y=liquidity / 1e6, line=dict(color=COLORS["jet"], width=1, dash="dot"),
                          annotation_text=f"cash available {money(liquidity)}", annotation_position="top left")
            style(fig, height=360, xtitle=f"{LABELS[underlying]} move", ytitle="$M")
            fig.update_xaxes(tickformat="+.0%")
            chart(st, fig, f"Cash needed as {LABELS[underlying]} moves",
                  f"Collateral is called when prices **fall** and the hedge book (swaps, sold puts) becomes a liability "
                  f"of more than the {money(csa_threshold)} CSA threshold. LaR = {alpha:.0%} quantile of {hz} "
                  f"collateral calls = {money(lar)}.")
            if not risk.has_obligation(legs):
                st.info("This hedge is only bought options: the premium is paid upfront, so the airline never "
                        "posts margin or collateral.")

        with right:
            st.subheader("Limit monitor")
            lo, hi = policy_band[0] / 100, policy_band[1] / 100
            hr_dist = max(lo - hedge_ratio, hedge_ratio - hi, 0.0)
            hr_status = "Green" if hr_dist == 0 else ("Amber" if hr_dist <= 0.05 else "Red")
            limits = pd.DataFrame([
                {"Limit": f"Net VaR ({alpha:.0%}, {hz})", "Current": money(net_var), "Limit value": money(var_limit),
                 "Usage": risk.usage(net_var, var_limit), "Status": risk.rag(risk.usage(net_var, var_limit))},
                {"Limit": "Worst stress loss", "Current": money(worst_stress), "Limit value": money(stress_limit),
                 "Usage": risk.usage(worst_stress, stress_limit),
                 "Status": risk.rag(risk.usage(worst_stress, stress_limit))},
                {"Limit": "Margin need (IM + LaR)", "Current": money(im + lar), "Limit value": money(liquidity),
                 "Usage": risk.usage(im + lar, liquidity),
                 "Status": risk.rag(risk.usage(im + lar, liquidity))},
                {"Limit": "Hedge ratio in policy band", "Current": f"{hedge_ratio:.0%}", "Limit value": f"{lo:.0%}–{hi:.0%}",
                 "Usage": np.nan, "Status": hr_status},
            ])
            limits["Status"] = limits["Status"].map(RAG_ICON)
            st.dataframe(limits, hide_index=True, width="stretch", column_config={
                "Usage": st.column_config.ProgressColumn(format="percent", min_value=0, max_value=1.5)})
            st.caption("🟢 under 80% of limit · 🟡 80–100% · 🔴 breached. Hedge ratio: amber within 5 pp of the band. "
                       "Change limits under *Fine-tune → Limits & liquidity* in the sidebar.")

            corr = log_returns(window_px[["jet"] + PROXIES]).corr()
            names = [LABELS[c] for c in corr.columns]
            fig = go.Figure(go.Heatmap(
                z=corr.values, x=names, y=names, zmin=-1, zmax=1, zmid=0,
                colorscale=[[0, "#d03b3b"], [0.5, "#f0efec"], [1, "#256abf"]],
                text=np.round(corr.values, 2), texttemplate="%{text}", hovertemplate="%{y} vs %{x}: %{z:.2f}<extra></extra>",
                xgap=2, ygap=2, showscale=False))
            style(fig, height=300, unified=False)
            fig.update_yaxes(autorange="reversed", gridcolor=None)
            chart(st, fig, f"Correlation of daily returns ({lookback} lookback)")

        st.subheader("VaR backtest (Kupiec test)")
        st.caption("Would yesterday's VaR model have held up? A 95% VaR should be breached on about 1 day in 20.")
        bt_method = st.radio("VaR model to backtest", risk.BACKTEST_METHODS, horizontal=True,
                             help="Historical uses the last 250 days equally; EWMA weights recent days most, "
                                  "so it reacts faster when volatility jumps.")
        bt, kp = risk.backtest(pos, prices_gal, alpha, method=bt_method)
        other = next(m for m in risk.BACKTEST_METHODS if m != bt_method)
        _, kp_other = risk.backtest(pos, prices_gal, alpha, method=other)
        verdict = "Green" if kp["p_value"] > 0.05 else ("Amber" if kp["p_value"] > 0.01 else "Red")
        k1, k2, k3, k4 = st.columns(4)
        card(k1, "Days VaR was breached", f"{kp['exceptions']} / {kp['n']}", f"expected about {kp['expected']:.0f}")
        card(k2, "Kupiec LR statistic", f"{kp['LR']:.2f}", "higher = worse fit")
        card(k3, "p-value", f"{kp['p_value']:.3f}", "below 0.05 = reject the model")
        card(k4, "Model status", RAG_ICON[verdict], "rejected at 5%" if kp["p_value"] <= 0.05 else "not rejected")
        fig = go.Figure()
        fig.add_bar(x=bt.index, y=bt["pnl"] / 1e6, name="Daily P&L (net, delta-equiv.)", marker_color=MUTED,
                    hovertemplate="$%{y:.2f}M")
        fig.add_scatter(x=bt.index, y=-bt["var"] / 1e6, name=f"−VaR {alpha:.0%} ({bt_method})",
                        line=dict(color=COLORS["jet"], width=2), hovertemplate="$%{y:.2f}M")
        ex = bt[bt["exception"]]
        fig.add_scatter(x=ex.index, y=ex["pnl"] / 1e6, mode="markers", name="Breach",
                        marker=dict(color=CRIT, size=9, symbol="x"), hovertemplate="$%{y:.2f}M")
        style(fig, height=360, ytitle="$M")
        chart(st, fig, "Last 500 days: realised P&L vs prior-day 1-day VaR")
        st.info(f"**Compare:** {other} gives {kp_other['exceptions']} breaches out of {kp_other['n']} "
                f"(expected about {kp_other['expected']:.0f}, Kupiec p = {kp_other['p_value']:.3f}). A model that weights "
                "all 250 days equally is slow to notice when markets become more volatile, so it under-states risk "
                "just after a shock.")

# ====================================================================== TAB 4
with tab4:
    st.header("Learn: jet fuel hedging in plain English")
    st.caption("A short guide to every concept in this app, with real airline examples. "
               "No finance background needed. Each section says which tab it explains.")

    left, right = st.columns([1, 1.3])
    with left:
        st.subheader("How to use the app")
        st.markdown(education.HOW_TO_USE)
    with right:
        st.subheader("Worked example: why fuel matters")
        annual_gal = st.number_input("Airline's annual fuel burn (gallons)", 10_000_000, 10_000_000_000, 1_000_000_000,
                                     step=100_000_000, format="%d",
                                     help="A large US network airline burns roughly 3–4 billion gallons a year.")
        cc = education.crack_context((prices_gal["jet"] - prices_gal["brent"]) * GAL_PER_BBL)
        w1, w2, w3 = st.columns(3)
        card(w1, "Annual fuel bill", money(education.fuel_bill(annual_gal, jet0)), f"at today's ${jet0:.2f}/gal")
        card(w2, "Cost of +$10/bbl", money(education.cost_of_bbl_move(annual_gal, 10)), f"= +${10 / GAL_PER_BBL:.3f}/gal")
        card(w3, "Jet crack vs Brent", f"${cc['now']:,.1f}/bbl",
             f"above {cc['pct_rank']:.0%} of days since {prices_gal.index[0]:%Y}",
             help=f"Median ${cc['median']:.0f}/bbl; 80% of days between ${cc['p10']:.0f} and ${cc['p90']:.0f}.")
        st.caption(f"Every $1/bbl move changes this airline's annual bill by about "
                   f"{money(education.cost_of_bbl_move(annual_gal))}. That's the risk hedging manages. "
                   f"The jet crack's long-run median is ${cc['median']:.0f}/bbl; a Brent hedge does not cover a rise in it.")

    basis_now = 0.0 if underlying == "jet" else jet0 - und0
    st.info(education.describe_hedge(structure, [l.strike for l in legs], premium, hedge_ratio,
                                     "Jet fuel" if underlying == "jet" else LABELS[underlying], basis_now)
            + " Change the sidebar and this summary updates.")

    st.subheader("Lessons")
    for i, lesson in enumerate(education.LESSONS):
        with st.expander(f"{lesson.title}  ·  *{lesson.tab}*", expanded=i == 0):
            st.markdown(lesson.body)
            if lesson.case:
                st.success("**🏢 In the real world**\n\n" + lesson.case.strip())

    st.subheader("Glossary")
    st.dataframe(pd.DataFrame(education.GLOSSARY.items(), columns=["Term", "Meaning"]), hide_index=True,
                 width="stretch")
    st.caption("Business examples are simplified for teaching; figures are approximate and drawn from public reporting.")

st.divider()
st.caption(f"Data: {source}. Prices: U.S. EIA daily spot prices via FRED (public domain): Gulf Coast jet fuel, "
           "Brent, WTI, New York Harbor ULSD (heating oil). Source: U.S. Energy Information Administration (Dec 2026), "
           "via FRED. Assumption: spot prices stand in for the futures "
           "the hedge would trade, so the basis to the actual futures contract is ignored. "
           "For teaching only, not investment advice.")
