#!/usr/bin/env bash
# One full campaign, starting from an EMPTY dedicated database.
#   campaign.sh OUT_DIR
# Writes OUT_DIR/steps.log (everything, in order), OUT_DIR/actual/*.csv (the
# outcome files compared with fixtures/expected and between campaigns) and the
# logs of the second-session, permission and rate-verification steps.
# Exit 0 only if every expectation passes.
set -uo pipefail
. "$(dirname "$0")/guard.sh"
OUT="$(mkdir -p "${1:?out dir}" && cd "$1" && pwd)"; mkdir -p "$OUT/actual"
EXPECTED="${REFDATA_EXPECTED_DIR:-$PRD_ROOT/fixtures/expected}"
cd "$PRD_ROOT"; F=fixtures; P="bash scripts/pipeline.sh"; LOG="$OUT/steps.log"; : > "$LOG"
: > "$OUT/assertions_detail.txt"; echo "check_id,result" > "$OUT/actual/assertions.csv"
echo "step,source,calc_period,file,decision,rows,reasons" > "$OUT/actual/load_outcomes.csv"
say() { echo; echo "### $*"; } >> "$LOG"
q() { "${PRD_PSQL[@]}" -At -c "$1"; }
assert() {  # id, description, actual, expected
  local r=FAIL; [ "$3" = "$4" ] && r=PASS
  echo "$1,$r" >> "$OUT/actual/assertions.csv"
  printf '%s %s — %s\n    actual:   %s\n    expected: %s\n' "$1" "$r" "$2" "$3" "$4" >> "$OUT/assertions_detail.txt"
}
N=0
load() {  # source period file [--synthetic]
  N=$((N + 1)); local line; line="$($P load "$@" 2>&1)"; echo "$line" >> "$LOG"
  local dec rows reasons
  dec="$(echo "$line" | sed -n 's/.* decision=\([A-Z_]*\).*/\1/p')"; rows="$(echo "$line" | sed -n 's/.* rows=\([0-9]*\).*/\1/p')"
  reasons="$(echo "$line" | sed -n 's/.* reasons=\[\(.*\)\]$/\1/p')"
  echo "$(printf 'L%02d' "$N"),$1,$2,$(basename "$3"),$dec,$rows,$reasons" >> "$OUT/actual/load_outcomes.csv"
  LAST="$dec"
}
run() { LAST="$("$@" 2>&1)"; echo "$LAST" >> "$LOG"; }
verify() {  # release_key file ndc_col rate_col unit_col
  "${PRD_PSQL[@]}" --csv -t -v k="$1" > "$OUT/rate_export_${1/:/_}.csv" <<'SQL'
SELECT line_no, ndc_raw, ndc11, rate_raw, rate_dec, unit FROM refdata.price
 WHERE release_id = (SELECT release_id FROM refdata.release WHERE release_key = :'k') ORDER BY line_no;
SQL
  local line; line="$1 $(python3 -I scripts/verify_rates.py "$2" "$3" "$4" "$5" "$OUT/rate_export_${1/:/_}.csv")"
  echo "$line" | tee -a "$OUT/rate_verification.log" >> "$LOG"
  case "$line" in *VERIFIED) ;; *) RATES_OK=no ;; esac
}
RATES_OK=yes
counts() { q "select (select count(*) from refdata.release) || ' releases, ' || (select count(*) from refdata.price) || ' prices'"; }
FULV=(NDC "ACA FUL" "MDR Unit Type")

say "S00 environment, guard, empty database"
{ date -u +"started_utc=%Y-%m-%dT%H:%M:%SZ"; echo "os=$(uname -sr)"; echo "python=$(python3 -I -V 2>&1)"; echo "bash=$BASH_VERSION"; } > "$OUT/environment.txt"
bash scripts/guard_selftest.sh > "$OUT/guard_selftest.log" 2>&1; assert A00 "guard self-test passes" "$?" 0
bash scripts/reset_schema.sh >> "$LOG" 2>&1 || { echo "reset failed" >&2; exit 2; }
prd_guard runtime
{ prd_versions; echo "database=$(q 'select current_database()') runtime_role=$(q 'select current_user') runtime_is_superuser=$(q "select rolsuper from pg_roles where rolname = current_user")"
  echo "owner_role=$PRD_OWNER owner_is_superuser=$(q "select rolsuper from pg_roles where rolname = '$PRD_OWNER'")"; } >> "$OUT/environment.txt"
sha256sum --quiet -c fixtures/FIXTURES_SHA256.txt >> "$LOG" 2>&1; assert A01 "fixtures match fixtures/FIXTURES_SHA256.txt" "$?" 0
assert A02 "database starts empty" "$(counts), $(q 'select count(*) from refdata.audit') audit rows, $(q 'select count(*) from refdata.stage') stages" "0 releases, 0 prices, 0 audit rows, 0 stages"
run $P lookup FUL 00002-3227-30 2026-06-01 0
assert A03 "lookup with nothing published" "${LAST%%,*}" "NO_RELEASE_IN_FORCE"

say "S01 rejected releases: each is refused as a whole"
for f in $F/rejects/r0*.csv; do load FUL 2026-04 "$f" --synthetic; done
assert A04 "8 rejected files, nothing published, no staged rows" "$(counts), $(q "select count(*) from refdata.stage where status = 'REJECTED'") rejected stages, $(q 'select count(*) from refdata.stage_row') staged rows" "0 releases, 0 prices, 8 rejected stages, 0 staged rows"
run $P load AAC 2026-04 $F/synthetic/aac_synthetic_2026_04.csv
assert A05 "AAC without the synthetic marker is refused before the database" "$(echo "$LAST" | grep -c 'REFUSED: AAC exists only as synthetic fixtures')" 1

say "S02 FUL April: staged, no verified publication date, HTTP 403, then verified and published"
load FUL 2026-04 $F/ful_slice/ful_slice_2026_04.csv
run $P publish FUL 2026-04
assert A06 "publish before any update check stays staged" "$(echo "$LAST" | sed 's/.*result=\([A-Z_]*\).*/\1/')" STAYS_STAGED
run $P check-updates FUL 403 $F/listing/http_403_forbidden.html
assert A07 "HTTP 403 is reported as could-not-check" "$(echo "$LAST" | sed 's/.*outcome=\([A-Z_]*\).*/\1/')" COULD_NOT_CHECK
run $P publish FUL 2026-04
assert A08 "after 403 the release stays staged and says why" "$(echo "$LAST" | sed 's/.*result=//')" 'STAYS_STAGED message="could not check for updates"'
assert A09 "after 403 nothing is published" "$(counts)" "0 releases, 0 prices"
run $P check-updates FUL 200 $F/listing/ful_listing_through_2026_04.json
run $P publish FUL 2026-04
assert A10 "April published once its publication date is verified" "$(counts)" "1 releases, 29 prices"
verify FUL:2026-04 $F/ful_slice/ful_slice_2026_04.csv "${FULV[@]}"

say "S03 FUL May"
load FUL 2026-05 $F/ful_slice/ful_slice_2026_05.csv
run $P check-updates FUL 200 $F/listing/ful_listing_through_2026_05.json
run $P publish FUL 2026-05
verify FUL:2026-05 $F/ful_slice/ful_slice_2026_05.csv "${FULV[@]}"

say "S04 FUL June: unverified update leaves good data available; failed publication seen from a second session"
load FUL 2026-06 $F/ful_slice/ful_slice_2026_06.csv
run $P check-updates FUL 403 $F/listing/http_403_forbidden.html
run $P publish FUL 2026-06
assert A11 "June stays staged after 403" "$(echo "$LAST" | sed 's/.*result=//')" 'STAYS_STAGED message="could not check for updates"'
run $P lookup FUL 00002-3227-30 2026-07-01 0
assert A12 "while June is unverified the lookup still returns the May publication" "$(echo "$LAST" | cut -d, -f1,4,11)" "MATCH,FUL:2026-05,0.495924"
run $P check-updates FUL 200 $F/listing/ful_listing_through_2026_06.json
bash scripts/second_session.sh "$OUT/second_session" FUL 2026-06 >> "$LOG" 2>&1
SS="$OUT/second_session"; SEEN="releases=[FUL:2026-04 FUL:2026-05]|price_rows=58|lookup FUL 00002-3227-30 on 2026-07-01 lag 0=MATCH:FUL:2026-05:0.495924"
for ph in before during after; do
  assert "A13-$ph" "second session, $ph the failure: only the prior releases are visible" "$(grep "^B|$ph|" "$SS/session_B.log" | cut -d'|' -f4-)" "$SEEN"
done
BP="$(grep -o 'observer_pid=[0-9]*' "$SS/session_B.log" | sort -u | wc -l)"; AP="$(sed -n 's/^A|session|.*backend_pid=\([0-9]*\).*/\1/p' "$SS/session_A.log")"
assert A14 "observer is one session with one backend PID, different from the publisher's" "$BP observer pid(s); differs from publisher: $([ -n "$AP" ] && ! grep -q "observer_pid=$AP|" "$SS/session_B.log" && echo yes || echo no); observer saw publisher in transaction: $(grep -c "^B|sees A|publisher_pid=$AP|.*in_transaction=true" "$SS/session_B.log")" "1 observer pid(s); differs from publisher: yes; observer saw publisher in transaction: 1"
assert A15 "publisher wrote the release inside its transaction, then failed" "$(grep -c 'A sees releases=\[FUL:2026-04 FUL:2026-05 FUL:2026-06\]|price_rows=87' "$SS/session_A.log") $(grep -c 'FORCED FAILURE' "$SS/session_A.log") $(grep -c 'MUST NOT APPEAR' "$SS/session_A.log") $(grep 'A|psql exit' "$SS/session_A.log")" "1 1 0 A|psql exit status=3"
assert A16 "June is still staged after the failed publication" "$(cat "$SS/after_part1.log" | sed 's/^stage [0-9]* //')" "status=STAGED release_id=none"
assert A17 "defective staged row: publication fails partway through the rows and nothing is published" "$(grep -c 'violates check constraint "price_ndc11_check"' "$SS/part2.log") $(grep '^C-before' "$SS/part2.log" | cut -d'|' -f3-) $(grep '^C-after' "$SS/part2.log" | cut -d'|' -f3-)" "1 $SEEN $SEEN"
run $P publish FUL 2026-06
assert A18 "June publishes normally after the failures" "$(counts)" "3 releases, 87 prices"
verify FUL:2026-06 $F/ful_slice/ful_slice_2026_06.csv "${FULV[@]}"
run $P check-updates FUL 200 $F/listing/ful_listing_through_2026_06.json
assert A19 "successful check with no new release is its own outcome" "$(echo "$LAST" | sed 's/.*outcome=//')" 'NO_NEW_RELEASE message="checked: no new release"'

say "S05 replay and different bytes under an existing identity"
load FUL 2026-04 $F/ful_slice/ful_slice_2026_04.csv
assert A20 "replay of the April file: no change, no duplicate prices" "$LAST; $(counts); duplicate price keys: $(q 'select count(*) from (select release_id, ndc11 from refdata.price group by 1, 2 having count(*) > 1) d'); FUL:2026-04 releases: $(q "select count(*) from refdata.release where release_key = 'FUL:2026-04'")" "REPLAY_NO_CHANGE; 3 releases, 87 prices; duplicate price keys: 0; FUL:2026-04 releases: 1"
load FUL 2026-05 $F/ful_slice/ful_slice_2026_05_TAMPERED.csv
HP="$(sha256sum $F/ful_slice/ful_slice_2026_05_TAMPERED.csv | cut -d' ' -f1)"; HM="$(sha256sum $F/ful_slice/ful_slice_2026_05.csv | cut -d' ' -f1)"
assert A21 "different bytes under FUL:2026-05 are held; the audit carries both hashes" "$LAST $(q "select sha256_presented || ' ' || sha256_published from refdata.audit where event = 'HELD_FOR_REVIEW' and calc_period = '2026-05'")" "HELD_FOR_REVIEW $HP $HM"
run $P lookup FUL 00002-3227-30 2026-06-01 0
assert A22 "lookup still returns the published May version, not the held one" "$(echo "$LAST" | cut -d, -f1,4,8,11); $(counts)" "MATCH,FUL:2026-05,$HM,0.495924; 3 releases, 87 prices"

say "S06 synthetic AAC and WAC, several dates"
for m in 04 05 06; do load AAC 2026-$m $F/synthetic/aac_synthetic_2026_$m.csv --synthetic; done
run $P check-updates AAC 200 $F/listing/synthetic_aac_listing.json
for m in 04 05 06; do run $P publish AAC 2026-$m; verify AAC:2026-$m $F/synthetic/aac_synthetic_2026_$m.csv NDC AAC Unit; done
for m in 05 06 07; do load WAC 2026-$m $F/synthetic/wac_synthetic_2026_$m.csv --synthetic; done
run $P check-updates WAC 200 $F/listing/synthetic_wac_listing.json
for m in 05 06 07; do run $P publish WAC 2026-$m; verify WAC:2026-$m $F/synthetic/wac_synthetic_2026_$m.csv NDC "WAC Unit Price" Unit; done
assert A23 "every loaded row verified in both rate forms, 9 releases" "$RATES_OK $(grep -c 'VERIFIED$' "$OUT/rate_verification.log")" "yes 9"
assert A24 "equal row counts, different content stay distinguishable" "$(q "select string_agg(release_key || '=' || row_count, ' ' order by release_key) || '; distinct retrieval hashes ' || count(distinct retrieval_sha256) || '; distinct content hashes ' || count(distinct content_sha256) from refdata.release where release_key in ('FUL:2026-04','FUL:2026-05','FUL:2026-06','AAC:2026-04','AAC:2026-05')")" "AAC:2026-04=5 AAC:2026-05=5 FUL:2026-04=29 FUL:2026-05=29 FUL:2026-06=29; distinct retrieval hashes 5; distinct content hashes 5"
assert A25 "identical content under a new identity is a separate release recorded as content-identical" "$(q "select r.release_key || ' identical to ' || p.release_key || '; WAC releases ' || (select count(*) from refdata.release where source_code = 'WAC') || '; audit rows ' || (select count(*) from refdata.audit where event = 'CONTENT_IDENTICAL_TO_PREDECESSOR') from refdata.release r join refdata.release p on p.release_id = r.content_identical_to")" "WAC:2026-07 identical to WAC:2026-06; WAC releases 3; audit rows 1"
assert A26 "all AAC and WAC releases carry the synthetic marker; no FUL release does" "$(q "select string_agg(distinct source_code || '=' || synthetic, ' ' order by source_code || '=' || synthetic) from refdata.release")" "AAC=true FUL=false WAC=true"

say "S07 stored forms"
assert A27 "raw and normalized NDC stored separately; 11 ASCII digits; leading zeros kept" "$(q "select count(*) filter (where ndc11 !~ '^[0-9]{11}\$') || ' not 11 digits; ' || count(*) filter (where ndc_raw <> ndc11) || ' rows where raw differs from normalized; ' || count(*) filter (where ndc11 like '0%') || ' with a leading zero; ' || count(*) filter (where length(ndc11) <> 11) || ' wrong length' from refdata.price")" "0 not 11 digits; 103 rows where raw differs from normalized; 92 with a leading zero; 0 wrong length"
assert A28 "calc period, publication date, effective date and retrieval hash are separate columns" "$(q "select string_agg(column_name, ' ' order by column_name) from information_schema.columns where table_schema = 'refdata' and table_name = 'release' and column_name in ('calc_period','publication_date','effective_date','retrieval_sha256')")" "calc_period effective_date publication_date retrieval_sha256"
assert A29 "lag outside 0-30 and missing lag are refused by the database function itself" "$(for l in -1 31 NULL; do "${PRD_PSQL[@]}" -At -c "select outcome from refdata.lookup('FUL', '00002-3227-30', DATE '2026-06-01', $l)" 2>&1 | grep -c 'lag rejected'; done | tr '\n' ' ')" "1 1 1 "

say "S08 runtime role cannot change published data"
bash scripts/permission_refusals.sh > "$OUT/permission_refusals.log" 2>&1; cat "$OUT/permission_refusals.log" >> "$LOG"
assert A30 "UPDATE and DELETE on published prices and releases refused for the runtime role (four attempts)" "$(grep -cE '^P[1-4]-.*\|role=cyph_prd_runtime\|exit=1\|ERROR:  42501: permission denied' "$OUT/permission_refusals.log")" 4
assert A31 "TRUNCATE refused for the runtime role; triggers refuse the owner; data unchanged" "$(grep -cE '^P[56]-.*42501' "$OUT/permission_refusals.log") $(grep -cE '^O[1-3]-.*append-only' "$OUT/permission_refusals.log") $(grep -E '^(before|after)' "$OUT/permission_refusals.log" | sed 's/^[^:]*: //' | sort -u | wc -l)" "2 3 1"

assert A32 "RW-1 probe 1: runtime INSERT of a price row into published FUL:2026-05 is refused" "$(grep -cE '^P7-.*\|role=cyph_prd_runtime\|exit=1\|ERROR:  42501: permission denied for table price' "$OUT/permission_refusals.log")" 1
assert A33 "RW-1 probe 2: runtime INSERT of a release record is refused" "$(grep -cE '^P8-.*\|role=cyph_prd_runtime\|exit=1\|ERROR:  42501: permission denied for table release' "$OUT/permission_refusals.log")" 1
assert A34 "RW-1: published rows and both probe lookups are the same before and after the probes, also after the owner attempts" "$(grep -E '^probe-state-' "$OUT/permission_refusals.log" | sed 's/^[^:]*: //' | sort -u | sed 's/^published_md5=[0-9a-f]*|/3 states identical|/' | sed "s/^/$(grep -cE '^probe-state-' "$OUT/permission_refusals.log") lines; /")" "3 lines; 3 states identical|lookup FUL 00002-4415-30 2026-06-01 lag 0=NO_REFERENCE:FUL:2026-05:|lookup FUL 00002-3227-30 2026-06-15 lag 0=MATCH:FUL:2026-05:0.495924"
assert A35 "RW-1: triggers refuse the owner too: a price row for a release published earlier, and a release created outside publish_release" "$(grep -cE '^O4-.*sealed' "$OUT/permission_refusals.log") $(grep -cE '^O5-.*incomplete' "$OUT/permission_refusals.log")" "1 1"
assert A36 "RW-1: runtime role holds no INSERT, UPDATE, DELETE or TRUNCATE on release or price" "$(q "select string_agg(t || '.' || p || '=' || has_table_privilege('cyph_prd_runtime', 'refdata.' || t, p), ' ' order by t, p) from unnest(array['release','price']) t, unnest(array['INSERT','UPDATE','DELETE','TRUNCATE']) p")" "price.DELETE=false price.INSERT=false price.TRUNCATE=false price.UPDATE=false release.DELETE=false release.INSERT=false release.TRUNCATE=false release.UPDATE=false"
assert A37 "RW-1: publish_release is SECURITY DEFINER, owned by the owner role, with a fixed search_path; only the owner and the runtime role may execute it" "$(q "select 'definer=' || p.prosecdef || ' owner=' || pg_get_userbyid(p.proowner) || ' config=' || array_to_string(p.proconfig, ',') || ' public_execute=' || has_function_privilege('public', p.oid, 'EXECUTE') || ' runtime_execute=' || has_function_privilege('cyph_prd_runtime', p.oid, 'EXECUTE') from pg_proc p join pg_namespace n on n.oid = p.pronamespace where n.nspname = 'refdata' and p.proname = 'publish_release'")" "definer=true owner=cyph_prd_owner config=search_path=pg_catalog, pg_temp public_execute=false runtime_execute=true"

say "S08b release invariants (RW-1)"
"${PRD_PSQL[@]}" --csv -c "select release_key, row_count, (select count(*) from refdata.price p where p.release_id = r.release_id) as price_rows, (select count(*) from refdata.audit a where a.release_id = r.release_id and a.event = 'PUBLISHED') as published_audit_events, case when row_count = (select count(*) from refdata.price p where p.release_id = r.release_id) and 1 = (select count(*) from refdata.audit a where a.release_id = r.release_id and a.event = 'PUBLISHED') then 'HOLDS' else 'BROKEN' end as invariant from refdata.release r order by release_id" > "$OUT/actual/release_invariants.csv"
cat "$OUT/actual/release_invariants.csv" >> "$LOG"
assert A38 "RW-1 invariant: every release holds exactly row_count price rows and has exactly one PUBLISHED audit event; no price row or PUBLISHED event is outside a release" "$(q "select (select count(*) from refdata.release) || ' releases, ' || (select count(*) from refdata.release r where row_count = (select count(*) from refdata.price p where p.release_id = r.release_id) and 1 = (select count(*) from refdata.audit a where a.release_id = r.release_id and a.event = 'PUBLISHED')) || ' hold; price rows ' || (select count(*) from refdata.price) || ' = sum of row_count ' || (select sum(row_count) from refdata.release) || '; PUBLISHED events ' || (select count(*) from refdata.audit where event = 'PUBLISHED') || '; PUBLISHED events without a release ' || (select count(*) from refdata.audit a where event = 'PUBLISHED' and not exists (select 1 from refdata.release r where r.release_id = a.release_id))")" "9 releases, 9 hold; price rows 114 = sum of row_count 114; PUBLISHED events 9; PUBLISHED events without a release 0"

say "S09 lookups"
python3 -I scripts/run_lookups.py "$EXPECTED/lookups.csv" "$OUT/actual/lookups.csv" >> "$LOG" 2>&1 || { echo "lookup run failed" >&2; exit 2; }

say "S10 exports"
ex() { "${PRD_PSQL[@]}" --csv -c "$2" > "$OUT/actual/$1"; }
ex releases.csv "select release_key, case when synthetic then 'SYNTHETIC' else '' end as marker, calc_period, publication_date, effective_date, row_count, retrieval_sha256, coalesce((select release_key from refdata.release p where p.release_id = r.content_identical_to), '') as content_identical_to from refdata.release r order by release_id"
ex audit_events.csv "select 'E' || lpad(row_number() over (order by audit_id)::text, 2, '0') as seq, event, source_code, calc_period, coalesce(sha256_presented, '') as sha256_presented, coalesce(sha256_published, '') as sha256_published from refdata.audit order by audit_id"
ex update_checks.csv "select 'C' || lpad(row_number() over (order by check_id)::text, 2, '0') as seq, source_code, http_status, outcome, message from refdata.update_check order by check_id"
ex stages.csv "select 'T' || lpad(stage_id::text, 2, '0') as stage, source_code || ':' || calc_period as identity, file_name, status, status_reason, coalesce(publication_date::text, '') as publication_date from refdata.stage order by stage_id"
ex reject_reasons.csv "select 'R' || lpad(row_number() over (order by s.stage_id, r.line_no nulls first, r.code)::text, 2, '0') as seq, s.file_name, r.level, coalesce(r.line_no::text, '') as line_no, r.code from refdata.stage_reason r join refdata.stage s using (stage_id) order by s.stage_id, r.line_no nulls first, r.code"
$P status >> "$LOG" 2>&1
( cd "$OUT/actual" && sha256sum *.csv > ../ACTUAL_SHA256.txt )
python3 -I scripts/check_expectations.py "$EXPECTED" "$OUT/actual" > "$OUT/expectations_result.txt" 2>&1; RC=$?
cat "$OUT/expectations_result.txt" | tee -a "$LOG" | tail -25
date -u +"finished_utc=%Y-%m-%dT%H:%M:%SZ" >> "$OUT/environment.txt"
echo "$RC" > "$OUT/exit_code.txt"
exit "$RC"
