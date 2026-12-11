-- PROTO-MATH-VECTORS — isolated schema pmv in the dedicated prototype database.
-- Reset drops this schema only.

CREATE SCHEMA pmv;

-- Inputs. Unconstrained NUMERIC everywhere: a fixed-scale column would round a
-- raw rate before the explicit half-to-even step (CONTRACT §5.1).
CREATE TABLE pmv.fixture_case (
  case_id               text PRIMARY KEY,   -- stable vector/sub-case/scenario ID
  vector_id             text NOT NULL,
  scenario              text NOT NULL,
  origin                text NOT NULL CHECK (origin IN ('original','supplemental')),
  source_ref            text NOT NULL,
  calc_kind             text NOT NULL CHECK (calc_kind IN ('priced','owed_only','bin_probe','non_arithmetic')),
  na_reason             text,
  ref_generic_indicator text CHECK (ref_generic_indicator IN ('Y','N')),  -- reference classification; NULL = blank
  claim_flag_generic    boolean,            -- claim-side flag; never authoritative when the reference is present
  qty                   numeric,
  aac                   numeric,
  ful                   numeric,
  wac_package           numeric,
  package_size          numeric,
  package_mult          numeric,
  supplied_rate         numeric,            -- ledger gives the rate directly
  supplied_method       text,
  fee                   numeric,
  total_paid            numeric,            -- source field, as in the ledger
  payment               numeric,            -- source field, as in the ledger
  paid_operand          numeric,            -- explicit operand for owed; NULL when not unambiguous
  uc                    numeric,
  expected_in           numeric,            -- owed_only rows: expected supplied as an operand
  bin                   text,
  pcn                   text,
  assumption            text CHECK (assumption IN
                          ('blank_fallback_claim_flag','blank_default_brand','mechanical_nonpositive_qty',
                           'uc_statute','uc_fee_on_uc','bin_strip_nondigits')),
  note                  text,
  CHECK (calc_kind <> 'non_arithmetic' OR na_reason IS NOT NULL)
);

-- Expectations, one row per asserted field. expected_value stays text so loading
-- cannot alter it; it is cast to NUMERIC only at comparison time.
CREATE TABLE pmv.fixture_expect (
  case_id         text NOT NULL REFERENCES pmv.fixture_case(case_id),
  field           text NOT NULL CHECK (field IN
                    ('status','method','wac_unit_trunc','raw_rate','rate_rounded','expected','owed')),
  grade_mode      text NOT NULL CHECK (grade_mode IN ('GRADED','OBSERVED','NOT-APPLICABLE')),
  expected_value  text,     -- GRADED: settled value. OBSERVED: reference value for comparison only, may be NULL
  open_dependency text,
  source_ref      text NOT NULL,
  PRIMARY KEY (case_id, field),
  CHECK (grade_mode <> 'GRADED' OR expected_value IS NOT NULL)
);

CREATE TABLE pmv.half_even_control (
  control_id text PRIMARY KEY,
  input      numeric NOT NULL,
  expected   numeric NOT NULL,
  kind       text    NOT NULL,
  source_ref text    NOT NULL
);

-- Minimal synthetic reference for the V-18 BIN-only probe.
CREATE TABLE pmv.pbm_probe_ref (
  bin_key     text PRIMARY KEY,
  match_scope text NOT NULL CHECK (match_scope = 'bin_only'),
  source_ref  text NOT NULL
);

-- Common output shape for both NUMERIC paths.
CREATE TYPE pmv.calc_result AS (
  status         text,     -- PRICED | TAKE_ACTION | OPEN_BLANK_CLASSIFICATION | OPEN_NONPOSITIVE_QTY
                           -- | SUBTRACTION_ONLY | MATCH | NO_MATCH | NOT_APPLICABLE
  method         text,     -- AAC | FUL | GWAC | BWAC | TIE(x=FUL) | supplied label | probe key
  wac_unit_trunc numeric,  -- per-unit WAC truncated at 5 dp, before any brand factor
  raw_rate       numeric,  -- selected/adjusted rate before half-to-even
  rate_rounded   numeric,  -- after explicit half-to-even at 5 dp
  base           numeric,  -- qty * rate_rounded, no cents rounding
  pre_floor      numeric,  -- base + fee
  expected       numeric,  -- floor(pre_floor * 100) / 100 (then the declared U&C scenario, if any)
  owed           numeric   -- expected - paid_operand, signed
);
