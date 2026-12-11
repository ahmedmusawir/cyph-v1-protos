-- PROTO-MATH-VECTORS — explicit NUMERIC half-to-even primitive (CONTRACT §5.3).
-- Shared by both graded paths, as §5.0 allows.
-- round(numeric, n) is NOT used to decide anything: it rounds ties away from zero.
-- Every step is NUMERIC. No float8 appears in this file.

CREATE OR REPLACE FUNCTION pmv.half_even(x numeric, s integer DEFAULT 5)
RETURNS numeric
LANGUAGE plpgsql
IMMUTABLE
STRICT
AS $$
DECLARE
  factor  numeric := ('1' || repeat('0', s))::numeric;  -- exact 10^s, no power()
  scaled  numeric;
  ipart   numeric;
  fpart   numeric;
BEGIN
  IF s < 0 THEN
    RAISE EXCEPTION 'pmv.half_even: negative scale % not supported', s;
  END IF;
  scaled := abs(x) * factor;          -- exact: numeric multiplication
  ipart  := trunc(scaled);            -- integer part of the magnitude
  fpart  := scaled - ipart;           -- exact fractional part, 0 <= fpart < 1
  IF fpart > 0.5 THEN
    ipart := ipart + 1;
  ELSIF fpart = 0.5 THEN
    ipart := ipart + mod(ipart, 2);   -- tie: stay if even, step up if odd
  END IF;                             -- fpart < 0.5: keep ipart
  -- ipart is an integer, so ipart / 10^s terminates within s digits; the
  -- outer round() only fixes the display scale and can never meet a tie.
  RETURN round(sign(x) * ipart / factor, s);
END;
$$;

COMMENT ON FUNCTION pmv.half_even(numeric, integer) IS
  'Decimal half-to-even rounding of a NUMERIC to s places. CONTRACT §5.3.';
