-- PROTO-MATH-VECTORS — grading, agreement, integrity checks and exports.
-- One read-only session: everything it creates is a TEMP table.
-- psql variables: outdir, mode ('normal' | 'control'); in control mode also
-- ctl_id, ctl_case, ctl_field, ctl_value (one overridden expected value).
\set ON_ERROR_STOP on
SET extra_float_digits = 1;      -- shortest round-trip text for float8 (PostgreSQL 12+ default)

-- Effective expectations for THIS session. The canonical table is never written.
CREATE TEMP TABLE expect_eff AS SELECT * FROM pmv.fixture_expect;
\if :is_control
UPDATE expect_eff SET expected_value = :'ctl_value'
 WHERE case_id = :'ctl_case' AND field = :'ctl_field' AND grade_mode = 'GRADED';
\endif

CREATE TEMP TABLE out_row AS SELECT * FROM pmv.calc_row_all;
CREATE TEMP TABLE out_set AS SELECT * FROM pmv.calc_set;
CREATE TEMP TABLE out_f8  AS SELECT * FROM pmv.calc_float8;

-- Long form: one row per (path, case, field).
CREATE TEMP TABLE out_long AS
SELECT 'row' AS path, o.case_id, v.field, v.is_num, v.txt, v.num
FROM out_row o CROSS JOIN LATERAL (VALUES
  ('status', false, o.status, NULL::numeric), ('method', false, o.method, NULL),
  ('wac_unit_trunc', true, NULL, o.wac_unit_trunc), ('raw_rate', true, NULL, o.raw_rate),
  ('rate_rounded', true, NULL, o.rate_rounded), ('base', true, NULL, o.base),
  ('pre_floor', true, NULL, o.pre_floor), ('expected', true, NULL, o.expected), ('owed', true, NULL, o.owed)
) v(field, is_num, txt, num)
UNION ALL
SELECT 'set', o.case_id, v.field, v.is_num, v.txt, v.num
FROM out_set o CROSS JOIN LATERAL (VALUES
  ('status', false, o.status, NULL::numeric), ('method', false, o.method, NULL),
  ('wac_unit_trunc', true, NULL, o.wac_unit_trunc), ('raw_rate', true, NULL, o.raw_rate),
  ('rate_rounded', true, NULL, o.rate_rounded), ('base', true, NULL, o.base),
  ('pre_floor', true, NULL, o.pre_floor), ('expected', true, NULL, o.expected), ('owed', true, NULL, o.owed)
) v(field, is_num, txt, num);

-- Field-level grading of both paths against the same expectations.
CREATE TEMP TABLE r_field AS
SELECT e.case_id, c.vector_id, c.origin, e.field, e.grade_mode, e.expected_value,
       COALESCE(r.txt, trim_scale(r.num)::text) AS row_value,
       COALESCE(s.txt, trim_scale(s.num)::text) AS set_value,
       g.row_verdict, g.set_verdict,
       CASE WHEN e.grade_mode = 'OBSERVED' AND e.expected_value IS NOT NULL
            THEN CASE WHEN g.row_match AND g.set_match THEN 'equals reference'
                      ELSE 'differs from reference' END END AS observed_vs_reference,
       e.open_dependency, e.source_ref
FROM expect_eff e
JOIN pmv.fixture_case c USING (case_id)
LEFT JOIN out_long r ON r.path = 'row' AND r.case_id = e.case_id AND r.field = e.field
LEFT JOIN out_long s ON s.path = 'set' AND s.case_id = e.case_id AND s.field = e.field
CROSS JOIN LATERAL (
  SELECT CASE WHEN e.field IN ('status','method') THEN COALESCE(r.txt = e.expected_value, false)
              ELSE COALESCE(r.num = e.expected_value::numeric, false) END AS row_match,
         CASE WHEN e.field IN ('status','method') THEN COALESCE(s.txt = e.expected_value, false)
              ELSE COALESCE(s.num = e.expected_value::numeric, false) END AS set_match
) m
CROSS JOIN LATERAL (
  SELECT m.row_match, m.set_match,
         CASE e.grade_mode WHEN 'GRADED' THEN CASE WHEN m.row_match THEN 'PASS' ELSE 'FAIL' END
                           ELSE e.grade_mode END AS row_verdict,
         CASE e.grade_mode WHEN 'GRADED' THEN CASE WHEN m.set_match THEN 'PASS' ELSE 'FAIL' END
                           ELSE e.grade_mode END AS set_verdict
) g;

-- Row-wise versus set-based agreement, every case, every output field, NULL-safe.
CREATE TEMP TABLE r_agree AS
SELECT COALESCE(r.case_id, s.case_id) AS case_id, COALESCE(r.field, s.field) AS field,
       COALESCE(r.txt, trim_scale(r.num)::text) AS row_value,
       COALESCE(s.txt, trim_scale(s.num)::text) AS set_value,
       (r.case_id IS NOT NULL AND s.case_id IS NOT NULL
        AND r.txt IS NOT DISTINCT FROM s.txt AND r.num IS NOT DISTINCT FROM s.num) AS agrees,
       CASE WHEN r.case_id IS NULL THEN 'missing from row-wise'
            WHEN s.case_id IS NULL THEN 'missing from set-based' END AS presence
FROM (SELECT * FROM out_long WHERE path = 'row') r
FULL JOIN (SELECT * FROM out_long WHERE path = 'set') s USING (case_id, field);

-- Half-to-even helper controls (graded as helper tests, counted separately).
CREATE TEMP TABLE r_helper AS
SELECT h.control_id, h.kind, h.input, h.expected,
       pmv.half_even(h.input, 5) AS half_even_result,
       CASE WHEN pmv.half_even(h.input, 5) = h.expected THEN 'PASS' ELSE 'FAIL' END AS verdict,
       round(h.input, 5) AS builtin_round_result,     -- diagnostic: ties away from zero
       CASE WHEN round(h.input, 5) = h.expected THEN 'same' ELSE 'DIFFERS (built-in round is not half-to-even)' END AS builtin_round_note,
       h.source_ref
FROM pmv.half_even_control h;

-- Independent scaled-integer quotient/remainder cross-check of WAC truncation.
CREATE TEMP TABLE r_wac AS
SELECT c.case_id, c.wac_package, d.denom, q.quotient, (c.wac_package * 100000 - q.quotient * d.denom) AS remainder,
       r.wac_unit_trunc AS row_value, s.wac_unit_trunc AS set_value,
       (q.quotient * d.denom <= c.wac_package * 100000
        AND c.wac_package * 100000 < (q.quotient + 1) * d.denom
        AND q.quotient = floor(q.quotient)
        AND r.wac_unit_trunc * 100000 = q.quotient
        AND s.wac_unit_trunc * 100000 = q.quotient) AS ok
FROM pmv.fixture_case c
JOIN out_row r USING (case_id) JOIN out_set s USING (case_id)
CROSS JOIN LATERAL (SELECT c.package_size * COALESCE(c.package_mult, 1) AS denom) d
CROSS JOIN LATERAL (SELECT r.wac_unit_trunc * 100000 AS quotient) q
WHERE r.wac_unit_trunc IS NOT NULL OR s.wac_unit_trunc IS NOT NULL;

-- Integrity / structural checks.
CREATE TEMP TABLE r_integrity (check_id text, verdict text, detail text);
INSERT INTO r_integrity
SELECT 'COVERAGE-ROW', CASE WHEN a = b AND miss = 0 AND extra = 0 THEN 'PASS' ELSE 'FAIL' END,
       format('fixture cases %s; row-wise rows %s; missing %s; extra %s', a, b, miss, extra)
FROM (SELECT (SELECT count(*) FROM pmv.fixture_case) a, (SELECT count(*) FROM out_row) b,
             (SELECT count(*) FROM pmv.fixture_case c WHERE NOT EXISTS (SELECT 1 FROM out_row o WHERE o.case_id = c.case_id)) miss,
             (SELECT count(*) FROM out_row o WHERE NOT EXISTS (SELECT 1 FROM pmv.fixture_case c WHERE c.case_id = o.case_id)) extra) x;
INSERT INTO r_integrity
SELECT 'COVERAGE-SET', CASE WHEN a = b AND miss = 0 AND extra = 0 THEN 'PASS' ELSE 'FAIL' END,
       format('fixture cases %s; set-based rows %s; missing %s; extra %s', a, b, miss, extra)
FROM (SELECT (SELECT count(*) FROM pmv.fixture_case) a, (SELECT count(*) FROM out_set) b,
             (SELECT count(*) FROM pmv.fixture_case c WHERE NOT EXISTS (SELECT 1 FROM out_set o WHERE o.case_id = c.case_id)) miss,
             (SELECT count(*) FROM out_set o WHERE NOT EXISTS (SELECT 1 FROM pmv.fixture_case c WHERE c.case_id = o.case_id)) extra) x;
INSERT INTO r_integrity
SELECT 'NONEMPTY', CASE WHEN n > 0 THEN 'PASS' ELSE 'FAIL' END, format('%s fixture cases loaded', n)
FROM (SELECT count(*) n FROM pmv.fixture_case) x;
INSERT INTO r_integrity
SELECT 'UNIQUE-IDS', CASE WHEN dr = 0 AND ds = 0 THEN 'PASS' ELSE 'FAIL' END,
       format('duplicate IDs: row-wise %s; set-based %s (fixture IDs are a primary key)', dr, ds)
FROM (SELECT (SELECT count(*) FROM (SELECT case_id FROM out_row GROUP BY 1 HAVING count(*) > 1) d) dr,
             (SELECT count(*) FROM (SELECT case_id FROM out_set GROUP BY 1 HAVING count(*) > 1) d) ds) x;
INSERT INTO r_integrity
SELECT 'PATH-AGREEMENT', CASE WHEN bad = 0 AND n > 0 THEN 'PASS' ELSE 'FAIL' END,
       format('%s case-field comparisons; %s disagreements (NULL-safe)', n, bad)
FROM (SELECT count(*) n, count(*) FILTER (WHERE NOT agrees) bad FROM r_agree) x;
INSERT INTO r_integrity
SELECT 'EXPECTATION-COVERAGE', CASE WHEN none = 0 AND money = 0 THEN 'PASS' ELSE 'FAIL' END,
       format('cases with no expectation row %s; priced/owed cases lacking an expected or owed row %s', none, money)
FROM (SELECT (SELECT count(*) FROM pmv.fixture_case c WHERE NOT EXISTS (SELECT 1 FROM expect_eff e WHERE e.case_id = c.case_id)) none,
             (SELECT count(*) FROM pmv.fixture_case c WHERE c.calc_kind IN ('priced','owed_only')
                AND (SELECT count(*) FROM expect_eff e WHERE e.case_id = c.case_id AND e.field IN ('expected','owed')) < 2) money) x;
INSERT INTO r_integrity
SELECT 'REQUIRED-VECTORS', CASE WHEN missing = '' THEN 'PASS' ELSE 'FAIL' END,
       CASE WHEN missing = '' THEN 'all required vector IDs present' ELSE 'missing: ' || missing END
FROM (SELECT COALESCE(string_agg(req, ', '), '') AS missing
      FROM unnest(ARRAY['V-01','V-02','V-03','V-04','V-05','V-06','V-07','V-08','V-09','V-10','V-11','V-12','V-13',
                        'V-13b','V-14','V-15','V-16','V-17','V-18','V-19','V-20','V-21','S-01','S-02','S-03',
                        'SUP-MIDPOINT-01','SUP-DIVERGENCE-01','SUP-ZERO-QTY-01']) req
      WHERE NOT EXISTS (SELECT 1 FROM pmv.fixture_case c WHERE c.vector_id = req)) x;
INSERT INTO r_integrity
SELECT 'V-16-SUBCASES', CASE WHEN n = 3 THEN 'PASS' ELSE 'FAIL' END, format('%s V-16 sub-cases', n)
FROM (SELECT count(*) n FROM pmv.fixture_case WHERE vector_id = 'V-16') x;
INSERT INTO r_integrity
SELECT 'WAC-BOUNDARY', CASE WHEN bool_and(ok) THEN 'PASS' ELSE 'FAIL' END,
       format('%s WAC cases: q*d <= wac*100000 < (q+1)*d holds and both paths equal q/100000', count(*))
FROM r_wac;
INSERT INTO r_integrity
SELECT 'STRUCT-NUMERIC-OUTPUTS', CASE WHEN bad = 0 THEN 'PASS' ELSE 'FAIL' END,
       format('%s numeric output columns checked on both paths; %s not of type numeric', n, bad)
FROM (SELECT count(*) n, count(*) FILTER (WHERE a.atttypid <> 'numeric'::regtype) bad
      FROM pg_attribute a
      WHERE a.attrelid IN ('pmv.calc_row_all'::regclass, 'pmv.calc_set'::regclass)
        AND a.attnum > 0 AND a.attname IN ('wac_unit_trunc','raw_rate','rate_rounded','base','pre_floor','expected','owed')) x;
INSERT INTO r_integrity
SELECT 'STRUCT-NO-FLOAT-IN-GRADED-CODE', CASE WHEN hits = 0 THEN 'PASS' ELSE 'FAIL' END,
       format('%s float/double/real tokens in pmv.half_even, pmv.calc_row, pmv.calc_row_all, pmv.calc_set', hits)
FROM (SELECT count(*) hits FROM (
        SELECT pg_get_functiondef('pmv.half_even(numeric,integer)'::regprocedure) AS src
        UNION ALL SELECT pg_get_functiondef('pmv.calc_row(pmv.fixture_case)'::regprocedure)
        UNION ALL SELECT pg_get_viewdef('pmv.calc_row_all'::regclass)
        UNION ALL SELECT pg_get_viewdef('pmv.calc_set'::regclass)) s
      WHERE s.src ~* '(float|double precision|\mreal\M)') x;
INSERT INTO r_integrity
SELECT 'STRUCT-SET-INDEPENDENT', CASE WHEN pg_get_viewdef('pmv.calc_set'::regclass) !~* 'calc_row' THEN 'PASS' ELSE 'FAIL' END,
       'pmv.calc_set definition does not reference pmv.calc_row or pmv.calc_row_all';
INSERT INTO r_integrity
SELECT 'STRUCT-V20', CASE WHEN hits = 0 THEN 'PASS' ELSE 'FAIL' END,
       format('%s references to payer/contract/Medicare/Tricare in either graded calculation; fixture table has no payer-type column. Limitation: this shows the arithmetic has no payer input; it does not test Medicare classification', hits)
FROM (SELECT (SELECT count(*) FROM (
               SELECT pg_get_functiondef('pmv.calc_row(pmv.fixture_case)'::regprocedure) AS src
               UNION ALL SELECT pg_get_viewdef('pmv.calc_set'::regclass)) s
              WHERE s.src ~* '(payer|contract_id|medicare|tricare)')
           + (SELECT count(*) FROM pg_attribute WHERE attrelid = 'pmv.fixture_case'::regclass
                AND attnum > 0 AND attname ~* '(payer|contract)') AS hits) x;

-- Per-vector comparison table (CONTRACT §7). trim_scale() only drops trailing zeros
-- for display; grading above compares the unformatted NUMERIC values.
-- float8 results are converted to NUMERIC only to print a signed difference.
CREATE TEMP TABLE r_vector AS
SELECT c.case_id, c.vector_id, c.scenario, c.origin, c.source_ref, c.calc_kind,
       COALESCE(c.assumption, '') AS declared_assumption,
       c.ref_generic_indicator, c.claim_flag_generic, c.qty, c.aac, c.ful, c.wac_package, c.package_size, c.package_mult,
       c.supplied_rate, c.fee, c.total_paid, c.payment, c.paid_operand, c.uc, c.expected_in, c.bin,
       r.status AS row_status, r.method AS row_method,
       trim_scale(r.wac_unit_trunc) AS row_wac_unit_trunc, trim_scale(r.raw_rate) AS row_raw_rate,
       r.rate_rounded AS row_rate_rounded, trim_scale(r.base) AS row_qty_product, c.fee AS fee_added,
       trim_scale(r.pre_floor) AS row_amount_before_floor, trim_scale(r.expected) AS row_expected, trim_scale(r.owed) AS row_owed,
       s.status AS set_status, s.method AS set_method, s.rate_rounded AS set_rate_rounded,
       trim_scale(s.pre_floor) AS set_amount_before_floor, trim_scale(s.expected) AS set_expected, trim_scale(s.owed) AS set_owed,
       ee.grade_mode AS expected_grade_mode, ee.expected_value AS fixture_expected,
       fe.row_verdict AS row_expected_vs_fixture, fe.set_verdict AS set_expected_vs_fixture,
       eo.grade_mode AS owed_grade_mode, eo.expected_value AS fixture_owed,
       fo.row_verdict AS row_owed_vs_fixture, fo.set_verdict AS set_owed_vs_fixture,
       trim_scale(r.expected - s.expected) AS row_minus_set_expected,
       trim_scale(r.owed - s.owed) AS row_minus_set_owed,
       CASE WHEN ag.bad = 0 THEN 'AGREE' ELSE 'DISAGREE' END AS paths_agree_all_fields,
       f.f8_wac_unit, f.f8_raw_rate, f.f8_rate, f.f8_base, f.f8_scaled_pre_floor, f.f8_expected, f.f8_owed,
       trim_scale(r.expected - f.f8_expected::numeric) AS row_minus_float8_expected,
       trim_scale(s.expected - f.f8_expected::numeric) AS set_minus_float8_expected,
       trim_scale(r.owed - f.f8_owed::numeric) AS row_minus_float8_owed,
       trim_scale(s.owed - f.f8_owed::numeric) AS set_minus_float8_owed,
       CASE WHEN r.status = 'PRICED' AND c.assumption IS NULL
            THEN trim_scale(floor((c.qty * round(r.raw_rate, 5) + c.fee) * 100) / 100) END AS diag_half_away_expected,
       CASE WHEN r.status = 'PRICED' AND c.assumption IS NULL
            THEN trim_scale(floor((c.qty * r.raw_rate + c.fee) * 100) / 100) END AS diag_unrounded_rate_expected,
       (SELECT string_agg(DISTINCT e.open_dependency, '; ') FROM expect_eff e
         WHERE e.case_id = c.case_id AND e.open_dependency IS NOT NULL) AS open_dependencies,
       c.na_reason, c.note
FROM pmv.fixture_case c
LEFT JOIN out_row r USING (case_id)
LEFT JOIN out_set s USING (case_id)
LEFT JOIN out_f8  f USING (case_id)
LEFT JOIN expect_eff ee ON ee.case_id = c.case_id AND ee.field = 'expected'
LEFT JOIN expect_eff eo ON eo.case_id = c.case_id AND eo.field = 'owed'
LEFT JOIN r_field fe ON fe.case_id = c.case_id AND fe.field = 'expected'
LEFT JOIN r_field fo ON fo.case_id = c.case_id AND fo.field = 'owed'
CROSS JOIN LATERAL (SELECT count(*) FILTER (WHERE NOT a.agrees) AS bad FROM r_agree a WHERE a.case_id = c.case_id) ag;

-- Counts by category. Ungraded scenarios never enter a pass count.
CREATE TEMP TABLE r_counts AS
SELECT 'settled field assertions (GRADED)' AS category, 'row-wise NUMERIC' AS path,
       count(*) FILTER (WHERE grade_mode = 'GRADED') AS total,
       count(*) FILTER (WHERE row_verdict = 'PASS') AS pass, count(*) FILTER (WHERE row_verdict = 'FAIL') AS fail
FROM r_field
UNION ALL
SELECT 'settled field assertions (GRADED)', 'set-based NUMERIC',
       count(*) FILTER (WHERE grade_mode = 'GRADED'),
       count(*) FILTER (WHERE set_verdict = 'PASS'), count(*) FILTER (WHERE set_verdict = 'FAIL')
FROM r_field
UNION ALL
SELECT 'half-to-even helper controls', 'shared primitive', count(*),
       count(*) FILTER (WHERE verdict = 'PASS'), count(*) FILTER (WHERE verdict = 'FAIL') FROM r_helper
UNION ALL
SELECT 'integrity and structural checks', 'both', count(*),
       count(*) FILTER (WHERE verdict = 'PASS'), count(*) FILTER (WHERE verdict = 'FAIL') FROM r_integrity
UNION ALL
SELECT 'path agreement comparisons (case x field)', 'row-wise vs set-based', count(*),
       count(*) FILTER (WHERE agrees), count(*) FILTER (WHERE NOT agrees) FROM r_agree
UNION ALL
SELECT 'open observations (OBSERVED, not graded)', 'both', count(*), NULL, NULL FROM r_field WHERE grade_mode = 'OBSERVED'
UNION ALL
SELECT 'not applicable fields', 'both', count(*), NULL, NULL FROM r_field WHERE grade_mode = 'NOT-APPLICABLE'
UNION ALL
SELECT 'fixture scenario rows', 'both', count(*), NULL, NULL FROM pmv.fixture_case
UNION ALL
SELECT 'distinct vectors', 'both', count(DISTINCT vector_id), NULL, NULL FROM pmv.fixture_case;

-- Exports.
\pset format csv
\pset tuples_only off
\o :outdir/results_fields.csv
SELECT * FROM r_field ORDER BY case_id, field;
\o :outdir/results_vectors.csv
SELECT * FROM r_vector ORDER BY case_id;
\o :outdir/agreement.csv
SELECT * FROM r_agree ORDER BY case_id, field;
\o :outdir/helper_controls.csv
SELECT * FROM r_helper ORDER BY control_id;
\o :outdir/wac_boundary.csv
SELECT * FROM r_wac ORDER BY case_id;
\o :outdir/integrity.csv
SELECT * FROM r_integrity ORDER BY check_id;
\o :outdir/counts.csv
SELECT * FROM r_counts;
\o :outdir/float8_differences.csv
SELECT case_id, scenario, row_expected, set_expected, f8_expected, row_minus_float8_expected, set_minus_float8_expected,
       row_owed, f8_owed, row_minus_float8_owed, f8_raw_rate, f8_rate, f8_base, f8_scaled_pre_floor,
       row_rate_rounded, row_qty_product, row_amount_before_floor
FROM r_vector
WHERE row_minus_float8_expected <> 0 OR set_minus_float8_expected <> 0
   OR row_minus_float8_owed <> 0 OR set_minus_float8_owed <> 0
   OR (row_expected IS NULL) <> (f8_expected IS NULL)
ORDER BY case_id;
\o :outdir/db_fixture_digest.txt
\pset tuples_only on
SELECT 'fixture_case ' || encode(sha256(convert_to(string_agg(c::text, E'\n' ORDER BY case_id), 'UTF8')), 'hex') FROM pmv.fixture_case c
UNION ALL
SELECT 'fixture_expect ' || encode(sha256(convert_to(string_agg(e::text, E'\n' ORDER BY case_id, field), 'UTF8')), 'hex') FROM pmv.fixture_expect e
UNION ALL
SELECT 'half_even_control ' || encode(sha256(convert_to(string_agg(h::text, E'\n' ORDER BY control_id), 'UTF8')), 'hex') FROM pmv.half_even_control h
UNION ALL
SELECT 'pbm_probe_ref ' || encode(sha256(convert_to(string_agg(p::text, E'\n' ORDER BY bin_key), 'UTF8')), 'hex') FROM pmv.pbm_probe_ref p;
\o :outdir/summary.txt
SELECT format('graded_fail_row=%s', (SELECT count(*) FROM r_field WHERE row_verdict = 'FAIL'))
UNION ALL SELECT format('graded_fail_set=%s', (SELECT count(*) FROM r_field WHERE set_verdict = 'FAIL'))
UNION ALL SELECT format('helper_fail=%s', (SELECT count(*) FROM r_helper WHERE verdict = 'FAIL'))
UNION ALL SELECT format('integrity_fail=%s', (SELECT count(*) FROM r_integrity WHERE verdict = 'FAIL'))
UNION ALL SELECT format('graded_total=%s', (SELECT count(*) FROM r_field WHERE grade_mode = 'GRADED'))
UNION ALL SELECT format('graded_pass_row=%s', (SELECT count(*) FROM r_field WHERE row_verdict = 'PASS'))
UNION ALL SELECT format('graded_pass_set=%s', (SELECT count(*) FROM r_field WHERE set_verdict = 'PASS'))
UNION ALL SELECT format('observed=%s', (SELECT count(*) FROM r_field WHERE grade_mode = 'OBSERVED'));
\o
