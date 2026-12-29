# Dokumentasi Pengujian Kualitas Database (QA)

Dokumen ini memuat rencana dan acuan pengujian kualitas data (*Database Quality Assurance*) untuk repository **Earthquake Data Platform** berdasarkan struktur tabel, aturan *quality gate*, dan implementasi pada:

- `notebooks/earthquake_pipeline.ipynb` (pipeline PySpark dan *upsert* ke Supabase PostgreSQL)
- `app.py` (dashboard Streamlit yang membaca `earthquake_fact` dan `pipeline_audit`)
- `README.md` (ringkasan hasil pengolahan data acuan)
- `tests/quality_check.sql` (kumpulan query pengujian *read-only* PostgreSQL)

> **Catatan Status Pengujian:** Seluruh query pada dokumen ini belum dijalankan secara langsung terhadap database Supabase. Oleh karena itu, tidak ada hasil aktual yang diisi dan seluruh skenario berstatus **`NOT RUN`**.

---

## 1. Tujuan Pengujian

Pengujian kualitas database ini bertujuan untuk memastikan hal-hal berikut:

1. Jumlah data bersih (`earthquake_fact`) dan data karantina (`earthquake_quarantine`) sesuai dengan hasil pemrosesan pipeline.
2. Tidak terdapat duplikasi `event_id` di dalam masing-masing tabel maupun irisan data yang sama di antara keduanya.
3. Constraint `PRIMARY KEY` atau `UNIQUE` pada kolom `event_id` telah terpasang dengan benar untuk mendukung operasi `ON CONFLICT (event_id) DO UPDATE`.
4. Nilai koordinat (`latitude` dan `longitude`), magnitudo (`magnitude`), kedalaman (`depth_km`), dan waktu kejadian (`time_ms`) mematuhi aturan *quality gate* yang diterapkan di notebook PySpark.
5. Tidak terdapat nilai `NULL` atau string kosong pada kolom-kolom penting yang wajib terisi.
6. Jumlah data memenuhi persamaan konsistensi **`RAW = CLEAN + QUARANTINE`**.
7. Tabel `pipeline_audit` menyimpan catatan eksekusi pipeline secara lengkap dan konsisten.

---

## 2. Ruang Lingkup dan Aturan Quality Gate Acuan

Berdasarkan Tahap 3.2 pada `notebooks/earthquake_pipeline.ipynb`, rentang waktu acuan pipeline adalah **`2026-12-01T00:00:00Z`** sampai **`2026-12-12T23:59:59Z`**, dengan aturan penolakan sebagai berikut:

| Kode Penolakan | Aturan Validasi |
| --- | --- |
| `MISSING_ID` | `event_id` bernilai `NULL` atau string kosong setelah `trim` |
| `INVALID_LONGITUDE` | `longitude` bernilai `NULL`, `< -180`, atau `> 180` |
| `INVALID_LATITUDE` | `latitude` bernilai `NULL`, `< -90`, atau `> 90` |
| `INVALID_MAGNITUDE` | `magnitude` bernilai `NULL` atau `< 0` |
| `INVALID_DEPTH` | `depth_km` bernilai `NULL` atau `< 0` |
| `OUTSIDE_UTC_WINDOW` | `time_ms` bernilai `NULL`, `< start_ms`, atau `> end_ms` |

Angka acuan yang tercatat pada output `notebooks/earthquake_pipeline.ipynb` dan `README.md` (digunakan sebagai ekspektasi, bukan hasil uji database):

- Data mentah (*raw*): **4.785** baris
- Data bersih (*clean*): **4.565** baris
- Data karantina (*quarantine*): **220** baris (`INVALID_MAGNITUDE`: 126, `INVALID_DEPTH`: 78, `INVALID_MAGNITUDE; INVALID_DEPTH`: 16)
- `execution_duration_sec` pada audit saat ini dikirim sebagai `None` (`NULL`) oleh notebook.

---

## 3. Ringkasan Status Skenario Pengujian

| ID | Skenario Pengujian | Status |
| --- | --- | --- |
| QA-01 | Menghitung jumlah data `earthquake_fact` | `NOT RUN` |
| QA-02 | Menghitung jumlah data `earthquake_quarantine` | `NOT RUN` |
| QA-03a | Duplikasi `event_id` pada `earthquake_fact` | `NOT RUN` |
| QA-03b | Duplikasi `event_id` pada `earthquake_quarantine` | `NOT RUN` |
| QA-03c | Irisan `event_id` antara `earthquake_fact` dan `earthquake_quarantine` | `NOT RUN` |
| QA-04 | Constraint `PRIMARY KEY` atau `UNIQUE` pada `event_id` | `NOT RUN` |
| QA-05 | Validitas `latitude` dan `longitude` pada `earthquake_fact` | `NOT RUN` |
| QA-06a | Nilai `NULL`/kosong pada kolom penting `earthquake_fact` | `NOT RUN` |
| QA-06b | Nilai `NULL`/kosong pada `earthquake_quarantine` | `NOT RUN` |
| QA-07a | Pelanggaran `magnitude`, `depth_km`, dan jendela waktu UTC di `earthquake_fact` | `NOT RUN` |
| QA-07b | Distribusi `rejection_reason` di `earthquake_quarantine` | `NOT RUN` |
| QA-07c | Validasi tidak ada data valid yang salah masuk ke `earthquake_quarantine` | `NOT RUN` |
| QA-08 | Konsistensi `RAW = CLEAN + QUARANTINE` | `NOT RUN` |
| QA-09a | Integritas seluruh baris `pipeline_audit` | `NOT RUN` |
| QA-09b | Pemeriksaan detail riwayat run `pipeline_audit` | `NOT RUN` |

---

## 4. Rincian Skenario Pengujian

Semua query berikut bersifat *read-only* (`SELECT` / `WITH ... SELECT`) dan identik dengan isi file `tests/quality_check.sql`.

### QA-01: Menghitung Jumlah Data `earthquake_fact`

- **Skenario:** Menghitung total baris data gempa bersih yang tersimpan pada tabel `public.earthquake_fact`.
- **Query SQL:**

```sql
SELECT
    'QA-01' AS test_id,
    COUNT(*) AS total_earthquake_fact
FROM public.earthquake_fact;
```

- **Hasil yang Diharapkan:** `total_earthquake_fact` sesuai dengan jumlah data bersih dari output pipeline (`4565` untuk jendela acuan `2026-12-01` s.d. `2026-12-12`).
- **Hasil Aktual:** *(Belum dijalankan)*
- **Status:** `NOT RUN`

---

### QA-02: Menghitung Jumlah Data `earthquake_quarantine`

- **Skenario:** Menghitung total baris data gempa yang ditolak oleh *quality gate* dan tersimpan pada tabel `public.earthquake_quarantine`.
- **Query SQL:**

```sql
SELECT
    'QA-02' AS test_id,
    COUNT(*) AS total_earthquake_quarantine
FROM public.earthquake_quarantine;
```

- **Hasil yang Diharapkan:** `total_earthquake_quarantine` sesuai dengan jumlah data karantina dari output pipeline (`220` untuk jendela acuan `2026-12-01` s.d. `2026-12-12`).
- **Hasil Aktual:** *(Belum dijalankan)*
- **Status:** `NOT RUN`

---

### QA-03: Memeriksa Duplikasi `event_id`

#### QA-03a: Duplikasi di Dalam `earthquake_fact`

- **Skenario:** Memeriksa apakah ada `event_id` yang muncul lebih dari satu kali pada `public.earthquake_fact`.
- **Query SQL:**

```sql
SELECT
    'QA-03a' AS test_id,
    event_id,
    COUNT(*) AS duplicate_count
FROM public.earthquake_fact
GROUP BY event_id
HAVING COUNT(*) > 1
ORDER BY duplicate_count DESC, event_id;
```

- **Hasil yang Diharapkan:** Mengembalikan **0 baris** (tidak ada duplikasi `event_id`).
- **Hasil Aktual:** *(Belum dijalankan)*
- **Status:** `NOT RUN`

#### QA-03b: Duplikasi di Dalam `earthquake_quarantine`

- **Skenario:** Memeriksa apakah ada `event_id` yang muncul lebih dari satu kali pada `public.earthquake_quarantine`.
- **Query SQL:**

```sql
SELECT
    'QA-03b' AS test_id,
    event_id,
    COUNT(*) AS duplicate_count
FROM public.earthquake_quarantine
GROUP BY event_id
HAVING COUNT(*) > 1
ORDER BY duplicate_count DESC, event_id;
```

- **Hasil yang Diharapkan:** Mengembalikan **0 baris** (tidak ada duplikasi `event_id`).
- **Hasil Aktual:** *(Belum dijalankan)*
- **Status:** `NOT RUN`

#### QA-03c: Irisan `event_id` antara `earthquake_fact` dan `earthquake_quarantine`

- **Skenario:** Memastikan tidak ada satu `event_id` yang secara bersamaan berada di tabel data bersih dan tabel karantina.
- **Query SQL:**

```sql
SELECT
    'QA-03c' AS test_id,
    f.event_id,
    q.rejection_reason
FROM public.earthquake_fact AS f
INNER JOIN public.earthquake_quarantine AS q
    ON f.event_id = q.event_id
ORDER BY f.event_id;
```

- **Hasil yang Diharapkan:** Mengembalikan **0 baris** (setiap kejadian gempa hanya berada pada salah satu tabel).
- **Hasil Aktual:** *(Belum dijalankan)*
- **Status:** `NOT RUN`

---

### QA-04: Memeriksa Constraint `PRIMARY KEY` atau `UNIQUE` pada `event_id`

- **Skenario:** Memeriksa metadata katalog PostgreSQL (`pg_constraint`) untuk memastikan tabel `earthquake_fact` dan `earthquake_quarantine` memiliki constraint `PRIMARY KEY` atau `UNIQUE` tunggal pada kolom `event_id`.
- **Query SQL:**

```sql
WITH table_constraints AS (
    SELECT
        n.nspname AS table_schema,
        cls.relname AS table_name,
        c.conname AS constraint_name,
        CASE c.contype
            WHEN 'p' THEN 'PRIMARY KEY'
            WHEN 'u' THEN 'UNIQUE'
        END AS constraint_type,
        array_agg(a.attname ORDER BY k.ord) AS constraint_columns
    FROM pg_constraint AS c
    INNER JOIN pg_class AS cls
        ON cls.oid = c.conrelid
    INNER JOIN pg_namespace AS n
        ON n.oid = cls.relnamespace
    INNER JOIN LATERAL unnest(c.conkey) WITH ORDINALITY AS k(attnum, ord)
        ON TRUE
    INNER JOIN pg_attribute AS a
        ON a.attrelid = cls.oid
       AND a.attnum = k.attnum
    WHERE n.nspname = 'public'
      AND cls.relname IN ('earthquake_fact', 'earthquake_quarantine')
      AND c.contype IN ('p', 'u')
    GROUP BY
        n.nspname,
        cls.relname,
        c.conname,
        c.contype
)
SELECT
    'QA-04' AS test_id,
    t.table_name,
    tc.constraint_name,
    tc.constraint_type,
    array_to_string(tc.constraint_columns, ', ') AS constraint_columns,
    COALESCE('event_id' = ANY(tc.constraint_columns), FALSE) AS covers_event_id,
    COALESCE(tc.constraint_columns = ARRAY['event_id']::name[], FALSE) AS is_single_event_id_key
FROM (
    VALUES ('earthquake_fact'), ('earthquake_quarantine')
) AS t(table_name)
LEFT JOIN table_constraints AS tc
    ON tc.table_name = t.table_name
ORDER BY t.table_name, tc.constraint_type, tc.constraint_name;
```

- **Hasil yang Diharapkan:** Kedua tabel (`earthquake_fact` dan `earthquake_quarantine`) masing-masing memiliki minimal satu baris constraint bertipe `PRIMARY KEY` atau `UNIQUE` dengan `covers_event_id = true` dan `is_single_event_id_key = true`.
- **Hasil Aktual:** *(Belum dijalankan)*
- **Status:** `NOT RUN`

---

### QA-05: Memeriksa Validitas `latitude` dan `longitude`

- **Skenario:** Memastikan seluruh data pada `public.earthquake_fact` memiliki nilai koordinat yang valid (`longitude` di `[-180, 180]`, `latitude` di `[-90, 90]`, dan tidak `NULL`).
- **Query SQL:**

```sql
SELECT
    'QA-05' AS test_id,
    COUNT(*) FILTER (
        WHERE longitude IS NULL
           OR longitude < -180
           OR longitude > 180
    ) AS invalid_longitude_count,
    COUNT(*) FILTER (
        WHERE latitude IS NULL
           OR latitude < -90
           OR latitude > 90
    ) AS invalid_latitude_count,
    COUNT(*) FILTER (
        WHERE longitude IS NULL
           OR longitude < -180
           OR longitude > 180
           OR latitude IS NULL
           OR latitude < -90
           OR latitude > 90
    ) AS total_invalid_coordinate_rows
FROM public.earthquake_fact;
```

- **Hasil yang Diharapkan:** `invalid_longitude_count = 0`, `invalid_latitude_count = 0`, dan `total_invalid_coordinate_rows = 0`.
- **Hasil Aktual:** *(Belum dijalankan)*
- **Status:** `NOT RUN`

---

### QA-06: Memeriksa Nilai `NULL` pada Kolom Penting

#### QA-06a: Kolom Penting pada `earthquake_fact`

- **Skenario:** Menghitung nilai `NULL` (dan string kosong untuk kolom teks wajib) pada `public.earthquake_fact`. Kolom `place`, `alert`, `tsunami`, `significance`, dan `event_type` ditampilkan dengan awalan `info_` sebagai informasi tambahan karena sebagian atribut tersebut (seperti `place` dan `alert`) memang dapat bernilai `NULL` pada data asli USGS.
- **Query SQL:**

```sql
SELECT
    'QA-06a' AS test_id,
    COUNT(*) FILTER (
        WHERE event_id IS NULL OR BTRIM(event_id) = ''
    ) AS null_or_blank_event_id,
    COUNT(*) FILTER (WHERE magnitude IS NULL) AS null_magnitude,
    COUNT(*) FILTER (WHERE time_ms IS NULL) AS null_time_ms,
    COUNT(*) FILTER (WHERE longitude IS NULL) AS null_longitude,
    COUNT(*) FILTER (WHERE latitude IS NULL) AS null_latitude,
    COUNT(*) FILTER (WHERE depth_km IS NULL) AS null_depth_km,
    COUNT(*) FILTER (WHERE event_time_utc IS NULL) AS null_event_time_utc,
    COUNT(*) FILTER (WHERE event_date_utc IS NULL) AS null_event_date_utc,
    COUNT(*) FILTER (
        WHERE magnitude_category IS NULL OR BTRIM(magnitude_category) = ''
    ) AS null_or_blank_magnitude_category,
    COUNT(*) FILTER (
        WHERE depth_category IS NULL OR BTRIM(depth_category) = ''
    ) AS null_or_blank_depth_category,
    COUNT(*) FILTER (
        WHERE region IS NULL OR BTRIM(region) = ''
    ) AS null_or_blank_region,
    COUNT(*) FILTER (WHERE place IS NULL) AS info_null_place,
    COUNT(*) FILTER (WHERE alert IS NULL) AS info_null_alert,
    COUNT(*) FILTER (WHERE tsunami IS NULL) AS info_null_tsunami,
    COUNT(*) FILTER (WHERE significance IS NULL) AS info_null_significance,
    COUNT(*) FILTER (WHERE event_type IS NULL) AS info_null_event_type
FROM public.earthquake_fact;
```

- **Hasil yang Diharapkan:** Seluruh kolom wajib (tanpa awalan `info_`) bernilai **`0`**. Kolom berawalan `info_` dicatat untuk pemantauan kelengkapan data.
- **Hasil Aktual:** *(Belum dijalankan)*
- **Status:** `NOT RUN`

#### QA-06b: Kolom Identitas dan Alasan Penolakan pada `earthquake_quarantine`

- **Skenario:** Memastikan setiap baris karantina memiliki `event_id` dan `rejection_reason` yang tidak `NULL` dan tidak kosong.
- **Query SQL:**

```sql
SELECT
    'QA-06b' AS test_id,
    COUNT(*) FILTER (
        WHERE event_id IS NULL OR BTRIM(event_id) = ''
    ) AS null_or_blank_event_id,
    COUNT(*) FILTER (
        WHERE rejection_reason IS NULL OR BTRIM(rejection_reason) = ''
    ) AS null_or_blank_rejection_reason
FROM public.earthquake_quarantine;
```

- **Hasil yang Diharapkan:** `null_or_blank_event_id = 0` dan `null_or_blank_rejection_reason = 0`.
- **Hasil Aktual:** *(Belum dijalankan)*
- **Status:** `NOT RUN`

---

### QA-07: Memeriksa Magnitudo, Kedalaman, dan Jendela Waktu UTC (Quality Gate)

#### QA-07a: Validasi Aturan Quality Gate pada `earthquake_fact`

- **Skenario:** Memastikan tidak ada baris pada `public.earthquake_fact` yang memiliki `magnitude` bernilai `NULL` atau `< 0`, `depth_km` bernilai `NULL` atau `< 0`, maupun `time_ms` di luar jendela waktu UTC dari run terbaru pada `pipeline_audit`.
- **Query SQL:**

```sql
WITH latest_audit AS (
    SELECT
        window_start_utc,
        window_end_utc,
        (EXTRACT(EPOCH FROM window_start_utc) * 1000)::numeric AS start_ms,
        (EXTRACT(EPOCH FROM window_end_utc) * 1000)::numeric AS end_ms
    FROM public.pipeline_audit
    ORDER BY created_at DESC
    LIMIT 1
)
SELECT
    'QA-07a' AS test_id,
    COUNT(*) FILTER (WHERE f.magnitude IS NULL) AS null_magnitude_count,
    COUNT(*) FILTER (WHERE f.magnitude < 0) AS negative_magnitude_count,
    COUNT(*) FILTER (WHERE f.depth_km IS NULL) AS null_depth_count,
    COUNT(*) FILTER (WHERE f.depth_km < 0) AS negative_depth_count,
    COUNT(*) FILTER (
        WHERE f.time_ms IS NULL
           OR (a.start_ms IS NOT NULL AND f.time_ms::numeric < a.start_ms)
           OR (a.end_ms IS NOT NULL AND f.time_ms::numeric > a.end_ms)
    ) AS outside_latest_utc_window_count,
    MIN(f.magnitude) AS min_magnitude,
    MAX(f.magnitude) AS max_magnitude,
    MIN(f.depth_km) AS min_depth_km,
    MAX(f.depth_km) AS max_depth_km,
    a.window_start_utc AS audit_window_start_utc,
    a.window_end_utc AS audit_window_end_utc
FROM public.earthquake_fact AS f
LEFT JOIN latest_audit AS a
    ON TRUE
GROUP BY
    a.window_start_utc,
    a.window_end_utc,
    a.start_ms,
    a.end_ms;
```

- **Hasil yang Diharapkan:** `null_magnitude_count = 0`, `negative_magnitude_count = 0`, `null_depth_count = 0`, `negative_depth_count = 0`, dan `outside_latest_utc_window_count = 0` (untuk skenario satu jendela waktu). Nilai `min_magnitude >= 0` dan `min_depth_km >= 0`.
- **Hasil Aktual:** *(Belum dijalankan)*
- **Status:** `NOT RUN`

#### QA-07b: Distribusi `rejection_reason` pada `earthquake_quarantine`

- **Skenario:** Meninjau komposisi alasan penolakan data pada tabel `public.earthquake_quarantine`.
- **Query SQL:**

```sql
SELECT
    'QA-07b' AS test_id,
    rejection_reason,
    COUNT(*) AS total_rows
FROM public.earthquake_quarantine
GROUP BY rejection_reason
ORDER BY total_rows DESC, rejection_reason;
```

- **Hasil yang Diharapkan:** Untuk jendela acuan notebook:
  - `INVALID_MAGNITUDE`: `126`
  - `INVALID_DEPTH`: `78`
  - `INVALID_MAGNITUDE; INVALID_DEPTH`: `16`
- **Hasil Aktual:** *(Belum dijalankan)*
- **Status:** `NOT RUN`

#### QA-07c: Validasi Tidak Ada Data Valid yang Salah Masuk Karantina

- **Skenario:** Memastikan setiap baris di `public.earthquake_quarantine` benar-benar melanggar setidaknya satu aturan *quality gate*.
- **Query SQL:**

```sql
WITH latest_audit AS (
    SELECT
        (EXTRACT(EPOCH FROM window_start_utc) * 1000)::numeric AS start_ms,
        (EXTRACT(EPOCH FROM window_end_utc) * 1000)::numeric AS end_ms
    FROM public.pipeline_audit
    ORDER BY created_at DESC
    LIMIT 1
)
SELECT
    'QA-07c' AS test_id,
    COUNT(*) AS falsely_quarantined_count
FROM public.earthquake_quarantine AS q
LEFT JOIN latest_audit AS a
    ON TRUE
WHERE NOT (
    q.event_id IS NULL
    OR BTRIM(q.event_id) = ''
    OR q.longitude IS NULL
    OR q.longitude < -180
    OR q.longitude > 180
    OR q.latitude IS NULL
    OR q.latitude < -90
    OR q.latitude > 90
    OR q.magnitude IS NULL
    OR q.magnitude < 0
    OR q.depth_km IS NULL
    OR q.depth_km < 0
    OR q.time_ms IS NULL
    OR (a.start_ms IS NOT NULL AND q.time_ms::numeric < a.start_ms)
    OR (a.end_ms IS NOT NULL AND q.time_ms::numeric > a.end_ms)
);
```

- **Hasil yang Diharapkan:** `falsely_quarantined_count = 0`.
- **Hasil Aktual:** *(Belum dijalankan)*
- **Status:** `NOT RUN`

---

### QA-08: Memeriksa Konsistensi `RAW = CLEAN + QUARANTINE`

- **Skenario:** Membandingkan jumlah aktual baris `earthquake_fact` dan `earthquake_quarantine` dengan nilai `raw_count`, `clean_count`, dan `rejected_count` pada run terbaru di `public.pipeline_audit`.
- **Catatan:** Perbandingan antara jumlah tabel aktual dan satu baris `pipeline_audit` berlaku tepat untuk skenario satu jendela waktu (*single-window*). Jika kelak pipeline dijalankan berulang untuk rentang waktu berbeda dan datanya digabung ke tabel yang sama, maka jumlah aktual mencerminkan akumulasi seluruh data.
- **Query SQL:**

```sql
WITH table_counts AS (
    SELECT
        (SELECT COUNT(*) FROM public.earthquake_fact) AS actual_clean_count,
        (SELECT COUNT(*) FROM public.earthquake_quarantine) AS actual_quarantine_count
),
latest_audit AS (
    SELECT
        run_id,
        window_start_utc,
        window_end_utc,
        raw_count,
        clean_count,
        rejected_count,
        status,
        created_at
    FROM public.pipeline_audit
    ORDER BY created_at DESC
    LIMIT 1
)
SELECT
    'QA-08' AS test_id,
    a.run_id,
    a.raw_count AS audit_raw_count,
    a.clean_count AS audit_clean_count,
    a.rejected_count AS audit_rejected_count,
    (a.clean_count + a.rejected_count) AS audit_clean_plus_rejected,
    c.actual_clean_count,
    c.actual_quarantine_count,
    (c.actual_clean_count + c.actual_quarantine_count) AS actual_total_rows,
    (a.raw_count = a.clean_count + a.rejected_count) AS is_audit_formula_valid,
    (a.clean_count = c.actual_clean_count) AS is_clean_count_matched,
    (a.rejected_count = c.actual_quarantine_count) AS is_quarantine_count_matched,
    (a.raw_count = c.actual_clean_count + c.actual_quarantine_count) AS is_raw_matched_to_tables
FROM table_counts AS c
LEFT JOIN latest_audit AS a
    ON TRUE;
```

- **Hasil yang Diharapkan:** Keempat flag boolean bernilai **`true`**. Untuk jendela acuan notebook: `audit_raw_count = 4785`, `audit_clean_count = 4565`, `audit_rejected_count = 220`, `actual_clean_count = 4565`, `actual_quarantine_count = 220`, dan `actual_total_rows = 4785`.
- **Hasil Aktual:** *(Belum dijalankan)*
- **Status:** `NOT RUN`

---

### QA-09: Memeriksa Konsistensi `pipeline_audit`

#### QA-09a: Ringkasan Integritas Tabel `pipeline_audit`

- **Skenario:** Memeriksa seluruh baris pada `public.pipeline_audit` terkait keunikan `run_id`, validitas rentang waktu, nilai hitungan non-negatif, kesesuaian `raw_count = clean_count + rejected_count`, durasi eksekusi, `status`, dan `created_at`.
- **Query SQL:**

```sql
SELECT
    'QA-09a' AS test_id,
    COUNT(*) AS total_audit_runs,
    COUNT(DISTINCT run_id) AS distinct_run_ids,
    COUNT(*) - COUNT(DISTINCT run_id) AS duplicate_run_id_count,
    COUNT(*) FILTER (
        WHERE run_id IS NULL OR BTRIM(run_id::text) = ''
    ) AS null_or_blank_run_id,
    COUNT(*) FILTER (
        WHERE window_start_utc IS NULL
           OR window_end_utc IS NULL
           OR window_start_utc > window_end_utc
    ) AS invalid_time_window_count,
    COUNT(*) FILTER (
        WHERE raw_count IS NULL OR raw_count < 0
           OR clean_count IS NULL OR clean_count < 0
           OR rejected_count IS NULL OR rejected_count < 0
    ) AS invalid_count_value_rows,
    COUNT(*) FILTER (
        WHERE raw_count IS DISTINCT FROM (clean_count + rejected_count)
    ) AS inconsistent_raw_sum_rows,
    COUNT(*) FILTER (
        WHERE execution_duration_sec IS NOT NULL
          AND execution_duration_sec < 0
    ) AS negative_duration_rows,
    COUNT(*) FILTER (
        WHERE execution_duration_sec IS NULL
    ) AS info_null_duration_rows,
    COUNT(*) FILTER (
        WHERE status IS NULL OR BTRIM(status) = ''
    ) AS null_or_blank_status,
    COUNT(*) FILTER (WHERE created_at IS NULL) AS null_created_at
FROM public.pipeline_audit;
```

- **Hasil yang Diharapkan:** `total_audit_runs >= 1`, dan seluruh kolom pemeriksaan anomali bernilai **`0`**. Kolom `info_null_duration_rows` dapat bernilai `>= 1` karena notebook saat ini belum mencatat `execution_duration_sec`.
- **Hasil Aktual:** *(Belum dijalankan)*
- **Status:** `NOT RUN`

#### QA-09b: Riwayat Lengkap Run `pipeline_audit`

- **Skenario:** Menampilkan seluruh riwayat eksekusi pipeline secara kronologis terbalik (terbaru di atas) beserta selisih `raw_count - (clean_count + rejected_count)`.
- **Query SQL:**

```sql
SELECT
    'QA-09b' AS test_id,
    run_id,
    window_start_utc,
    window_end_utc,
    raw_count,
    clean_count,
    rejected_count,
    (raw_count - (clean_count + rejected_count)) AS raw_diff,
    execution_duration_sec,
    status,
    created_at
FROM public.pipeline_audit
ORDER BY created_at DESC;
```

- **Hasil yang Diharapkan:** Minimal terdapat satu baris dengan `raw_diff = 0` dan `status = 'SUCCESS'` (sesuai log eksekusi pipeline di notebook).
- **Hasil Aktual:** *(Belum dijalankan)*
- **Status:** `NOT RUN`

---

## 5. Panduan Menjalankan Pengujian melalui Supabase SQL Editor

1. Masuk ke dashboard **Supabase** dan pilih proyek database `earthquake-data-platform`.
2. Pada panel navigasi sebelah kiri, buka menu **SQL Editor**.
3. Klik **New query** untuk membuka lembar kerja query baru.
4. Buka file `tests/quality_check.sql` dari repository lokal, lalu salin isinya ke dalam SQL Editor.
5. Karena Supabase SQL Editor umumnya hanya menampilkan hasil dari query terakhir saat dijalankan sekaligus, **sorot satu blok query** (misalnya mulai dari `QA-01`, lalu `QA-02`, dan seterusnya), kemudian klik tombol **Run**.
6. Pastikan tidak ada pernyataan yang mengubah data; seluruh query pada skrip ini hanya menggunakan `SELECT` / `WITH ... SELECT`.
7. Catat hasil aktual setiap query ke bagian **Hasil Aktual** pada dokumen ini.
8. Perbarui kolom **Status** menjadi:
   - **`PASS`**: hasil aktual sesuai dengan hasil yang diharapkan.
   - **`FAIL`**: hasil aktual menyimpang dari hasil yang diharapkan (sertakan catatan penyebab atau temuan).
   - **`NOT RUN`**: query belum sempat dijalankan.
9. Jangan menyalin atau menyimpan kredensial database, *connection string*, maupun *password* ke dalam repository.

---

## 6. Kesimpulan

Kerangka pengujian kualitas database untuk `earthquake-data-platform` telah disusun dalam `tests/quality_check.sql` dan didokumentasikan pada `docs/QA.md`. Cakupan pengujian meliputi validasi jumlah baris, duplikasi dan irisan `event_id`, keberadaan constraint `PRIMARY KEY`/`UNIQUE`, validitas koordinat, pemeriksaan nilai `NULL`, kepatuhan terhadap aturan *quality gate*, konsistensi `RAW = CLEAN + QUARANTINE`, serta integritas `pipeline_audit`.

Karena pengujian **belum dijalankan terhadap database Supabase**, seluruh skenario saat ini berstatus **`NOT RUN`** dan belum ada kesimpulan `PASS`/`FAIL` yang dapat dinyatakan. Setelah seluruh query dijalankan melalui Supabase SQL Editor, dokumen ini perlu diperbarui dengan hasil aktual dan status akhir masing-masing skenario.
