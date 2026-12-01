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
                  per_gallon_factor, to_per_gallon)

st.set_page_config(page_title="Jet Fuel Hedging Lab", page_icon="✈️", layout="wide")

# Fixed entity colours (validated categorical order: blue, orange, aqua, yellow).
COLORS = {"jet": "#2a78d6", "brent": "#eb6834", "wti": "#1baf7a", "heating_oil": "#eda100"}
MUTED = "#8a8985"
ACCENT = "#6250d6"  # secondary line (violet slot)
CRIT = "#d03b3b"
PROXIES = ["brent", "wti", "heating_oil"]
RAG_ICON = {"Green": "🟢 Green", "Amber": "🟡 Amber", "Red": "🔴 Red"}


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


def style(fig: go.Figure, title: str | None = None, height: int = 380, ytitle=None, xtitle=None, unified=True):
    fig.update_layout(
        title=dict(text=title, x=0, font=dict(size=15)) if title else None,
        height=height,
        margin=dict(l=10, r=10, t=60 if title else 30, b=10),
        legend=dict(orientation="h", yanchor="bottom", y=1.0, x=0, title=None),
        hovermode="x unified" if unified else "closest",
    )
    fig.update_xaxes(showgrid=False, title=xtitle)
    fig.update_yaxes(gridcolor="rgba(128,128,128,0.18)", zeroline=False, title=ytitle)
    return fig


def shade_episodes(fig: go.Figure, index: pd.DatetimeIndex):
    for name, (start, end) in EPISODES.items():
        if pd.Timestamp(end) < index[0] or pd.Timestamp(start) > index[-1]:
            continue
        fig.add_vrect(x0=start, x1=end, fillcolor="rgba(128,128,128,0.18)", line_width=0,
                      annotation_text=name.split(" ", 1)[0], annotation_position="top left",
                      annotation_font_size=11)


@st.cache_data(ttl=6 * 3600, show_spinner="Loading price history…")
def get_prices(prefer_live: bool):
    return load_prices(prefer_live)


def native_round(value: float, unit: str) -> float:
    step = 0.5 if unit == "$/bbl" else 0.05
    return float(round(value / step) * step)


# ------------------------------------------------------------------ data
st.sidebar.title("✈️ Jet Fuel Hedging Lab")
prefer_live = st.sidebar.toggle("Download live data", value=True,
                                help="FRED jet fuel + yfinance futures. Off = bundled CSV / synthetic.")
prices_native, source = get_prices(prefer_live)
prices_gal = to_per_gallon(prices_native)
st.sidebar.caption(f"**Data:** {source}  \n{prices_native.index[0]:%b %Y} – {prices_native.index[-1]:%d %b %Y}, "
                   f"{len(prices_native):,} days")

# ---------------------------------------------------------- hedge program
st.sidebar.header("Hedge program")
und_options = ["heating_oil", "brent", "wti", "jet"]
underlying = st.sidebar.selectbox(
    "Hedge underlying", und_options,
    format_func=lambda c: "Jet fuel (OTC swap/option, no basis)" if c == "jet" else f"{LABELS[c]} ({NATIVE_UNITS[c]})")
unit = NATIVE_UNITS[underlying]
to_gal = per_gallon_factor(underlying)
und_native0 = float(prices_native[underlying].iloc[-1])
und0 = float(prices_gal[underlying].iloc[-1])
jet0 = float(prices_gal["jet"].iloc[-1])

structure = st.sidebar.selectbox("Structure", pricing.STRUCTURES, index=2)
exposure_gal = st.sidebar.number_input("Fuel exposure over tenor (gal)", 1_000_000, 2_000_000_000, 30_000_000,
                                       step=1_000_000, format="%d")
hedge_ratio = st.sidebar.slider("Hedge ratio (% of exposure)", 0, 100, 50, step=5) / 100
tenor_m = st.sidebar.slider("Tenor / option expiry (months)", 1, 24, 6)
T = tenor_m / 12
hedge_gal = exposure_gal * hedge_ratio

st.sidebar.markdown(f"**Strikes** ({unit}) · current {LABELS[underlying]}: **{und_native0:,.2f}**")
k = f"{underlying}-{structure}"  # reset defaults when the underlying/structure changes
step = 0.5 if unit == "$/bbl" else 0.01
fmt = "%.2f"
if structure == "Swap":
    strikes = [st.sidebar.number_input("Swap fixed price", value=native_round(und_native0, unit), step=step, format=fmt, key=k + "s")]
elif structure == "Call (cap)":
    strikes = [st.sidebar.number_input("Call strike", value=native_round(und_native0 * 1.10, unit), step=step, format=fmt, key=k + "c")]
elif structure == "Collar":
    strikes = [st.sidebar.number_input("Put strike (sold floor)", value=native_round(und_native0 * 0.85, unit), step=step, format=fmt, key=k + "p"),
               st.sidebar.number_input("Call strike (bought cap)", value=native_round(und_native0 * 1.10, unit), step=step, format=fmt, key=k + "c")]
else:
    strikes = [st.sidebar.number_input("Put strike (sold)", value=native_round(und_native0 * 0.85, unit), step=step, format=fmt, key=k + "p"),
               st.sidebar.number_input("Call strike (bought)", value=native_round(und_native0 * 1.05, unit), step=step, format=fmt, key=k + "c"),
               st.sidebar.number_input("Upper call strike (sold)", value=native_round(und_native0 * 1.30, unit), step=step, format=fmt, key=k + "u")]

hist_vol = float(log_returns(prices_native[[underlying]].iloc[-253:]).std().iloc[0] * np.sqrt(252))
price_mode = st.sidebar.radio("Option premiums", ["Black-76", "Manual"], horizontal=True)
sigma = st.sidebar.number_input("Implied vol (%)", 5.0, 200.0, round(hist_vol * 100, 1), step=1.0,
                                help=f"Default = trailing 1y realised vol ({hist_vol:.1%})") / 100
rate = st.sidebar.number_input("Risk-free rate (%)", 0.0, 15.0, 4.0, step=0.25) / 100

try:
    legs = pricing.build_structure(structure, *[s * to_gal for s in strikes])
except ValueError as e:
    st.error(f"Invalid strikes: {e}")
    st.stop()

b76_premium = pricing.upfront_premium(legs, und0, T, sigma, rate)
if price_mode == "Manual" and structure != "Swap":
    premium = st.sidebar.number_input("Net premium ($/gal, + = paid)", value=round(b76_premium, 4), step=0.005, format="%.4f")
else:
    premium = b76_premium

# ------------------------------------------------------------ risk settings
st.sidebar.header("Risk settings")
alpha = st.sidebar.select_slider("Confidence", [0.95, 0.99], value=0.95, format_func=lambda a: f"{a:.0%}")
horizon_label = st.sidebar.radio("Horizon", ["1d", "10d", "1m"], index=1, horizontal=True)
horizon = {"1d": 1, "10d": 10, "1m": 21}[horizon_label]
lookback = st.sidebar.selectbox("Lookback for VaR estimation", ["1y", "3y", "5y", "10y", "All"], index=1)
n_sims = st.sidebar.select_slider("Monte Carlo paths", [5_000, 10_000, 20_000, 50_000], value=20_000)

st.sidebar.header("Limits & liquidity")
var_limit = st.sidebar.number_input("Net VaR limit ($)", 0, 10**10, 15_000_000, step=500_000, format="%d")
stress_limit = st.sidebar.number_input("Stress loss limit ($)", 0, 10**10, 60_000_000, step=1_000_000, format="%d")
liquidity = st.sidebar.number_input("Available liquidity for margin ($)", 0, 10**10, 25_000_000, step=1_000_000, format="%d")
csa_threshold = st.sidebar.number_input("CSA threshold ($)", 0, 10**10, 5_000_000, step=500_000, format="%d",
                                        help="Hedge-book loss above this is called as variation margin.")
im_pct = st.sidebar.number_input("Initial margin (% of hedge notional)", 0.0, 50.0, 5.0, step=0.5) / 100
policy_band = st.sidebar.slider("Hedge-ratio policy band (%)", 0, 100, (30, 70), step=5)

# ------------------------------------------------------------------- tabs
st.title("Jet Fuel Hedging Lab")
st.caption(f"Jet fuel (USGC) **${jet0:.3f}/gal** (${jet0 * GAL_PER_BBL:.2f}/bbl) · "
           f"{LABELS[underlying]} **{und_native0:,.2f} {unit}** · basis jet − underlying "
           f"**{(jet0 - und0) * GAL_PER_BBL:+.2f} $/bbl** · as of {prices_native.index[-1]:%d %b %Y}")
tab1, tab2, tab3, tab4 = st.tabs(["📈 Payoff Builder", "🔗 Proxy Analyzer", "🛡️ Risk & VaR", "🎓 Learn"])

# ====================================================================== TAB 1
with tab1:
    basis = jet0 - und0
    m = pricing.profile_metrics(legs, premium, basis)
    be = ", ".join(f"${lo:.3f}" if abs(hi - lo) < 1e-9 else f"${lo:.3f}–${hi:.3f}" for lo, hi in m["breakevens"]) or "—"

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Upfront premium", f"{'-' if premium < 0 else ''}${abs(premium):.4f}/gal", f"{money(premium * hedge_gal)} total",
              delta_color="off", delta_arrow="off", help="Net option premium; negative = credit received. Swaps have none.")
    c2.metric("Effective cap (jet)", f"${m['cap']:.3f}/gal" if m["cap"] is not None else "None",
              None if m["max_payoff"] is None else f"protection capped at ${m['max_payoff']:.3f}/gal",
              delta_color="off", delta_arrow="off")
    c3.metric("Effective floor (jet)", f"${m['floor']:.3f}/gal" if m["floor"] is not None else "None",
              "full downside participation" if m["floor"] is None else None, delta_color="off", delta_arrow="off")
    c4.metric("Hedge breakeven (jet spot)", be, help="Jet price where hedge payoff equals premium paid.")

    st.caption(f"Per gallon of hedged volume at expiry ({tenor_m} m). X-axis is jet fuel spot; the hedge underlying is "
               f"assumed to move with jet at today's basis of {basis * GAL_PER_BBL:+.2f} $/bbl — Tab 2 shows how unstable that is.")

    x = np.linspace(max(0.2, jet0 * 0.3), jet0 * 2.0, 400)
    unhedged = x
    hedged = pricing.net_cost(legs, x, premium, basis, 1.0)
    blended = pricing.net_cost(legs, x, premium, basis, hedge_ratio)
    hedge_pnl = pricing.book_payoff(legs, x - basis) - premium

    left, right = st.columns(2)
    fig = go.Figure()
    fig.add_scatter(x=x, y=unhedged, name="Unhedged", line=dict(color=MUTED, width=2, dash="dash"))
    fig.add_scatter(x=x, y=hedged, name="Hedged volume", line=dict(color=COLORS["jet"], width=2))
    fig.add_scatter(x=x, y=blended, name=f"Blended @ {hedge_ratio:.0%} hedged", line=dict(color=ACCENT, width=2))
    fig.add_vline(x=jet0, line=dict(color=MUTED, width=1, dash="dot"), annotation_text="spot", annotation_position="top")
    style(fig, "Net fuel cost vs jet spot", ytitle="Net cost ($/gal)", xtitle="Jet fuel spot at expiry ($/gal)")
    fig.update_traces(hovertemplate="$%{y:.3f}")
    left.plotly_chart(fig, width="stretch")

    fig = go.Figure()
    fig.add_scatter(x=x, y=hedge_pnl, name="Hedge P&L (net of premium)", line=dict(color=COLORS["jet"], width=2),
                    fill="tozeroy", fillcolor="rgba(42,120,214,0.10)", hovertemplate="$%{y:.3f}/gal")
    fig.add_hline(y=0, line=dict(color=MUTED, width=1))
    fig.add_vline(x=jet0, line=dict(color=MUTED, width=1, dash="dot"), annotation_text="spot", annotation_position="top")
    for leg in legs:
        fig.add_vline(x=leg.strike + basis, line=dict(color=MUTED, width=1, dash="dash"))
    style(fig, "Hedge payoff per gal", ytitle="P&L ($/gal)", xtitle="Jet fuel spot at expiry ($/gal)")
    right.plotly_chart(fig, width="stretch")

    # Greeks
    st.subheader("Black-76 pricing & Greeks")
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
    g1, g2, g3, g4 = st.columns(4)
    g1.metric("Hedged volume", f"{hedge_gal / 1e6:,.1f}M gal", f"{hedge_gal / GAL_PER_BBL / 1e3:,.0f}K bbl", delta_color="off", delta_arrow="off")
    g2.metric("Book delta", f"{float(bg['delta']) * hedge_gal / 1e6:,.2f}M gal",
              f"≈ {float(bg['delta']) * hedge_gal / CONTRACT_GAL[underlying]:,.0f} contracts", delta_color="off", delta_arrow="off")
    g3.metric("Book gamma", f"{float(bg['gamma']) * hedge_gal / 1e6:,.2f}M gal per $/gal")
    g4.metric("Book vega", f"{money(float(bg['vega']) * hedge_gal)} per vol pt")
    if price_mode == "Manual" and structure != "Swap":
        st.caption(f"Manual premium in use; Black-76 would give ${b76_premium:.4f}/gal "
                   f"(σ = {sigma:.1%}, T = {T:.2f}y, F = ${und0:.3f}/gal).")

# ====================================================================== TAB 2
with tab2:
    c1, c2, c3 = st.columns([1, 1, 2])
    freq = c1.radio("Frequency", list(proxy.FREQ_RULES), index=1, horizontal=True,
                    help="Weekly avoids timing mismatch between spot assessments and futures settlements.")
    default_win = {"Daily": 250, "Weekly": 52, "Monthly": 24}[freq]
    window = c2.number_input("Rolling window (obs)", 10, 1000, default_win, key=f"win-{freq}")
    years = sorted(set(prices_gal.index.year))
    y0, y1 = c3.select_slider("Sample period", years, value=(years[0], years[-1]))
    sample = proxy.resample(prices_gal.loc[str(y0):str(y1)], freq)

    fig = go.Figure()
    for col in ["jet"] + PROXIES:
        fig.add_scatter(x=sample.index, y=sample[col], name=LABELS[col], line=dict(color=COLORS[col], width=2))
    shade_episodes(fig, sample.index)
    style(fig, "Prices, all in $/gal", ytitle="$/gal")
    fig.update_traces(hovertemplate="$%{y:.3f}")
    st.plotly_chart(fig, width="stretch")

    table = proxy.hedge_table(sample, PROXIES, hedge_gal)
    st.subheader("Minimum-variance hedge ratios")
    st.caption(f"Regression of Δ jet on Δ proxy ({freq.lower()} $/gal changes). "
               f"h* = ρ·σ_jet/σ_proxy; contracts = h* × {hedge_gal / 1e6:,.1f}M gal hedged ÷ 42,000 gal per contract.")
    st.dataframe(table, hide_index=True, width="stretch", column_config={
        "Correlation ρ": st.column_config.NumberColumn(format="%.3f"),
        "R² (hedge effectiveness)": st.column_config.ProgressColumn(format="%.3f", min_value=0, max_value=1),
        "σ jet ($/gal)": st.column_config.NumberColumn(format="%.4f"),
        "σ proxy ($/gal)": st.column_config.NumberColumn(format="%.4f"),
        "Hedge ratio h*": st.column_config.NumberColumn(format="%.3f"),
        "Contracts needed": st.column_config.NumberColumn(format="%.0f"),
    })
    best = table["R² (hedge effectiveness)"].idxmax()
    st.info(f"Best proxy over {y0}–{y1}: **{LABELS[best]}** (R² = {table.loc[best, 'R² (hedge effectiveness)']:.2f}). "
            f"Even the best proxy leaves {1 - table.loc[best, 'R² (hedge effectiveness)']:.0%} of jet price variance unhedged — that's basis risk.")

    left, right = st.columns(2)
    rc = proxy.rolling_correlation(sample, PROXIES, int(window))
    fig = go.Figure()
    for p in PROXIES:
        fig.add_scatter(x=rc.index, y=rc[p], name=LABELS[p], line=dict(color=COLORS[p], width=2))
    shade_episodes(fig, rc.index)
    style(fig, f"Rolling {window}-obs correlation with jet", ytitle="ρ")
    fig.update_traces(hovertemplate="%{y:.2f}")
    left.plotly_chart(fig, width="stretch")

    bs = proxy.basis_bbl(sample, PROXIES)
    fig = go.Figure()
    for p in PROXIES:
        fig.add_scatter(x=bs.index, y=bs[p], name=f"Jet − {LABELS[p]}", line=dict(color=COLORS[p], width=2))
    fig.add_hline(y=0, line=dict(color=MUTED, width=1))
    shade_episodes(fig, bs.index)
    style(fig, "Basis / crack spread: jet minus proxy", ytitle="$/bbl")
    fig.update_traces(hovertemplate="%{y:+.2f} $/bbl")
    right.plotly_chart(fig, width="stretch")

    left, right = st.columns(2)
    pick = left.selectbox("Scatter: proxy", PROXIES, format_func=LABELS.get)
    ch = proxy.price_changes(sample)
    st_pick = proxy.min_variance_hedge(ch["jet"], ch[pick])
    xs = np.linspace(ch[pick].min(), ch[pick].max(), 50)
    fig = go.Figure()
    fig.add_scatter(x=ch[pick], y=ch["jet"], mode="markers", name="Observations",
                    marker=dict(color=COLORS[pick], size=8, opacity=0.45, line=dict(width=1, color="white")),
                    customdata=ch.index.strftime("%Y-%m-%d"),
                    hovertemplate="%{customdata}<br>Δproxy %{x:.3f}<br>Δjet %{y:.3f}<extra></extra>")
    fig.add_scatter(x=xs, y=st_pick["beta_ols"] * xs, name=f"OLS slope {st_pick['beta_ols']:.2f}, R² {st_pick['r2']:.2f}",
                    line=dict(color=MUTED, width=2), hoverinfo="skip")
    style(fig, f"Δ jet vs Δ {LABELS[pick]} ({freq.lower()}, $/gal)", height=420, unified=False,
          xtitle=f"Δ {LABELS[pick]} ($/gal)", ytitle="Δ jet ($/gal)")
    left.plotly_chart(fig, width="stretch")

    rh = proxy.rolling_hedge_ratio(sample, pick, int(window))
    fig = go.Figure()
    fig.add_scatter(x=rh.index, y=rh, name="Rolling h*", line=dict(color=COLORS[pick], width=2), hovertemplate="%{y:.2f}")
    fig.add_hline(y=st_pick["h_star"], line=dict(color=MUTED, width=1, dash="dash"),
                  annotation_text=f"full-sample h* {st_pick['h_star']:.2f}", annotation_position="bottom right")
    shade_episodes(fig, rh.index)
    style(fig, f"Rolling minimum-variance hedge ratio — {LABELS[pick]}", height=420, ytitle="h*")
    right.plotly_chart(fig, width="stretch")

# ====================================================================== TAB 3
with tab3:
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
    lar = risk.liquidity_at_risk(samples["Monte Carlo"]["Hedge book"], csa_threshold, alpha)
    headroom = liquidity - im - lar

    custom = [
        {"name": "Custom: proxy −40%", "proxy_shock": -0.40, "crack_shock_bbl": 0.0},
        {"name": "Custom: crack +$20/bbl", "proxy_shock": 0.0, "crack_shock_bbl": 20.0},
        {"name": "Custom: proxy +50%, crack +$20", "proxy_shock": 0.50, "crack_shock_bbl": 20.0},
    ]
    with st.expander("Custom stress shock", expanded=False):
        cc1, cc2 = st.columns(2)
        u_shock = cc1.slider("Hedge underlying shock (%)", -80, 100, -25, step=5)
        c_shock = cc2.slider("Jet crack shock ($/bbl)", -30, 60, 10, step=5)
    custom.append({"name": f"User: underlying {u_shock:+d}%, crack {c_shock:+d}$/bbl",
                   "proxy_shock": u_shock / 100, "crack_shock_bbl": float(c_shock)})
    stress = risk.stress_table(pos, prices_gal, custom, csa_threshold)
    worst_stress = float(-stress["Net P&L"].min())

    hz = {"1d": "1-day", "10d": "10-day", "1m": "1-month"}[horizon_label]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric(f"Net VaR ({alpha:.0%}, {hz}, MC)", money(net_var),
              f"{1 - net_var / unh_var:.0%} lower than unhedged" if unh_var > 0 else None, delta_color="off", delta_arrow="off")
    c2.metric("Net CVaR / Expected Shortfall", money(net_es))
    c3.metric("Hedge book MTM", money(mtm), help="Current value of the hedge book (positive = asset).")
    c4.metric("Margin headroom", money(headroom), f"IM {money(im)} + LaR {money(lar)}",
              delta_color="off", delta_arrow="off")

    left, right = st.columns([1.1, 1])
    with left:
        st.subheader("VaR & Expected Shortfall by method")
        piv = var_table.pivot(index="View", columns="Method", values=["VaR", "ES"]).reindex(risk.VIEWS)
        piv.columns = [f"{a} · {b}" for a, b in piv.columns]
        order = [f"{m} · {meth}" for meth in ["Historical", "Parametric", "Monte Carlo"] for m in ["VaR", "ES"]]
        st.dataframe(piv[order].map(money), width="stretch")
        st.caption("Historical & Monte Carlo use full Black-76 revaluation; Parametric is delta-normal. "
                   f"Lookback: {lookback}. MC: {n_sims:,} correlated paths via Cholesky.")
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
        style(fig, f"Loss distribution — {view}", height=340, xtitle="Loss ($M, positive = loss)", ytitle="Scenarios",
              unified=False)
        fig.update_layout(showlegend=False, bargap=0.02)
        st.plotly_chart(fig, width="stretch")

    st.subheader("Stress tests")
    st.caption("Instantaneous shocks to today's position. Historical windows apply the actual jet and hedge-underlying "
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
                      annotation_text=f"available liquidity {money(liquidity)}", annotation_position="top left")
        style(fig, f"Cash needed as {LABELS[underlying]} moves", height=360,
              xtitle=f"{LABELS[underlying]} move", ytitle="$M")
        fig.update_xaxes(tickformat="+.0%")
        st.plotly_chart(fig, width="stretch")
        st.caption(f"Collateral calls arise when prices **fall** and the hedge book (swaps, sold puts) loses value beyond "
                   f"the {money(csa_threshold)} CSA threshold. LaR = {alpha:.0%} quantile of {hz} collateral calls = {money(lar)}.")

    with right:
        st.subheader("Limit monitor")
        lo, hi = policy_band[0] / 100, policy_band[1] / 100
        hr_dist = max(lo - hedge_ratio, hedge_ratio - hi, 0.0)
        hr_status = "Green" if hr_dist == 0 else ("Amber" if hr_dist <= 0.05 else "Red")
        limits = pd.DataFrame([
            {"Limit": f"Net VaR ({alpha:.0%}, {hz})", "Current": money(net_var), "Limit value": money(var_limit),
             "Usage": net_var / var_limit if var_limit else np.inf, "Status": risk.rag(net_var / var_limit if var_limit else np.inf)},
            {"Limit": "Worst stress loss", "Current": money(worst_stress), "Limit value": money(stress_limit),
             "Usage": worst_stress / stress_limit if stress_limit else np.inf,
             "Status": risk.rag(worst_stress / stress_limit if stress_limit else np.inf)},
            {"Limit": "Margin need (IM + LaR)", "Current": money(im + lar), "Limit value": money(liquidity),
             "Usage": (im + lar) / liquidity if liquidity else np.inf,
             "Status": risk.rag((im + lar) / liquidity if liquidity else np.inf)},
            {"Limit": "Hedge ratio in policy band", "Current": f"{hedge_ratio:.0%}", "Limit value": f"{lo:.0%}–{hi:.0%}",
             "Usage": np.nan, "Status": hr_status},
        ])
        limits["Status"] = limits["Status"].map(RAG_ICON)
        st.dataframe(limits, hide_index=True, width="stretch", column_config={
            "Usage": st.column_config.ProgressColumn(format="percent", min_value=0, max_value=1.5)})
        st.caption("Green < 80% of limit · Amber 80–100% · Red ≥ 100%. Hedge ratio: amber within 5 pp of the band.")

        st.subheader("Correlation of daily returns")
        corr = log_returns(window_px[["jet"] + PROXIES]).corr()
        names = [LABELS[c] for c in corr.columns]
        fig = go.Figure(go.Heatmap(
            z=corr.values, x=names, y=names, zmin=-1, zmax=1, zmid=0,
            colorscale=[[0, "#d03b3b"], [0.5, "#f0efec"], [1, "#256abf"]],
            text=np.round(corr.values, 2), texttemplate="%{text}", hovertemplate="%{y} vs %{x}: %{z:.2f}<extra></extra>",
            xgap=2, ygap=2))
        style(fig, None, height=320, unified=False)
        fig.update_yaxes(autorange="reversed", gridcolor=None)
        st.plotly_chart(fig, width="stretch")

    st.subheader("VaR backtest (Kupiec POF)")
    bt, kp = risk.backtest(pos, prices_gal, alpha)
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Exceptions", f"{kp['exceptions']} / {kp['n']}", f"expected {kp['expected']:.1f}", delta_color="off", delta_arrow="off")
    k2.metric("Kupiec LR", f"{kp['LR']:.2f}")
    k3.metric("p-value", f"{kp['p_value']:.3f}")
    verdict = "Green" if kp["p_value"] > 0.05 else ("Amber" if kp["p_value"] > 0.01 else "Red")
    k4.metric("Model status", RAG_ICON[verdict], "reject at 5%" if kp["p_value"] <= 0.05 else "not rejected", delta_color="off", delta_arrow="off")
    fig = go.Figure()
    fig.add_bar(x=bt.index, y=bt["pnl"] / 1e6, name="Daily P&L (net, delta-equiv.)", marker_color=MUTED,
                hovertemplate="$%{y:.2f}M")
    fig.add_scatter(x=bt.index, y=-bt["var"] / 1e6, name=f"−VaR {alpha:.0%} (250d historical)",
                    line=dict(color=COLORS["jet"], width=2), hovertemplate="$%{y:.2f}M")
    ex = bt[bt["exception"]]
    fig.add_scatter(x=ex.index, y=ex["pnl"] / 1e6, mode="markers", name="Exception",
                    marker=dict(color=CRIT, size=9, symbol="x"), hovertemplate="$%{y:.2f}M")
    style(fig, "Last 500 days: realised P&L vs prior-day 1-day VaR", height=360, ytitle="$M")
    st.plotly_chart(fig, width="stretch")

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
        crack = (jet0 - float(prices_gal["brent"].iloc[-1])) * GAL_PER_BBL
        w1, w2, w3 = st.columns(3)
        w1.metric("Annual fuel bill", money(education.fuel_bill(annual_gal, jet0)), f"at today's ${jet0:.2f}/gal",
                  delta_color="off", delta_arrow="off")
        w2.metric("Cost of +$10/bbl", money(education.cost_of_bbl_move(annual_gal, 10)),
                  f"= +${10 / GAL_PER_BBL:.3f}/gal", delta_color="off", delta_arrow="off")
        w3.metric("Jet crack vs Brent", f"${crack:,.1f}/bbl", "typical ≈ $15–25", delta_color="off", delta_arrow="off")
        st.caption(f"Every $1/bbl move changes this airline's annual bill by about "
                   f"{money(education.cost_of_bbl_move(annual_gal))}. That's the risk hedging manages.")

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
