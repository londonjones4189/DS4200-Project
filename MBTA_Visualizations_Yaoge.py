
import pandas as pd
import altair as alt
from pathlib import Path


# Load the dataset
project_dir = Path(__file__).resolve().parent

data_path = (
    project_dir / "Data" / "MBTAData"
    / "MBTA_Data_Per_Passenger.csv"
)

if not data_path.exists():
    data_path = project_dir / "MBTA_Data_Per_Passenger(1).csv"

df = pd.read_csv(data_path)

line_order = ["Blue", "Orange", "Red"]
day_order = ["Weekday", "Weekend", "Holiday"]

line_colors = alt.Scale(
    domain=line_order,
    range=["#003DA5", "#ED8B00", "#DA291C"]
)


# Visualization 1: Wait Time Comparison

# Select and rename the relevant columns
day_wait_df = df[[
    "route_id",
    "day",
    "est_pax",
    "weighted_bl_wait_time_per_passenger",
    "weighted_wait_time_per_passenger"
]].copy()

day_wait_df = day_wait_df.rename(columns={
    "route_id": "Line",
    "day": "Day Type",
    "est_pax": "Passengers",
    "weighted_bl_wait_time_per_passenger": "Baseline",
    "weighted_wait_time_per_passenger": "Actual"
})

# Combine Saturday and Sunday
day_wait_df["Day Type"] = day_wait_df["Day Type"].replace({
    "Saturday": "Weekend",
    "Sunday": "Weekend"
})

# Calculate passenger-weighted wait times
day_wait_df["Weighted_Baseline"] = (
    day_wait_df["Baseline"] * day_wait_df["Passengers"]
)

day_wait_df["Weighted_Actual"] = (
    day_wait_df["Actual"] * day_wait_df["Passengers"]
)

# Aggregate by line and day type
day_summary = day_wait_df.groupby(
    ["Line", "Day Type"]
)[
    ["Passengers", "Weighted_Baseline", "Weighted_Actual"]
].sum().reset_index()

day_summary["Baseline"] = (
    day_summary["Weighted_Baseline"] / day_summary["Passengers"]
)

day_summary["Actual"] = (
    day_summary["Weighted_Actual"] / day_summary["Passengers"]
)

day_summary = day_summary[
    ["Line", "Day Type", "Baseline", "Actual"]
].copy()

# Calculate excess wait time and percentage difference
day_summary["Excess"] = (
    day_summary["Actual"] - day_summary["Baseline"]
)

day_summary["Percentage Difference"] = (
    day_summary["Excess"] / day_summary["Baseline"] * 100
)

# Reshape the data for the grouped bar chart
day_bar_data = day_summary.melt(
    id_vars=["Line", "Day Type"],
    value_vars=["Baseline", "Actual"],
    var_name="Wait Type",
    value_name="Wait Time"
)

# Create the grouped bar chart
day_base = alt.Chart(day_bar_data).encode(
    x=alt.X(
        "Line:N",
        title="MBTA Line",
        sort=line_order,
        axis=alt.Axis(labelAngle=0)
    ),
    y=alt.Y(
        "Wait Time:Q",
        title="Average Wait Time (minutes)",
        scale=alt.Scale(domain=[0, 6])
    ),
    xOffset=alt.XOffset(
        "Wait Type:N",
        sort=["Baseline", "Actual"]
    )
)

day_bars = day_base.transform_calculate(
    Color_Group="datum['Wait Type'] == 'Baseline' ? 'Baseline' : datum.Line + ' Actual'"
).mark_bar(
    size=28,
    cornerRadiusTopLeft=3,
    cornerRadiusTopRight=3
).encode(
    color=alt.Color(
        "Color_Group:N",
        scale=alt.Scale(
            domain=[
                "Baseline",
                "Blue Actual",
                "Orange Actual",
                "Red Actual"
            ],
            range=[
                "#D1D5DB",
                "#003DA5",
                "#ED8B00",
                "#DA291C"
            ]
        ),
        legend=alt.Legend(
            title="Wait Time Type",
            orient="top"
        )
    )
)

day_labels = day_base.mark_text(
    dy=-10,
    fontSize=11
).encode(
    text=alt.Text("Wait Time:Q", format=".2f")
)

# Facet the chart by day type
top_chart = (day_bars + day_labels).properties(
    width=250,
    height=320
).facet(
    column=alt.Column(
        "Day Type:N",
        sort=day_order,
        title=None,
        header=alt.Header(
            labelFontSize=15,
            labelFontWeight="bold"
        )
    )
).resolve_scale(
    y="shared"
).properties(
    title="Average Baseline vs. Actual Wait Time by Line and Day Type"
)


# Create the percentage difference chart
pct_base = alt.Chart(day_summary).encode(
    x=alt.X(
        "Line:N",
        title="MBTA Line",
        sort=line_order,
        axis=alt.Axis(labelAngle=0)
    ),
    y=alt.Y(
        "Percentage Difference:Q",
        title="Difference from Baseline (%)",
        scale=alt.Scale(domain=[-25, 50])
    )
)

pct_bars = pct_base.mark_bar(
    size=45,
    cornerRadius=3
).encode(
    color=alt.Color(
        "Line:N",
        scale=line_colors,
        legend=None
    )
)

# Add labels for positive and negative percentages
pct_positive_labels = pct_base.transform_filter(
    alt.datum["Percentage Difference"] >= 0
).transform_calculate(
    Label="format(datum['Percentage Difference'], '+.1f') + '%'"
).mark_text(
    dy=-10,
    fontSize=12
).encode(
    text="Label:N"
)

pct_negative_labels = pct_base.transform_filter(
    alt.datum["Percentage Difference"] < 0
).transform_calculate(
    Label="format(datum['Percentage Difference'], '+.1f') + '%'"
).mark_text(
    dy=12,
    fontSize=12
).encode(
    text="Label:N"
)

# Add the zero reference line
zero_line = alt.Chart(day_summary).mark_rule(
    color="#666666",
    strokeDash=[5, 4],
    strokeWidth=1.2
).encode(
    y=alt.datum(0)
)

bottom_chart = (
    pct_bars +
    zero_line +
    pct_positive_labels +
    pct_negative_labels
).properties(
    width=250,
    height=250
).facet(
    column=alt.Column(
        "Day Type:N",
        sort=day_order,
        title=None,
        header=alt.Header(
            labelFontSize=15,
            labelFontWeight="bold"
        )
    )
).resolve_scale(
    y="shared"
).properties(
    title="Percentage Difference from Baseline Wait Time"
)

# Combine both bar charts
combined_chart = alt.vconcat(
    top_chart,
    bottom_chart,
    spacing=35
).resolve_scale(
    color="independent",
    y="independent"
).configure_title(
    fontSize=18,
    anchor="middle",
    offset=20
).configure_axis(
    labelFontSize=12,
    titleFontSize=13,
    gridColor="#E5E7EB"
).configure_legend(
    labelFontSize=12,
    titleFontSize=13
).configure_view(
    stroke=None
)

# Export Visualization 1
combined_chart.save(
    str(project_dir / "MBTA_Wait_Time_Comparison.html")
)

combined_chart.save(
    str(project_dir / "MBTA_Wait_Time_Comparison.json")
)


# Visualization 3: Interactive Line Chart

# Select and rename the relevant columns
time_df = df[[
    "svc_date",
    "route_id",
    "est_pax",
    "weighted_bl_wait_time_per_passenger",
    "weighted_wait_time_per_passenger"
]].copy()

time_df = time_df.rename(columns={
    "svc_date": "Date",
    "route_id": "Line",
    "est_pax": "Passengers",
    "weighted_bl_wait_time_per_passenger": "Baseline",
    "weighted_wait_time_per_passenger": "Actual"
})

time_df["Date"] = pd.to_datetime(time_df["Date"])

# Calculate excess wait time
time_df["Excess"] = (
    time_df["Actual"] - time_df["Baseline"]
)

time_df["Weighted_Excess"] = (
    time_df["Excess"] * time_df["Passengers"]
)

# Aggregate by date and line
daily_summary = time_df.groupby(
    ["Date", "Line"]
)[
    ["Passengers", "Weighted_Excess"]
].sum().reset_index()

daily_summary["Daily Excess"] = (
    daily_summary["Weighted_Excess"]
    / daily_summary["Passengers"]
)

daily_summary = daily_summary.sort_values(
    ["Line", "Date"]
).reset_index(drop=True)

# Create a complete calendar for each line
all_dates = pd.date_range(
    start=daily_summary["Date"].min(),
    end=daily_summary["Date"].max(),
    freq="D"
)

full_index = pd.MultiIndex.from_product(
    [line_order, all_dates],
    names=["Line", "Date"]
)

rolling_df = daily_summary.set_index(
    ["Line", "Date"]
).reindex(full_index).reset_index()

# Calculate the seven-day rolling average
# Require at least five valid daily observations
rolling_df["7-day Rolling Average"] = (
    rolling_df.groupby("Line")["Daily Excess"]
    .transform(
        lambda x: x.rolling(
            window=7,
            min_periods=5
        ).mean()
    )
)

# Create interactive selections
legend_select = alt.selection_point(
    fields=["Line"],
    bind="legend",
    name="LineSelection"
)

date_brush = alt.selection_interval(
    encodings=["x"],
    name="TimeSelection"
)

# Create the rolling average lines
new_rolling = alt.Chart(rolling_df).mark_line(
    strokeWidth=3,
    clip=True
).encode(
    x=alt.X(
        "Date:T",
        title="Service Date",
        scale=alt.Scale(domain=date_brush),
        axis=alt.Axis(
            format="%b %d",
            labelAngle=0
        )
    ),
    y=alt.Y(
        "7-day Rolling Average:Q",
        title="Excess Wait Time (minutes)"
    ),
    color=alt.Color(
        "Line:N",
        scale=line_colors,
        legend=alt.Legend(
            title="MBTA Line",
            orient="top"
        )
    ),
    opacity=alt.condition(
        legend_select,
        alt.value(1),
        alt.value(0.08)
    )
).add_params(
    legend_select
)

# Create the daily excess wait time lines
new_daily = alt.Chart(rolling_df).mark_line(
    strokeWidth=1,
    clip=True
).encode(
    x=alt.X(
        "Date:T",
        scale=alt.Scale(domain=date_brush)
    ),
    y=alt.Y(
        "Daily Excess:Q",
        title="Excess Wait Time (minutes)"
    ),
    color=alt.Color(
        "Line:N",
        scale=line_colors,
        legend=None
    ),
    opacity=alt.condition(
        legend_select,
        alt.value(0.20),
        alt.value(0.015)
    )
)

# Add the zero reference line
time_zero_line = alt.Chart(
    pd.DataFrame({"Zero": [0]})
).mark_rule(
    color="#666666",
    strokeDash=[5, 4],
    strokeWidth=1.2
).encode(
    y="Zero:Q"
)

# Create the main interactive chart
new_main = (
    new_rolling +
    new_daily +
    time_zero_line
).resolve_scale(
    color="independent"
).properties(
    width=850,
    height=380,
    title=alt.TitleParams(
        text="MBTA Service Reliability Over Time",
        subtitle=[
            "Thin lines: Daily values | Thick lines: 7-day rolling averages",
            "Click the legend to focus on a line",
            "Drag on the lower chart to select a date range"
        ]
    )
)

# Create the overview chart for interval brushing
new_overview = alt.Chart(rolling_df).mark_line(
    strokeWidth=2
).encode(
    x=alt.X(
        "Date:T",
        title="Drag to Select Date Range",
        axis=alt.Axis(
            format="%b",
            labelAngle=0
        )
    ),
    y=alt.Y(
        "7-day Rolling Average:Q",
        title="Excess (min)"
    ),
    color=alt.Color(
        "Line:N",
        scale=line_colors,
        legend=None
    )
).properties(
    width=850,
    height=110
).add_params(
    date_brush
)

# Combine the main chart and overview chart
interactive_trend_chart = alt.vconcat(
    new_main,
    new_overview,
    spacing=25
).resolve_scale(
    color="independent",
    x="independent",
    y="independent"
).configure_title(
    fontSize=18,
    subtitleFontSize=12,
    anchor="middle",
    offset=20
).configure_axis(
    labelFontSize=12,
    titleFontSize=13,
    gridColor="#E5E7EB"
).configure_legend(
    labelFontSize=13,
    titleFontSize=14,
    symbolOpacity=1,
    symbolStrokeWidth=4
).configure_view(
    stroke=None
)

# Export Visualization 3
interactive_trend_chart.save(
    str(project_dir / "MBTA_Service_Reliability.html")
)

interactive_trend_chart.save(
    str(project_dir / "MBTA_Service_Reliability.json")
)

print("Both visualizations were generated successfully!")
