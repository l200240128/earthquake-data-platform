# Earthquake Data Platform

## Deskripsi Proyek

Earthquake Data Platform merupakan proyek pengolahan data gempa bumi berbasis cloud yang menggunakan data dari USGS Earthquake API. Proyek ini dibuat untuk mengambil, mengolah, membersihkan, menyimpan, dan menampilkan data gempa bumi melalui dashboard interaktif.

Sistem menggunakan PySpark untuk proses pengolahan data, Supabase PostgreSQL sebagai database, serta Streamlit untuk menampilkan hasil visualisasi.

## Teknologi yang Digunakan

- Python
- Google Colab
- PySpark
- USGS Earthquake API
- Supabase PostgreSQL
- Streamlit
- Pandas
- Plotly
- GitHub

## Arsitektur Sistem

USGS Earthquake API → PySpark (Data Processing) → Supabase PostgreSQL → Streamlit Dashboard

## Struktur Repository

```text
earthquake-data-platform/
├── app.py
├── requirements.txt
├── README.md
├── docs/
│   └── QA.md
├── tests/
│   └── quality_check.sql
└── notebooks/
    └── earthquake_pipeline.ipynb
```

Dokumentasi skenario pemeriksaan kualitas database tersedia di [`docs/QA.md`](docs/QA.md), dan query PostgreSQL read-only-nya ada di [`tests/quality_check.sql`](tests/quality_check.sql). Query tersebut belum dijalankan terhadap database Supabase; lihat status tiap skenario di dokumentasi QA.

## Fitur Utama

1. Pengambilan data gempa bumi berdasarkan rentang waktu UTC.
2. Pemrosesan data menggunakan PySpark.
3. Pembersihan dan validasi kualitas data.
4. Pemisahan data bersih dan data quarantine.
5. Feature engineering data gempa.
6. Penyimpanan data ke Supabase PostgreSQL.
7. Pencatatan aktivitas pipeline melalui audit.
8. Dashboard visualisasi data gempa bumi.
9. Filter data berdasarkan tanggal, wilayah, magnitude, kedalaman, dan atribut lainnya.
10. Mengunduh data hasil filter dashboard dalam format CSV.
11. Menampilkan tabel data dengan pilihan ukuran halaman.

## Hasil Pengolahan Data

| Keterangan | Jumlah |
|---|---:|
| Data mentah | 4.785 |
| Data bersih | 4.565 |
| Data quarantine | 220 |
| Jumlah region | 72 |

## Instalasi dan Menjalankan Aplikasi

### 1. Clone Repository

```bash
git clone https://github.com/l200240128/earthquake-data-platform.git
cd earthquake-data-platform
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Konfigurasi Supabase

Buat konfigurasi rahasia Supabase melalui Streamlit Secrets dengan variabel berikut. Untuk menjalankan secara lokal, simpan nilainya pada `.streamlit/secrets.toml`; untuk deployment, isi melalui pengaturan secrets di layanan hosting.

- SUPABASE_HOST
- SUPABASE_PORT
- SUPABASE_DB
- SUPABASE_USER
- SUPABASE_PASSWORD

Jangan mengunggah file `secrets.toml`, password, atau kredensial database ke repository publik. Dashboard memberi pesan konfigurasi atau koneksi yang bisa ditindaklanjuti jika secret belum lengkap atau database tidak dapat dijangkau.

### 4. Jalankan Dashboard

```bash
streamlit run app.py
```

## Dashboard

Aplikasi menampilkan informasi jumlah kejadian gempa, rata-rata magnitude, kedalaman, distribusi gempa, tren kejadian harian, peta episentrum, dan tabel data gempa.

## Link Proyek

- GitHub Repository: https://github.com/l200240128/earthquake-data-platform
- Streamlit Dashboard: https://earthquake-data-platform-pawxhxxnrvupjrnktuwqcl.streamlit.app/

## Penutup

Proyek ini dibuat sebagai implementasi pengolahan data berbasis cloud dengan memanfaatkan API publik, teknologi big data, database PostgreSQL, dan dashboard interaktif.
