-- ============================================================================
-- Earthquake Data Platform - Database Quality Assurance Checks
-- File    : tests/quality_check.sql
-- Dialect : PostgreSQL (Supabase SQL Editor compatible)
-- Mode    : READ-ONLY (hanya query SELECT / WITH ... SELECT)
--
-- Catatan:
-- 1. Skrip ini TIDAK mengubah skema maupun isi database.
-- 2. Seluruh query mengacu pada struktur tabel dan aturan quality gate di
--    notebooks/earthquake_pipeline.ipynb serta app.py.
-- 3. Pada Supabase SQL Editor, jalankan setiap blok query satu per satu
--    (sorot blok lalu klik Run) agar setiap hasil pengujian dapat dilihat
--    secara terpisah.
-- 4. Jendela waktu acuan pada notebook:
--    START_TIME = 2026-12-01T00:00:00Z
--    END_TIME   = 2026-12-12T23:59:59Z
-- ============================================================================


-- ============================================================================
-- QA-01: Menghitung jumlah data pada tabel earthquake_fact
-- ============================================================================
SELECT
    'QA-01' AS test_id,
    COUNT(*) AS total_earthquake_fact
FROM public.earthquake_fact;


-- ============================================================================
-- QA-02: Menghitung jumlah data pada tabel earthquake_quarantine
-- ============================================================================
SELECT
    'QA-02' AS test_id,
    COUNT(*) AS total_earthquake_quarantine
FROM public.earthquake_quarantine;


-- ============================================================================
-- QA-03: Memeriksa duplikasi event_id
-- ============================================================================

-- QA-03a: Duplikasi event_id di dalam tabel earthquake_fact
SELECT
    'QA-03a' AS test_id,
    event_id,
    COUNT(*) AS duplicate_count
FROM public.earthquake_fact
GROUP BY event_id
HAVING COUNT(*) > 1
ORDER BY duplicate_count DESC, event_id;

-- QA-03b: Duplikasi event_id di dalam tabel earthquake_quarantine
SELECT
    'QA-03b' AS test_id,
    event_id,
    COUNT(*) AS duplicate_count
FROM public.earthquake_quarantine
GROUP BY event_id
HAVING COUNT(*) > 1
ORDER BY duplicate_count DESC, event_id;

-- QA-03c: Irisan (overlap) event_id antara earthquake_fact dan earthquake_quarantine
SELECT
    'QA-03c' AS test_id,
    f.event_id,
    q.rejection_reason
FROM public.earthquake_fact AS f
INNER JOIN public.earthquake_quarantine AS q
    ON f.event_id = q.event_id
ORDER BY f.event_id;


-- ============================================================================
-- QA-04: Memeriksa constraint PRIMARY KEY atau UNIQUE pada event_id
-- ============================================================================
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


-- ============================================================================
-- QA-05: Memeriksa validitas latitude dan longitude pada earthquake_fact
-- Aturan quality gate:
--   longitude tidak NULL dan berada pada rentang [-180, 180]
--   latitude  tidak NULL dan berada pada rentang [-90, 90]
-- ============================================================================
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


-- ============================================================================
-- QA-06: Memeriksa nilai NULL (dan string kosong) pada kolom penting
-- ============================================================================

-- QA-06a: Kolom penting dan atribut pendukung pada earthquake_fact
-- Catatan: kolom place dan alert dapat bernilai NULL secara wajar pada data USGS,
-- sehingga keduanya dipisahkan sebagai kolom informasional.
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

-- QA-06b: Kolom identitas dan alasan penolakan pada earthquake_quarantine
SELECT
    'QA-06b' AS test_id,
    COUNT(*) FILTER (
        WHERE event_id IS NULL OR BTRIM(event_id) = ''
    ) AS null_or_blank_event_id,
    COUNT(*) FILTER (
        WHERE rejection_reason IS NULL OR BTRIM(rejection_reason) = ''
    ) AS null_or_blank_rejection_reason
FROM public.earthquake_quarantine;


-- ============================================================================
-- QA-07: Memeriksa magnitude, depth_km, dan jendela waktu UTC
--        berdasarkan aturan quality gate di notebooks/earthquake_pipeline.ipynb
-- Aturan quality gate (Tahap 3.2):
--   INVALID_MAGNITUDE  : magnitude IS NULL OR magnitude < 0
--   INVALID_DEPTH      : depth_km IS NULL OR depth_km < 0
--   OUTSIDE_UTC_WINDOW : time_ms IS NULL OR time_ms < start_ms OR time_ms > end_ms
-- ============================================================================

-- QA-07a: Memeriksa tidak ada pelanggaran quality gate pada earthquake_fact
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

-- QA-07b: Distribusi rejection_reason pada earthquake_quarantine
SELECT
    'QA-07b' AS test_id,
    rejection_reason,
    COUNT(*) AS total_rows
FROM public.earthquake_quarantine
GROUP BY rejection_reason
ORDER BY total_rows DESC, rejection_reason;

-- QA-07c: Memastikan setiap baris di earthquake_quarantine memang melanggar
--         setidaknya satu aturan quality gate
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


-- ============================================================================
-- QA-08: Memeriksa konsistensi RAW = CLEAN + QUARANTINE
-- Catatan:
--   Perbandingan jumlah tabel aktual terhadap satu baris pipeline_audit
--   berlaku tepat untuk skenario satu jendela waktu (single-window).
--   Jika di kemudian hari terdapat beberapa run dengan rentang berbeda,
--   jumlah aktual mencerminkan total akumulasi pada tabel.
-- ============================================================================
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


-- ============================================================================
-- QA-09: Memeriksa konsistensi tabel pipeline_audit
-- ============================================================================

-- QA-09a: Ringkasan pemeriksaan integritas seluruh baris pipeline_audit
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

-- QA-09b: Daftar seluruh riwayat run pipeline_audit (terbaru di atas)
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
