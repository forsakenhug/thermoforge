"""Interactive Streamlit workbench for pinch targets and utility economics."""

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from thermoforge.economics import UtilityPrices, estimate_annual_utility_cost, sensitivity_by_dt_min
from thermoforge.models import ProcessStream, StreamKind
from thermoforge.pinch import analyze_pinch


ROOT = Path(__file__).parent
EXAMPLE_CSV = ROOT / "data" / "example_streams.csv"
REQUIRED_COLUMNS = ["name", "kind", "supply_c", "target_c", "cp_kw_per_k"]


def load_example_streams() -> None:
    example = pd.read_csv(EXAMPLE_CSV)
    st.session_state.stream_table = example
    st.session_state.stream_editor = example


st.set_page_config(page_title="ThermoForge | Pinch Analysis", page_icon="♨", layout="wide")
st.markdown(
    """
    <style>
    .stApp { background: #101a22; }
    [data-testid="stMetric"] { background: #172630; border: 1px solid #2b3d48; padding: 14px; border-radius: 9px; }
    [data-testid="stMetricLabel"] { color: #a7bac2; }
    .scope-note { color: #9eb0b9; font-size: .92rem; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("♨ ThermoForge")
st.subheader("Pinch analysis & utility-cost screening")
st.markdown(
    '<p class="scope-note">Explore minimum utility targets for process streams with constant heat-capacity flow rates. '
    "All outputs are screening estimates, not equipment or process-safety design.</p>",
    unsafe_allow_html=True,
)

with st.sidebar:
    st.header("Scenario")
    dt_min = st.slider("Minimum approach temperature, ΔTmin (°C)", 2.0, 40.0, 10.0, 1.0)
    st.caption("Hot and cold streams are shifted by ΔTmin/2 before the heat cascade.")
    st.divider()
    st.subheader("Utility price assumptions")
    currency = st.text_input("Currency label", value="USD", max_chars=8)
    hot_price = st.number_input("Hot utility price / GJ", min_value=0.0, value=8.0, step=0.5)
    cold_price = st.number_input("Cold utility price / GJ", min_value=0.0, value=1.5, step=0.25)
    hours = st.number_input("Operating hours / year", min_value=0.0, max_value=8784.0, value=8000.0, step=100.0)
    st.caption("User-entered scenario assumptions. Costs exclude capital, maintenance and fixed charges.")
    st.divider()
    st.button("Load example stream set", on_click=load_example_streams, use_container_width=True)

if "stream_table" not in st.session_state:
    st.session_state.stream_table = pd.read_csv(EXAMPLE_CSV)

st.markdown("### Process streams")
st.caption("Temperatures: °C · Heat-capacity flow: kW/K · Hot streams cool; cold streams heat.")
edited = st.data_editor(
    st.session_state.stream_table,
    num_rows="dynamic",
    use_container_width=True,
    hide_index=True,
    column_config={
        "name": st.column_config.TextColumn("Stream", required=True),
        "kind": st.column_config.SelectboxColumn("Type", options=["hot", "cold"], required=True),
        "supply_c": st.column_config.NumberColumn("Supply (°C)", format="%.1f", required=True),
        "target_c": st.column_config.NumberColumn("Target (°C)", format="%.1f", required=True),
        "cp_kw_per_k": st.column_config.NumberColumn("CP (kW/K)", min_value=0.001, format="%.3f", required=True),
    },
    key="stream_editor",
)
st.session_state.stream_table = edited

try:
    if not currency.strip():
        raise ValueError("Currency label cannot be empty.")
    if edited.empty:
        raise ValueError("Add at least one hot and one cold stream.")
    missing_columns = set(REQUIRED_COLUMNS) - set(edited.columns)
    if missing_columns:
        raise ValueError(f"Stream table is missing columns: {', '.join(sorted(missing_columns))}.")

    streams = [
        ProcessStream(
            name=str(row["name"]),
            kind=StreamKind(str(row["kind"]).strip().lower()),
            supply_c=float(row["supply_c"]),
            target_c=float(row["target_c"]),
            cp_kw_per_k=float(row["cp_kw_per_k"]),
        )
        for row in edited.to_dict(orient="records")
    ]
    result = analyze_pinch(streams, dt_min)
    prices = UtilityPrices(hot_price, cold_price, hours, currency.strip().upper())
    cost = estimate_annual_utility_cost(result, prices)

    st.markdown("### Utility targets")
    kpis = st.columns(4)
    kpis[0].metric("Minimum hot utility", f"{result.hot_utility_kw:,.1f} kW")
    kpis[1].metric("Minimum cold utility", f"{result.cold_utility_kw:,.1f} kW")
    kpis[2].metric("Annual utility cost", f"{cost.currency} {cost.total_cost_per_year:,.0f}")
    kpis[3].metric("Pinch boundaries", str(len(result.pinch_points)))

    if result.pinch_points:
        pinch_text = "; ".join(
            f"Hot {point.hot_c:.1f} °C / Cold {point.cold_c:.1f} °C"
            for point in result.pinch_points
        )
        st.info(f"Shifted-cascade pinch pair(s): {pinch_text}.")
    else:
        st.info("No internal zero-cascade pinch boundary was identified for this scenario.")

    left, right = st.columns([1.2, 1])
    with left:
        st.markdown("### Heat cascade")
        cascade = pd.DataFrame(
            {
                "Shifted temperature (°C)": result.shifted_temperature_boundaries_c,
                "Raw cascade (kW)": result.raw_cascade_boundaries_kw,
                "Adjusted cascade (kW)": result.adjusted_cascade_boundaries_kw,
            }
        )
        figure = go.Figure()
        figure.add_trace(
            go.Scatter(
                x=cascade["Raw cascade (kW)"],
                y=cascade["Shifted temperature (°C)"],
                mode="lines+markers",
                name="Raw cascade",
                line={"color": "#ff927f", "width": 2},
            )
        )
        figure.add_trace(
            go.Scatter(
                x=cascade["Adjusted cascade (kW)"],
                y=cascade["Shifted temperature (°C)"],
                mode="lines+markers",
                name="Adjusted cascade",
                line={"color": "#5de0d2", "width": 2},
            )
        )
        figure.add_vline(x=0, line_dash="dot", line_color="#81949d")
        figure.update_layout(
            template="plotly_dark",
            height=390,
            margin={"l": 10, "r": 10, "t": 20, "b": 10},
            xaxis_title="Cumulative heat (kW)",
            yaxis_title="Shifted temperature (°C)",
            legend={"orientation": "h", "y": 1.12},
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
        )
        st.plotly_chart(figure, use_container_width=True)
        st.caption("The hot-utility target lifts the raw cascade to its non-negative adjusted profile.")

    with right:
        st.markdown("### ΔTmin sensitivity")
        candidates = [float(value) for value in range(5, 31, 5)]
        if all(abs(candidate - dt_min) > 1e-9 for candidate in candidates):
            candidates.append(float(dt_min))
        sensitivity = pd.DataFrame(
            sensitivity_by_dt_min(streams, sorted(candidates), prices)
        )
        sensitivity_figure = go.Figure()
        sensitivity_figure.add_trace(
            go.Scatter(
                x=sensitivity["dt_min_c"],
                y=sensitivity["hot_utility_kw"],
                mode="lines+markers",
                name="Hot utility",
                line={"color": "#ffc574"},
            )
        )
        sensitivity_figure.add_trace(
            go.Scatter(
                x=sensitivity["dt_min_c"],
                y=sensitivity["cold_utility_kw"],
                mode="lines+markers",
                name="Cold utility",
                line={"color": "#a99bff"},
            )
        )
        sensitivity_figure.update_layout(
            template="plotly_dark",
            height=390,
            margin={"l": 10, "r": 10, "t": 20, "b": 10},
            xaxis_title="Minimum approach temperature (°C)",
            yaxis_title="Utility target (kW)",
            legend={"orientation": "h", "y": 1.12},
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
        )
        st.plotly_chart(sensitivity_figure, use_container_width=True)

    with st.expander("Inspect interval heat cascade"):
        interval_table = pd.DataFrame(
            [
                {
                    "Upper shifted °C": interval.upper_shifted_c,
                    "Lower shifted °C": interval.lower_shifted_c,
                    "Hot CP kW/K": interval.hot_cp_kw_per_k,
                    "Cold CP kW/K": interval.cold_cp_kw_per_k,
                    "Interval heat kW": interval.net_heat_kw,
                    "Adjusted cascade kW": interval.adjusted_cascade_kw,
                }
                for interval in result.intervals
            ]
        )
        st.dataframe(interval_table, use_container_width=True, hide_index=True)

except (TypeError, ValueError, OverflowError) as error:
    st.error(f"Cannot calculate this scenario: {error}")
    st.stop()

st.divider()
st.markdown(
    "**Model boundary:** constant heat-capacity flow, steady state, no heat loss, and one selected "
    "minimum approach temperature. ThermoForge targets utilities only; it does not design an exchanger "
    "network or establish safe operating limits. Validate all inputs and engineering decisions independently."
)
