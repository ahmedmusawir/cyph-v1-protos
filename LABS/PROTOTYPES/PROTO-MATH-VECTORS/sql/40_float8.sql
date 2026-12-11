-- PROTO-MATH-VECTORS — float8 (binary64) DIAGNOSTIC path. Never graded.
-- A separate calculation in the documented legacy operation order (ledger Part 3;
-- VERIFY/recompute_vectors_binary64.py), on the same declared input scenario:
--   per-unit = trunc((wac / pkg / mult) * 100000) / 100000
--   rate     = round5(rate)             (brand WAC: per-unit * 0.96 first)
--   expected = round2(floor((qty * rate + fee) * 100) / 100)   if rate > 0 else 0
--   owed     = round2(expected - paid)
-- It is NOT the NUMERIC answer cast to float.
--
-- Rounding implementation: PostgreSQL has no round(double precision, n). This
-- path uses round(x * 10^n) / 10^n, where round(double precision) is the C
-- library's rint() (ties to even on the binary value). Python's round(x, 5)
-- rounds the exact decimal expansion of the double; the two can differ in rare
-- cases. The preserved Python script remains the separate historical reference.

CREATE VIEW pmv.calc_float8 AS
WITH b AS (
  SELECT c.case_id, c.calc_kind, c.assumption,
         c.qty::float8 AS qty, c.aac::float8 AS aac, c.ful::float8 AS ful,
         c.wac_package::float8 AS wac_package, c.package_size::float8 AS package_size,
         COALESCE(c.package_mult, 1)::float8 AS package_mult,
         c.supplied_rate::float8 AS supplied_rate, c.supplied_method,
         c.fee::float8 AS fee, c.paid_operand::float8 AS paid, c.uc::float8 AS uc,
         c.expected_in::float8 AS expected_in,
         (c.qty <= 0 AND c.assumption IS DISTINCT FROM 'mechanical_nonpositive_qty') AS qty_open,
         CASE
           WHEN c.ref_generic_indicator = 'Y' THEN 'generic'
           WHEN c.ref_generic_indicator = 'N' THEN 'brand'
           WHEN c.assumption = 'blank_fallback_claim_flag' AND c.claim_flag_generic THEN 'generic'
           WHEN c.assumption = 'blank_fallback_claim_flag' AND NOT c.claim_flag_generic THEN 'brand'
           WHEN c.assumption = 'blank_default_brand' THEN 'brand'
         END AS cls
  FROM pmv.fixture_case c
  WHERE c.calc_kind IN ('priced', 'owed_only')
),
w AS (
  SELECT b.*,
         CASE WHEN b.wac_package > 0 AND b.package_size > 0 AND b.package_mult > 0
              THEN trunc((b.wac_package / b.package_size / b.package_mult) * 100000::float8) / 100000::float8
         END AS f8_wac_unit
  FROM b
),
sel AS (
  SELECT w.*,
         CASE
           WHEN w.supplied_rate IS NOT NULL THEN w.supplied_rate
           WHEN w.cls = 'brand'   THEN CASE WHEN w.aac > 0 THEN w.aac ELSE w.f8_wac_unit * 0.96::float8 END
           WHEN w.cls = 'generic' THEN LEAST(CASE WHEN w.aac > 0 THEN w.aac ELSE w.f8_wac_unit END,
                                             CASE WHEN w.ful > 0 THEN w.ful END)
         END AS f8_raw_rate
  FROM w
),
r AS (
  SELECT sel.*, round(sel.f8_raw_rate * 100000::float8) / 100000::float8 AS f8_rate
  FROM sel
),
m AS (
  SELECT r.*,
         r.qty * r.f8_rate                                   AS f8_base,
         (r.qty * r.f8_rate + r.fee) * 100::float8           AS f8_scaled_pre_floor,
         round(floor((r.qty * r.f8_rate + r.fee) * 100::float8) / 100::float8 * 100::float8) / 100::float8 AS f8_ladder_expected
  FROM r
),
e AS (
  SELECT m.*,
         CASE
           WHEN m.calc_kind = 'owed_only' THEN NULL
           WHEN m.qty_open THEN NULL
           WHEN m.supplied_rate IS NULL AND m.cls IS NULL THEN NULL
           WHEN m.f8_rate IS NULL OR m.f8_rate <= 0 THEN 0::float8      -- legacy: "if rate > 0 else 0"
           WHEN m.assumption = 'uc_statute'   THEN LEAST(m.f8_ladder_expected, m.uc)
           WHEN m.assumption = 'uc_fee_on_uc' THEN LEAST(m.f8_ladder_expected, m.uc + m.fee)
           ELSE m.f8_ladder_expected
         END AS f8_expected
  FROM m
)
SELECT e.case_id,
       CASE WHEN e.calc_kind = 'priced' AND NOT e.qty_open THEN e.f8_wac_unit END          AS f8_wac_unit,
       CASE WHEN e.calc_kind = 'priced' AND NOT e.qty_open THEN e.f8_raw_rate END          AS f8_raw_rate,
       CASE WHEN e.calc_kind = 'priced' AND NOT e.qty_open THEN e.f8_rate END              AS f8_rate,
       CASE WHEN e.calc_kind = 'priced' AND NOT e.qty_open THEN e.f8_base END              AS f8_base,
       CASE WHEN e.calc_kind = 'priced' AND NOT e.qty_open THEN e.f8_scaled_pre_floor END  AS f8_scaled_pre_floor,
       e.f8_expected,
       CASE WHEN e.calc_kind = 'owed_only'
            THEN round((e.expected_in - e.paid) * 100::float8) / 100::float8
            ELSE round((e.f8_expected - e.paid) * 100::float8) / 100::float8
       END AS f8_owed
FROM e;
