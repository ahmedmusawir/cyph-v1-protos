#!/usr/bin/env bash
# Publication failure seen from a second database session.
#   second_session.sh OUT_DIR SOURCE CALC_PERIOD
# The identity SOURCE:CALC_PERIOD must be staged with a verified publication date.
#
# Part 1 (held open): publisher session A opens a transaction, runs the real
#   refdata.publish_release (release and all price rows written, uncommitted),
#   pauses, then fails by a forced error before commit. Observer session B is
#   ONE persistent session with a different backend PID. It records what it can
#   see before A starts, while A is paused inside its transaction, and after A
#   has failed and gone.
# Part 2 (mid-statement): a deliberately defective staged release (row 3 of 5
#   breaks a constraint of the published table) is published; the INSERT fails
#   partway through the rows. Separate observer sessions look before and after.
# Nothing here changes the pipeline; the defect lives only in test staging rows.
set -uo pipefail
. "$(dirname "$0")/guard.sh"
prd_guard runtime
OUT="${1:?out dir}"; SOURCE="${2:?source}"; PERIOD="${3:?calc period}"; mkdir -p "$OUT"
SID="$("${PRD_PSQL[@]}" -At -v s="$SOURCE" -v p="$PERIOD" <<'SQL'
SELECT stage_id FROM refdata.stage WHERE source_code = :'s' AND calc_period = :'p' AND status = 'STAGED' AND publication_date IS NOT NULL;
SQL
)"
[ -n "$SID" ] || { echo "no publishable stage for $SOURCE:$PERIOD" >&2; exit 2; }
OBS="format('observer_pid=%s|releases=[%s]|price_rows=%s|lookup FUL 00002-3227-30 on 2026-07-01 lag 0=%s', pg_backend_pid(),
  (SELECT string_agg(release_key, ' ' ORDER BY release_id) FROM refdata.release), (SELECT count(*) FROM refdata.price),
  (SELECT outcome || ':' || coalesce(release_key, '') || ':' || coalesce(rate_raw, '') FROM refdata.lookup('FUL', '00002-3227-30', DATE '2026-07-01', 0)))"

# ---- Part 1
PGAPPNAME=refdata-observer-B "${PRD_PSQL[@]}" -At > "$OUT/session_B.log" 2>&1 <<SQL &
SELECT 'B|session|application_name=' || current_setting('application_name') || '|backend_pid=' || pg_backend_pid() || '|backend_start=' || backend_start FROM pg_stat_activity WHERE pid = pg_backend_pid();
SELECT 'B|before|' || $OBS;
DO \$\$ BEGIN
  FOR i IN 1..600 LOOP
    PERFORM pg_stat_clear_snapshot();
    EXIT WHEN EXISTS (SELECT 1 FROM pg_stat_activity WHERE application_name = 'refdata-publisher-A' AND wait_event = 'PgSleep');
    PERFORM pg_sleep(0.05);
  END LOOP;
END \$\$;
SELECT 'B|sees A|publisher_pid=' || pid || '|state=' || state || '|wait_event=' || wait_event || '|in_transaction=' || (xact_start IS NOT NULL)
  FROM pg_stat_activity WHERE application_name = 'refdata-publisher-A';
SELECT 'B|during|' || $OBS;
DO \$\$ BEGIN
  FOR i IN 1..600 LOOP
    PERFORM pg_stat_clear_snapshot();
    EXIT WHEN NOT EXISTS (SELECT 1 FROM pg_stat_activity WHERE application_name = 'refdata-publisher-A');
    PERFORM pg_sleep(0.05);
  END LOOP;
END \$\$;
SELECT 'B|publisher sessions still connected=' || count(*) FROM pg_stat_activity WHERE application_name = 'refdata-publisher-A';
SELECT 'B|after|' || $OBS;
SQL
BPID=$!
for _ in $(seq 1 100); do grep -q '^B|before|' "$OUT/session_B.log" 2>/dev/null && break; sleep 0.1; done
PGAPPNAME=refdata-publisher-A "${PRD_PSQL[@]}" -At -v sid="$SID" > "$OUT/session_A.log" 2>&1 <<'SQL'
BEGIN;
SELECT 'A|session|application_name=' || current_setting('application_name') || '|backend_pid=' || pg_backend_pid() || '|txid=' || txid_current();
SELECT 'A|publish_release(' || :sid || ') returned release_id=' || refdata.publish_release(:sid);
SELECT 'A|inside its own uncommitted transaction A sees releases=[' || (SELECT string_agg(release_key, ' ' ORDER BY release_id) FROM refdata.release) || ']|price_rows=' || (SELECT count(*) FROM refdata.price);
SELECT 'A|pausing inside the transaction' FROM pg_sleep(0);
SELECT 'A|pause over' FROM pg_sleep(3);
DO $$ BEGIN RAISE EXCEPTION 'FORCED FAILURE (test): publication aborted midway, before commit'; END $$;
COMMIT;
SELECT 'A|THIS LINE MUST NOT APPEAR';
SQL
echo "A|psql exit status=$?" >> "$OUT/session_A.log"
wait "$BPID"; echo "B|psql exit status=$?" >> "$OUT/session_B.log"
"${PRD_PSQL[@]}" -At -v sid="$SID" > "$OUT/after_part1.log" 2>&1 <<'SQL'
SELECT 'stage ' || stage_id || ' status=' || status || ' release_id=' || coalesce(release_id::text, 'none') FROM refdata.stage WHERE stage_id = :sid;
SQL

# ---- Part 2
one_shot() { PGAPPNAME="refdata-observer-$1" "${PRD_PSQL[@]}" -At -c "SELECT '$1|' || $OBS" ; }
{
  one_shot C-before
  DID="$("${PRD_PSQL[@]}" -At <<'SQL'
INSERT INTO refdata.stage (source_code, calc_period, synthetic, file_name, retrieval_sha256, content_sha256, byte_count, row_count,
       status, status_reason, publication_date, publication_evidence_sha256)
VALUES ('AAC', '2026-09', true, 'DEFECTIVE STAGE (test input, not a file)', repeat('d', 64), repeat('e', 64), 0, 5,
       'STAGED', 'test: defective rows placed directly in staging', DATE '2026-09-10', repeat('f', 64)) RETURNING stage_id \gset
INSERT INTO refdata.stage_row VALUES
 (:stage_id, 2, '99999-0001-01', '99999000101', '1.00000', 1.00000, 'EA'),
 (:stage_id, 3, '99999-0001-02', '99999000102', '2.00000', 2.00000, 'EA'),
 (:stage_id, 4, '99999-0002-1',  '9999900021',  '3.00000', 3.00000, 'ML'),
 (:stage_id, 5, '99999-0004-05', '99999000405', '4.00000', 4.00000, 'EA'),
 (:stage_id, 6, '99999-0005-30', '99999000530', '5.00000', 5.00000, 'EA');
SELECT :stage_id;
SQL
)"
  echo "defective stage_id=$DID (row 3 of 5 carries a ten-digit identifier)"
  PGAPPNAME=refdata-publisher-D "${PRD_PSQL[@]}" -At -v sid="$DID" <<'SQL'
BEGIN;
SELECT 'D|backend_pid=' || pg_backend_pid();
SELECT 'D|publish_release returned ' || refdata.publish_release(:sid);
COMMIT;
SQL
  echo "D|psql exit status=$?"
  one_shot C-after
  "${PRD_PSQL[@]}" -At -v sid="$DID" <<'SQL'
UPDATE refdata.stage SET status = 'REJECTED', status_reason = 'test: defective stage; publication failed midway and nothing was published' WHERE stage_id = :sid;
SELECT 'defective stage ' || stage_id || ' closed as ' || status || '; releases for AAC:2026-09=' || (SELECT count(*) FROM refdata.release WHERE release_key = 'AAC:2026-09') FROM refdata.stage WHERE stage_id = :sid;
SQL
} > "$OUT/part2.log" 2>&1
cat "$OUT/session_B.log" "$OUT/session_A.log" "$OUT/after_part1.log" "$OUT/part2.log"
