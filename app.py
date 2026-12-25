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

    regions = sorted(df["region"].dropna().unique())
    selected_regions = st.sidebar.multiselect(
        "Pilih wilayah",
        regions,
        default=regions
    )

    categories = sorted(
        df["magnitude_category"].dropna().unique()
    )
    selected_categories = st.sidebar.multiselect(
        "Kategori Magnitudo",
        categories,
        default=categories
    )

    min_mag = float(df["magnitude"].min())
    max_mag = float(df["magnitude"].max())

    mag_range = st.sidebar.slider(
        "Rentang Magnitudo",
        min_value=min_mag,
        max_value=max_mag,
        value=(min_mag, max_mag)
    )

    filtered = df[
        df["region"].isin(selected_regions)
        & df["magnitude_category"].isin(selected_categories)
        & df["magnitude"].between(*mag_range)
    ].copy()

    st.subheader("Ringkasan Gempa")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Gempa", f"{len(filtered):,}")
    col2.metric(
        "Rata-rata Magnitudo",
        f"{filtered['magnitude'].mean():.2f}"
    )
    col3.metric(
        "Rata-rata Kedalaman",
        f"{filtered['depth_km'].mean():.2f} km"
    )
    col4.metric(
        "Wilayah Terdampak",
        filtered["region"].nunique()
    )

    st.divider()

    left, right = st.columns(2)

    with left:
        st.subheader("Distribusi Magnitudo")
        fig = px.histogram(
            filtered,
            x="magnitude",
            color="magnitude_category",
            title="Distribusi Magnitudo Gempa"
        )
        st.plotly_chart(fig, use_container_width=True)

    with right:
        st.subheader("Distribusi Kedalaman")
        depth = filtered["depth_category"].value_counts().reset_index()
        depth.columns = ["Kategori", "Jumlah"]

        fig = px.pie(
            depth,
            names="Kategori",
            values="Jumlah",
            title="Kategori Kedalaman Gempa"
        )
        st.plotly_chart(fig, use_container_width=True)

    st.divider()

    st.subheader("Jumlah Gempa Berdasarkan Tanggal")

    daily = (
        filtered.groupby("event_date_utc")
        .size()
        .reset_index(name="total_events")
    )

    fig = px.line(
        daily,
        x="event_date_utc",
        y="total_events",
        markers=True,
        title="Tren Gempa Harian (UTC)"
    )
    st.plotly_chart(fig, use_container_width=True)

    st.divider()

    st.subheader("Peta Persebaran Episentrum")

    map_data = filtered.dropna(
        subset=["latitude", "longitude"]
    )

    st.map(
        map_data.rename(
            columns={
                "latitude": "lat",
                "longitude": "lon"
            }
        ),
        latitude="lat",
        longitude="lon"
    )

    st.divider()

    st.subheader("Data Gempa")

    st.dataframe(
        filtered.sort_values(
            "event_time_utc",
            ascending=False
        ),
        use_container_width=True,
        hide_index=True
    )

    st.caption("Sumber data: USGS Earthquake API")

except Exception as e:
    st.error("Gagal mengambil data dari Supabase.")
    st.code(str(e))
