-- PROTO-REFDATA functions. Run by cyph_prd_owner. All run with the caller's
-- rights (SECURITY INVOKER), so the runtime role's privileges still apply,
-- with ONE exception (RW-1): publish_release is SECURITY DEFINER. It is owned
-- by cyph_prd_owner, runs with a fixed search_path (pg_catalog, pg_temp; every
-- object it touches is schema-qualified), and is the only way a release record
-- or a price row can be created. EXECUTE is revoked from PUBLIC and granted to
-- cyph_prd_runtime only.
\set ON_ERROR_STOP on
SET search_path = refdata;

-- 11 ASCII digits as text, leading zeros kept. Accepts the published hyphenated
-- 5-4-2 form or 11 plain digits. Anything else (ten digits, other hyphenation,
-- padding, spaces, non-ASCII digits) is NULL, which callers treat as a refusal.
CREATE OR REPLACE FUNCTION normalize_ndc(p text) RETURNS text LANGUAGE sql IMMUTABLE AS $$
  SELECT CASE WHEN p ~ '^[0-9]{5}-[0-9]{4}-[0-9]{2}$' THEN replace(p, '-', '')
              WHEN p ~ '^[0-9]{11}$' THEN p END
$$;

CREATE OR REPLACE FUNCTION derive_effective_date(p_source text, p_publication date) RETURNS date
LANGUAGE plpgsql STABLE AS $$
DECLARE v_rule text;
BEGIN
  SELECT effective_rule INTO v_rule FROM refdata.source WHERE source_code = p_source;
  IF v_rule IS NULL THEN RAISE EXCEPTION 'unknown source %', p_source; END IF;
  IF v_rule = 'FIRST_OF_NEXT_MONTH' THEN
    RETURN (date_trunc('month', p_publication) + interval '1 month')::date;
  END IF;
  RETURN p_publication;
END $$;

-- Registers one presented file. Decisions:
--   REJECTED               the validator refused the file as a whole
--   REPLAY_NO_CHANGE       same identity and same bytes as the published release
--   HELD_FOR_REVIEW        same identity, different bytes (published or already staged)
--   REPLAY_ALREADY_STAGED  same identity and same bytes as a release still staged
--   STAGE_NEW              new identity; rows are then copied into stage_row
CREATE OR REPLACE FUNCTION stage_open(p_source text, p_calc_period text, p_synthetic boolean, p_file_name text,
  p_retrieval_sha256 text, p_content_sha256 text, p_byte_count bigint, p_row_count integer, p_valid boolean,
  OUT stage_id bigint, OUT decision text)
LANGUAGE plpgsql AS $$
DECLARE v_pub refdata.release; v_st refdata.stage;
BEGIN
  PERFORM pg_advisory_xact_lock(hashtext('refdata:' || p_source));
  SELECT * INTO v_pub FROM refdata.release r WHERE r.source_code = p_source AND r.calc_period = p_calc_period;
  IF NOT p_valid THEN
    INSERT INTO refdata.stage (source_code, calc_period, synthetic, file_name, retrieval_sha256, byte_count, status, status_reason)
    VALUES (p_source, p_calc_period, p_synthetic, p_file_name, p_retrieval_sha256, p_byte_count, 'REJECTED',
            'rejected as a whole; nothing published from it') RETURNING stage.stage_id INTO stage_id;
    INSERT INTO refdata.audit (event, source_code, calc_period, stage_id, release_id, sha256_presented, sha256_published, detail)
    VALUES ('REJECTED', p_source, p_calc_period, stage_id, v_pub.release_id, p_retrieval_sha256, v_pub.retrieval_sha256,
            'file ' || p_file_name || ' rejected as a whole');
    decision := 'REJECTED'; RETURN;
  END IF;
  IF v_pub.release_id IS NOT NULL THEN
    IF v_pub.retrieval_sha256 = p_retrieval_sha256 THEN
      INSERT INTO refdata.audit (event, source_code, calc_period, release_id, sha256_presented, sha256_published, detail)
      VALUES ('REPLAY_NO_CHANGE', p_source, p_calc_period, v_pub.release_id, p_retrieval_sha256, v_pub.retrieval_sha256,
              'same bytes under the same identity; nothing written');
      decision := 'REPLAY_NO_CHANGE'; RETURN;
    END IF;
    INSERT INTO refdata.stage (source_code, calc_period, synthetic, file_name, retrieval_sha256, content_sha256, byte_count, row_count, status, status_reason)
    VALUES (p_source, p_calc_period, p_synthetic, p_file_name, p_retrieval_sha256, p_content_sha256, p_byte_count, p_row_count,
            'HELD_FOR_REVIEW', 'different bytes under an existing published identity') RETURNING stage.stage_id INTO stage_id;
    INSERT INTO refdata.audit (event, source_code, calc_period, stage_id, release_id, sha256_presented, sha256_published, detail)
    VALUES ('HELD_FOR_REVIEW', p_source, p_calc_period, stage_id, v_pub.release_id, p_retrieval_sha256, v_pub.retrieval_sha256,
            'different bytes under an existing published identity; published version unchanged');
    decision := 'HELD_FOR_REVIEW'; RETURN;
  END IF;
  SELECT * INTO v_st FROM refdata.stage s WHERE s.source_code = p_source AND s.calc_period = p_calc_period AND s.status = 'STAGED'
  ORDER BY s.stage_id LIMIT 1;
  IF v_st.stage_id IS NOT NULL THEN
    IF v_st.retrieval_sha256 = p_retrieval_sha256 THEN
      INSERT INTO refdata.audit (event, source_code, calc_period, stage_id, sha256_presented, detail)
      VALUES ('REPLAY_ALREADY_STAGED', p_source, p_calc_period, v_st.stage_id, p_retrieval_sha256, 'same bytes as the staged release; nothing written');
      stage_id := v_st.stage_id; decision := 'REPLAY_ALREADY_STAGED'; RETURN;
    END IF;
    INSERT INTO refdata.stage (source_code, calc_period, synthetic, file_name, retrieval_sha256, content_sha256, byte_count, row_count, status, status_reason)
    VALUES (p_source, p_calc_period, p_synthetic, p_file_name, p_retrieval_sha256, p_content_sha256, p_byte_count, p_row_count,
            'HELD_FOR_REVIEW', 'different bytes under an identity that is already staged') RETURNING stage.stage_id INTO stage_id;
    INSERT INTO refdata.audit (event, source_code, calc_period, stage_id, sha256_presented, sha256_published, detail)
    VALUES ('HELD_FOR_REVIEW', p_source, p_calc_period, stage_id, p_retrieval_sha256, NULL,
            'different bytes under an identity already staged (staged sha256 ' || v_st.retrieval_sha256 || ')');
    decision := 'HELD_FOR_REVIEW'; RETURN;
  END IF;
  INSERT INTO refdata.stage (source_code, calc_period, synthetic, file_name, retrieval_sha256, content_sha256, byte_count, row_count, status, status_reason)
  VALUES (p_source, p_calc_period, p_synthetic, p_file_name, p_retrieval_sha256, p_content_sha256, p_byte_count, p_row_count,
          'STAGED', 'validated; publication date not yet verified') RETURNING stage.stage_id INTO stage_id;
  INSERT INTO refdata.audit (event, source_code, calc_period, stage_id, sha256_presented, detail)
  VALUES ('STAGED', p_source, p_calc_period, stage_id, p_retrieval_sha256, 'validated as a whole; ' || p_row_count || ' rows staged');
  decision := 'STAGE_NEW';
END $$;

-- One "check for updates". p_readable is false when the response was not a
-- usable listing (for example HTTP 403). p_periods/p_dates are the listing's
-- rows for this source. A refusal never changes a publication date and is
-- never read as "no new release".
CREATE OR REPLACE FUNCTION process_update_check(p_source text, p_http_status integer, p_readable boolean,
  p_listing_sha256 text, p_periods text[], p_dates date[], OUT outcome text, OUT message text)
LANGUAGE plpgsql AS $$
DECLARE v_new text[]; v_s record;
BEGIN
  PERFORM pg_advisory_xact_lock(hashtext('refdata:' || p_source));
  IF NOT p_readable THEN
    outcome := 'COULD_NOT_CHECK'; message := 'could not check for updates (HTTP ' || p_http_status || ')';
    UPDATE refdata.stage SET status_reason = 'could not check for updates'
     WHERE source_code = p_source AND status = 'STAGED' AND publication_date IS NULL;
  ELSE
    FOR v_s IN SELECT s.stage_id, s.calc_period, s.retrieval_sha256, l.d
                 FROM refdata.stage s JOIN unnest(p_periods, p_dates) l(p, d) ON l.p = s.calc_period
                WHERE s.source_code = p_source AND s.status = 'STAGED' AND s.publication_date IS NULL ORDER BY s.stage_id LOOP
      UPDATE refdata.stage SET publication_date = v_s.d, publication_evidence_sha256 = p_listing_sha256,
             status_reason = 'validated; publication date verified from the listing' WHERE stage_id = v_s.stage_id;
      INSERT INTO refdata.audit (event, source_code, calc_period, stage_id, sha256_presented, detail)
      VALUES ('PUBLICATION_DATE_VERIFIED', p_source, v_s.calc_period, v_s.stage_id, v_s.retrieval_sha256,
              'publication date ' || v_s.d || ' from listing sha256 ' || p_listing_sha256);
    END LOOP;
    -- "New" means listed and later than the newest published calc period for this source.
    SELECT array_agg(l.p ORDER BY l.p) INTO v_new FROM unnest(p_periods) l(p)
     WHERE l.p > coalesce((SELECT max(r.calc_period) FROM refdata.release r WHERE r.source_code = p_source), '');
    IF v_new IS NULL THEN
      outcome := 'NO_NEW_RELEASE'; message := 'checked: no new release';
    ELSE
      outcome := 'NEW_RELEASE_LISTED'; message := 'checked: new release listed: ' || array_to_string(v_new, ' ');
    END IF;
  END IF;
  INSERT INTO refdata.update_check (source_code, http_status, listing_sha256, outcome, message)
  VALUES (p_source, p_http_status, CASE WHEN p_readable THEN p_listing_sha256 END, outcome, message);
END $$;

-- Publishes one staged release as a whole. Returns the new release_id, or
-- NULL when the release must stay staged (no verified publication date).
-- Any error inside leaves nothing published: the caller's transaction aborts.
-- SECURITY DEFINER (RW-1): see the header. Must be called at the top level of a
-- transaction, not inside a savepoint or EXCEPTION block (trigger price_sealed).
CREATE OR REPLACE FUNCTION publish_release(p_stage_id bigint) RETURNS bigint LANGUAGE plpgsql
SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
DECLARE v_st refdata.stage; v_pred refdata.release; v_id bigint; v_n integer; v_eff date; v_same bigint;
BEGIN
  SELECT * INTO v_st FROM refdata.stage WHERE stage_id = p_stage_id FOR UPDATE;
  IF v_st.stage_id IS NULL THEN RAISE EXCEPTION 'no such stage %', p_stage_id; END IF;
  PERFORM pg_advisory_xact_lock(hashtext('refdata:' || v_st.source_code));
  IF v_st.status <> 'STAGED' THEN RAISE EXCEPTION 'stage % has status %, not STAGED', p_stage_id, v_st.status; END IF;
  IF v_st.publication_date IS NULL THEN
    INSERT INTO refdata.audit (event, source_code, calc_period, stage_id, sha256_presented, detail)
    VALUES ('PUBLISH_REFUSED_NO_PUBLICATION_DATE', v_st.source_code, v_st.calc_period, p_stage_id, v_st.retrieval_sha256,
            'release stays staged: ' || v_st.status_reason);
    RETURN NULL;
  END IF;
  SELECT count(*) INTO v_n FROM refdata.stage_row WHERE stage_id = p_stage_id;
  IF v_n <> v_st.row_count OR v_n = 0 THEN RAISE EXCEPTION 'stage % holds % rows, expected %', p_stage_id, v_n, v_st.row_count; END IF;
  v_eff := refdata.derive_effective_date(v_st.source_code, v_st.publication_date);
  SELECT * INTO v_pred FROM refdata.release r WHERE r.source_code = v_st.source_code AND r.effective_date < v_eff
   ORDER BY r.effective_date DESC LIMIT 1;
  IF v_pred.content_sha256 = v_st.content_sha256 THEN v_same := v_pred.release_id; END IF;
  INSERT INTO refdata.release (source_code, calc_period, release_key, synthetic, publication_date, publication_evidence_sha256,
         effective_date, retrieval_sha256, content_sha256, byte_count, row_count, file_name, content_identical_to, stage_id)
  VALUES (v_st.source_code, v_st.calc_period, v_st.source_code || ':' || v_st.calc_period, v_st.synthetic, v_st.publication_date,
         v_st.publication_evidence_sha256, v_eff, v_st.retrieval_sha256, v_st.content_sha256, v_st.byte_count, v_st.row_count,
         v_st.file_name, v_same, p_stage_id) RETURNING release_id INTO v_id;
  INSERT INTO refdata.price (release_id, line_no, ndc_raw, ndc11, rate_raw, rate_dec, unit)
  SELECT v_id, line_no, ndc_raw, ndc11, rate_raw, rate_dec, unit FROM refdata.stage_row WHERE stage_id = p_stage_id ORDER BY line_no;
  GET DIAGNOSTICS v_n = ROW_COUNT;
  IF v_n <> v_st.row_count THEN RAISE EXCEPTION 'published % rows, expected %', v_n, v_st.row_count; END IF;
  UPDATE refdata.stage SET status = 'PUBLISHED', status_reason = 'published as release ' || v_id, release_id = v_id WHERE stage_id = p_stage_id;
  INSERT INTO refdata.audit (event, source_code, calc_period, stage_id, release_id, sha256_presented, sha256_published, detail)
  VALUES ('PUBLISHED', v_st.source_code, v_st.calc_period, p_stage_id, v_id, v_st.retrieval_sha256, v_st.retrieval_sha256,
          v_n || ' rows; publication ' || v_st.publication_date || '; effective ' || v_eff);
  IF v_same IS NOT NULL THEN
    INSERT INTO refdata.audit (event, source_code, calc_period, stage_id, release_id, sha256_presented, sha256_published, detail)
    VALUES ('CONTENT_IDENTICAL_TO_PREDECESSOR', v_st.source_code, v_st.calc_period, p_stage_id, v_id, v_st.retrieval_sha256,
            v_pred.retrieval_sha256, 'content identical to predecessor ' || v_pred.release_key || '; accepted as a separate release');
  END IF;
  RETURN v_id;
END $$;
REVOKE ALL ON FUNCTION publish_release(bigint) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION publish_release(bigint) TO cyph_prd_runtime;

-- The reference in force. Selects the release first, then looks for the NDC
-- inside that release only. Never returns zero and never falls back.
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
    outcome := 'NO_REFERENCE'; message := 'no reference in the release in force'; RETURN;
  END IF;
  outcome := 'MATCH'; message := 'reference found';
  ndc_raw := v_price.ndc_raw; rate_raw := v_price.rate_raw; rate_dec := v_price.rate_dec; unit := v_price.unit;
END $$;
