-- CONTROL ONLY — PLANTED DEFECT. Never part of the pipeline.
-- This is refdata.lookup with one deliberate defect: when the NDC is absent
-- from the release in force it falls back to an older release. It is installed
-- only by scripts/control_planted_fallback.sh, which must see the suite FAIL
-- and then reinstalls sql/20_functions.sql.
\set ON_ERROR_STOP on
SET search_path = refdata;

CREATE OR REPLACE FUNCTION lookup(p_source text, p_ndc text, p_on date, p_lag_days integer,
  OUT outcome text, OUT message text, OUT marker text, OUT release_id bigint, OUT release_key text, OUT calc_period text,
  OUT publication_date date, OUT effective_date date, OUT retrieval_sha256 text,
  OUT ndc11 text, OUT ndc_raw text, OUT rate_raw text, OUT rate_dec numeric, OUT unit text)
LANGUAGE plpgsql STABLE AS $$
DECLARE v_rel refdata.release; v_price refdata.price;
BEGIN
  IF p_lag_days IS NULL OR p_lag_days < 0 OR p_lag_days > 30 THEN
    RAISE EXCEPTION 'lag rejected: implementation lag must be 0 to 30 whole days' USING ERRCODE = 'invalid_parameter_value';
  END IF;
  IF p_on IS NULL THEN RAISE EXCEPTION 'date rejected: a lookup date is required' USING ERRCODE = 'invalid_parameter_value'; END IF;
  IF NOT EXISTS (SELECT 1 FROM refdata.source s WHERE s.source_code = p_source) THEN
    RAISE EXCEPTION 'source rejected: unknown source' USING ERRCODE = 'invalid_parameter_value';
  END IF;
  ndc11 := refdata.normalize_ndc(p_ndc);
  IF ndc11 IS NULL THEN
    RAISE EXCEPTION 'identifier rejected: not an 11-digit NDC' USING ERRCODE = 'invalid_parameter_value';
  END IF;
  SELECT * INTO v_rel FROM refdata.release r
   WHERE r.source_code = p_source AND r.effective_date + p_lag_days <= p_on ORDER BY r.effective_date DESC LIMIT 1;
  IF v_rel.release_id IS NULL THEN
    outcome := 'NO_RELEASE_IN_FORCE'; message := 'no release in force'; marker := ''; RETURN;
  END IF;
  release_id := v_rel.release_id; release_key := v_rel.release_key; calc_period := v_rel.calc_period;
  publication_date := v_rel.publication_date; effective_date := v_rel.effective_date; retrieval_sha256 := v_rel.retrieval_sha256;
  marker := CASE WHEN v_rel.synthetic THEN 'SYNTHETIC' ELSE '' END;
  SELECT * INTO v_price FROM refdata.price p WHERE p.release_id = v_rel.release_id AND p.ndc11 = lookup.ndc11;
  IF v_price.release_id IS NULL THEN
    -- PLANTED DEFECT (control only): fall back to the newest older release that lists the NDC.
    SELECT p.* INTO v_price FROM refdata.price p JOIN refdata.release r USING (release_id)
     WHERE r.source_code = p_source AND r.effective_date < v_rel.effective_date AND p.ndc11 = lookup.ndc11
     ORDER BY r.effective_date DESC LIMIT 1;
  END IF;
  IF v_price.release_id IS NULL THEN
    outcome := 'NO_REFERENCE'; message := 'no reference in the release in force'; RETURN;
  END IF;
  outcome := 'MATCH'; message := 'reference found';
  ndc_raw := v_price.ndc_raw; rate_raw := v_price.rate_raw; rate_dec := v_price.rate_dec; unit := v_price.unit;
END $$;
