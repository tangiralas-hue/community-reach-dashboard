"""
Community Reach — Volunteer Dashboard
Streamlit app — deploy on Streamlit Community Cloud for a free public URL.
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# ── Page config ───────────────────────────────────────────────
st.set_page_config(
    page_title="Community Reach Volunteer Dashboard",
    page_icon="🏠",
    layout="wide",
)

st.title("🏠 Community Reach — Volunteer Dashboard")
st.caption("Data from volunteer registration and service entry forms")

# ── Load data ─────────────────────────────────────────────────
@st.cache_data
def load_data():
    volunteers = pd.read_csv("dummy_volunteer_form_responses.csv")
    services   = pd.read_csv("dummy_service_form_responses.csv")

    volunteers.columns = volunteers.columns.str.strip().str.lower().str.replace(" ", "_")
    services.columns   = services.columns.str.strip().str.lower().str.replace(" ", "_")

    services["hours"]          = pd.to_numeric(services["hours"],          errors="coerce")
    services["value_per_hour"] = pd.to_numeric(services["value_per_hour"], errors="coerce")
    services["total_value"]    = services["hours"] * services["value_per_hour"]
    services["fiscal_year"]    = services["fiscal_year"].astype(str)

    # Build volunteer summary
    summary = (
        services
        .groupby("volunteer_name")
        .agg(
            total_hours  = ("hours",         "sum"),
            total_value  = ("total_value",   "sum"),
            num_entries  = ("hours",         "count"),
            programs     = ("program",       lambda x: ", ".join(sorted(x.unique()))),
            fiscal_years = ("fiscal_year",   lambda x: ", ".join(sorted(x.unique()))),
            primary_type = ("position_type", lambda x: x.value_counts().index[0]),
        )
        .reset_index()
    )
    summary["total_hours"] = summary["total_hours"].round(2)
    summary["total_value"] = summary["total_value"].round(2)

    contact_cols = ["volunteer_name", "email", "phone",
                    "start_date", "date_certainty", "how_found_us", "education_level"]
    available = [c for c in contact_cols if c in volunteers.columns]
    summary = summary.merge(volunteers[available], on="volunteer_name", how="left")

    return volunteers, services, summary

volunteers, services, summary = load_data()

# ── Sidebar filters ───────────────────────────────────────────
st.sidebar.header("Filters")

all_programs = sorted(services["program"].unique())
selected_programs = st.sidebar.multiselect(
    "Programs", all_programs, default=all_programs
)

all_types = sorted(services["position_type"].dropna().unique())
selected_types = st.sidebar.multiselect(
    "Volunteer Type", all_types, default=all_types
)

all_years = sorted(services["fiscal_year"].unique())
selected_years = st.sidebar.multiselect(
    "Fiscal Year", all_years, default=all_years
)

# Apply filters
filtered = services[
    services["program"].isin(selected_programs) &
    services["position_type"].isin(selected_types) &
    services["fiscal_year"].isin(selected_years)
]

# ── Headline metrics ──────────────────────────────────────────
st.subheader("Overview")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Total Volunteers",  filtered["volunteer_name"].nunique())
c2.metric("Total Hours",       f"{filtered['hours'].sum():,.0f}")
c3.metric("Total Value",       f"${filtered['total_value'].sum():,.0f}")
c4.metric("Programs Active",   filtered["program"].nunique())

st.divider()

# ── Row 1: Hours by program + Volunteer type donut ───────────
col1, col2 = st.columns([3, 2])

with col1:
    st.subheader("Hours by Program")
    prog_data = (
        filtered.groupby("program")["hours"]
        .sum().reset_index()
        .sort_values("hours", ascending=True)
    )
    fig = px.bar(
        prog_data, x="hours", y="program", orientation="h",
        labels={"hours": "Total Hours", "program": ""},
        color="hours", color_continuous_scale="Teal", text="hours",
    )
    fig.update_traces(texttemplate="%{text:.1f}", textposition="outside")
    fig.update_layout(coloraxis_showscale=False, height=380,
                      plot_bgcolor="white", margin=dict(l=0, r=30, t=10, b=10))
    st.plotly_chart(fig, use_container_width=True)

with col2:
    st.subheader("By Volunteer Type")
    type_data = filtered.groupby("position_type")["hours"].sum().reset_index()
    fig3 = px.pie(
        type_data, names="position_type", values="hours",
        color_discrete_sequence=["#1F3A5F", "#0D6E6E", "#F28C28"],
        hole=0.4,
    )
    fig3.update_traces(textinfo="percent+label")
    fig3.update_layout(showlegend=False, height=380, margin=dict(t=10, b=10))
    st.plotly_chart(fig3, use_container_width=True)

# ── Row 2: By fiscal year ─────────────────────────────────────
st.subheader("Trend by Fiscal Year")
by_year = (
    filtered.groupby("fiscal_year")
    .agg(unique_volunteers=("volunteer_name","nunique"),
         total_hours=("hours","sum"))
    .reset_index().sort_values("fiscal_year")
)
fig2 = go.Figure()
fig2.add_trace(go.Bar(
    x=by_year["fiscal_year"], y=by_year["total_hours"],
    name="Total Hours", marker_color="#0D6E6E", yaxis="y",
))
fig2.add_trace(go.Scatter(
    x=by_year["fiscal_year"], y=by_year["unique_volunteers"],
    name="Unique Volunteers", mode="lines+markers",
    marker=dict(size=9, color="#F28C28"),
    line=dict(color="#F28C28", width=2), yaxis="y2",
))
fig2.update_layout(
    yaxis=dict(title="Total Hours", showgrid=True),
    yaxis2=dict(title="Unique Volunteers", overlaying="y", side="right"),
    legend=dict(x=0.01, y=0.99),
    plot_bgcolor="white", height=360,
    margin=dict(l=0, r=0, t=10, b=10),
)
st.plotly_chart(fig2, use_container_width=True)

# ── Row 3: Monthly heatmap ────────────────────────────────────
st.subheader("Busiest Months by Program")
MONTH_ORDER = ["July","August","September","October","November","December",
               "January","February","March","April","May","June"]
heat = (
    filtered.groupby(["program","month_of_service"])["hours"]
    .sum().reset_index()
    .pivot(index="program", columns="month_of_service", values="hours")
    .fillna(0)
)
month_cols = [m for m in MONTH_ORDER if m in heat.columns]
heat = heat[month_cols]
fig5 = px.imshow(
    heat, color_continuous_scale="Teal", aspect="auto",
    labels=dict(x="Month", y="Program", color="Hours"),
)
fig5.update_layout(height=320, margin=dict(l=0, r=0, t=10, b=10))
st.plotly_chart(fig5, use_container_width=True)

# ── Row 4: How they found us ──────────────────────────────────
if "how_found_us" in volunteers.columns:
    st.subheader("How Volunteers Found Community Reach")
    hf = volunteers["how_found_us"].value_counts().reset_index()
    hf.columns = ["source", "count"]
    fig4 = px.bar(
        hf, x="count", y="source", orientation="h",
        labels={"count":"# Volunteers","source":""},
        color="count", color_continuous_scale="Blues", text="count",
    )
    fig4.update_traces(textposition="outside")
    fig4.update_layout(coloraxis_showscale=False, height=320,
                       plot_bgcolor="white", margin=dict(l=0, r=30, t=10, b=10))
    st.plotly_chart(fig4, use_container_width=True)

st.divider()

# ── Top volunteers table ──────────────────────────────────────
st.subheader("Top Volunteers by Total Hours")

filtered_summary = summary[
    summary["volunteer_name"].isin(filtered["volunteer_name"].unique())
].sort_values("total_hours", ascending=False).reset_index(drop=True)
filtered_summary.index += 1

show_cols = ["volunteer_name","total_hours","total_value","num_entries","programs","primary_type"]
display_names = {
    "volunteer_name": "Name", "total_hours": "Total Hours",
    "total_value": "Total Value ($)", "num_entries": "Entries",
    "programs": "Programs", "primary_type": "Type",
}
st.dataframe(
    filtered_summary[show_cols].rename(columns=display_names),
    use_container_width=True,
)

st.divider()

# ── Volunteer lookup ──────────────────────────────────────────
st.subheader("Volunteer Lookup")
search = st.text_input("Search by name (type at least 2 characters):", "")

if len(search.strip()) >= 2:
    matches = summary[
        summary["volunteer_name"].str.lower().str.contains(search.strip().lower(), na=False)
    ]
    if matches.empty:
        st.warning("No volunteers found.")
    else:
        for _, row in matches.iterrows():
            with st.expander(f"👤 {row['volunteer_name']}  —  {row['total_hours']:.1f} hrs   ${row['total_value']:,.2f}"):
                info_col, hist_col = st.columns([1, 2])
                with info_col:
                    st.markdown(f"**Email:** {row.get('email','—')}")
                    st.markdown(f"**Phone:** {row.get('phone','—')}")
                    st.markdown(f"**Start Date:** {row.get('start_date','—')} ({row.get('date_certainty','—')})")
                    st.markdown(f"**Programs:** {row.get('programs','—')}")
                    st.markdown(f"**Type:** {row.get('primary_type','—')}")
                    st.markdown(f"**How Found Us:** {row.get('how_found_us','—')}")
                with hist_col:
                    history = (
                        services[services["volunteer_name"] == row["volunteer_name"]]
                        [["fiscal_year","month_of_service","program","activity","position_type","hours","total_value"]]
                        .sort_values(["fiscal_year","month_of_service"])
                        .rename(columns={
                            "fiscal_year":"Year","month_of_service":"Month",
                            "program":"Program","activity":"Activity",
                            "position_type":"Type","hours":"Hours","total_value":"Value ($)"
                        })
                        .reset_index(drop=True)
                    )
                    st.dataframe(history, use_container_width=True, hide_index=True)
else:
    st.info("Type a volunteer's name above to see their full profile and service history.")
