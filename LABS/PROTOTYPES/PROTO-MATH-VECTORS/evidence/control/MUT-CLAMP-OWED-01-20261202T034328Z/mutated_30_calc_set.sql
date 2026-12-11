-- PROTO-MATH-VECTORS — graded path (b): set-based NUMERIC calculation query.
-- One relational statement over pmv.fixture_case. It does NOT call pmv.calc_row;
-- the only shared code is the half-to-even primitive (CONTRACT §5.0).
--
-- Deliberately different construction from the per-row function:
--   * WAC truncation uses the remainder identity (n - mod(n, d)) / d with
--     n = wac * 100000, instead of div(). The numerator is an exact multiple of
--     d, so the division is exact and cannot round across the boundary.
--   * The ladder is an unpivot of eligible candidates plus a ranked pick,
--     instead of nested IF branches.
--   * The BIN probe is a join, instead of an EXISTS inside a loop body.

CREATE VIEW pmv.calc_set AS
WITH b AS (
  SELECT c.*,
         (c.calc_kind = 'priced' AND c.qty <= 0
            AND c.assumption IS DISTINCT FROM 'mechanical_nonpositive_qty')      AS qty_open,
         CASE
           WHEN c.ref_generic_indicator = 'Y' THEN 'generic'
           WHEN c.ref_generic_indicator = 'N' THEN 'brand'
           WHEN c.assumption = 'blank_fallback_claim_flag' AND c.claim_flag_generic THEN 'generic'
           WHEN c.assumption = 'blank_fallback_claim_flag' AND NOT c.claim_flag_generic THEN 'brand'
           WHEN c.assumption = 'blank_default_brand' THEN 'brand'
         END                                                                     AS cls
  FROM pmv.fixture_case c
),
w AS (
  SELECT b.*,
         CASE WHEN b.calc_kind = 'priced' AND NOT b.qty_open AND b.wac_package > 0 AND s.d > 0
              THEN (s.n - mod(s.n, s.d)) / s.d / 100000
         END AS wac_unit_trunc
  FROM b
  CROSS JOIN LATERAL (SELECT b.wac_package * 100000                          AS n,
                             b.package_size * COALESCE(b.package_mult, 1)    AS d) s
),
candidate AS (
  SELECT w.case_id, v.label, v.rate, v.prio
  FROM w
  CROSS JOIN LATERAL (VALUES
    (COALESCE(w.supplied_method, 'SUPPLIED'), w.supplied_rate,
        w.supplied_rate > 0,                                                          0),
    ('AAC',  w.aac,
        w.supplied_rate IS NULL AND w.cls IS NOT NULL AND w.aac > 0,                  1),
    ('BWAC', w.wac_unit_trunc * 0.96,
        w.supplied_rate IS NULL AND w.cls = 'brand'
          AND NOT COALESCE(w.aac > 0, false) AND w.wac_unit_trunc IS NOT NULL,        1),
    ('GWAC', w.wac_unit_trunc,
        w.supplied_rate IS NULL AND w.cls = 'generic'
          AND NOT COALESCE(w.aac > 0, false) AND w.wac_unit_trunc IS NOT NULL,        1),
    ('FUL',  w.ful,
        w.supplied_rate IS NULL AND w.cls = 'generic' AND w.ful > 0,                  2)
  ) AS v(label, rate, eligible, prio)
  WHERE w.calc_kind = 'priced' AND NOT w.qty_open AND v.eligible
),
ranked AS (
  SELECT case_id, label, rate,
         row_number() OVER (PARTITION BY case_id ORDER BY rate, prio)   AS rn,
         count(*)     OVER (PARTITION BY case_id, rate)                 AS same_rate_n,
         string_agg(label, '=') OVER (PARTITION BY case_id, rate ORDER BY prio
                                      ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING) AS tie_labels
  FROM candidate
),
picked AS (
  SELECT case_id, rate AS raw_rate,
         CASE WHEN same_rate_n > 1 THEN 'TIE(' || tie_labels || ')' ELSE label END AS method
  FROM ranked
  WHERE rn = 1
),
priced AS (
  SELECT w.*, p.raw_rate, p.method,
         pmv.half_even(p.raw_rate, 5)                                       AS rate_rounded,
         w.qty * pmv.half_even(p.raw_rate, 5)                               AS base,
         w.qty * pmv.half_even(p.raw_rate, 5) + w.fee                       AS pre_floor,
         floor((w.qty * pmv.half_even(p.raw_rate, 5) + w.fee) * 100) / 100  AS ladder_expected
  FROM w
  LEFT JOIN picked p USING (case_id)
  WHERE w.calc_kind = 'priced'
),
priced_out AS (
  SELECT p.case_id,
         CASE
           WHEN p.qty_open                                   THEN 'OPEN_NONPOSITIVE_QTY'
           WHEN p.supplied_rate IS NULL AND p.cls IS NULL    THEN 'OPEN_BLANK_CLASSIFICATION'
           WHEN p.raw_rate IS NULL                           THEN 'TAKE_ACTION'
           ELSE 'PRICED'
         END AS status,
         p.method, p.wac_unit_trunc, p.raw_rate, p.rate_rounded, p.base, p.pre_floor,
         e.expected,
         CASE WHEN e.expected - p.paid_operand < 0 THEN 0 ELSE e.expected - p.paid_operand END /* MUTATION MUT-CLAMP-OWED-01 */ AS owed
  FROM priced p
  CROSS JOIN LATERAL (SELECT CASE p.assumption
                               WHEN 'uc_statute'   THEN LEAST(p.ladder_expected, p.uc)
                               WHEN 'uc_fee_on_uc' THEN LEAST(p.ladder_expected, p.uc + p.fee)
                               ELSE p.ladder_expected
                             END AS expected) e
),
probe AS (
  SELECT c.case_id, k.bin_key
  FROM pmv.fixture_case c
  CROSS JOIN LATERAL (SELECT CASE WHEN c.assumption = 'bin_strip_nondigits'
                                  THEN regexp_replace(c.bin, '[^0-9]', '', 'g') ELSE c.bin END AS cleaned) a
  CROSS JOIN LATERAL (SELECT CASE WHEN a.cleaned ~ '^[0-9]+$' THEN ltrim(a.cleaned, '0') ELSE a.cleaned END AS bin_key) k
  WHERE c.calc_kind = 'bin_probe'
)
SELECT case_id, status, method, wac_unit_trunc, raw_rate, rate_rounded, base, pre_floor, expected, owed
FROM priced_out
UNION ALL
SELECT c.case_id, 'SUBTRACTION_ONLY', NULL, NULL::numeric, NULL::numeric, NULL::numeric, NULL::numeric, NULL::numeric, NULL::numeric,
       c.expected_in - c.paid_operand
FROM pmv.fixture_case c WHERE c.calc_kind = 'owed_only'
UNION ALL
SELECT pr.case_id, CASE WHEN ref.bin_key IS NOT NULL THEN 'MATCH' ELSE 'NO_MATCH' END, pr.bin_key,
       NULL, NULL, NULL, NULL, NULL, NULL, NULL
FROM probe pr LEFT JOIN pmv.pbm_probe_ref ref ON ref.bin_key = pr.bin_key
UNION ALL
SELECT c.case_id, 'NOT_APPLICABLE', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL
FROM pmv.fixture_case c WHERE c.calc_kind = 'non_arithmetic';
