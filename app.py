from pathlib import Path
import pandas as pd
import streamlit as st
import plotly.express as px


st.set_page_config(page_title="Early Childhood Workforce Dashboard", layout="wide")

#reduce top whitespace
st.markdown(
    """
    <style>
        .block-container {
            padding-top: 1.5rem;
            padding-bottom: 2rem;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

# Read the CSV file
bls = pd.read_csv("bls.csv")
bls["date"] = pd.to_datetime(bls["date"])
bls["series_id"] = bls["series_id"].astype(str).str.strip()

min_year = int(bls["date"].dt.year.min())
max_year = int(bls["date"].dt.year.max())

# Compact single-line header
st.markdown(
    """
    <div style="display: flex; align-items: baseline; gap: 0.75rem; margin-bottom: -0.5rem;">
        <h3 style="margin: 0; white-space: nowrap;">U.S. Early Childhood Workforce &amp; Labor Market Dynamics</h3>
        <span style="color: gray; font-size: 0.9rem; white-space: nowrap;">BLS Data ({0}–{1})</span>
    </div>
    """.format(min_year, max_year),
    unsafe_allow_html=True,
)
st.divider()

# Sidebar navigation
st.sidebar.header("Navigation")
pages = [
    "1. Childcare Recovery",
    "2. Labor Force & Unemployment",
    "3. Price to Consumers",
    "4. Wages & Educator Salaries",
]

if "section" not in st.session_state or st.session_state.section not in pages:
    st.session_state.section = pages[0]

def set_section(page_name):
    st.session_state.section = page_name

for page in pages:
    btn_type = "primary" if st.session_state.section == page else "secondary"
    st.sidebar.button(
        page,
        key="nav_" + page,
        use_container_width=True,
        type=btn_type,
        on_click=set_section,
        args=(page,),
    )

section = st.session_state.section

# year range slider
st.sidebar.divider()
year_range = st.sidebar.slider(
    "Date Range",
    min_value=min_year,
    max_value=max_year,
    value=(2019, max_year),
)

# Filter the full dataset
bls_filtered = bls.loc[
    (bls["date"].dt.year >= year_range[0]) & (bls["date"].dt.year <= year_range[1]), :
].copy()

if section == "1. Childcare Recovery":
    # First research question
    st.subheader("Child Care Services vs. Total U.S. Nonfarm Employment")

    # I had each indexed to 100 rather than 0 to avoid negative numbers
    frames = []
    for sid in ["CES6562440001", "CES0000000001"]:
        sub = bls_filtered.loc[bls_filtered["series_id"] == sid, :].sort_values("date").copy()
        first_val = sub["value_clean"].iloc[0]
        sub["indexed"] = (sub["value_clean"] / first_val) * 100
        frames.append(sub)

    emp_df = pd.concat(frames, axis=0).reset_index(drop=True)
    base_label = emp_df["date"].min().strftime("%b %Y")

    # Interactive line chart
    fig = px.line(
        emp_df,
        x="date",
        y="indexed",
        color="metric",
        labels={
            "date": "Date",
            "indexed": "Employment Index ({0} = 100)".format(base_label),
            "metric": "Series",
        },
        title=(
            "Employment Growth: Child Care Services vs. Total Nonfarm"
            "<br><sup>Child care fell ~36% in Spring 2020 and took 38 months to regain Feb 2020 headcount ({0} = 100)</sup>".format(base_label)
        ),
    )
    fig.add_hline(
        y=100,
        line_dash="dash",
        line_color="gray",
        annotation_text="Baseline (100)",
        annotation_position="bottom right",
    )

    # Add key pandemic & policy milestones if within selected date range
    if emp_df["date"].min() <= pd.Timestamp("2020-04-01") <= emp_df["date"].max():
        fig.add_vline(x="2020-04-01", line_dash="dot", line_color="#d62728")
        fig.add_annotation(
            x="2020-04-01",
            y=1.03,
            yref="paper",
            text="Apr 2020 Lockdowns (-35.6%)",
            showarrow=False,
            font=dict(size=11, color="#d62728"),
        )
    if emp_df["date"].min() <= pd.Timestamp("2023-09-01") <= emp_df["date"].max():
        fig.add_vline(x="2023-09-01", line_dash="dot", line_color="#ff7f0e")
        fig.add_annotation(
            x="2023-09-01",
            y=1.03,
            yref="paper",
            text="Sep 2023 ARPA Funds Expire",
            showarrow=False,
            font=dict(size=11, color="#ff7f0e"),
        )

    st.plotly_chart(fig, use_container_width=True)

elif section == "2. Labor Force & Unemployment":
    # Second research question
    st.subheader("Prime-Age Labor Force Participation & Unemployment")

    # Plot Prime-Age Women's vs. Men's LFPR
    lfpr_df = bls_filtered.loc[
        bls_filtered["series_id"].isin(["LNS11300062", "LNS11300061"]), :
    ].sort_values("date").copy()

    label_map = {
        "LNS11300061": "Prime-Age Men LFPR (Ages 25–54)",
        "LNS11300062": "Prime-Age Women LFPR (Ages 25–54)",
    }
    lfpr_df["series_label"] = lfpr_df["series_id"].map(label_map).fillna(lfpr_df["metric"])

    fig_lfpr = px.line(
        lfpr_df,
        x="date",
        y="value_clean",
        color="series_label",
        color_discrete_map={
            "Prime-Age Men LFPR (Ages 25–54)": "#1f77b4",    
            "Prime-Age Women LFPR (Ages 25–54)": "#2ca02c",  
        },
        labels={
            "date": "Date",
            "value_clean": "Labor Force Participation Rate (%)",
            "series_label": "Series",
        },
        title=(
            "Labor Force Participation Rate (Ages 25–54): Women vs. Men"
            "<br><sup>Comparing participation rates (%) with the peak U.S. unemployment marked</sup>"
        ),
    )

    # Mark the peak unemployment month within the selected year range as a vertical dotted line
    unemp_sub = bls_filtered.loc[bls_filtered["series_id"] == "LNS14000000", :].sort_values("date")
    if not unemp_sub.empty:
        peak_row = unemp_sub.loc[unemp_sub["value_clean"].idxmax()]
        peak_date_str = peak_row["date"].strftime("%Y-%m-%d")
        peak_label = "Peak Unemployment: {0:.1f}% ({1})".format(
            peak_row["value_clean"], peak_row["date"].strftime("%b %Y")
        )
        fig_lfpr.add_vline(x=peak_date_str, line_dash="dot", line_color="#d62728")
        fig_lfpr.add_annotation(
            x=peak_date_str,
            y=1.03,
            yref="paper",
            text=peak_label,
            showarrow=False,
            font=dict(size=11, color="#d62728"),
        )

    st.plotly_chart(fig_lfpr, use_container_width=True)

#research question 3
elif section == "3. Price to Consumers":
    st.subheader("Family Child Care Cost & Affordability Calculator")
    st.write(
        "Enter your current monthly child care cost per child, number of children, and annual household income "
        "to compare your actual annual bill against the U.S. Department of Health and Human Services (HHS) "
        "7% affordability benchmark."
    )

    c1, c2, c3 = st.columns(3)
    num_kids = c1.number_input(
        "Number of Children in Care",
        min_value=1,
        max_value=6,
        value=2,
        step=1,
    )
    current_monthly_per_child = c2.number_input(
        "Current Monthly Cost per Child ($)",
        min_value=100,
        max_value=5000,
        value=1200,
        step=50,
    )
    household_income = c3.number_input(
        "Annual Household Income ($)",
        min_value=15000,
        max_value=500000,
        value=80000,
        step=5000,
    )

    now_total_monthly = current_monthly_per_child * num_kids
    now_total_annual = now_total_monthly * 12
    federal_target_annual = household_income * 0.07
    annual_diff = now_total_annual - federal_target_annual
    income_share_pct = (now_total_annual / household_income) * 100

    # Two wide columns so numbers never get truncated
    m1, m2 = st.columns(2)
    m1.metric(
        "Your Annual Bill ({0:.1f}% of Income)".format(income_share_pct),
        "${0:,.0f}/yr".format(now_total_annual),
        "${0:,.0f}/mo total".format(now_total_monthly),
    )
    m2.metric(
        "Gap vs. 7% Federal Benchmark",
        "{0:+,.0f}/yr".format(annual_diff).replace("+", "+$").replace("-", "-$"),
        "7% Target: ${0:,.0f}/yr".format(federal_target_annual),
        delta_color="inverse",
    )

    # Visual comparison: Reality vs. 7% Federal Affordability Recommendation
    kid_label = "Child" if num_kids == 1 else "Children"
    affordability_df = pd.DataFrame({
        "Category": [
            "Your Reality ({0} {1})".format(num_kids, kid_label),
            "Federal Recommendation (7% of Income)",
        ],
        "Annual Cost ($)": [
            now_total_annual,
            federal_target_annual,
        ],
    })

    fig_family = px.bar(
        affordability_df,
        x="Category",
        y="Annual Cost ($)",
        color="Category",
        text_auto="$,.0f",
        title=(
            "Reality vs. Federal Recommendation: Annual Child Care Cost"
            "<br><sup>U.S. HHS defines child care as affordable at 7% or less of household income</sup>"
        ),
    )
    fig_family.update_traces(textposition="outside")
    fig_family.update_layout(showlegend=False)
    fig_family.update_yaxes(range=[0, affordability_df["Annual Cost ($)"].max() * 1.2])
    st.plotly_chart(fig_family, use_container_width=True)

elif section == "4. Wages & Educator Salaries":
    # fourth research question + consumer inflation benchmark combined on one scale
    st.subheader("Child Care Wages vs. Tuition Inflation & Overall Consumer Prices")

    combined_rq3_ids = ["CES6562440003", "CUSR0000SEEB03"]
    if "CUSR0000SA0" in bls["series_id"].unique():
        combined_rq3_ids.append("CUSR0000SA0")

    label_map_rq3 = {
        "CES6562440003": "Child Care Hourly Earnings ($/hr)",
        "CUSR0000SEEB03": "Day Care & Preschool CPI (Tuition)",
        "CUSR0000SA0": "All-Items U.S. CPI (Overall Inflation)",
    }

    frames_rq3 = []
    for sid in combined_rq3_ids:
        sub = bls_filtered.loc[bls_filtered["series_id"] == sid, :].sort_values("date").copy()
        first_val = sub["value_clean"].iloc[0]
        sub["indexed"] = (sub["value_clean"] / first_val) * 100
        sub["series_label"] = label_map_rq3.get(sid, sub["metric"].iloc[0])
        frames_rq3.append(sub)

    rq3_df = pd.concat(frames_rq3, axis=0).reset_index(drop=True)
    base_label_rq3 = rq3_df["date"].min().strftime("%b %Y")

    fig_rq3 = px.line(
        rq3_df,
        x="date",
        y="indexed",
        color="series_label",
        line_dash="series_label",
        color_discrete_map={
            "Child Care Hourly Earnings ($/hr)": "#1f77b4",       # Blue
            "Day Care & Preschool CPI (Tuition)": "#d62728",      # Red
            "All-Items U.S. CPI (Overall Inflation)": "#7f7f7f",  # Gray
        },
        line_dash_map={
            "Child Care Hourly Earnings ($/hr)": "solid",
            "Day Care & Preschool CPI (Tuition)": "solid",
            "All-Items U.S. CPI (Overall Inflation)": "dash",
        },
        labels={
            "date": "Date",
            "indexed": "Growth Index ({0} = 100)".format(base_label_rq3),
            "series_label": "Series",
        },
        title=(
            "Child Care Worker Wages vs. Tuition & Overall Consumer Inflation"
            "<br><sup>All series indexed to {0} = 100 so wage growth ($/hr) and price inflation</sup>".format(base_label_rq3)
        ),
    )
    fig_rq3.add_hline(
        y=100,
        line_dash="dash",
        line_color="gray",
        annotation_text="Baseline (100)",
        annotation_position="bottom right",
    )
    st.plotly_chart(fig_rq3, use_container_width=True)

    oews_ids = [
        "OEUN000000000000039901113",  # Childcare Workers (All Settings)
        "OEUN000000000000025201113",  # Preschool Teachers (All Settings)
        "OEUN000000061100025201113",  # Preschool Teachers (School Districts)
        "OEUN000000000000025201213",  # Kindergarten Teachers
        "OEUN000000000000025202113",  # Elementary School Teachers
    ]

    # Pull OEWS directly from bls (not bls_filtered) so slider changes don't accidentally hide 2025
    oews_df = bls.loc[bls["series_id"].isin(oews_ids), :].copy()
    oews_df["year"] = oews_df["date"].dt.year
    latest_oews_year = int(oews_df["year"].max())
    latest_oews = (
        oews_df.loc[oews_df["year"] == latest_oews_year, :]
        .drop_duplicates(subset=["series_id"], keep="last")
        .sort_values("value_clean")
    )

    st.subheader("Educator Salary Benchmarks: Child Care vs. Public School Roles")

    fig_bar = px.bar(
        latest_oews,
        x="value_clean",
        y="metric",
        orientation="h",
        text_auto="$,.0f",
        labels={
            "value_clean": "Annual Median Wage ($)",
            "metric": "Occupation / Setting",
        },
        title=(
            "Annual Median Wage Comparison Across Early Childhood & K–5 Roles ({0})".format(latest_oews_year)
            + "<br><sup>BLS Occupational Employment and Wage Statistics (OEWS) latest annual release</sup>"
        ),
    )
    fig_bar.update_traces(textposition="outside")
    fig_bar.update_xaxes(range=[0, latest_oews["value_clean"].max() * 1.15])
    st.plotly_chart(fig_bar, use_container_width=True)