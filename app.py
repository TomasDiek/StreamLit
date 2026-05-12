import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go


# -------------------------------------------------
# Puslapio nustatymai
# -------------------------------------------------

st.set_page_config(
    page_title="Avarijų analizės suvestinė",
    page_icon="🚗",
    layout="wide"
)


# -------------------------------------------------
# Paprastas CSS dizainui
# -------------------------------------------------

st.markdown(
    """
    <style>
    .main {
        background-color: #f7f9fc;
    }

    .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
    }

    .metric-card {
        background-color: white;
        padding: 18px;
        border-radius: 14px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.06);
        text-align: center;
    }

    .section-card {
        background-color: white;
        padding: 22px;
        border-radius: 14px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.06);
        margin-bottom: 20px;
    }

    h1, h2, h3 {
        color: #1f2937;
    }
    </style>
    """,
    unsafe_allow_html=True
)


# -------------------------------------------------
# Duomenų įkėlimas
# -------------------------------------------------

@st.cache_data
def load_data():
    df = pd.read_csv("traffic_accidents.csv")

    # Datos tvarkymas
    df["crash_date"] = pd.to_datetime(df["crash_date"], errors="coerce")

    # Skaitinių stulpelių tvarkymas
    numeric_cols = [
        "num_units",
        "injuries_total",
        "injuries_fatal",
        "injuries_incapacitating",
        "injuries_non_incapacitating",
        "injuries_reported_not_evident",
        "injuries_no_indication",
        "crash_hour",
        "crash_day_of_week",
        "crash_month"
    ]

    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    # Tekstinių reikšmių sutvarkymas
    text_cols = [
        "weather_condition",
        "lighting_condition",
        "roadway_surface_cond",
        "most_severe_injury",
        "first_crash_type",
        "trafficway_type",
        "damage"
    ]

    for col in text_cols:
        if col in df.columns:
            df[col] = df[col].fillna("UNKNOWN").astype(str)

    # Pašaliname įrašus be pagrindinių reikšmių
    df = df.dropna(subset=["crash_date", "crash_hour", "crash_day_of_week", "crash_month"])

    return df


df = load_data()


# -------------------------------------------------
# Antraštė ir įvadas
# -------------------------------------------------

st.title("Avarijų analizės interaktyvi suvestinė")

st.markdown(
    """
    Šioje suvestinėje analizuojamas avarijų duomenų rinkinys. 
    Duomenyse pateikiama informacija apie avarijos datą, oro sąlygas, apšvietimą, 
    kelio dangos būklę, avarijos tipą, žalą, transporto priemonių skaičių ir sužalojimų sunkumą.

    Suvestinės tikslas – interaktyviai nagrinėti, kaip avarijų pasiskirstymas keičiasi pagal laiką, 
    oro sąlygas, kelio paviršių ir sužalojimų sunkumą.
    """
)


# -------------------------------------------------
# Šoninė juosta su filtrais
# -------------------------------------------------

st.sidebar.header("🔎 Filtrai")

min_date = df["crash_date"].min().date()
max_date = df["crash_date"].max().date()

date_range = st.sidebar.date_input(
    "Pasirinkite datos intervalą",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

if len(date_range) == 2:
    start_date, end_date = date_range
else:
    start_date, end_date = min_date, max_date


months = sorted(df["crash_month"].dropna().unique())
selected_months = st.sidebar.multiselect(
    "Mėnesiai",
    options=months,
    default=months
)

weather_options = sorted(df["weather_condition"].dropna().unique())
selected_weather = st.sidebar.multiselect(
    "Oro sąlygos",
    options=weather_options,
    default=weather_options
)

lighting_options = sorted(df["lighting_condition"].dropna().unique())
selected_lighting = st.sidebar.multiselect(
    "Apšvietimo sąlygos",
    options=lighting_options,
    default=lighting_options
)

injury_options = sorted(df["most_severe_injury"].dropna().unique())
selected_injuries = st.sidebar.multiselect(
    "Sužalojimo sunkumas",
    options=injury_options,
    default=injury_options
)

min_category_count = st.sidebar.slider(
    "Minimalus įrašų skaičius kategorijai",
    min_value=1,
    max_value=100,
    value=10,
    step=1
)


# -------------------------------------------------
# Duomenų filtravimas
# -------------------------------------------------

filtered_df = df[
    (df["crash_date"].dt.date >= start_date) &
    (df["crash_date"].dt.date <= end_date) &
    (df["crash_month"].isin(selected_months)) &
    (df["weather_condition"].isin(selected_weather)) &
    (df["lighting_condition"].isin(selected_lighting)) &
    (df["most_severe_injury"].isin(selected_injuries))
].copy()


# -------------------------------------------------
# Jei po filtravimo nėra duomenų
# -------------------------------------------------

if filtered_df.empty:
    st.warning("Pagal pasirinktus filtrus duomenų nėra. Pakeiskite filtrų reikšmes.")
    st.stop()


# -------------------------------------------------
# Santraukos kortelės
# -------------------------------------------------

total_crashes = len(filtered_df)
total_injuries = int(filtered_df["injuries_total"].sum())
avg_injuries = filtered_df["injuries_total"].mean()
fatal_crashes = filtered_df[filtered_df["injuries_fatal"] > 0].shape[0]

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric("Avarijų skaičius", f"{total_crashes:,}")

with col2:
    st.metric("Bendras sužeidimų skaičius", f"{total_injuries:,}")

with col3:
    st.metric("Vid. sužeidimų skaičius", f"{avg_injuries:.2f}")

with col4:
    st.metric("Avarijos su žūtimis", f"{fatal_crashes:,}")


# -------------------------------------------------
# 1 grafikas: avarijos pagal mėnesį
# -------------------------------------------------

st.markdown("## 1. Avarijų skaičius pagal mėnesį")

st.markdown(
    """
    Šis grafikas rodo, kaip avarijų skaičius pasiskirsto pagal mėnesius. 
    Keičiant filtrus galima matyti, ar tam tikromis oro, apšvietimo ar sužalojimų sąlygomis 
    avarijų sezoniškumas keičiasi.
    """
)

monthly_counts = (
    filtered_df
    .groupby("crash_month")
    .size()
    .reset_index(name="crash_count")
)

fig_month = px.bar(
    monthly_counts,
    x="crash_month",
    y="crash_count",
    text="crash_count",
    title="Avarijų skaičius pagal mėnesį",
    labels={
        "crash_month": "Mėnuo",
        "crash_count": "Avarijų skaičius"
    }
)

fig_month.update_layout(
    height=450,
    template="plotly_white"
)

st.plotly_chart(fig_month, use_container_width=True)


# -------------------------------------------------
# 2 grafikas: avarijos pagal paros valandą
# -------------------------------------------------

st.markdown("## 2. Avarijų skaičius pagal paros valandą")

st.markdown(
    """
    Šis grafikas parodo, kuriomis paros valandomis avarijų įvyksta daugiausia. 
    Jis padeda įvertinti dienos eismo intensyvumo ir avaringumo ryšį.
    """
)

hourly_counts = (
    filtered_df
    .groupby("crash_hour")
    .size()
    .reset_index(name="crash_count")
)

fig_hour = px.line(
    hourly_counts,
    x="crash_hour",
    y="crash_count",
    markers=True,
    title="Avarijų skaičius pagal paros valandą",
    labels={
        "crash_hour": "Paros valanda",
        "crash_count": "Avarijų skaičius"
    }
)

fig_hour.update_layout(
    height=450,
    template="plotly_white"
)

st.plotly_chart(fig_hour, use_container_width=True)


# -------------------------------------------------
# 3 grafikas: sužalojimai pagal oro sąlygas
# -------------------------------------------------

st.markdown("## 3. Sužalojimų pasiskirstymas pagal oro sąlygas")

st.markdown(
    """
    Ši diagrama rodo, kaip avarijos pagal sužalojimų sunkumą pasiskirsto skirtingomis oro sąlygomis.
    Ji leidžia palyginti, ar tam tikros oro sąlygos susijusios su sunkesnėmis avarijų pasekmėmis.
    """
)

injury_weather = (
    filtered_df
    .groupby(["weather_condition", "most_severe_injury"])
    .size()
    .reset_index(name="count")
)

weather_totals = injury_weather.groupby("weather_condition")["count"].sum()
valid_weather = weather_totals[weather_totals >= min_category_count].index

injury_weather = injury_weather[injury_weather["weather_condition"].isin(valid_weather)]

fig_weather_injury = px.bar(
    injury_weather,
    x="weather_condition",
    y="count",
    color="most_severe_injury",
    title="Sužalojimų sunkumas pagal oro sąlygas",
    labels={
        "weather_condition": "Oro sąlygos",
        "count": "Avarijų skaičius",
        "most_severe_injury": "Sužalojimo sunkumas"
    },
    barmode="stack"
)

fig_weather_injury.update_layout(
    height=500,
    template="plotly_white",
    xaxis_tickangle=-30
)

st.plotly_chart(fig_weather_injury, use_container_width=True)


# -------------------------------------------------
# 4 grafikas: šilumos žemėlapis
# -------------------------------------------------

st.markdown("## 4. Šilumos žemėlapis: savaitės diena ir paros valanda")

st.markdown(
    """
    Tai daugiamatė vizualizacija. Ji rodo avarijų intensyvumą pagal dvi laiko dimensijas: 
    savaitės dieną ir paros valandą. Tamsesnės / intensyvesnės langelių reikšmės reiškia didesnį avarijų skaičių.
    """
)

heatmap_data = (
    filtered_df
    .groupby(["crash_day_of_week", "crash_hour"])
    .size()
    .reset_index(name="crash_count")
)

heatmap_pivot = heatmap_data.pivot(
    index="crash_day_of_week",
    columns="crash_hour",
    values="crash_count"
).fillna(0)

fig_heatmap = px.imshow(
    heatmap_pivot,
    aspect="auto",
    title="Avarijų skaičius pagal savaitės dieną ir paros valandą",
    labels={
        "x": "Paros valanda",
        "y": "Savaitės diena",
        "color": "Avarijų skaičius"
    }
)

fig_heatmap.update_layout(
    height=500,
    template="plotly_white"
)

st.plotly_chart(fig_heatmap, use_container_width=True)


# -------------------------------------------------
# 5 grafikas: Sankey diagrama
# -------------------------------------------------

st.markdown("## 5. Sankey diagrama: oro sąlygos → kelio danga → sužalojimo sunkumas")

st.markdown(
    """
    Tai daugiamatė vizualizacija, kuri parodo avarijų srautus tarp kelių kategorinių kintamųjų:
    oro sąlygų, kelio dangos būklės ir sužalojimo sunkumo. Storesnė jungtis reiškia didesnį avarijų skaičių.
    """
)

sankey_data = filtered_df[
    ["weather_condition", "roadway_surface_cond", "most_severe_injury"]
].dropna().copy()

# Paliekame dažniausias kategorijas, kad Sankey nebūtų per daug apkrauta
top_weather = sankey_data["weather_condition"].value_counts().head(5).index
top_surface = sankey_data["roadway_surface_cond"].value_counts().head(5).index

sankey_data = sankey_data[
    sankey_data["weather_condition"].isin(top_weather) &
    sankey_data["roadway_surface_cond"].isin(top_surface)
]

flow1 = (
    sankey_data
    .groupby(["weather_condition", "roadway_surface_cond"])
    .size()
    .reset_index(name="count")
)

flow2 = (
    sankey_data
    .groupby(["roadway_surface_cond", "most_severe_injury"])
    .size()
    .reset_index(name="count")
)

labels = (
    list(flow1["weather_condition"].unique()) +
    list(flow1["roadway_surface_cond"].unique()) +
    list(flow2["most_severe_injury"].unique())
)

labels = list(dict.fromkeys(labels))
label_to_id = {label: i for i, label in enumerate(labels)}

source = []
target = []
value = []

for _, row in flow1.iterrows():
    source.append(label_to_id[row["weather_condition"]])
    target.append(label_to_id[row["roadway_surface_cond"]])
    value.append(row["count"])

for _, row in flow2.iterrows():
    source.append(label_to_id[row["roadway_surface_cond"]])
    target.append(label_to_id[row["most_severe_injury"]])
    value.append(row["count"])

fig_sankey = go.Figure(
    data=[
        go.Sankey(
            node=dict(
                pad=18,
                thickness=18,
                line=dict(color="gray", width=0.5),
                label=labels
            ),
            link=dict(
                source=source,
                target=target,
                value=value
            )
        )
    ]
)

fig_sankey.update_layout(
    title_text="Sankey: oro sąlygos → kelio danga → sužalojimo sunkumas",
    height=550,
    font_size=12
)

st.plotly_chart(fig_sankey, use_container_width=True)


# -------------------------------------------------
# 6 grafikas: 3D sklaidos diagrama
# -------------------------------------------------

st.markdown("## 6. 3D sklaidos diagrama: laikas, transporto vienetai ir sužalojimai")

st.markdown(
    """
    Tai daugiamatė vizualizacija. Ji vienu metu rodo paros valandą, transporto vienetų skaičių,
    sužalojimų skaičių ir oro sąlygas. Šis grafikas leidžia ieškoti galimų ryšių tarp avarijos laiko, 
    dalyvavusių transporto priemonių skaičiaus ir pasekmių.
    """
)

scatter_3d_data = filtered_df.dropna(
    subset=["crash_hour", "num_units", "injuries_total", "weather_condition"]
).copy()

# Ribojame imtį, kad 3D grafikas veiktų sklandžiau
if len(scatter_3d_data) > 5000:
    scatter_3d_data = scatter_3d_data.sample(5000, random_state=42)

fig_3d = px.scatter_3d(
    scatter_3d_data,
    x="crash_hour",
    y="num_units",
    z="injuries_total",
    color="weather_condition",
    hover_data=[
        "lighting_condition",
        "roadway_surface_cond",
        "most_severe_injury",
        "crash_date"
    ],
    title="3D sklaida: paros valanda, transporto vienetai ir sužalojimai",
    labels={
        "crash_hour": "Paros valanda",
        "num_units": "Transporto vienetų skaičius",
        "injuries_total": "Sužalojimų skaičius",
        "weather_condition": "Oro sąlygos"
    },
    opacity=0.65
)

fig_3d.update_layout(
    height=650,
    template="plotly_white"
)

st.plotly_chart(fig_3d, use_container_width=True)


# -------------------------------------------------
# Duomenų lentelė
# -------------------------------------------------

st.markdown("## Filtruotų duomenų lentelė")

st.markdown(
    """
    Lentelėje pateikiami tie patys filtruoti įrašai, kurie naudojami visoms vizualizacijoms.
    Ji leidžia patikrinti konkrečius avarijų įrašus ir detaliau nagrinėti duomenis.
    """
)

display_columns = [
    "crash_date",
    "weather_condition",
    "lighting_condition",
    "first_crash_type",
    "roadway_surface_cond",
    "damage",
    "most_severe_injury",
    "num_units",
    "injuries_total",
    "crash_hour",
    "crash_day_of_week",
    "crash_month"
]

available_display_columns = [col for col in display_columns if col in filtered_df.columns]

st.dataframe(
    filtered_df[available_display_columns].head(1000),
    use_container_width=True
)


# -------------------------------------------------
# Baigiamoji pastaba
# -------------------------------------------------

st.markdown(
    """
    ---
    **Pastaba:** visi grafikai naudoja tą pačią filtruotą duomenų aibę. 
    Keičiant filtrus šoninėje juostoje, automatiškai atsinaujina tiek santraukos kortelės, 
    tiek visos šešios vizualizacijos ir duomenų lentelė.
    """
)