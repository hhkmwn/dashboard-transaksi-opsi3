# Dashboard Monitoring Transaksi: Opsi 3
# Dibuat dengan Python + Streamlit + Plotly + Folium
# Opsi 3: upload file CSV atau Excel, dan kurs dari API exchangerate-api.
# Cara menjalankan: streamlit run app.py, lalu buka http://localhost:8501
# Data: dummy_transaksi.csv (1.000 baris, 1-31 Januari 2026)
# Peta: indonesia.geojson (34 provinsi) di atas ubin Google Maps, tanpa kunci API.

import base64
import json

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests
import streamlit as st
from streamlit_folium import st_folium

from peta import buat_peta_kota, buat_peta_provinsi

# ---------- Pengaturan halaman ----------
st.set_page_config(
    page_title="Dashboard Monitoring Transaksi: Opsi 3",
    page_icon="📊",
    layout="wide",
)

# Warna tema (sama seperti dashboard v2: gelap, angka kuning).
WARNA_LATAR = "#150A2E"
WARNA_KARTU = "#251344"
WARNA_GARIS = "#3D2A6B"
WARNA_KUNING = "#FFD21F"
WARNA_MERAH_MUDA = "#FF4D6D"
WARNA_UNGU = "#B537F2"
WARNA_TEKS = "#FFFFFF"
WARNA_TEKS_REDUP = "#C9B8E8"

st.markdown(
    f"""
    <style>
    .stApp {{
        background: linear-gradient(180deg, {WARNA_LATAR} 0%, #1D0B3C 55%, #221040 100%);
    }}
    section[data-testid="stSidebar"] {{
        background-color: #1A0C33;
    }}
    section[data-testid="stSidebar"] p, section[data-testid="stSidebar"] span,
    section[data-testid="stSidebar"] label {{
        color: {WARNA_TEKS};
    }}
    div[data-testid="stWidgetLabel"] p {{
        color: {WARNA_TEKS_REDUP};
    }}
    .stRadio label p, .stMultiSelect label p, .stDateInput label p {{
        color: {WARNA_TEKS_REDUP};
    }}
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------- Fungsi bantu ----------


def rupiah(angka):
    """Ubah angka menjadi teks Rp dengan pemisah ribuan titik, tanpa desimal."""
    return "Rp" + f"{angka:,.0f}".replace(",", ".")


def dolar(angka):
    """Ubah angka menjadi teks USD dengan dua desimal."""
    return "$" + f"{angka:,.2f}"


def logo_base64(nama_file="logo-undira.jpg"):
    """Baca file logo dan ubah menjadi data URI untuk ditampilkan di header."""
    try:
        with open(nama_file, "rb") as f:
            isi = base64.b64encode(f.read()).decode("utf-8")
        return f"data:image/jpeg;base64,{isi}"
    except FileNotFoundError:
        return ""


def judul_bagian(teks):
    """Judul bagian dengan warna putih tebal, seperti judul kartu di contoh."""
    st.markdown(
        f'<div style="color:{WARNA_TEKS}; font-size:20px; font-weight:700;'
        f' margin:20px 0 10px;">{teks}</div>',
        unsafe_allow_html=True,
    )


def kartu_kpi(label, nilai, keterangan=""):
    """Satu kartu KPI: label kecil di atas, angka kuning besar di tengah."""
    return (
        f'<div style="background:{WARNA_KARTU}; border:1px solid {WARNA_GARIS};'
        f' border-radius:12px; padding:20px 10px; text-align:center;">'
        f'<div style="color:{WARNA_TEKS_REDUP}; font-size:13px;">{label}</div>'
        f'<div style="color:{WARNA_KUNING}; font-size:38px; font-weight:800;'
        f' margin-top:10px;">{nilai}</div>'
        f'<div style="color:#8F7FBF; font-size:12px; margin-top:6px;">'
        f"{keterangan}</div></div>"
    )


def gaya_grafik(fig):
    """Samakan tampilan grafik Plotly dengan tema gelap dashboard."""
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=WARNA_TEKS),
        xaxis=dict(gridcolor=WARNA_GARIS),
        yaxis=dict(gridcolor=WARNA_GARIS),
    )
    return fig


@st.cache_data
def load_data(file):
    """Baca file CSV atau Excel menjadi DataFrame."""
    if isinstance(file, str) and file.endswith(".xlsx"):
        df = pd.read_excel(file)
    elif hasattr(file, "name") and file.name.endswith(".xlsx"):
        df = pd.read_excel(file)
    else:
        df = pd.read_csv(file)
    df["Tanggal"] = pd.to_datetime(df["Tanggal"], errors="coerce")
    return df


@st.cache_data
def load_geojson():
    """Baca file peta Indonesia (GeoJSON 34 provinsi)."""
    with open("indonesia.geojson", encoding="utf-8") as f:
        return json.load(f)


@st.cache_data(ttl=3600)
def ambil_kurs():
    """Ambil kurs terbaru dari exchangerate-api (gratis, tanpa kunci).

    Mengembalikan kamus mata uang ke nilai per 1 USD. Kalau API tidak bisa
    dijangkau, requests memunculkan pengecualian dan pemanggil menanganinya.
    """
    tanggapan = requests.get(
        "https://api.exchangerate-api.com/v4/latest/USD", timeout=10
    )
    tanggapan.raise_for_status()
    return tanggapan.json()["rates"]


# Nama provinsi di file GeoJSON (kolom state) berbeda untuk dua provinsi ini.
PEMETAAN_PROVINSI = {
    "DKI Jakarta": "Jakarta Raya",
    "DI Yogyakarta": "Yogyakarta",
}

# Provinsi dikelompokkan ke area untuk filter Area.
AREA = {
    "Sumatera Utara": "Area 1 Pulau Sumatera",
    "Sumatera Selatan": "Area 1 Pulau Sumatera",
    "Riau": "Area 1 Pulau Sumatera",
    "Kepulauan Riau": "Area 1 Pulau Sumatera",
    "Lampung": "Area 1 Pulau Sumatera",
    "Jawa Barat": "Area 2 Pulau Jawa",
    "DKI Jakarta": "Area 2 Pulau Jawa",
    "Jawa Tengah": "Area 2 Pulau Jawa",
    "Jawa Timur": "Area 2 Pulau Jawa",
    "DI Yogyakarta": "Area 2 Pulau Jawa",
    "Banten": "Area 2 Pulau Jawa",
    "Bali": "Area 3 Bali Nusra",
    "Kalimantan Timur": "Area 4 Kalimantan, Sulawesi, Papua, Maluku",
    "Kalimantan Barat": "Area 4 Kalimantan, Sulawesi, Papua, Maluku",
    "Sulawesi Selatan": "Area 4 Kalimantan, Sulawesi, Papua, Maluku",
}
AREAS = [
    "Area 1 Pulau Sumatera", "Area 2 Pulau Jawa", "Area 3 Bali Nusra",
    "Area 4 Kalimantan, Sulawesi, Papua, Maluku",
]

# Koordinat (lintang, bujur) tiap kota di data, untuk peta titik per kota.
KOORDINAT_KOTA = {
    "Kota Jakarta Selatan": (-6.26, 106.81),
    "Kota Jakarta Pusat": (-6.17, 106.84),
    "Kota Jakarta Timur": (-6.24, 106.88),
    "Kota Jakarta Barat": (-6.17, 106.76),
    "Kota Jakarta Utara": (-6.13, 106.88),
    "Kota Bandung": (-6.92, 107.61),
    "Kota Bekasi": (-6.24, 106.99),
    "Kabupaten Bogor": (-6.48, 106.83),
    "Kota Bogor": (-6.60, 106.80),
    "Kota Depok": (-6.40, 106.79),
    "Kota Cirebon": (-6.73, 108.56),
    "Kabupaten Bandung": (-7.02, 107.53),
    "Kota Tangerang": (-6.17, 106.63),
    "Kota Tangerang Selatan": (-6.29, 106.71),
    "Semarang": (-6.97, 110.42),
    "Kota Semarang": (-6.97, 110.42),
    "Kota Solo": (-7.57, 110.82),
    "Kota Yogyakarta": (-7.80, 110.37),
    "Kabupaten Sleman": (-7.72, 110.36),
    "Kota Surabaya": (-7.26, 112.75),
    "Kota Malang": (-7.98, 112.62),
    "Kota Medan": (3.59, 98.67),
    "Deli Serdang": (3.55, 98.80),
    "Kota Palembang": (-2.99, 104.76),
    "Kota Pekanbaru": (0.51, 101.45),
    "Kota Batam": (1.13, 104.05),
    "Kota Makassar": (-5.15, 119.42),
    "Kota Denpasar": (-8.67, 115.21),
    "Kota Balikpapan": (-1.24, 116.83),
    "Kota Pontianak": (-0.03, 109.34),
    "Kota Bandar Lampung": (-5.43, 105.27),
}

# Warna tiap status transaksi (dipakai di grafik donut dan kartu ringkasan).
WARNA_STATUS = {
    "Berhasil": "#00E676",
    "Gagal": "#FF5252",
    "Pending": "#FFC107",
    "Dibatalkan": "#9E9E9E",
}

# ---------- Header (logo kiri, judul kanan) ----------
logo_uri = logo_base64()
logo_html = (
    f'<div style="background:#FFFFFF; border-radius:10px; padding:8px 12px;">'
    f'<img src="{logo_uri}" style="height:48px;"></div>'
    if logo_uri else ""
)
st.markdown(
    f'<div style="display:flex; align-items:center; gap:16px;'
    f' background:{WARNA_KARTU}; border:1px solid {WARNA_GARIS};'
    f' border-radius:12px; padding:12px 18px;">'
    f"{logo_html}"
    f'<div><div style="color:{WARNA_TEKS}; font-size:24px; font-weight:800;">'
    f"Dashboard Monitoring Transaksi: Opsi 3</div>"
    f'<div style="color:{WARNA_TEKS_REDUP}; font-size:13px;">'
    f"API kurs mata uang | "
    f"Dummy Transaksi, 1-31 Januari 2026 | Grafik dan Visualisasi Data (H555K)"
    f"</div></div></div>",
    unsafe_allow_html=True,
)

# ---------- Baca data ----------
st.sidebar.header("📁 Data")
uploaded = st.sidebar.file_uploader(
    "Upload file CSV atau Excel baru",
    type=["csv", "xlsx"],
    help="Kalau tidak ada file yang diupload, dashboard memakai dummy_transaksi.csv.",
)
if uploaded is not None:
    df = load_data(uploaded)
    st.sidebar.success(f"Memakai file upload: {uploaded.name}")
else:
    df = load_data("dummy_transaksi.csv")

df["Area"] = df["Provinsi"].map(AREA)
tanggal_min = df["Tanggal"].min().date()
tanggal_max = df["Tanggal"].max().date()

# ---------- Filter di atas (filter bar) ----------
judul_bagian("Filter")
f1, f2, f3, f4 = st.columns(4)
with f1:
    mode_periode = st.selectbox("Periode", ["Sebulan penuh", "Rentang tanggal"])
with f2:
    tgl_awal = st.date_input(
        "Dari tanggal", value=tanggal_min,
        min_value=tanggal_min, max_value=tanggal_max,
        disabled=(mode_periode == "Sebulan penuh"),
    )
with f3:
    tgl_akhir = st.date_input(
        "Sampai tanggal", value=tanggal_max,
        min_value=tanggal_min, max_value=tanggal_max,
        disabled=(mode_periode == "Sebulan penuh"),
    )
with f4:
    area_pilih = st.selectbox(
        "Area",
        ["Pilih semua"] + AREAS,
        key="area_pilih",
    )

if mode_periode == "Sebulan penuh":
    tgl_awal, tgl_akhir = tanggal_min, tanggal_max
if tgl_awal > tgl_akhir:
    tgl_awal, tgl_akhir = tgl_akhir, tgl_awal

# Saat Area berubah, Provinsi kembali ke "Pilih semua".
if st.session_state.get("area_sebelum") != area_pilih:
    st.session_state["area_sebelum"] = area_pilih
    st.session_state["provinsi_pilih"] = "Pilih semua"

g1, g2, g3 = st.columns(3)
with g1:
    if area_pilih == "Pilih semua":
        prov_tersedia = sorted(df["Provinsi"].dropna().unique())
    else:
        prov_tersedia = sorted(
            df[df["Area"] == area_pilih]["Provinsi"].dropna().unique()
        )
    provinsi_pilih = st.selectbox(
        "Provinsi", ["Pilih semua"] + prov_tersedia, key="provinsi_pilih",
    )
with g2:
    status_pilih = st.selectbox(
        "Status Transaksi",
        ["Pilih semua"] + sorted(df["Status Transaksi"].dropna().unique()),
    )
with g3:
    kategori_pilih = st.selectbox(
        "Kategori Transaksi",
        ["Pilih semua"] + sorted(df["Kategori Transaksi"].dropna().unique()),
    )

df_f = df[
    (df["Tanggal"].dt.date >= tgl_awal)
    & (df["Tanggal"].dt.date <= tgl_akhir)
    & ((area_pilih == "Pilih semua") | (df["Area"] == area_pilih))
    & ((provinsi_pilih == "Pilih semua") | (df["Provinsi"] == provinsi_pilih))
    & ((status_pilih == "Pilih semua") | (df["Status Transaksi"] == status_pilih))
    & ((kategori_pilih == "Pilih semua") | (df["Kategori Transaksi"] == kategori_pilih))
].copy()

if df_f.empty:
    st.warning("Tidak ada data yang cocok dengan filter. Longgarkan filternya.")
    st.stop()

# ---------- Kartu KPI ----------
total_penjualan = df_f["Total Transaksi"].sum()
jumlah_transaksi = len(df_f)
tingkat_berhasil = (df_f["Status Transaksi"] == "Berhasil").mean() * 100
total_pengembalian = df_f["Pengembalian"].sum()
total_diskon = df_f["Diskon"].sum()

k1, k2, k3, k4, k5 = st.columns(5)
with k1:
    st.markdown(
        kartu_kpi("Total Penjualan", rupiah(total_penjualan), "Total Transaksi"),
        unsafe_allow_html=True,
    )
with k2:
    st.markdown(
        kartu_kpi("Jumlah Transaksi", f"{jumlah_transaksi:,}".replace(",", "."),
                  "transaksi"),
        unsafe_allow_html=True,
    )
with k3:
    st.markdown(
        kartu_kpi("Tingkat Keberhasilan",
                  f"{tingkat_berhasil:.1f}%".replace(".", ","),
                  "dari seluruh transaksi"),
        unsafe_allow_html=True,
    )
with k4:
    st.markdown(
        kartu_kpi("Total Pengembalian", rupiah(total_pengembalian),
                  "Gagal dan Dibatalkan"),
        unsafe_allow_html=True,
    )
with k5:
    status_hit = df_f["Status Transaksi"].value_counts()
    fig_ringkas = go.Figure(data=[go.Pie(
        labels=status_hit.index,
        values=status_hit.values,
        hole=0.62,
        marker=dict(colors=[WARNA_STATUS.get(s, "#888888")
                            for s in status_hit.index]),
        textinfo="none",
    )])
    fig_ringkas.update_layout(
        title=dict(text="Ringkasan Status", font=dict(color=WARNA_TEKS, size=14)),
        annotations=[dict(text=f"Total<br><b>{jumlah_transaksi:,}</b>".replace(",", "."),
                           x=0.5, y=0.5, font_size=15, showarrow=False,
                           font=dict(color=WARNA_TEKS))],
        paper_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=10, r=10, t=40, b=10),
        height=190,
        showlegend=False,
    )
    st.plotly_chart(fig_ringkas, width="stretch")
    for s in ["Berhasil", "Gagal", "Pending", "Dibatalkan"]:
        n = int(status_hit.get(s, 0))
        persen = n / jumlah_transaksi * 100 if jumlah_transaksi else 0
        n_teks = f"{n:,}".replace(",", ".")
        persen_teks = f"{persen:.1f}".replace(".", ",")
        st.markdown(
            f'<div style="display:flex; justify-content:space-between;'
            f' background:{WARNA_KARTU}; border:1px solid {WARNA_GARIS};'
            f' border-radius:8px; padding:5px 10px; margin-bottom:5px;">'
            f'<span style="color:{WARNA_TEKS}; font-size:12px;">'
            f'<span style="color:{WARNA_STATUS[s]};">●</span> {s} '
            f"({persen_teks}%)</span>"
            f'<b style="color:{WARNA_TEKS}; font-size:12px;">{n_teks}</b></div>',
            unsafe_allow_html=True,
        )

# ---------- Bagian API kurs (Opsi 3) ----------
judul_bagian("💱 Kurs Mata Uang (API)")
try:
    rates = ambil_kurs()
    kurs_idr = rates["IDR"]
    total_usd = total_penjualan / kurs_idr
    a1, a2 = st.columns(2)
    with a1:
        st.markdown(
            kartu_kpi("Total Penjualan (USD)", dolar(total_usd),
                      f"Kurs 1 USD = {rupiah(kurs_idr)}"),
            unsafe_allow_html=True,
        )
    with a2:
        kurs_bar = pd.DataFrame({
            "Mata Uang": ["USD", "EUR", "SGD", "JPY"],
            "Kurs IDR per 1 unit": [
                rates["IDR"],
                rates["IDR"] / rates["EUR"],
                rates["IDR"] / rates["SGD"],
                rates["IDR"] / rates["JPY"],
            ],
        })
        fig_kurs = px.bar(
            kurs_bar, x="Mata Uang", y="Kurs IDR per 1 unit",
            title="Kurs IDR per 1 Mata Uang Asing",
            color_discrete_sequence=[WARNA_KUNING],
        )
        gaya_grafik(fig_kurs)
        st.plotly_chart(fig_kurs, width="stretch")
    st.caption("Sumber kurs: api.exchangerate-api.com (gratis, tanpa kunci).")
except Exception:
    st.warning("Kurs tidak dapat dimuat, nilai tetap dalam Rupiah")

# ---------- Grafik tren ----------
judul_bagian("Tren Transaksi Harian")
harian = df_f.groupby("Tanggal", as_index=False).agg(
    Total_Penjualan=("Total Transaksi", "sum"),
    Jumlah_Gagal=("Status Transaksi", lambda s: (s == "Gagal").sum()),
).sort_values("Tanggal")
fig_tren = go.Figure()
fig_tren.add_trace(go.Scatter(
    x=harian["Tanggal"], y=harian["Total_Penjualan"],
    name="Total Penjualan", line=dict(color=WARNA_KUNING, width=3),
))
fig_tren.add_trace(go.Scatter(
    x=harian["Tanggal"], y=harian["Jumlah_Gagal"],
    name="Jumlah Gagal", line=dict(color=WARNA_MERAH_MUDA, width=3),
    yaxis="y2",
))
fig_tren.update_layout(
    yaxis=dict(title="Total Penjualan (Rp)", gridcolor=WARNA_GARIS),
    yaxis2=dict(title="Jumlah Gagal", overlaying="y", side="right",
                gridcolor=WARNA_GARIS),
    legend=dict(orientation="h", y=-0.25),
    height=340,
)
gaya_grafik(fig_tren)
st.plotly_chart(fig_tren, width="stretch")

# ---------- Grafik kategori, provinsi, alasan gagal ----------
judul_bagian("Kategori, Provinsi, dan Alasan Gagal")
g1, g2, g3 = st.columns(3)
with g1:
    kat = (
        df_f.groupby("Kategori Transaksi", as_index=False)["Total Transaksi"]
        .sum()
        .sort_values("Total Transaksi", ascending=False)
    )
    fig_kat = px.bar(
        kat, x="Kategori Transaksi", y="Total Transaksi",
        title="Total Penjualan per Kategori",
        color_discrete_sequence=[WARNA_UNGU],
    )
    gaya_grafik(fig_kat)
    st.plotly_chart(fig_kat, width="stretch")
with g2:
    prov_jual = (
        df_f.groupby("Provinsi", as_index=False)["Total Transaksi"]
        .sum()
        .sort_values("Total Transaksi", ascending=False)
        .head(10)
    )
    fig_prov = px.bar(
        prov_jual, x="Total Transaksi", y="Provinsi", orientation="h",
        title="Total Penjualan per Provinsi (10 Teratas)",
        color_discrete_sequence=[WARNA_KUNING],
    )
    fig_prov.update_layout(yaxis={"categoryorder": "total ascending"})
    gaya_grafik(fig_prov)
    st.plotly_chart(fig_prov, width="stretch")
with g3:
    gagal = df_f[df_f["Status Transaksi"] == "Gagal"]
    alasan = gagal["Alasan Gagal"].value_counts().reset_index()
    alasan.columns = ["Alasan Gagal", "Jumlah"]
    alasan = alasan.sort_values("Jumlah", ascending=False)
    fig_alasan = px.bar(
        alasan, x="Alasan Gagal", y="Jumlah",
        title="Alasan Gagal (Transaksi Gagal Saja)",
        color_discrete_sequence=[WARNA_MERAH_MUDA],
    )
    gaya_grafik(fig_alasan)
    st.plotly_chart(fig_alasan, width="stretch")

# ---------- Grafik metode pembayaran dan channel ----------
judul_bagian("Metode Pembayaran dan Channel")
h1, h2 = st.columns(2)
with h1:
    bayar = df_f["Metode Pembayaran"].value_counts().reset_index()
    bayar.columns = ["Metode Pembayaran", "Jumlah"]
    fig_bayar = px.pie(
        bayar, names="Metode Pembayaran", values="Jumlah", hole=0.4,
        title="Transaksi per Metode Pembayaran",
        color_discrete_sequence=[
            WARNA_KUNING, WARNA_UNGU, "#00E5CC", WARNA_MERAH_MUDA, "#7C4DFF",
        ],
    )
    gaya_grafik(fig_bayar)
    st.plotly_chart(fig_bayar, width="stretch")
with h2:
    channel = df_f["Channel"].value_counts().reset_index()
    channel.columns = ["Channel", "Jumlah"]
    fig_channel = px.bar(
        channel, x="Channel", y="Jumlah", title="Transaksi per Channel",
        color_discrete_sequence=["#00E5CC"],
    )
    gaya_grafik(fig_channel)
    st.plotly_chart(fig_channel, width="stretch")

# ---------- Peta Indonesia per provinsi ----------
judul_bagian("🗺️ Peta Indonesia: Sebaran Transaksi Gagal per Provinsi (Google Maps)")
st.markdown(
    f'<div style="color:{WARNA_TEKS_REDUP}; font-size:13px; margin-bottom:8px;">'
    f"Warna hijau berarti transaksi gagalnya sedikit, kuning berarti sedang, "
    f"dan merah berarti banyak. Arahkan kursor ke provinsi untuk melihat "
    f"angkanya.</div>",
    unsafe_allow_html=True,
)
prov = df_f.groupby("Provinsi").agg(
    Jumlah_Transaksi=("No", "count"),
    Jumlah_Gagal=("Status Transaksi", lambda s: (s == "Gagal").sum()),
).reset_index()
prov["Provinsi Peta"] = prov["Provinsi"].replace(PEMETAAN_PROVINSI)
geojson = load_geojson()
peta_prov = buat_peta_provinsi(geojson, prov)
st_folium(peta_prov, use_container_width=True, height=480)

# ---------- Peta titik per kota ----------
judul_bagian("📍 Peta Kota: Sebaran Transaksi Gagal per Kota (Google Maps)")
st.markdown(
    f'<div style="color:{WARNA_TEKS_REDUP}; font-size:13px; margin-bottom:8px;">'
    f"Lingkaran besar berarti transaksinya banyak. Warna merah berarti "
    f"gagalnya banyak, hijau berarti gagalnya sedikit. Klik lingkaran untuk "
    f"melihat angka kotanya.</div>",
    unsafe_allow_html=True,
)
kota = df_f.groupby("Kabupaten/Kota").agg(
    Jumlah_Transaksi=("No", "count"),
    Jumlah_Gagal=("Status Transaksi", lambda s: (s == "Gagal").sum()),
).reset_index()
peta_kota = buat_peta_kota(kota, KOORDINAT_KOTA)
st_folium(peta_kota, use_container_width=True, height=480)

# ---------- Kartu bawah: gauge dan daftar teratas ----------
judul_bagian("Ringkasan Kinerja")
b1, b2, b3, b4 = st.columns(4)
with b1:
    fig_gauge1 = go.Figure(data=[go.Pie(
        values=[tingkat_berhasil, 100 - tingkat_berhasil],
        hole=0.72,
        marker=dict(colors=["#00E676", WARNA_GARIS]),
        textinfo="none",
    )])
    fig_gauge1.update_layout(
        title=dict(text="Tingkat Keberhasilan", font=dict(color=WARNA_TEKS, size=14)),
        annotations=[dict(
            text=f"{tingkat_berhasil:.1f}%".replace(".", ","),
            x=0.5, y=0.5, font_size=22, showarrow=False,
            font=dict(color=WARNA_TEKS))],
        paper_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=10, r=10, t=40, b=10),
        height=210, showlegend=False,
    )
    st.plotly_chart(fig_gauge1, width="stretch")
with b2:
    tingkat_gagal = (df_f["Status Transaksi"] == "Gagal").mean() * 100
    fig_gauge2 = go.Figure(data=[go.Pie(
        values=[tingkat_gagal, 100 - tingkat_gagal],
        hole=0.72,
        marker=dict(colors=["#FF5252", WARNA_GARIS]),
        textinfo="none",
    )])
    fig_gauge2.update_layout(
        title=dict(text="Tingkat Kegagalan", font=dict(color=WARNA_TEKS, size=14)),
        annotations=[dict(
            text=f"{tingkat_gagal:.1f}%".replace(".", ","),
            x=0.5, y=0.5, font_size=22, showarrow=False,
            font=dict(color=WARNA_TEKS))],
        paper_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=10, r=10, t=40, b=10),
        height=210, showlegend=False,
    )
    st.plotly_chart(fig_gauge2, width="stretch")
with b3:
    rata_rata = total_penjualan / jumlah_transaksi if jumlah_transaksi else 0
    st.markdown(
        kartu_kpi("Rata-rata Transaksi", rupiah(rata_rata), "per transaksi"),
        unsafe_allow_html=True,
    )
    st.markdown(
        kartu_kpi("Total Diskon", rupiah(total_diskon), "untuk member"),
        unsafe_allow_html=True,
    )
with b4:
    top_kota = (
        kota.sort_values("Jumlah_Gagal", ascending=False)
        .head(5)
        .reset_index(drop=True)
    )
    baris = "".join(
        f'<div style="display:flex; justify-content:space-between;'
        f' background:{WARNA_KARTU}; border:1px solid {WARNA_GARIS};'
        f' border-radius:8px; padding:7px 10px; margin-bottom:5px;">'
        f'<span style="color:{WARNA_TEKS}; font-size:12px;">'
        f"{i + 1}. {row['Kabupaten/Kota']}</span>"
        f'<b style="color:{WARNA_MERAH_MUDA}; font-size:12px;">'
        f"{int(row['Jumlah_Gagal'])} gagal</b></div>"
        for i, (_, row) in enumerate(top_kota.iterrows())
    )
    st.markdown(
        f'<div style="color:{WARNA_TEKS}; font-size:14px; font-weight:700;'
        f' margin-bottom:8px;">5 Kota dengan Gagal Terbanyak</div>{baris}',
        unsafe_allow_html=True,
    )

# ---------- Tabel data dan unduh ----------
judul_bagian("📋 Data Transaksi (Setelah Filter)")
st.dataframe(df_f, width="stretch")
csv_hasil = df_f.to_csv(index=False).encode("utf-8")
st.download_button(
    "⬇️ Unduh data hasil filter (CSV)",
    data=csv_hasil,
    file_name="dummy_transaksi_hasil_filter.csv",
    mime="text/csv",
)
