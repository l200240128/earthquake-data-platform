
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


# ==========================================
# LOAD DATA GEMPA DARI SUPABASE
# ==========================================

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

    try:
        query = """
            SELECT
                event_id, magnitude, place, tsunami, alert,
                longitude, latitude, depth_km,
                event_time_utc, event_date_utc,
                magnitude_category, depth_category,
                region, event_type
            FROM earthquake_fact
        """
        return pd.read_sql_query(query, conn)
    finally:
        conn.close()


# ==========================================
# LOAD PIPELINE AUDIT
# ==========================================

@st.cache_data(ttl=60)
def load_audit():
    conn = psycopg2.connect(
        host=st.secrets["SUPABASE_HOST"],
        port=st.secrets["SUPABASE_PORT"],
        dbname=st.secrets["SUPABASE_DB"],
        user=st.secrets["SUPABASE_USER"],
        password=st.secrets["SUPABASE_PASSWORD"],
        sslmode="require"
    )

    try:
        query = """
            SELECT
                run_id,
                window_start_utc,
                window_end_utc,
                raw_count,
                clean_count,
                rejected_count,
                execution_duration_sec,
                status
            FROM pipeline_audit
            ORDER BY created_at DESC
        """
        return pd.read_sql_query(query, conn)
    finally:
        conn.close()


# ==========================================
# DASHBOARD
# ==========================================

try:
    df = load_data()

    if df.empty:
        st.info(
            "Belum ada data gempa yang tersedia di database. "
            "Jalankan pipeline terlebih dahulu, lalu muat ulang dashboard."
        )
        st.stop()

    df["event_date_utc"] = pd.to_datetime(
        df["event_date_utc"]
    ).dt.date

    # ======================================
    # FILTER DATA
    # ======================================

    st.sidebar.header("Filter Data")

    min_date = df["event_date_utc"].min()
    max_date = df["event_date_utc"].max()

    date_range = st.sidebar.date_input(
        "Rentang Tanggal (UTC)",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date
    )

    if not isinstance(date_range, (tuple, list)) or len(date_range) != 2:
        date_range = (min_date, max_date)

    regions = sorted(df["region"].dropna().unique().tolist())

    selected_regions = st.sidebar.multiselect(
        "Wilayah",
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

    mag_range = st.sidebar.slider(
        "Rentang Magnitudo",
        float(df["magnitude"].min()),
        float(df["magnitude"].max()),
        (
            float(df["magnitude"].min()),
            float(df["magnitude"].max())
        )
    )

    depth_range = st.sidebar.slider(
        "Kedalaman (km)",
        float(df["depth_km"].min()),
        float(df["depth_km"].max()),
        (
            float(df["depth_km"].min()),
            float(df["depth_km"].max())
        )
    )

    df["tsunami_filter"] = (
        df["tsunami"].fillna(0).astype(int)
    )

    tsunami_options = sorted(
        df["tsunami_filter"].unique().tolist()
    )

    selected_tsunami = st.sidebar.multiselect(
        "Status Tsunami (0 = Tidak, 1 = Ya)",
        tsunami_options,
        default=tsunami_options
    )

    df["alert_filter"] = (
        df["alert"].fillna("Unknown").astype(str)
    )

    alert_options = sorted(df["alert_filter"].unique())

    selected_alert = st.sidebar.multiselect(
        "Tingkat Alert",
        alert_options,
        default=alert_options
    )

    df["event_type_filter"] = (
        df["event_type"].fillna("Unknown").astype(str)
    )

    event_options = sorted(
        df["event_type_filter"].unique()
    )

    selected_event = st.sidebar.multiselect(
        "Tipe Kejadian",
        event_options,
        default=event_options
    )

    # ======================================
    # APPLY FILTER
    # ======================================

    filtered = df[
        df["region"].isin(selected_regions)
        & df["magnitude_category"].isin(selected_categories)
        & df["magnitude"].between(*mag_range)
        & df["depth_km"].between(*depth_range)
        & df["tsunami_filter"].isin(selected_tsunami)
        & df["alert_filter"].isin(selected_alert)
        & df["event_type_filter"].isin(selected_event)
        & df["event_date_utc"].between(
            date_range[0], date_range[1]
        )
    ].copy()

    export_data = filtered.drop(
        columns=["tsunami_filter", "alert_filter", "event_type_filter"],
        errors="ignore"
    )
    st.download_button(
        label="Unduh hasil filter (CSV)",
        data=export_data.to_csv(index=False).encode("utf-8-sig"),
        file_name="earthquake_data_filtered.csv",
        mime="text/csv",
        disabled=filtered.empty
    )

    # ======================================
    # KPI
    # ======================================

    st.subheader("Ringkasan Gempa")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Total Gempa",
        f"{len(filtered):,}"
    )

    c2.metric(
        "Rata-rata Magnitudo",
        f"{filtered['magnitude'].mean():.2f}"
        if not filtered.empty else "-"
    )

    c3.metric(
        "Rata-rata Kedalaman",
        f"{filtered['depth_km'].mean():.2f} km"
        if not filtered.empty else "-"
    )

    c4.metric(
        "Wilayah Terdampak",
        filtered["region"].nunique()
    )

    st.divider()

    # ======================================
    # CHARTS
    # ======================================

    if filtered.empty:
        st.warning(
            "Tidak ada data sesuai filter yang dipilih."
        )

    else:
        left, right = st.columns(2)

        with left:
            st.subheader("Distribusi Magnitudo")

            fig = px.histogram(
                filtered,
                x="magnitude",
                color="magnitude_category",
                title="Distribusi Magnitudo Gempa"
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

        with right:
            st.subheader("Distribusi Kedalaman")

            depth = (
                filtered["depth_category"]
                .value_counts()
                .reset_index()
            )

            depth.columns = ["Kategori", "Jumlah"]

            fig = px.pie(
                depth,
                names="Kategori",
                values="Jumlah",
                title="Kategori Kedalaman Gempa"
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

        st.divider()

        # ==================================
        # DAILY EARTHQUAKE TREND
        # ==================================

        st.subheader(
            "Jumlah Gempa Berdasarkan Tanggal"
        )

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

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        st.divider()

        # ==================================
        # EARTHQUAKE MAP
        # ==================================

        st.subheader(
            "Peta Persebaran Episentrum"
        )

        map_data = filtered.dropna(
            subset=["latitude", "longitude"]
        )

        st.map(
            map_data,
            latitude="latitude",
            longitude="longitude"
        )

        st.divider()

        # ==================================
        # DATA TABLE
        # ==================================

        st.subheader("Data Gempa")

        st.dataframe(
            filtered.sort_values(
                "event_time_utc",
                ascending=False
            ),
            use_container_width=True,
            hide_index=True
        )

    # ======================================
    # PIPELINE RUN HISTORY
    # ======================================

    st.divider()

    st.subheader("📊 Pipeline Run History")
    st.caption(
        "Riwayat eksekusi pipeline pengolahan data gempa."
    )

    audit_df = load_audit()

    if audit_df.empty:
        st.info("Belum ada riwayat pipeline.")
    else:
        st.dataframe(
            audit_df,
            use_container_width=True,
            hide_index=True
        )

        # Ringkasan run terakhir
        latest_run = audit_df.iloc[0]

        a1, a2, a3 = st.columns(3)

        a1.metric(
            "Status Run Terakhir",
            str(latest_run["status"])
        )

        a2.metric(
            "Durasi Eksekusi",
            f"{latest_run['execution_duration_sec']:.2f} detik"
            if pd.notna(latest_run["execution_duration_sec"])
            else "-"
        )

        a3.metric(
            "Data Bersih Terakhir",
            f"{int(latest_run['clean_count']):,}"
        )

    st.caption(
        "Sumber data: USGS Earthquake API"
    )

except Exception as e:
    st.error(
        "Terjadi kesalahan saat menjalankan dashboard."
    )
    st.exception(e)
