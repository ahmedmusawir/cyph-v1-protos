-- PROTO-MATH-VECTORS — fixture loader. Run from the module root.
-- \copy sends decimal strings straight into NUMERIC/text columns; nothing is
-- converted through a float. Expected values stay text.
\copy pmv.fixture_case      FROM 'fixtures/cases.csv'              WITH (FORMAT csv, HEADER true)
\copy pmv.fixture_expect    FROM 'fixtures/expect.csv'             WITH (FORMAT csv, HEADER true)
\copy pmv.half_even_control FROM 'fixtures/half_even_controls.csv' WITH (FORMAT csv, HEADER true)
\copy pmv.pbm_probe_ref     FROM 'fixtures/pbm_probe_ref.csv'      WITH (FORMAT csv, HEADER true)
