# Modul peta untuk Dashboard Monitoring Transaksi.
# Peta memakai ubin (tile) Google Maps lewat Folium, tanpa kunci API.
# File ini tidak memakai Streamlit, supaya bisa dites langsung dengan Python.
import copy

import branca.colormap as cm
import folium

# Ubin peta jalan Google Maps (tanpa kunci API).
GOOGLE_TILES = "https://mt1.google.com/vt/lyrs=m&x={x}&y={y}&z={z}"
GOOGLE_ATTR = "Google"

# Gradasi warna peta: hijau (gagal sedikit) - kuning - merah (gagal banyak).
WARNA_MIN = (0, 176, 80)      # #00B050 hijau
WARNA_TENGAH = (255, 192, 0)   # #FFC000 kuning
WARNA_MAX = (255, 0, 0)        # #FF0000 merah

# Titik tengah peta Indonesia.
TENGAH_INDONESIA = [-2.5, 118.0]


def _campur(warna_a, warna_b, t):
    """Campur dua warna RGB dengan bobot t (0 sampai 1)."""
    return tuple(round(a + (b - a) * t) for a, b in zip(warna_a, warna_b))


def warna_gagal(nilai, maks):
    """Ubah jumlah gagal menjadi warna hex pada gradasi hijau-kuning-merah."""
    if maks <= 0:
        return "#00B050"
    t = max(0.0, min(1.0, nilai / maks))
    if t < 0.5:
        rgb = _campur(WARNA_MIN, WARNA_TENGAH, t / 0.5)
    else:
        rgb = _campur(WARNA_TENGAH, WARNA_MAX, (t - 0.5) / 0.5)
    return "#%02X%02X%02X" % rgb


def buat_peta_provinsi(geojson, prov):
    """Peta choropleth provinsi di atas ubin Google Maps.

    geojson: isi file indonesia.geojson (34 provinsi).
    prov: DataFrame dengan kolom Provinsi, Provinsi Peta, Jumlah_Transaksi,
    dan Jumlah_Gagal.
    """
    maks_gagal = int(prov["Jumlah_Gagal"].max()) if len(prov) else 0
    data = {
        row["Provinsi Peta"]: (int(row["Jumlah_Transaksi"]), int(row["Jumlah_Gagal"]))
        for _, row in prov.iterrows()
    }
    peta_geo = copy.deepcopy(geojson)
    for fitur in peta_geo["features"]:
        nama = fitur["properties"]["state"]
        jumlah, gagal = data.get(nama, (0, 0))
        fitur["properties"]["Jumlah_Transaksi"] = jumlah
        fitur["properties"]["Jumlah_Gagal"] = gagal

    peta = folium.Map(
        location=TENGAH_INDONESIA, zoom_start=5,
        tiles=GOOGLE_TILES, attr=GOOGLE_ATTR,
    )
    folium.GeoJson(
        peta_geo,
        style_function=lambda f: {
            "fillColor": warna_gagal(f["properties"]["Jumlah_Gagal"], maks_gagal),
            "color": "white",
            "weight": 1,
            "fillOpacity": 0.75,
        },
        tooltip=folium.GeoJsonTooltip(
            fields=["state", "Jumlah_Transaksi", "Jumlah_Gagal"],
            aliases=["Provinsi:", "Jumlah Transaksi:", "Jumlah Gagal:"],
        ),
    ).add_to(peta)
    skala = cm.LinearColormap(
        ["#00B050", "#FFC000", "#FF0000"],
        vmin=0, vmax=maks_gagal,
        caption="Jumlah Transaksi Gagal",
    )
    skala.add_to(peta)
    return peta


def buat_peta_kota(kota, koordinat):
    """Peta titik (bubble map) per kota di atas ubin Google Maps.

    kota: DataFrame dengan kolom Kabupaten/Kota, Jumlah_Transaksi, Jumlah_Gagal.
    koordinat: kamus nama kota ke (lintang, bujur).
    """
    maks_gagal = int(kota["Jumlah_Gagal"].max()) if len(kota) else 0
    maks_transaksi = int(kota["Jumlah_Transaksi"].max()) if len(kota) else 0
    peta = folium.Map(
        location=TENGAH_INDONESIA, zoom_start=5,
        tiles=GOOGLE_TILES, attr=GOOGLE_ATTR,
    )
    for _, row in kota.iterrows():
        nama = row["Kabupaten/Kota"]
        if nama not in koordinat:
            continue
        jumlah = int(row["Jumlah_Transaksi"])
        gagal = int(row["Jumlah_Gagal"])
        warna = warna_gagal(gagal, maks_gagal)
        radius = 6 + 18 * (jumlah / maks_transaksi) if maks_transaksi else 6
        folium.CircleMarker(
            location=koordinat[nama],
            radius=round(radius, 1),
            color=warna,
            weight=2,
            fill=True,
            fill_color=warna,
            fill_opacity=0.7,
            tooltip=nama,
            popup=(
                f"<b>{nama}</b><br>"
                f"Jumlah Transaksi: {jumlah}<br>"
                f"Jumlah Gagal: {gagal}"
            ),
        ).add_to(peta)
    skala = cm.LinearColormap(
        ["#00B050", "#FFC000", "#FF0000"],
        vmin=0, vmax=maks_gagal,
        caption="Jumlah Transaksi Gagal",
    )
    skala.add_to(peta)
    return peta
