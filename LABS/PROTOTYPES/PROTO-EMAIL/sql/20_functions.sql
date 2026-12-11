-- PROTO-EMAIL — the controlled operations. The ONLY way the runtime role
-- writes to the ledger.
--
-- Every function granted to cyph_pem_runtime is SECURITY DEFINER, is owned by
-- cyph_pem_owner (the role that installs this file), and has a fixed
-- search_path of pg_catalog, pg_temp; every object is schema-qualified.
-- Functions whose name starts with "_" are internal and are not granted.
--
-- "p_now" is the simulated clock (E-21). No function reads the wall clock.
\set ON_ERROR_STOP on

CREATE FUNCTION email._cfg(p_name text) RETURNS bigint LANGUAGE sql STABLE SET search_path = pg_catalog, pg_temp
  AS $$ SELECT value FROM email.setting WHERE name = p_name $$;

CREATE FUNCTION email._log(p_send bigint, p_op text, p_from text, p_to text, p_actor text, p_detail text, p_now timestamptz)
RETURNS void LANGUAGE sql SET search_path = pg_catalog, pg_temp AS $$
  INSERT INTO email.send_history (send_id, seq, op, from_state, to_state, actor, detail, at)
  SELECT p_send, coalesce(max(seq), 0) + 1, p_op, p_from, p_to, p_actor, coalesce(p_detail, ''), p_now
  FROM email.send_history WHERE send_id = p_send
$$;

-- THE DUPLICATE CHECK: is there already a ledger record for this exact key?
-- (Control 2 replaces this function with one that always answers "no".)
CREATE FUNCTION email._find_send(p_report text, p_content_sha256 text, p_recipient_norm text) RETURNS bigint
LANGUAGE sql STABLE SET search_path = pg_catalog, pg_temp AS $$
  SELECT send_id FROM email.send
  WHERE report_id = p_report AND content_sha256 = p_content_sha256 AND recipient_norm = p_recipient_norm
  ORDER BY send_id LIMIT 1
$$;

-- A report version is registered by its content hash. Registering the same hash again changes nothing.
CREATE FUNCTION email.register_report_version(p_report text, p_content_sha256 text, p_now timestamptz) RETURNS int
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
DECLARE v_no int; v_prev text;
BEGIN
  PERFORM 1 FROM email.report WHERE report_id = p_report FOR UPDATE;
  IF NOT FOUND THEN RAISE EXCEPTION 'UNKNOWN_REPORT: no report %', p_report; END IF;
  SELECT version_no INTO v_no FROM email.report_version WHERE report_id = p_report AND content_sha256 = p_content_sha256;
  IF FOUND THEN RETURN v_no; END IF;
  SELECT version_no, content_sha256 INTO v_no, v_prev FROM email.report_version WHERE report_id = p_report ORDER BY version_no DESC LIMIT 1;
  INSERT INTO email.report_version VALUES (p_report, p_content_sha256, coalesce(v_no, 0) + 1, v_prev, p_now);
  RETURN coalesce(v_no, 0) + 1;
END $$;

-- Queue a send, or reuse the existing ledger record for the same key.
-- Refuses, before anything is queued: a malformed or non-test recipient, and
-- any pairing of one pharmacy's report with another pharmacy's Reply-To or
-- recipient list.
CREATE FUNCTION email.request_send(
  p_pharmacy text, p_report text, p_content_sha256 text, p_recipient text, p_from text, p_reply_to text,
  p_mode text, p_subject text, p_rendered_sha256 text, p_actor text, p_now timestamptz,
  OUT o_send_id bigint, OUT o_outcome text, OUT o_state text, OUT o_key text)
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
DECLARE
  v_norm text := email.normalize_recipient(p_recipient);
  v_ph email.pharmacy; v_rep email.report; v_pred bigint;
BEGIN
  IF v_norm IS NULL OR v_norm !~ '^[^@[:space:]]+@[^@[:space:]]+$' THEN
    RAISE EXCEPTION 'MALFORMED_RECIPIENT: the recipient is not one address';
  END IF;
  IF NOT email.is_reserved_test_address(v_norm) THEN
    RAISE EXCEPTION 'RECIPIENT_NOT_RESERVED_TEST_DOMAIN: only reserved test domains may be queued in this prototype';
  END IF;
  SELECT * INTO v_ph FROM email.pharmacy WHERE pharmacy_id = p_pharmacy;
  IF NOT FOUND THEN RAISE EXCEPTION 'UNKNOWN_PHARMACY: no pharmacy %', p_pharmacy; END IF;
  SELECT * INTO v_rep FROM email.report WHERE report_id = p_report;
  IF NOT FOUND THEN RAISE EXCEPTION 'UNKNOWN_REPORT: no report %', p_report; END IF;
  IF v_rep.pharmacy_id <> p_pharmacy THEN
    RAISE EXCEPTION 'CROSS_PHARMACY_REPORT: report % does not belong to pharmacy %', p_report, p_pharmacy;
  END IF;
  IF p_reply_to IS DISTINCT FROM v_ph.reply_to THEN
    IF EXISTS (SELECT 1 FROM email.pharmacy WHERE reply_to = p_reply_to) THEN
      RAISE EXCEPTION 'CROSS_PHARMACY_REPLY_TO: the Reply-To belongs to another pharmacy';
    END IF;
    RAISE EXCEPTION 'REPLY_TO_MISMATCH: the Reply-To is not this pharmacy''s';
  END IF;
  IF p_from IS DISTINCT FROM v_ph.from_address THEN RAISE EXCEPTION 'FROM_MISMATCH: the From address is not this pharmacy''s'; END IF;
  IF NOT EXISTS (SELECT 1 FROM email.pharmacy_recipient WHERE pharmacy_id = p_pharmacy AND recipient_norm = v_norm) THEN
    IF EXISTS (SELECT 1 FROM email.pharmacy_recipient WHERE recipient_norm = v_norm) THEN
      RAISE EXCEPTION 'CROSS_PHARMACY_RECIPIENT: the recipient is on another pharmacy''s list, not this one''s';
    END IF;
    RAISE EXCEPTION 'RECIPIENT_NOT_LISTED: the recipient is not on this pharmacy''s list';
  END IF;
  IF NOT EXISTS (SELECT 1 FROM email.report_version WHERE report_id = p_report AND content_sha256 = p_content_sha256) THEN
    RAISE EXCEPTION 'UNKNOWN_REPORT_VERSION: this content hash is not a registered version of report %', p_report;
  END IF;
  IF p_mode IS NULL OR p_mode NOT IN ('ATTACHMENT', 'LINK') THEN RAISE EXCEPTION 'BAD_MODE: delivery mode must be ATTACHMENT or LINK'; END IF;

  o_send_id := email._find_send(p_report, p_content_sha256, v_norm);
  IF o_send_id IS NULL THEN
    SELECT s.send_id INTO v_pred FROM email.send s
     WHERE s.report_id = p_report AND s.recipient_norm = v_norm AND s.content_sha256 <> p_content_sha256
     ORDER BY s.send_id DESC LIMIT 1;
    INSERT INTO email.send AS s (pharmacy_id, report_id, content_sha256, recipient_norm, recipient_as_requested, predecessor_send_id,
                            delivery_mode, from_address, reply_to, subject, rendered_sha256, idempotency_key, created_at)
    VALUES (p_pharmacy, p_report, p_content_sha256, v_norm, p_recipient, v_pred, p_mode, p_from, p_reply_to, p_subject, p_rendered_sha256,
            'pem-' || substr(encode(sha256(convert_to(p_report || E'\n' || p_content_sha256 || E'\n' || v_norm, 'UTF8')), 'hex'), 1, 40),
            p_now)
    ON CONFLICT DO NOTHING
    RETURNING s.send_id INTO o_send_id;
    IF o_send_id IS NOT NULL THEN
      PERFORM email._log(o_send_id, 'REQUEST', NULL, 'PREPARED', p_actor, '', p_now);
      SELECT 'CREATED', s.state, s.idempotency_key INTO o_outcome, o_state, o_key FROM email.send s WHERE s.send_id = o_send_id;
      RETURN;
    END IF;
    o_send_id := email._find_send(p_report, p_content_sha256, v_norm);   -- another session created it first
  END IF;
  SELECT 'EXISTING', s.state, s.idempotency_key INTO o_outcome, o_state, o_key FROM email.send s WHERE s.send_id = o_send_id FOR UPDATE;
  PERFORM email._log(o_send_id, 'DUPLICATE_REQUEST', o_state, o_state, p_actor,
                     CASE WHEN p_recipient <> v_norm THEN 'recipient as requested differs from the normalized form' ELSE '' END, p_now);
END $$;

-- PREPARED -> CLAIMED. Exactly one caller wins.
CREATE FUNCTION email.claim(p_send bigint, p_worker text, p_now timestamptz) RETURNS text
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
DECLARE v_state text;
BEGIN
  UPDATE email.send SET state = 'CLAIMED', claimed_by = p_worker, claimed_at = p_now WHERE send_id = p_send AND state = 'PREPARED';
  IF FOUND THEN
    PERFORM email._log(p_send, 'CLAIM', 'PREPARED', 'CLAIMED', p_worker, '', p_now);
    RETURN 'CLAIMED';
  END IF;
  SELECT state INTO v_state FROM email.send WHERE send_id = p_send;
  RETURN 'NOT_CLAIMED:' || coalesce(v_state, 'NO_SUCH_SEND');
END $$;

-- REJECTED -> CLAIMED, only for a confirmed temporary rejection, within the bound, when due. The key is the original key.
CREATE FUNCTION email.claim_retry(p_send bigint, p_worker text, p_now timestamptz) RETURNS text
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
DECLARE r email.send;
BEGIN
  SELECT * INTO r FROM email.send WHERE send_id = p_send FOR UPDATE;
  IF NOT FOUND THEN RETURN 'NOT_CLAIMED:NO_SUCH_SEND'; END IF;
  IF r.state <> 'REJECTED' THEN RETURN 'NOT_CLAIMED:' || r.state; END IF;
  IF r.reject_kind <> 'TEMPORARY' THEN RETURN 'NOT_CLAIMED:PERMANENT_REJECTION_FINAL'; END IF;
  IF r.temp_retry_count >= email._cfg('temp_retry_bound') THEN RETURN 'NOT_CLAIMED:RETRY_BOUND_REACHED'; END IF;
  IF p_now < r.next_retry_at THEN RETURN 'NOT_CLAIMED:NOT_DUE'; END IF;
  UPDATE email.send SET state = 'CLAIMED', claimed_by = p_worker, claimed_at = p_now, temp_retry_count = temp_retry_count + 1,
                        reject_kind = NULL, reject_reason = NULL, next_retry_at = NULL
   WHERE send_id = p_send;
  PERFORM email._log(p_send, 'CLAIM_RETRY', 'REJECTED', 'CLAIMED', p_worker,
                     'retry ' || (r.temp_retry_count + 1) || ' of ' || email._cfg('temp_retry_bound') || ' after: ' || r.reject_reason || '; original key', p_now);
  RETURN 'CLAIMED';
END $$;

-- Recorded by the claimant BEFORE it calls the provider.
CREATE FUNCTION email.begin_provider_call(p_send bigint, p_worker text, p_now timestamptz) RETURNS text
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
DECLARE r email.send;
BEGIN
  SELECT * INTO r FROM email.send WHERE send_id = p_send FOR UPDATE;
  IF NOT FOUND OR r.state <> 'CLAIMED' THEN RAISE EXCEPTION 'NOT_CLAIMED_STATE: the send is %', coalesce(r.state, 'missing'); END IF;
  IF r.claimed_by <> p_worker THEN RAISE EXCEPTION 'NOT_CLAIMANT: the send is claimed by another worker'; END IF;
  UPDATE email.send SET provider_calls = provider_calls + 1, key_first_used_at = coalesce(key_first_used_at, p_now) WHERE send_id = p_send;
  PERFORM email._log(p_send, 'PROVIDER_CALL', 'CLAIMED', 'CLAIMED', p_worker, 'call ' || (r.provider_calls + 1), p_now);
  RETURN 'OK';
END $$;

-- Apply one delivery report to one send, if the matrix allows the move.
CREATE FUNCTION email._apply_event(p_send bigint, p_event_id text, p_type text, p_occurred timestamptz, p_now timestamptz) RETURNS text
LANGUAGE plpgsql SET search_path = pg_catalog, pg_temp AS $$
DECLARE r email.send; v_target text;
BEGIN
  SELECT * INTO r FROM email.send WHERE send_id = p_send FOR UPDATE;
  v_target := CASE p_type WHEN 'delivered' THEN 'DELIVERED' WHEN 'bounced' THEN 'BOUNCED' WHEN 'complained' THEN 'COMPLAINED' END;
  IF v_target IS NULL THEN RETURN 'NOT_APPLIED:UNSUPPORTED_EVENT_TYPE'; END IF;
  IF NOT (r.state = 'ACCEPTED' OR (r.state = 'DELIVERED' AND v_target = 'COMPLAINED')) THEN
    RETURN 'NOT_APPLIED:' || r.state || '_CANNOT_BECOME_' || v_target;
  END IF;
  UPDATE email.send SET state = v_target, delivery_status = v_target, delivery_reported_at = p_occurred WHERE send_id = p_send;
  PERFORM email._log(p_send, 'EVENT_' || v_target, r.state, v_target, 'provider-event', 'event ' || p_event_id, p_now);
  RETURN 'APPLIED';
END $$;

-- Once a send has a provider message identifier, apply the reports that arrived before it was known.
CREATE FUNCTION email._link_events(p_send bigint, p_now timestamptz) RETURNS void
LANGUAGE plpgsql SET search_path = pg_catalog, pg_temp AS $$
DECLARE e email.provider_event; v_msg text;
BEGIN
  SELECT provider_message_id INTO v_msg FROM email.send WHERE send_id = p_send;
  IF v_msg IS NULL THEN RETURN; END IF;
  FOR e IN SELECT * FROM email.provider_event p
            WHERE p.provider_message_id = v_msg AND p.disposition = 'PENDING_LINK'
              AND NOT EXISTS (SELECT 1 FROM email.provider_event l WHERE l.provider_event_id = p.provider_event_id AND l.disposition LIKE 'LINKED%')
            ORDER BY p.occurred_at, p.event_seq LOOP
    INSERT INTO email.provider_event (provider_event_id, provider_message_id, event_type, occurred_at, received_at, disposition, send_id)
    VALUES (e.provider_event_id, e.provider_message_id, e.event_type, e.occurred_at, p_now,
            'LINKED_' || email._apply_event(p_send, e.provider_event_id, e.event_type, e.occurred_at, p_now), p_send);
  END LOOP;
END $$;

-- CLAIMED -> ACCEPTED | REJECTED | UNRESOLVED, by the claimant only.
CREATE FUNCTION email.record_outcome(p_send bigint, p_worker text, p_outcome text, p_provider_message_id text, p_reason text, p_now timestamptz)
RETURNS text LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
DECLARE r email.send;
BEGIN
  SELECT * INTO r FROM email.send WHERE send_id = p_send FOR UPDATE;
  IF NOT FOUND OR r.state <> 'CLAIMED' THEN RAISE EXCEPTION 'NOT_CLAIMED_STATE: the send is %', coalesce(r.state, 'missing'); END IF;
  IF r.claimed_by <> p_worker THEN RAISE EXCEPTION 'NOT_CLAIMANT: the send is claimed by another worker'; END IF;
  IF p_outcome = 'ACCEPTED' THEN
    IF coalesce(p_provider_message_id, '') = '' THEN RAISE EXCEPTION 'ACCEPTANCE_NEEDS_PROVIDER_MESSAGE_ID: no provider message identifier'; END IF;
    UPDATE email.send SET state = 'ACCEPTED', acceptance_basis = 'PROVIDER_RESPONSE', acceptance_recorded_at = p_now,
                          provider_message_id = p_provider_message_id WHERE send_id = p_send;
    PERFORM email._log(p_send, 'OUTCOME_ACCEPTED', 'CLAIMED', 'ACCEPTED', p_worker, 'accepted by provider as ' || p_provider_message_id, p_now);
    PERFORM email._link_events(p_send, p_now);
  ELSIF p_outcome IN ('REJECTED_PERMANENT', 'REJECTED_TEMPORARY') THEN
    IF coalesce(p_reason, '') = '' THEN RAISE EXCEPTION 'REJECTION_NEEDS_REASON: the provider''s reason must be kept'; END IF;
    UPDATE email.send SET state = 'REJECTED', reject_kind = substr(p_outcome, 10), reject_reason = p_reason,
                          next_retry_at = CASE WHEN p_outcome = 'REJECTED_TEMPORARY'
                                               THEN p_now + make_interval(secs => email._cfg('temp_retry_delay_seconds') * (temp_retry_count + 1)) END
     WHERE send_id = p_send;
    PERFORM email._log(p_send, 'OUTCOME_' || p_outcome, 'CLAIMED', 'REJECTED', p_worker, p_reason, p_now);
  ELSIF p_outcome = 'UNRESOLVED' THEN
    IF coalesce(p_reason, '') = '' THEN RAISE EXCEPTION 'UNRESOLVED_NEEDS_REASON: say why the outcome is unknown'; END IF;
    UPDATE email.send SET state = 'UNRESOLVED', unresolved_reason = p_reason WHERE send_id = p_send;
    PERFORM email._log(p_send, 'OUTCOME_UNRESOLVED', 'CLAIMED', 'UNRESOLVED', p_worker, p_reason, p_now);
  ELSE
    RAISE EXCEPTION 'BAD_OUTCOME: %', p_outcome;
  END IF;
  RETURN (SELECT state FROM email.send WHERE send_id = p_send);
END $$;

-- A claim older than the lease with no recorded outcome becomes UNRESOLVED. It is never sent again from here.
CREATE FUNCTION email.recover_abandoned(p_worker text, p_now timestamptz) RETURNS int
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
DECLARE r email.send; n int := 0;
BEGIN
  FOR r IN SELECT * FROM email.send WHERE state = 'CLAIMED' AND claimed_at + make_interval(secs => email._cfg('claim_lease_seconds')) <= p_now
           ORDER BY send_id FOR UPDATE LOOP
    UPDATE email.send SET state = 'UNRESOLVED', unresolved_reason = 'ABANDONED_CLAIM' WHERE send_id = r.send_id;
    PERFORM email._log(r.send_id, 'RECOVER_ABANDONED', 'CLAIMED', 'UNRESOLVED', p_worker,
                       'claim by ' || r.claimed_by || ' had no recorded outcome; provider calls started: ' || r.provider_calls, p_now);
    n := n + 1;
  END LOOP;
  RETURN n;
END $$;

-- Reconciling an UNRESOLVED send by repeating the call with the ORIGINAL key.
-- Allowed only inside this ledger's key retention window. The send stays
-- UNRESOLVED, on the original attempt, while the call is made.
CREATE FUNCTION email.begin_reconcile_retry(p_send bigint, p_worker text, p_now timestamptz) RETURNS text
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
DECLARE r email.send;
BEGIN
  SELECT * INTO r FROM email.send WHERE send_id = p_send FOR UPDATE;
  IF NOT FOUND OR r.state <> 'UNRESOLVED' THEN RAISE EXCEPTION 'NOT_UNRESOLVED: the send is %', coalesce(r.state, 'missing'); END IF;
  IF r.key_first_used_at IS NOT NULL AND p_now >= r.key_first_used_at + make_interval(secs => email._cfg('key_retention_seconds')) THEN
    RAISE EXCEPTION 'KEY_EXPIRED: a same-key retry is outside the key retention window; use status reconciliation or a recorded human decision';
  END IF;
  UPDATE email.send SET provider_calls = provider_calls + 1, key_first_used_at = coalesce(key_first_used_at, p_now) WHERE send_id = p_send;
  PERFORM email._log(p_send, 'RECONCILE_RETRY_CALL', 'UNRESOLVED', 'UNRESOLVED', p_worker, 'same key; call ' || (r.provider_calls + 1), p_now);
  RETURN 'OK';
END $$;

-- A reconciliation attempt that settled nothing. The send stays UNRESOLVED.
CREATE FUNCTION email.note_still_unresolved(p_send bigint, p_worker text, p_detail text, p_now timestamptz) RETURNS text
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
BEGIN
  PERFORM 1 FROM email.send WHERE send_id = p_send AND state = 'UNRESOLVED' FOR UPDATE;
  IF NOT FOUND THEN RAISE EXCEPTION 'NOT_UNRESOLVED: the send is not unresolved'; END IF;
  PERFORM email._log(p_send, 'STILL_UNRESOLVED', 'UNRESOLVED', 'UNRESOLVED', p_worker, p_detail, p_now);
  RETURN 'UNRESOLVED';
END $$;

-- UNRESOLVED -> ACCEPTED | REJECTED, by exactly one of three recorded methods.
--   SAME_KEY_RETRY, STATUS_QUERY : provider evidence. ACCEPTED needs the provider message identifier.
--   HUMAN_DECISION               : who and why are recorded. It can say "treat as accepted" or
--                                  "treat as not sent" (final). It cannot establish delivery.
CREATE FUNCTION email.resolve_unresolved(p_send bigint, p_method text, p_result text, p_reject_kind text, p_provider_message_id text,
                                         p_reason text, p_actor text, p_why text, p_now timestamptz)
RETURNS text LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
DECLARE r email.send;
BEGIN
  SELECT * INTO r FROM email.send WHERE send_id = p_send FOR UPDATE;
  IF NOT FOUND OR r.state <> 'UNRESOLVED' THEN RAISE EXCEPTION 'NOT_UNRESOLVED: the send is %', coalesce(r.state, 'missing'); END IF;
  IF p_method IS NULL OR p_method NOT IN ('SAME_KEY_RETRY', 'STATUS_QUERY', 'HUMAN_DECISION') THEN RAISE EXCEPTION 'BAD_METHOD: %', p_method; END IF;
  IF p_method = 'HUMAN_DECISION' THEN
    IF p_result IN ('DELIVERED', 'BOUNCED', 'COMPLAINED') THEN
      RAISE EXCEPTION 'HUMAN_DECISION_CANNOT_ESTABLISH_DELIVERY: delivery needs a provider report';
    END IF;
    IF coalesce(p_actor, '') = '' OR coalesce(p_why, '') = '' THEN RAISE EXCEPTION 'HUMAN_DECISION_NEEDS_WHO_AND_WHY: both are required'; END IF;
    IF coalesce(p_provider_message_id, '') <> '' THEN RAISE EXCEPTION 'HUMAN_DECISION_HAS_NO_PROVIDER_EVIDENCE: a person cannot supply a provider message identifier'; END IF;
  END IF;
  IF p_result = 'ACCEPTED' THEN
    IF p_method <> 'HUMAN_DECISION' AND coalesce(p_provider_message_id, '') = '' THEN
      RAISE EXCEPTION 'ACCEPTANCE_NEEDS_PROVIDER_MESSAGE_ID: no provider message identifier';
    END IF;
    UPDATE email.send SET state = 'ACCEPTED', unresolved_reason = NULL, acceptance_basis = p_method, acceptance_recorded_at = p_now,
                          provider_message_id = nullif(p_provider_message_id, '') WHERE send_id = p_send;
    PERFORM email._log(p_send, 'RESOLVE_' || p_method, 'UNRESOLVED', 'ACCEPTED', p_actor,
                       CASE WHEN p_method = 'HUMAN_DECISION' THEN 'decision by ' || p_actor || ': ' || p_why
                            ELSE 'provider holds ' || p_provider_message_id END, p_now);
    PERFORM email._link_events(p_send, p_now);
  ELSIF p_result = 'REJECTED' THEN
    IF p_method = 'HUMAN_DECISION' THEN p_reject_kind := 'PERMANENT'; p_reason := 'HUMAN_DECISION by ' || p_actor || ': ' || p_why; END IF;
    IF p_reject_kind IS NULL OR p_reject_kind NOT IN ('PERMANENT', 'TEMPORARY') OR coalesce(p_reason, '') = '' THEN
      RAISE EXCEPTION 'REJECTION_NEEDS_KIND_AND_REASON: both are required';
    END IF;
    UPDATE email.send SET state = 'REJECTED', unresolved_reason = NULL, reject_kind = p_reject_kind, reject_reason = p_reason,
                          next_retry_at = CASE WHEN p_reject_kind = 'TEMPORARY'
                                               THEN p_now + make_interval(secs => email._cfg('temp_retry_delay_seconds') * (temp_retry_count + 1)) END
     WHERE send_id = p_send;
    PERFORM email._log(p_send, 'RESOLVE_' || p_method, 'UNRESOLVED', 'REJECTED', p_actor, p_reject_kind || ': ' || p_reason, p_now);
  ELSE
    RAISE EXCEPTION 'BAD_RESULT: %', p_result;
  END IF;
  RETURN (SELECT state FROM email.send WHERE send_id = p_send);
END $$;

-- A delivery report from the provider. Harmless when repeated, out of order, or about a message we do not know.
CREATE FUNCTION email.ingest_event(p_event_id text, p_provider_message_id text, p_type text, p_occurred timestamptz, p_now timestamptz)
RETURNS text LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
DECLARE v_send bigint; v_disp text;
BEGIN
  IF coalesce(p_event_id, '') = '' OR coalesce(p_provider_message_id, '') = '' OR coalesce(p_type, '') = '' THEN
    RAISE EXCEPTION 'MALFORMED_EVENT: event id, provider message id and type are required';
  END IF;
  PERFORM pg_advisory_xact_lock(hashtext(p_event_id));
  SELECT send_id INTO v_send FROM email.send WHERE provider_message_id = p_provider_message_id ORDER BY send_id LIMIT 1;
  IF EXISTS (SELECT 1 FROM email.provider_event WHERE provider_event_id = p_event_id) THEN
    v_disp := 'DUPLICATE';
  ELSIF v_send IS NULL THEN
    v_disp := 'PENDING_LINK';
  ELSE
    v_disp := email._apply_event(v_send, p_event_id, p_type, p_occurred, p_now);
  END IF;
  INSERT INTO email.provider_event (provider_event_id, provider_message_id, event_type, occurred_at, received_at, disposition, send_id)
  VALUES (p_event_id, p_provider_message_id, p_type, p_occurred, p_now, v_disp, v_send);
  RETURN v_disp;
END $$;

-- Intentional resend of the same version: disabled (contract v1.0). Always refuses.
CREATE FUNCTION email.resend_same_version(p_send bigint, p_actor text, p_why text, p_now timestamptz) RETURNS text
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
BEGIN
  RAISE EXCEPTION 'RESEND_DISABLED: an intentional resend of the same report version is disabled in this prototype; who may authorise one is an open product decision';
END $$;

REVOKE ALL ON ALL FUNCTIONS IN SCHEMA email FROM PUBLIC;
GRANT EXECUTE ON FUNCTION
  email.register_report_version(text, text, timestamptz),
  email.request_send(text, text, text, text, text, text, text, text, text, text, timestamptz),
  email.claim(bigint, text, timestamptz),
  email.claim_retry(bigint, text, timestamptz),
  email.begin_provider_call(bigint, text, timestamptz),
  email.record_outcome(bigint, text, text, text, text, timestamptz),
  email.recover_abandoned(text, timestamptz),
  email.begin_reconcile_retry(bigint, text, timestamptz),
  email.note_still_unresolved(bigint, text, text, timestamptz),
  email.resolve_unresolved(bigint, text, text, text, text, text, text, text, timestamptz),
  email.ingest_event(text, text, text, timestamptz, timestamptz),
  email.resend_same_version(bigint, text, text, timestamptz)
TO cyph_pem_runtime;
