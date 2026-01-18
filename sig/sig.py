import streamlit as st
import pandas as pd
import folium
from streamlit_folium import st_folium
from geopy.distance import geodesic
import json
import os
from datetime import datetime

# =====================
# KONFIGURASI HALAMAN
# =====================
st.set_page_config(
    page_title="Peta Kampus Jakarta",
    layout="wide"
)

st.title("🎓 Peta Kampus di Jakarta")
st.markdown("---")

# =====================
# KONFIGURASI GLOBAL
# =====================
JAKARTA_CENTER = (-6.175392, 106.827153)
DATA_FILE = "data_kampus.json"

# =====================
# FUNGSI FILE JSON
# =====================
def load_data():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return []
    else:
        save_data([])
        return []

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

# =====================
# SESSION STATE
# =====================
if "kampus" not in st.session_state:
    st.session_state.kampus = load_data()

if "user_location" not in st.session_state:
    st.session_state.user_location = None

if "nearest_kampus" not in st.session_state:
    st.session_state.nearest_kampus = []

# =====================
# FUNGSI UTILITAS
# =====================
def calculate_distance(lat1, lon1, lat2, lon2):
    return geodesic((lat1, lon1), (lat2, lon2)).kilometers

def find_nearest_kampus(lat, lon, kampus, limit=10):
    result = []
    for k in kampus:
        d = calculate_distance(lat, lon, k["latitude"], k["longitude"])
        result.append({**k, "distance": round(d, 3)})
    result.sort(key=lambda x: x["distance"])
    return result[:limit]

def create_map(kampus, user_location=None,
               center_lat=JAKARTA_CENTER[0],
               center_lon=JAKARTA_CENTER[1],
               zoom=12):

    m = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=zoom,
        tiles="OpenStreetMap"
    )

    for k in kampus:
        popup = f"""
        <b>{k['nama']}</b><br>
        Alamat: {k['alamat']}<br>
        Info: {k['info']}<br>
        {f"Jarak: {k['distance']} km" if 'distance' in k else ""}
        """

        folium.Marker(
            location=[k["latitude"], k["longitude"]],
            popup=popup,
            tooltip=k["nama"],
            icon=folium.Icon(color="blue", icon="university", prefix="fa")
        ).add_to(m)

    if user_location:
        folium.Marker(
            location=[user_location["latitude"], user_location["longitude"]],
            tooltip="Lokasi Anda",
            icon=folium.Icon(color="red", icon="user", prefix="fa")
        ).add_to(m)

    return m

def add_new_kampus(nama, alamat, lat, lon, info):
    max_id = max([k["id"] for k in st.session_state.kampus]) if st.session_state.kampus else 0
    new_data = {
        "id": max_id + 1,
        "nama": nama,
        "alamat": alamat,
        "latitude": lat,
        "longitude": lon,
        "info": info or "Tidak ada informasi tambahan"
    }
    st.session_state.kampus.append(new_data)
    save_data(st.session_state.kampus)

# =====================
# SIDEBAR
# =====================
with st.sidebar:
    st.header("Navigasi")
    page = st.radio(
        "Pilih Halaman:",
        ["Beranda", "Peta Kampus", "Cari Kampus Terdekat", "Tambah Data Kampus", "Data Kampus"]
    )

    st.markdown("---")
    st.metric("Total Kampus", len(st.session_state.kampus))

# =====================
# HALAMAN BERANDA
# =====================
if page == "Beranda":
    st.header("📌 Tentang Aplikasi")
    st.markdown("""
    Aplikasi GIS ini menampilkan **persebaran kampus di Jakarta**  
    dengan fitur pencarian kampus terdekat dan pengelolaan data kampus.
    """)

    st.subheader("🗺️ Peta Overview Kampus Jakarta")
    m = create_map(st.session_state.kampus)
    st_folium(m, width=1200, height=500)

# =====================
# HALAMAN PETA
# =====================
elif page == "Peta Kampus":
    st.header("🗺️ Peta Kampus Jakarta")
    zoom = st.slider("Zoom", 10, 17, 12)
    m = create_map(st.session_state.kampus, zoom=zoom)
    st_folium(m, width=1200, height=600)

# =====================
# HALAMAN CARI TERDEKAT
# =====================
elif page == "Cari Kampus Terdekat":
    st.header("📍 Cari Kampus Terdekat")

    col1, col2 = st.columns(2)
    with col1:
        lat = st.number_input("Latitude", value=JAKARTA_CENTER[0], format="%.6f")
        lon = st.number_input("Longitude", value=JAKARTA_CENTER[1], format="%.6f")

        if st.button("Cari", type="primary"):
            st.session_state.user_location = {
                "latitude": lat,
                "longitude": lon
            }
            st.session_state.nearest_kampus = find_nearest_kampus(
                lat, lon, st.session_state.kampus
            )

    if st.session_state.nearest_kampus:
        df = pd.DataFrame(st.session_state.nearest_kampus)
        st.dataframe(df[["nama", "alamat", "distance"]], use_container_width=True)

        st.subheader("🗺️ Peta Kampus Terdekat")
        m = create_map(
            st.session_state.nearest_kampus,
            st.session_state.user_location,
            lat, lon, 14
        )
        st_folium(m, width=1200, height=500)

# =====================
# HALAMAN TAMBAH DATA
# =====================
elif page == "Tambah Data Kampus":
    st.header("➕ Tambah Data Kampus")

    with st.form("form_kampus"):
        nama = st.text_input("Nama Kampus*")
        alamat = st.text_area("Alamat*")
        lat = st.number_input("Latitude*", format="%.6f")
        lon = st.number_input("Longitude*", format="%.6f")
        info = st.text_input("Informasi Tambahan")

        submitted = st.form_submit_button("Simpan", type="primary")

        if submitted:
            if not nama or not alamat:
                st.error("Nama dan alamat wajib diisi")
            else:
                add_new_kampus(nama, alamat, lat, lon, info)
                st.success("✅ Data kampus berhasil disimpan")

# =====================
# HALAMAN DATA
# =====================
elif page == "Data Kampus":
    st.header("📊 Data Kampus Jakarta")

    if st.session_state.kampus:
        df = pd.DataFrame(st.session_state.kampus)
        st.dataframe(df, use_container_width=True)

        st.markdown("---")
        st.subheader("⬇️ Ekspor Data")

        csv = df.to_csv(index=False).encode("utf-8")
        st.download_button(
            "Download CSV",
            csv,
            f"data_kampus_{datetime.now().strftime('%Y%m%d')}.csv",
            "text/csv"
        )

        json_data = df.to_json(orient="records", force_ascii=False)
        st.download_button(
            "Download JSON",
            json_data,
            f"data_kampus_{datetime.now().strftime('%Y%m%d')}.json",
            "application/json"
        )
    else:
        st.info("Belum ada data kampus")

# =====================
# FOOTER
# =====================
st.markdown("---")
st.markdown(
    "<center style='color:gray'>Aplikasi GIS Kampus Jakarta • Streamlit & Folium</center>",
    unsafe_allow_html=True
)
