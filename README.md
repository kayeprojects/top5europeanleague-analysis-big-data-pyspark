# Analisis Big Data Top-5 Liga Eropa (2021/22–2025/26 · Pasca-COVID)

Pipeline **PySpark Big Data** end-to-end untuk menganalisis **8.907 pertandingan terverifikasi pasca-COVID** lintas **Top-5 Liga Eropa** (**Premier League, La Liga, Serie A, Bundesliga, Ligue 1**) pada periode **2021/22–2025/26** (bebas distorsi stadion kosong akibat pandemi), dengan harmonisasi **25 file CSV yang mengalami *schema drift* (`105–132` kolom)** menjadi **24 atribut statistik bersih**.

## Mulai Cepat (Windows)

Menjalankan bootstrap otomatis untuk Java 17 (`runtime/jdk`), Hadoop 3.3.5 (`runtime/hadoop`), dan PySpark tanpa perlu mengatur *environment variable* secara manual:

```powershell
.\run.ps1
```

Atau jalankan langsung dengan Python:

```powershell
python -u pipeline.py
```

Verifikasi integritas data dan seluruh kontrak pengujian:

```powershell
python -m pytest tests/ -v
```

## Keluaran & Artefak Proyek

| Komponen | Lokasi | Fungsi |
|---|---|---|
| **Dashboard Interaktif Offline** | `outputs/EPL_Analytics_Dashboard.html` | Dashboard HTML5 offline (filter liga, pencarian klub, tab `1`–`5`, mode presentasi `P`) |
| **Grafik Resolusi Tinggi (300 DPI)** | `outputs/charts/*.png` | 6 grafik visualisasi PNG hasil agregasi analitik |
| **Notebook Interaktif** | `notebooks/EPL_home_advantage_pipeline.ipynb` | Notebook eksekusi bertahap mulai dari ingesti hingga analitik deskriptif |
| **Dataset & Ringkasan Metrik** | `data/euro5_original.csv`, `data/executive_metrics.json`, `data/*.csv` | Dataset terharmonisasi, audit *schema drift*, hasil benchmark storage, dan ringkasan statistik |

> Catatan: Folder `outputs/` diabaikan oleh `.gitignore` dan dibuat secara lokal saat menjalankan `pipeline.py`.

Sumber data: [Football-Data.co.uk](https://www.football-data.co.uk/). Hanya untuk keperluan tugas akademik.
