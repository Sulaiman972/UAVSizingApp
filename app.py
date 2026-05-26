from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st

from sizing_model import UAVParameters, evaluate_design


st.set_page_config(
    page_title="Commercial Surveillance UAV Sizing",
    layout="wide",
    initial_sidebar_state="collapsed",
)


st.markdown(
    """
    <style>
      .block-container {padding-top: 1.25rem; padding-bottom: 1.25rem;}
      .hero {
        padding: 1.1rem 1.25rem;
        border: 1px solid rgba(49, 51, 63, 0.12);
        border-radius: 18px;
        background: linear-gradient(135deg, rgba(16, 87, 151, 0.10), rgba(42, 127, 98, 0.10));
        margin-bottom: 1rem;
      }
      .hero h1 {
        margin: 0 0 0.2rem 0;
        font-size: 1.9rem;
      }
      .hero p {
        margin: 0;
        color: rgba(49, 51, 63, 0.8);
      }
    </style>
    <div class="hero">
      <h1>UAV Wing and Power Sizing App</h1>
      <p>Interactive preliminary sizing for a UAV with compact controls, live metrics, and interactive matching plots.</p>
    </div>
    """,
    unsafe_allow_html=True,
)


def build_layout_figure(fig: go.Figure, title: str) -> go.Figure:
    fig.update_layout(
        title=title,
        template="plotly_white",
        legend={
            "orientation": "h",
            "yanchor": "bottom",
            "y": 1.02,
            "x": 0.0,
            "bgcolor": "rgba(255,255,255,0.85)",
        },
        margin={"l": 36, "r": 18, "t": 72, "b": 36},
        hoverlabel={"bgcolor": "white"},
    )
    fig.update_xaxes(showgrid=True, gridcolor="rgba(0,0,0,0.08)", zeroline=False)
    fig.update_yaxes(showgrid=True, gridcolor="rgba(0,0,0,0.08)", zeroline=False)
    return fig


def matching_plot_figure(result: dict) -> go.Figure:
    wing_loading = result["wing_loading"]
    curves = result["curves"]
    stall_limit = result["design_wing_loading"]

    colors = {
        "Maximum speed": "#175caa",
        "Take-off distance": "#b56a00",
        "Rate of climb": "#1f8a63",
        "Highest altitude": "#7a3eb1",
    }
    dashes = {
        "Maximum speed": "solid",
        "Take-off distance": "dot",
        "Rate of climb": "dash",
        "Highest altitude": "dashdot",
    }

    fig = go.Figure()
    fig.add_vline(
        x=stall_limit,
        line_width=2,
        line_color="#202020",
        annotation_text="Stall-speed limit",
        annotation_position="top right",
    )

    for label, y in curves.items():
        fig.add_trace(
            go.Scatter(
                x=wing_loading,
                y=y,
                mode="lines",
                name=label,
                line={"color": colors[label], "width": 3, "dash": dashes[label]},
                hovertemplate="W/S=%{x:.1f} N/m^2<br>W/P=%{y:.2f} N/kW<extra>" + label + "</extra>",
            )
        )

    fig.update_xaxes(title="Power Loading (W/S) [N/m^2]")
    fig.update_yaxes(title="Wing Loading (W/P) [N/kW]")
    return build_layout_figure(fig, "Matching Plot")


def acceptable_region_figure(result: dict) -> go.Figure:
    wing_loading = result["wing_loading"]
    curves = result["curves"]
    feasible_upper_bound = result["feasible_upper_bound"]
    valid_region = result["valid_region"]
    stall_limit = result["design_wing_loading"]
    design_power_loading = result["design_power_loading"]
    feasible_x = wing_loading[valid_region]
    feasible_y = feasible_upper_bound[valid_region]

    colors = {
        "Maximum speed": "#175caa",
        "Take-off distance": "#b56a00",
        "Rate of climb": "#1f8a63",
        "Highest altitude": "#7a3eb1",
    }
    dashes = {
        "Maximum speed": "solid",
        "Take-off distance": "dot",
        "Rate of climb": "dash",
        "Highest altitude": "dashdot",
    }

    fig = go.Figure()
    fig.add_vline(
        x=stall_limit,
        line_width=2,
        line_color="#202020",
        annotation_text="Stall-speed limit",
        annotation_position="top right",
    )

    for label, y in curves.items():
        fig.add_trace(
            go.Scatter(
                x=wing_loading,
                y=y,
                mode="lines",
                name=label,
                line={"color": colors[label], "width": 2.5, "dash": dashes[label]},
                hovertemplate="W/S=%{x:.1f} N/m^2<br>W/P=%{y:.2f} N/kW<extra>" + label + "</extra>",
            )
        )

    if len(feasible_x) > 0:
        fig.add_trace(
            go.Scatter(
                x=feasible_x,
                y=feasible_y,
                mode="lines",
                line={"width": 0},
                showlegend=False,
                hoverinfo="skip",
            )
        )
        fig.add_trace(
            go.Scatter(
                x=feasible_x,
                y=[0.0] * len(feasible_x),
                mode="lines",
                fill="tonexty",
                fillcolor="rgba(143, 181, 112, 0.30)",
                line={"width": 0},
                name="Acceptable region",
                hoverinfo="skip",
            )
        )

    fig.add_trace(
        go.Scatter(
            x=[stall_limit],
            y=[design_power_loading],
            mode="markers+text",
            marker={"size": 10, "color": "#b22222"},
            text=["Design point"],
            textposition="top right",
            name="Design point",
            hovertemplate="W/S=%{x:.2f} N/m^2<br>W/P=%{y:.2f} N/kW<extra>Design point</extra>",
        )
    )

    fig.update_xaxes(title="Power Loading (W/S) [N/m^2]")
    fig.update_yaxes(title="Wing Loading (W/P) [N/kW]")
    return build_layout_figure(fig, "Acceptable Region Plot")


controls_col, summary_col = st.columns([1.0, 1.5], gap="large")

with controls_col:
    st.markdown("### Inputs")
    st.caption("Grouped into mission requirements and design assumptions to keep the workflow compact.")

    req_tab, assump_tab = st.tabs(["Requirements", "Assumptions"])

    with req_tab:
        req_left, req_right = st.columns(2)
        with req_left:
            mtow = st.number_input("MTOW (N)", min_value=50.0, value=250.0, step=10.0)
            v_max = st.number_input("Maximum speed (m/s)", min_value=10.0, value=32., step=1.0)
            v_stall = st.number_input("Stall speed (m/s)", min_value=5.0, value=12.0, step=0.5)
            s_to = st.number_input("Take-off ground run (m)", min_value=10.0, value=70.0, step=5.0)
        with req_right:
            roc = st.number_input("Sea-level ROC requirement (m/s)", min_value=0.1, max_value=10.0, value=3.4, step=0.1)
            roc_c = st.number_input("Highest-altitude ROC requirement (m/s)", min_value=0.05, max_value=5.0, value=2.0, step=0.05)
            field_altitude_m = st.number_input("Field altitude (m)", min_value=0.0, value=0.0, step=10.0)
            max_operational_altitude_m = st.number_input("Maximum operational altitude (m)", min_value=10.0, value=100.0, step=10.0)
            highest_altitude_m = st.number_input("Highest altitude (m)", min_value=10.0, value=120.0, step=10.0)

    with assump_tab:
        asm_left, asm_right = st.columns(2)
        with asm_left:
            cd_0 = st.number_input("CD_0", min_value=0.01, max_value=0.15, value=0.035, step=0.001, format="%.3f")
            cl_max = st.number_input("CL_max", min_value=1.0, max_value=4.0, value=2.4, step=0.1)
            ar = st.number_input("Aspect ratio", min_value=4.0, max_value=20.0, value=10.0, step=0.5)
            oswald = st.number_input("Oswald efficiency factor", min_value=0.75, max_value=0.95, value=0.80, step=0.01)
            l_to_d_max = st.number_input("Maximum L/D", min_value=5.0, max_value=30.0, value=13.0, step=0.5)
            mu = st.number_input("Ground-friction coefficient", min_value=0.01, max_value=0.20, value=0.01, step=0.01)
        with asm_right:
            prop_eff = st.number_input("Propeller efficiency", min_value=0.4, max_value=0.95, value=0.75, step=0.01)
            cl_c = st.number_input("CL_c", min_value=0.1, max_value=1.5, value=0.35, step=0.01)
            delta_cl_flap_to = st.number_input("Delta CL for take-off flaps", min_value=0.0, max_value=2.0, value=0.50, step=0.01)
            cd_0_lg = st.number_input("CD_0 landing gear increment", min_value=0.0, max_value=0.05, value=0.008, step=0.001, format="%.3f")
            cd_0_hld_to = st.number_input("CD_0 high-lift-device increment", min_value=0.0, max_value=0.05, value=0.004, step=0.001, format="%.3f")

    params = UAVParameters(
        mtow=mtow,
        cd_0=cd_0,
        v_max=v_max,
        v_stall=v_stall,
        cl_max=cl_max,
        s_to=s_to,
        ar=ar,
        oswald=oswald,
        prop_eff=prop_eff,
        mu=mu,
        cl_c=cl_c,
        delta_cl_flap_to=delta_cl_flap_to,
        cd_0_lg=cd_0_lg,
        cd_0_hld_to=cd_0_hld_to,
        roc=roc,
        roc_c=roc_c,
        l_to_d_max=l_to_d_max,
        field_altitude_m=field_altitude_m,
        max_operational_altitude_m=max_operational_altitude_m,
        highest_altitude_m=highest_altitude_m,
    )

result = evaluate_design(params)

with summary_col:
    st.markdown("### Results")
    metric_1, metric_2, metric_3, metric_4 = st.columns([8, 7, 6, 5], gap="medium")
    metric_1.metric("Design W/S", f"{result['design_wing_loading']:.2f} N/m^2")
    metric_2.metric("Design W/P", f"{result['design_power_loading']:.2f} N/kW")
    metric_3.metric("Wing Area", f"{result['wing_area']:.2f} m^2")
    metric_4.metric("Engine Power", f"{result['engine_power']:.2f} kW")

    with st.container(border=True):
        st.markdown("#### Mission Summary")
        summary_left, summary_right = st.columns(2)
        with summary_left:
            st.write(f"**MTOW:** {params.mtow:.1f} N")
            st.write(f"**Maximum speed:** {params.v_max:.1f} m/s")
            st.write(f"**Stall speed:** {params.v_stall:.1f} m/s")
            st.write(f"**Take-off run:** {params.s_to:.1f} m")
        with summary_right:
            st.write(f"**ROC:** {params.roc:.2f} m/s")
            st.write(f"**Operational altitude:** {params.max_operational_altitude_m:.1f} m")
            st.write(f"**Highest altitude:** {params.highest_altitude_m:.1f} m")
            st.write(f"**Aspect ratio:** {params.ar:.1f}")
            st.write(f"**Maximum L/D:** {params.l_to_d_max:.1f}")

plot_tab, feasible_tab, summary_tab = st.tabs(["Matching Plot", "Acceptable Region", "Constraint Summary"])

with plot_tab:
    st.plotly_chart(matching_plot_figure(result), use_container_width=True)

with feasible_tab:
    st.plotly_chart(acceptable_region_figure(result), use_container_width=True)

with summary_tab:
    left_table, right_table = st.columns(2)
    with left_table:
        st.subheader("Constraint Values at Stall Limit")
        st.dataframe(
            {
                "Constraint": list(result["constraint_values_at_stall"].keys()),
                "W/P (N/kW)": [round(value, 3) for value in result["constraint_values_at_stall"].values()],
            },
            use_container_width=True,
            hide_index=True,
        )
    with right_table:
        st.subheader("Derived Values")
        st.dataframe(
            {
                "Quantity": list(result["derived"].keys()),
                "Value": [round(float(value), 5) for value in result["derived"].values()],
            },
            use_container_width=True,
            hide_index=True,
        )
