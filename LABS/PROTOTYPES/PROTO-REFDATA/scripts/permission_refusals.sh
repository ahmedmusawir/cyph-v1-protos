#!/usr/bin/env bash
# Runtime-role write refusals on published data.
# Four required attempts (UPDATE and DELETE on published price rows and on
# published release records) plus TRUNCATE on both, all as cyph_prd_runtime.
# RW-1: the QA Lead's two INSERT probes (P7, P8), verbatim, as cyph_prd_runtime,
# with a hash of every published row and the two affected lookups taken before
# and after.
# Then, as extra evidence, the triggers refusing the OWNER role: append-only
# (O1-O3) and sealing (O4 a price row added to a published release, O5 a
# release record inserted outside publish_release).
# Each attempt targets rows that exist. Prints one line per attempt.
set -uo pipefail
. "$(dirname "$0")/guard.sh"
count() { "${PRD_PSQL[@]}" -At -c "select (select count(*) from refdata.release) || ' releases, ' || (select count(*) from refdata.price) || ' prices, md5=' || md5((select string_agg(release_id || ndc11 || rate_raw, ',' order by release_id, ndc11) from refdata.price) || (select string_agg(release_key || publication_date, ',' order by release_id) from refdata.release))"; }
attempt() {  # $1 label, $2 sql
  local out; out="$("${PRD_PSQL[@]}" -At -v VERBOSITY=verbose -c "$2" 2>&1)"; local rc=$?
  echo "$1|role=$PRD_ROLE|exit=$rc|$(echo "$out" | grep -m1 -E 'ERROR' || echo "NOT REFUSED: $out")"
}
# Every column of every published row, plus the two lookups the QA Lead's probes changed.
state() { "${PRD_PSQL[@]}" -At -c "select 'published_md5=' || md5((select string_agg(r::text, chr(10) order by release_id) from refdata.release r) || (select string_agg(p::text, chr(10) order by release_id, line_no) from refdata.price p))
  || '|lookup FUL 00002-4415-30 2026-06-01 lag 0=' || (select outcome || ':' || coalesce(release_key, '') || ':' || coalesce(rate_raw, '') from refdata.lookup('FUL', '00002-4415-30', DATE '2026-06-01', 0))
  || '|lookup FUL 00002-3227-30 2026-06-15 lag 0=' || (select outcome || ':' || coalesce(release_key, '') || ':' || coalesce(rate_raw, '') from refdata.lookup('FUL', '00002-3227-30', DATE '2026-06-15', 0))"; }
PROBE1="insert into refdata.price (release_id,line_no,ndc_raw,ndc11,rate_raw,rate_dec,unit) select release_id, 9999, '00002-4415-30','00002441530','7.777777', 7.777777,'TAB' from refdata.release where release_key='FUL:2026-05'"
PROBE2="insert into refdata.release (source_code,calc_period,release_key,synthetic,publication_date, publication_evidence_sha256,effective_date,retrieval_sha256, content_sha256,byte_count,row_count,file_name,stage_id) select 'FUL','2026-12','FUL:2026-12',false,'2026-06-10',repeat('a',64), '2026-06-10',repeat('b',64),repeat('c',64),1,1,'not-a-real-file', max(stage_id) from refdata.stage"
prd_guard runtime
echo "target rows exist: $("${PRD_PSQL[@]}" -At -c "select count(*) || ' price rows in release 1; release 1 is ' || (select release_key from refdata.release where release_id = 1) from refdata.price where release_id = 1")"
echo "before: $(count)"
attempt P1-UPDATE-price    "UPDATE refdata.price SET rate_raw = '0', rate_dec = 0 WHERE release_id = 1"
attempt P2-DELETE-price    "DELETE FROM refdata.price WHERE release_id = 1"
attempt P3-UPDATE-release  "UPDATE refdata.release SET publication_date = publication_date + 1 WHERE release_id = 1"
attempt P4-DELETE-release  "DELETE FROM refdata.release WHERE release_id = 1"
attempt P5-TRUNCATE-price   "TRUNCATE refdata.price"
attempt P6-TRUNCATE-release "TRUNCATE refdata.release CASCADE"
echo "probe-state-before: $(state)"
attempt P7-INSERT-price-into-published-release "$PROBE1"
attempt P8-INSERT-release-directly             "$PROBE2"
echo "probe-state-after: $(state)"
echo "after runtime attempts: $(count)"
prd_guard owner
attempt O1-UPDATE-price-as-owner   "UPDATE refdata.price SET rate_raw = '0', rate_dec = 0 WHERE release_id = 1"
attempt O2-DELETE-release-as-owner "DELETE FROM refdata.release WHERE release_id = 1"
attempt O3-TRUNCATE-price-as-owner "TRUNCATE refdata.price"
attempt O4-INSERT-price-as-owner   "$PROBE1"
attempt O5-INSERT-release-as-owner "$PROBE2"
prd_guard runtime
echo "after owner attempts: $(count)"
echo "probe-state-after-owner: $(state)"
