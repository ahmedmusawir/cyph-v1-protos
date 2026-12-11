-- PROTO-LIBERTY import functions: the importer's ONLY way to write (Addendum 01, Q4).
--   1. A run is opened by presenting a key-and-NPI pair; the database resolves the store.
--   2. Every write is made against the run; the store of a row is taken from the run.
--   3. The importer role has no direct access to any table.
--   4. A run can be written to only by the database session that opened it.
-- The functions run with the table owner's rights. That is what lets a role with
-- no table access write through them, and nothing else.
--
-- Rework after the QA Lead's verdict of 2026-12-10:
--   RW-1  No advisory lock is used anywhere. Any role can take an advisory lock by
--         hand, so a lock can prove nothing. A run belongs to the session recorded
--         for it in plb.run_session, a table no caller can touch. Work for one
--         store is put in order by a lock on that store's own row in plb.store,
--         which no caller can touch either. Nothing is shared between stores.
--   RW-2  A page arrives as json and each row is read alone. A row that cannot be
--         read, holds a value over a length limit, or raises any data error is
--         rejected alone; the other rows of the page are stored.
\set ON_ERROR_STOP on

-- The store's own simulated clock. Called without a store it can do nothing.
CREATE FUNCTION plb.tick(p_store smallint DEFAULT NULL) RETURNS timestamptz
LANGUAGE sql SECURITY DEFINER SET search_path = plb, pg_temp AS
$$ INSERT INTO plb.sim_clock AS c (store_id, ticks) VALUES (p_store, 1)
   ON CONFLICT (store_id) DO UPDATE SET ticks = c.ticks + 1
   RETURNING timestamptz '2026-01-05 00:00:00+00' + ticks * interval '1 second' $$;

-- Text to date / time without raising on an impossible value such as 2025-02-30.
CREATE FUNCTION plb.to_date_or_null(t text) RETURNS date LANGUAGE plpgsql IMMUTABLE AS
$$ BEGIN
  IF t !~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' THEN RETURN NULL; END IF;
  RETURN t::date;
EXCEPTION WHEN others THEN RETURN NULL; END $$;

CREATE FUNCTION plb.to_marker_or_null(t text) RETURNS timestamptz LANGUAGE plpgsql IMMUTABLE AS
$$ BEGIN
  IF t !~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(\.[0-9]{1,6})?Z$' THEN RETURN NULL; END IF;
  RETURN t::timestamptz;
EXCEPTION WHEN others THEN RETURN NULL; END $$;

CREATE FUNCTION plb.content_fingerprint(p_claim text, p_date date, p_drug text, p_qty numeric, p_cents bigint) RETURNS text
LANGUAGE sql IMMUTABLE AS
$$ SELECT encode(sha256(convert_to(p_claim || chr(31) || p_date::text || chr(31) || p_drug || chr(31)
                                   || trim_scale(p_qty)::text || chr(31) || p_cents::text, 'UTF8')), 'hex') $$;

-- The moment THIS database session started, as the server recorded it. Together with
-- the session's process number it names the session; a later session that happens to
-- get the same process number has a different start. The owner role can read this for
-- importer sessions because the bootstrap made it a member of the importer role.
CREATE FUNCTION plb.my_session_start() RETURNS timestamptz
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = plb, pg_temp AS
$$ SELECT backend_start FROM pg_stat_activity WHERE pid = pg_backend_pid() $$;

-- Did THIS session open the run, and is the run still recorded as its own?
CREATE FUNCTION plb.run_is_mine(p_run bigint) RETURNS boolean
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = plb, pg_temp AS
$$ SELECT EXISTS (SELECT 1 FROM plb.run_session s WHERE s.run_id = p_run AND s.backend_pid = pg_backend_pid()
                  AND s.backend_start = plb.my_session_start()) $$;

CREATE FUNCTION plb.open_run(p_key text, p_npi text, p_start date, p_end date, p_resume boolean) RETURNS text
LANGUAGE plpgsql SECURITY DEFINER SET search_path = plb, pg_temp AS
$$
DECLARE
  v_store smallint; v_run bigint; v_page integer := 1; v_prev plb.import_run; r record; v_started timestamptz;
BEGIN
  -- The store comes from our own configuration, by the pair. One message for every kind of miss.
  SELECT store_id INTO v_store FROM plb.store WHERE customer_key = p_key AND npi = p_npi;
  IF v_store IS NULL THEN
    RAISE EXCEPTION 'PLB01 unknown or mismatched key-and-NPI pair' USING ERRCODE = 'P0001';
  END IF;
  v_started := plb.my_session_start();
  IF v_started IS NULL THEN
    RAISE EXCEPTION 'PLB08 this session cannot be identified; no run is opened' USING ERRCODE = 'P0001';
  END IF;
  IF EXISTS (SELECT 1 FROM plb.run_session WHERE backend_pid = pg_backend_pid() AND backend_start = v_started) THEN
    RAISE EXCEPTION 'PLB03 this session already has an open run' USING ERRCODE = 'P0001';
  END IF;
  PERFORM 1 FROM plb.store WHERE store_id = v_store FOR NO KEY UPDATE;     -- one opener per store at a time
  -- A run still marked running whose session is gone did not finish: mark it incomplete (L-13).
  FOR r IN SELECT run_id FROM plb.import_run WHERE store_id = v_store AND status = 'running' ORDER BY run_id LOOP
    IF NOT EXISTS (SELECT 1 FROM plb.run_session s JOIN pg_stat_activity a ON a.pid = s.backend_pid AND a.backend_start = s.backend_start
                    WHERE s.run_id = r.run_id) THEN
      UPDATE plb.import_run SET status = 'incomplete', ended_at = plb.tick(v_store),
             end_reason = 'the importer stopped without closing the run' WHERE run_id = r.run_id;
      DELETE FROM plb.run_session WHERE run_id = r.run_id;
    END IF;
  END LOOP;
  IF p_resume THEN
    SELECT * INTO v_prev FROM plb.import_run
     WHERE store_id = v_store AND window_start = p_start AND window_end = p_end ORDER BY run_id DESC LIMIT 1;
    IF FOUND AND v_prev.status IN ('incomplete', 'refused_location') THEN
      v_page := v_prev.progress_page + 1;               -- never past a page that was not recorded as done
    ELSE
      v_prev := NULL;
    END IF;
  END IF;
  INSERT INTO plb.import_run (store_id, window_start, window_end, started_at, start_page, resumed_run,
                              last_stored_page, progress_page, status)
  VALUES (v_store, p_start, p_end, plb.tick(v_store), v_page, v_prev.run_id, v_page - 1, v_page - 1, 'running')
  RETURNING run_id INTO v_run;
  INSERT INTO plb.run_session (run_id, backend_pid, backend_start) VALUES (v_run, pg_backend_pid(), v_started);
  RETURN json_build_object('run_id', v_run, 'start_page', v_page)::text;
END $$;

CREATE FUNCTION plb.store_page(p_run bigint, p_page integer, p_rows json, p_unknown jsonb) RETURNS text
LANGUAGE plpgsql SECURITY DEFINER SET search_path = plb, pg_temp AS
$$
DECLARE
  v_run plb.import_run; v_npi text; v_now timestamptz; v_n integer; v_e json; v_row jsonb; v_rows jsonb[] := '{}'; v_no integer;
  v_claim text; v_marker timestamptz; v_date date; v_drug text; v_qty numeric; v_cents bigint; v_fp text; t text;
  v_reason text; v_field text; v_raw text; v_what text;
  v_old plb.claim; v_ins integer := 0; v_upd integer := 0; v_unch integer := 0; v_rej integer := 0; v_stale integer := 0;
  v_unknown jsonb; k text; v_count text; v_name text;
BEGIN
  SELECT * INTO v_run FROM plb.import_run WHERE run_id = p_run;
  IF NOT FOUND OR v_run.status <> 'running' OR NOT plb.run_is_mine(p_run) THEN
    RAISE EXCEPTION 'PLB02 the run is not open in this session' USING ERRCODE = 'P0001';
  END IF;
  IF p_page < v_run.start_page OR (p_page <> v_run.last_stored_page + 1 AND p_page <> v_run.last_stored_page) THEN
    RAISE EXCEPTION 'PLB04 page % is out of order for this run', p_page USING ERRCODE = 'P0001';
  END IF;
  IF json_typeof(p_rows) IS DISTINCT FROM 'array' THEN
    RAISE EXCEPTION 'PLB05 a page must be a list of rows' USING ERRCODE = 'P0001';
  END IF;
  PERFORM 1 FROM plb.store WHERE store_id = v_run.store_id FOR NO KEY UPDATE;   -- pages of one store are stored one at a time (L-14)
  SELECT npi INTO v_npi FROM plb.store WHERE store_id = v_run.store_id;
  v_now := plb.tick(v_run.store_id);
  v_n := json_array_length(p_rows);

  -- Each row is read alone. A row that cannot be turned into text we can store (a NUL
  -- character, half of a character pair, a number too large to hold) is kept as NULL here.
  FOR v_e IN SELECT value FROM json_array_elements(p_rows) LOOP
    BEGIN
      v_row := v_e::text::jsonb;
    EXCEPTION WHEN data_exception THEN
      v_row := NULL;
    END;
    v_rows := array_append(v_rows, v_row);
  END LOOP;

  -- Location first, for the whole page (L-15). One wrong or missing location refuses every row.
  -- A row that could not be read takes no part: nothing of it is stored, not even its text.
  IF EXISTS (SELECT 1 FROM unnest(v_rows) e
              WHERE e IS NOT NULL AND (jsonb_typeof(e) <> 'object' OR jsonb_typeof(e -> 'location_npi') IS DISTINCT FROM 'string'
                                       OR e ->> 'location_npi' <> v_npi)) THEN
    INSERT INTO plb.rejected_row (run_id, store_id, page_no, row_no, reason)
    SELECT p_run, v_run.store_id, p_page, g, 'page refused: a row names another location or none' FROM generate_series(1, v_n) g;
    UPDATE plb.import_run SET received = received + v_n, rejected = rejected + v_n, status = 'refused_location',
           ended_at = v_now, end_reason = 'page ' || p_page || ' refused for location; nothing from it was stored'
     WHERE run_id = p_run;
    DELETE FROM plb.run_session WHERE run_id = p_run;
    RETURN json_build_object('status', 'refused_location', 'rows', v_n)::text;
  END IF;

  FOR v_no IN 1 .. v_n LOOP
    v_row := v_rows[v_no];
    v_reason := NULL; v_field := NULL; v_raw := NULL; v_claim := NULL; v_what := NULL;
    BEGIN                                               -- whatever goes wrong in here concerns this row only
      <<checks>>
      BEGIN
        -- Each check names the field and keeps the start of its raw text. The first failure rejects the row (L-9).
        IF v_row IS NULL THEN
          v_reason := 'row holds a value that cannot be stored as text'; EXIT checks;
        END IF;
        v_claim := NULLIF(v_row ->> 'claim_id', '');
        IF v_claim IS NULL OR jsonb_typeof(v_row -> 'claim_id') NOT IN ('string', 'number') THEN
          v_reason := 'missing claim identifier'; v_field := 'claim_id'; v_raw := v_row ->> 'claim_id'; v_claim := NULL; EXIT checks;
        END IF;
        IF char_length(v_claim) > 64 THEN
          v_reason := 'claim identifier is longer than 64 characters'; v_field := 'claim_id'; v_raw := v_claim; v_claim := NULL; EXIT checks;
        END IF;
        t := v_row ->> 'last_changed';
        v_marker := plb.to_marker_or_null(t);
        IF v_marker IS NULL THEN
          v_reason := CASE WHEN t IS NULL OR t = '' THEN 'missing last-changed marker' ELSE 'last-changed marker is not a UTC time' END;
          v_field := 'last_changed'; v_raw := t; EXIT checks;
        END IF;
        t := v_row ->> 'fill_date';
        v_date := plb.to_date_or_null(t);
        IF v_date IS NULL THEN
          v_reason := CASE WHEN t IS NULL OR t = '' THEN 'missing fill date' ELSE 'impossible fill date' END;
          v_field := 'fill_date'; v_raw := t; EXIT checks;
        END IF;
        v_drug := v_row ->> 'drug_code';
        IF v_drug IS NULL OR v_drug = '' OR char_length(v_drug) > 32 THEN
          v_reason := CASE WHEN v_drug IS NULL OR v_drug = '' THEN 'missing drug code' ELSE 'drug code is longer than 32 characters' END;
          v_field := 'drug_code'; v_raw := v_drug; EXIT checks;
        END IF;
        t := v_row ->> 'quantity';
        IF t IS NULL OR char_length(t) > 20 OR t !~ '^[0-9]+(\.[0-9]+)?$' THEN
          v_reason := CASE WHEN t IS NULL OR t = '' THEN 'missing quantity' WHEN char_length(t) > 20 THEN 'quantity is longer than 20 characters'
                           WHEN t ~ '^-[0-9]+(\.[0-9]+)?$' THEN 'negative quantity' ELSE 'quantity is not a number' END;
          v_field := 'quantity'; v_raw := t; EXIT checks;
        END IF;
        v_qty := t::numeric;
        t := v_row ->> 'paid';
        IF t IS NULL OR char_length(t) > 16 OR t !~ '^[0-9]+(\.[0-9]{1,2})?$' THEN
          v_reason := CASE WHEN t IS NULL OR t = '' THEN 'missing paid amount' WHEN char_length(t) > 16 THEN 'paid amount is longer than 16 characters'
                           WHEN t ~ '^-[0-9]+(\.[0-9]+)?$' THEN 'negative paid amount'
                           WHEN t ~ '^[0-9]+\.[0-9]{3,}$' THEN 'paid amount has more than two decimals'
                           ELSE 'paid amount is not a number' END;
          v_field := 'paid'; v_raw := t; EXIT checks;
        END IF;
        v_cents := (t::numeric * 100)::bigint;          -- exact: at most two decimals and sixteen characters were accepted
        v_fp := plb.content_fingerprint(v_claim, v_date, v_drug, v_qty, v_cents);

        SELECT * INTO v_old FROM plb.claim WHERE store_id = v_run.store_id AND claim_id = v_claim FOR UPDATE;
        IF NOT FOUND THEN
          INSERT INTO plb.claim (store_id, claim_id, fill_date, drug_code, quantity, paid_cents, last_changed, fingerprint,
                                 first_run, last_run, updated_at)
          VALUES (v_run.store_id, v_claim, v_date, v_drug, v_qty, v_cents, v_marker, v_fp, p_run, p_run, v_now);
          v_what := 'inserted';
        ELSIF v_marker > v_old.last_changed THEN        -- the rule for old and new (L-7): the newer marker wins
          INSERT INTO plb.claim_history (store_id, claim_id, fill_date, drug_code, quantity, paid_cents, last_changed,
                                         fingerprint, stored_by_run, replaced_by_run, replaced_at)
          VALUES (v_old.store_id, v_old.claim_id, v_old.fill_date, v_old.drug_code, v_old.quantity, v_old.paid_cents,
                  v_old.last_changed, v_old.fingerprint, v_old.last_run, p_run, v_now);
          UPDATE plb.claim SET fill_date = v_date, drug_code = v_drug, quantity = v_qty, paid_cents = v_cents,
                 last_changed = v_marker, fingerprint = v_fp, last_run = p_run, updated_at = v_now
           WHERE store_id = v_run.store_id AND claim_id = v_claim;
          v_what := 'updated';
        ELSIF v_marker < v_old.last_changed THEN        -- an older version: seen, not applied
          v_what := 'stale';
        ELSIF v_fp = v_old.fingerprint THEN             -- same marker, same content
          v_what := 'unchanged';
        ELSE                                            -- same marker, different content: the feed contradicts itself
          v_reason := 'same last-changed marker, different content'; v_field := 'last_changed'; v_raw := v_row ->> 'last_changed';
        END IF;
      END checks;
      IF v_reason IS NOT NULL THEN
        INSERT INTO plb.rejected_row (run_id, store_id, page_no, row_no, claim_id, reason, field_name, raw_text)
        VALUES (p_run, v_run.store_id, p_page, v_no, v_claim, v_reason, v_field, left(v_raw, 64));
        v_what := 'rejected';
      END IF;
    EXCEPTION WHEN data_exception OR integrity_constraint_violation OR program_limit_exceeded THEN
      -- The last line of defence: a value none of the checks above foresaw. What this row did is undone; the row is rejected alone.
      INSERT INTO plb.rejected_row (run_id, store_id, page_no, row_no, reason)
      VALUES (p_run, v_run.store_id, p_page, v_no, 'row could not be stored');
      v_what := 'rejected';
    END;
    IF v_what = 'inserted' THEN v_ins := v_ins + 1;
    ELSIF v_what = 'updated' THEN v_upd := v_upd + 1;
    ELSIF v_what = 'rejected' THEN v_rej := v_rej + 1;
    ELSE v_unch := v_unch + 1; IF v_what = 'stale' THEN v_stale := v_stale + 1; END IF;
    END IF;
  END LOOP;

  -- Unknown field names: plain names only; anything else is counted under a fixed label (Addendum 01, Q2).
  v_unknown := v_run.unknown_fields;
  FOR k, v_count IN SELECT * FROM jsonb_each_text(coalesce(p_unknown, '{}')) LOOP
    CONTINUE WHEN v_count !~ '^[0-9]{1,9}$';
    v_name := CASE WHEN k ~ '^[A-Za-z0-9_]{1,64}$' THEN k ELSE 'unnamed field' END;
    v_unknown := jsonb_set(v_unknown, ARRAY[v_name], to_jsonb(coalesce((v_unknown ->> v_name)::integer, 0) + v_count::integer));
  END LOOP;
  UPDATE plb.import_run SET received = received + v_n, inserted = inserted + v_ins, updated = updated + v_upd,
         unchanged = unchanged + v_unch, rejected = rejected + v_rej, stale = stale + v_stale,
         pages_stored = pages_stored + 1, last_stored_page = p_page, unknown_fields = v_unknown
   WHERE run_id = p_run;
  RETURN json_build_object('status', 'stored', 'rows', v_n, 'inserted', v_ins, 'updated', v_upd, 'unchanged', v_unch,
                           'rejected', v_rej)::text;
END $$;

-- Progress can be recorded only for a page this run has already stored.
CREATE FUNCTION plb.record_progress(p_run bigint, p_page integer) RETURNS text
LANGUAGE plpgsql SECURITY DEFINER SET search_path = plb, pg_temp AS
$$
DECLARE v_run plb.import_run;
BEGIN
  SELECT * INTO v_run FROM plb.import_run WHERE run_id = p_run;
  IF NOT FOUND OR v_run.status <> 'running' OR NOT plb.run_is_mine(p_run) THEN
    RAISE EXCEPTION 'PLB02 the run is not open in this session' USING ERRCODE = 'P0001';
  END IF;
  IF p_page <> v_run.progress_page + 1 OR p_page > v_run.last_stored_page THEN
    RAISE EXCEPTION 'PLB06 progress can only be recorded for the next page, after it is stored' USING ERRCODE = 'P0001';
  END IF;
  PERFORM plb.tick(v_run.store_id);
  UPDATE plb.import_run SET progress_page = p_page WHERE run_id = p_run;
  RETURN json_build_object('progress_page', p_page)::text;
END $$;

CREATE FUNCTION plb.close_run(p_run bigint, p_reached_last_page boolean, p_reason text) RETURNS text
LANGUAGE plpgsql SECURITY DEFINER SET search_path = plb, pg_temp AS
$$
DECLARE v_run plb.import_run; v_status text;
BEGIN
  SELECT * INTO v_run FROM plb.import_run WHERE run_id = p_run;
  IF NOT FOUND OR v_run.status <> 'running' OR NOT plb.run_is_mine(p_run) THEN
    RAISE EXCEPTION 'PLB02 the run is not open in this session' USING ERRCODE = 'P0001';
  END IF;
  IF p_reason NOT IN ('reached the last page', 'the feed returned an error', 'a page arrived cut short', 'stopped before the last page',
                      'a database error stopped the run') THEN
    RAISE EXCEPTION 'PLB07 unknown end reason' USING ERRCODE = 'P0001';
  END IF;
  v_status := CASE WHEN p_reached_last_page AND p_reason = 'reached the last page'
                        AND v_run.progress_page = v_run.last_stored_page THEN 'succeeded' ELSE 'incomplete' END;
  UPDATE plb.import_run SET status = v_status, reached_last_page = (v_status = 'succeeded'), ended_at = plb.tick(v_run.store_id),
         end_reason = CASE WHEN v_status = 'incomplete' AND p_reason = 'reached the last page'
                           THEN 'stopped before the last page' ELSE p_reason END
   WHERE run_id = p_run;
  DELETE FROM plb.run_session WHERE run_id = p_run;
  RETURN json_build_object('status', v_status)::text;
END $$;

REVOKE ALL ON ALL FUNCTIONS IN SCHEMA plb FROM PUBLIC;
GRANT EXECUTE ON FUNCTION plb.my_store() TO cyph_plb_reader_a, cyph_plb_reader_b;
GRANT EXECUTE ON FUNCTION plb.open_run(text, text, date, date, boolean),
                          plb.store_page(bigint, integer, json, jsonb),
                          plb.record_progress(bigint, integer),
                          plb.close_run(bigint, boolean, text) TO cyph_plb_importer;
