-- PROTO-MATH-VECTORS — graded path (a): per-row NUMERIC calculation function.
-- Procedural: one fixture row in, one pmv.calc_result out. CONTRACT §5.0–§5.2.
--
-- Order (§5.1): WAC per-unit truncation at 5 dp -> brand 0.96 -> explicit
-- half-to-even at 5 dp -> * qty -> + fee -> floor to cents -> signed owed.
--
-- WAC boundary safety: the per-unit value is taken with div(), the exact integer
-- quotient truncated toward zero, on the scaled numerator wac * 100000. No
-- rounded quotient is ever produced, so a repeating quotient cannot round
-- across the truncation boundary.
--
-- A rate is "valid" when it is present and > 0 (ledger Part 3 formula: "if rate > 0").

CREATE FUNCTION pmv.calc_row(c pmv.fixture_case)
RETURNS pmv.calc_result
LANGUAGE plpgsql
STABLE
AS $$
DECLARE
  r        pmv.calc_result;
  cls      text;      -- 'brand' | 'generic' | NULL (blank, open)
  denom    numeric;
  cand     numeric;   -- generic candidate compared against FUL
  cand_lbl text;
  has_aac  boolean;
  has_ful  boolean;
  k        text;
BEGIN
  IF c.calc_kind = 'non_arithmetic' THEN
    r.status := 'NOT_APPLICABLE';
    RETURN r;
  END IF;

  IF c.calc_kind = 'owed_only' THEN            -- signed subtraction helper (V-13, V-13b)
    r.status := 'SUBTRACTION_ONLY';
    r.owed   := c.expected_in - c.paid_operand;
    RETURN r;
  END IF;

  IF c.calc_kind = 'bin_probe' THEN            -- V-18 minimal BIN-only probe
    k := c.bin;
    IF c.assumption = 'bin_strip_nondigits' THEN
      k := regexp_replace(k, '[^0-9]', '', 'g');
    END IF;
    IF k ~ '^[0-9]+$' THEN
      k := ltrim(k, '0');
    END IF;
    r.method := k;
    IF EXISTS (SELECT 1 FROM pmv.pbm_probe_ref p WHERE p.bin_key = k) THEN
      r.status := 'MATCH';
    ELSE
      r.status := 'NO_MATCH';
    END IF;
    RETURN r;
  END IF;

  -- calc_kind = 'priced'
  -- Negative/zero quantity is an open business topic: not priced unless the
  -- fixture row declares the mechanical-formula observation scenario.
  IF c.qty <= 0 AND c.assumption IS DISTINCT FROM 'mechanical_nonpositive_qty' THEN
    r.status := 'OPEN_NONPOSITIVE_QTY';
    RETURN r;
  END IF;

  -- Step 2: per-unit WAC, truncated toward zero at five decimals.
  IF c.wac_package > 0 THEN
    denom := c.package_size * COALESCE(c.package_mult, 1);
    IF denom > 0 THEN
      r.wac_unit_trunc := div(c.wac_package * 100000, denom) / 100000;
    END IF;
  END IF;

  IF c.supplied_rate IS NOT NULL THEN
    -- Ledger supplies the selected rate directly; no ladder and no classification needed.
    IF c.supplied_rate > 0 THEN
      r.raw_rate := c.supplied_rate;
      r.method   := COALESCE(c.supplied_method, 'SUPPLIED');
    END IF;
  ELSE
    -- Reference classification is the authority (V-21). Blank is open unless the
    -- fixture row declares one of the two observation scenarios.
    IF c.ref_generic_indicator = 'Y' THEN
      cls := 'generic';
    ELSIF c.ref_generic_indicator = 'N' THEN
      cls := 'brand';
    ELSIF c.assumption = 'blank_fallback_claim_flag' AND c.claim_flag_generic IS NOT NULL THEN
      IF c.claim_flag_generic THEN cls := 'generic'; ELSE cls := 'brand'; END IF;
    ELSIF c.assumption = 'blank_default_brand' THEN
      cls := 'brand';
    END IF;

    IF cls IS NULL THEN
      r.status := 'OPEN_BLANK_CLASSIFICATION';
      RETURN r;
    END IF;

    has_aac := COALESCE(c.aac > 0, false);
    has_ful := COALESCE(c.ful > 0, false);

    IF cls = 'brand' THEN
      IF has_aac THEN
        r.raw_rate := c.aac;                       r.method := 'AAC';
      ELSIF r.wac_unit_trunc IS NOT NULL THEN
        r.raw_rate := r.wac_unit_trunc * 0.96;     r.method := 'BWAC';   -- FUL excluded for brands
      END IF;
    ELSE
      IF has_aac THEN
        cand := c.aac;               cand_lbl := 'AAC';
      ELSIF r.wac_unit_trunc IS NOT NULL THEN
        cand := r.wac_unit_trunc;    cand_lbl := 'GWAC';
      END IF;
      IF cand IS NOT NULL AND has_ful THEN
        IF cand < c.ful THEN
          r.raw_rate := cand;   r.method := cand_lbl;
        ELSIF c.ful < cand THEN
          r.raw_rate := c.ful;  r.method := 'FUL';
        ELSE
          r.raw_rate := cand;   r.method := 'TIE(' || cand_lbl || '=FUL)';   -- label is an open topic
        END IF;
      ELSIF cand IS NOT NULL THEN
        r.raw_rate := cand;     r.method := cand_lbl;
      ELSIF has_ful THEN
        r.raw_rate := c.ful;    r.method := 'FUL';
      END IF;
    END IF;
  END IF;

  IF r.raw_rate IS NULL THEN
    r.status := 'TAKE_ACTION';     -- unpriceable; money stays NULL (NULL-vs-0 is open)
    RETURN r;
  END IF;

  r.status       := 'PRICED';
  r.rate_rounded := pmv.half_even(r.raw_rate, 5);            -- step 4
  r.base         := c.qty * r.rate_rounded;                  -- step 5
  r.pre_floor    := r.base + c.fee;                          -- step 6
  r.expected     := floor(r.pre_floor * 100) / 100;          -- step 7, mathematical floor

  -- U&C fee leg is open: applied only in the two declared observation scenarios.
  IF c.assumption = 'uc_statute' THEN
    r.expected := LEAST(r.expected, c.uc);
  ELSIF c.assumption = 'uc_fee_on_uc' THEN
    r.expected := LEAST(r.expected, c.uc + c.fee);
  END IF;

  IF c.paid_operand IS NOT NULL THEN
    r.owed := CASE WHEN r.expected - c.paid_operand < 0 THEN 0 ELSE r.expected - c.paid_operand END; /* MUTATION MUT-CLAMP-OWED-01 */                  -- step 8, signed, never clamped
  END IF;
  RETURN r;
END;
$$;

CREATE VIEW pmv.calc_row_all AS
SELECT c.case_id, (x.r).*
FROM pmv.fixture_case c
CROSS JOIN LATERAL (SELECT pmv.calc_row(c) AS r) x;
