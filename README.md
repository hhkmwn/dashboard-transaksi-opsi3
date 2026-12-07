# Dashboard Monitoring Transaksi: Opsi 3

Tugas Besar Grafik dan Visualisasi Data (H555K). Dashboard v2 lengkap
ditambah API kurs mata uang: Total Penjualan ditampilkan juga dalam USD,
dengan kurs IDR per 1 USD, EUR, SGD, dan JPY dari api.exchangerate-api.com
(gratis, tanpa kunci). Kalau API tidak bisa dijangkau, dashboard tetap jalan
dan menampilkan nilai dalam Rupiah.

## Cara menjalankan

```bash
pip install -r requirements.txt
streamlit run app.py
```

Lalu buka http://localhost:8501. Upload file CSV atau Excel baru lewat sidebar.

## File

- app.py: aplikasi Streamlit
- peta.py: peta Folium di atas ubin Google Maps
- dummy_transaksi.csv: data (1.000 baris, 1-31 Januari 2026)
- indonesia.geojson: peta 34 provinsi
- index.html: versi web interaktif (filter berjalan di browser, kurs diambil
  dari API saat halaman dimuat)
- logo-undira.jpg

## Tautan (dibuat terpisah)

- Repo: https://github.com/hhkmwn/dashboard-transaksi-opsi3
- Situs: https://hhkmwn.github.io/dashboard-transaksi-opsi3/
