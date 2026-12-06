# Instacart BI — Decision Support Layer

Aplikasi Business Intelligence interaktif berbasis **Streamlit + Plotly + XGBoost v2** untuk pemantauan retensi pelanggan, segmentasi Product Habitual Index (PHI), analisis aturan transisi sekuensial antar-aisle, serta simulasi *Smart Reorder List (Buy It Again)* lengkap dengan penjelasan **TreeSHAP** natif.

## Struktur Direktori

```text
UAS/
├── .streamlit/
│   └── config.toml                     # Tema warna & konfigurasi UI Streamlit
├── .venv/                              # Virtual environment Python 3.12 khusus proyek
├── app.py                              # Entrypoint utama Streamlit (navigasi 3 halaman)
├── data/
│   └── artifacts/                      # Analytical Mart (Parquet), evaluasi CSV, & model XGBoost v2
│       ├── bi_department_metrics.parquet
│       ├── ds_aisle_sequential_rules.parquet
│       ├── eval_cv_summary.csv
│       ├── eval_holdout_summary.csv
│       ├── feature_store_products.parquet
│       ├── model_config_v2.json
│       └── xgb_reorder_v2.json
├── notebooks/
│   └── Pipeline.ipynb                  # Notebook CRISP-DM pelatihan & pembuatan artefak
├── src/
│   ├── config.py                       # Token desain Figma, konstanta, & formatter angka Indonesia
│   ├── styles.py                       # Stylesheet CSS (Inter font, card, table, pill badges)
│   ├── data_loader.py                  # Loader ter-cache untuk Parquet, CSV, JSON, & XGBoost
│   ├── simulator.py                    # Mesin inferensi XGBoost v2 + TreeSHAP natif + Cross-Aisle
│   ├── components.py                   # Komponen UI bersama (sidebar, header, KPI, Plotly theme)
│   └── pages/
│       ├── bi_phi.py                   # Halaman 1: Dashboard BI & PHI
│       ├── aisle_rules.py              # Halaman 2: Aturan Transisi Aisle (DS)
│       └── buy_it_again.py             # Halaman 3: Simulasi Buy It Again (XGBoost)
├── requirements.txt
└── run.bat                             # Peluncur instan untuk Windows
```

## Cara Menjalankan

### Opsi 1 — Klik ganda `run.bat` (Windows)
Cukup klik ganda file `run.bat` di folder root proyek.

### Opsi 2 — Melalui Terminal (PowerShell)
```powershell
.\.venv\Scripts\Activate.ps1
streamlit run app.py
```

## Pembaruan Analytical Mart (ETL Sekali Jalan)
Dataset mentah Instacart di `data/instacart-market-basket/` (~713 MB) tidak dibaca langsung oleh Streamlit agar aplikasi tetap ringan (<0,2 detik). Untuk membangun ulang `data/artifacts/product_catalog.parquet` (49.688 produk asli) dan `data/artifacts/holdout_sample_users.parquet` (300 pengguna Hold-Out asli beserta 37 fitur & label aktual), jalankan:

```powershell
.\.venv\Scripts\python.exe scripts\build_dashboard_mart.py
```
