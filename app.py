import streamlit as st
import pandas as pd
import psycopg2
import plotly.express as px

st.set_page_config(
    page_title="Earthquake Data Platform",
    page_icon="🌍",
    layout="wide"
)

st.title("🌍 Earthquake Data Platform")
st.caption("Time-Windowed Cloud Data Platform for Earthquake Data")

@st.cache_data(ttl=300)
def load_data():
    conn = psycopg2.connect(
        host=st.secrets["SUPABASE_HOST"],
        port=st.secrets["SUPABASE_PORT"],
        dbname=st.secrets["SUPABASE_DB"],
        user=st.secrets["SUPABASE_USER"],
        password=st.secrets["SUPABASE_PASSWORD"],
        sslmode="require"
    )

    query = """
        SELECT
            event_id, magnitude, place, tsunami, alert,
            longitude, latitude, depth_km,
            event_time_utc, event_date_utc,
            magnitude_category, depth_category, region
        FROM earthquake_fact
    """

    df = pd.read_sql_query(query, conn)
    conn.close()
    return df


try:
    df = load_data()

   
st.sidebar.header("Filter Data")

# Siapkan data tanggal
df["event_date_utc"] = pd.to_datetime(
    df["event_date_utc"]
).dt.date

# Filter tanggal UTC
min_date = df["event_date_utc"].min()
max_date = df["event_date_utc"].max()

date_range = st.sidebar.date_input(
    "Rentang Tanggal (UTC)",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

# Filter wilayah
regions = sorted(df["region"].dropna().unique())

selected_regions = st.sidebar.multiselect(
    "Pilih Wilayah",
    regions,
    default=regions
)

# Filter kategori magnitudo
categories = sorted(
    df["magnitude_category"].dropna().unique()
)

selected_categories = st.sidebar.multiselect(
    "Kategori Magnitudo",
    categories,
    default=categories
)

# Filter rentang magnitudo
mag_range = st.sidebar.slider(
    "Rentang Magnitudo",
    float(df["magnitude"].min()),
    float(df["magnitude"].max()),
    (
        float(df["magnitude"].min()),
        float(df["magnitude"].max())
    )
)

# Filter kedalaman
depth_range = st.sidebar.slider(
    "Kedalaman (km)",
    float(df["depth_km"].min()),
    float(df["depth_km"].max()),
    (
        float(df["depth_km"].min()),
        float(df["depth_km"].max())
    )
)

# Filter tsunami
df["tsunami_filter"] = df["tsunami"].fillna(0).astype(int)

tsunami_options = sorted(
    df["tsunami_filter"].unique().tolist()
)

selected_tsunami = st.sidebar.multiselect(
    "Status Tsunami (0 = Tidak, 1 = Ya)",
    tsunami_options,
    default=tsunami_options
)

# Filter alert
df["alert_filter"] = df["alert"].fillna("Unknown").astype(str)

alert_options = sorted(df["alert_filter"].unique())

selected_alert = st.sidebar.multiselect(
    "Tingkat Alert",
    alert_options,
    default=alert_options
)

# Filter tipe kejadian
df["event_type_filter"] = (
    df["event_type"].fillna("Unknown").astype(str)
)

event_options = sorted(df["event_type_filter"].unique())

selected_event = st.sidebar.multiselect(
    "Tipe Kejadian",
    event_options,
    default=event_options
)


filtered = df[
    df["region"].isin(selected_regions)
    & df["magnitude_category"].isin(selected_categories)
    & df["magnitude"].between(*mag_range)
    & df["depth_km"].between(*depth_range)
    & df["tsunami_filter"].isin(selected_tsunami)
    & df["alert_filter"].isin(selected_alert)
    & df["event_type_filter"].isin(selected_event)
    & df["event_date_utc"].between(
        date_range[0], date_range[-1]
    )
].copy()
