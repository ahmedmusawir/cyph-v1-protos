#!/bin/sh
# REWORK (QA Lead verdict of 2026-12-10). Writes the expected results of the
# rework stages from the rework fixtures, BEFORE the changed importer runs.
#
# Method, as before: POSIX shell, awk and sort only. No Python, no SQL. It shares
# no code with the importer, the database functions, the simulated feed or the
# checker. It reads fixtures/stages_rw.tsv and fixtures/feed/*.tsv.
# It does not read or write any file of the first 48 stages.
#
# The rework stages run after the 63 runs of the first part, so the stage
# number (64 and up) is again the run number.
#
# Rules applied here. Those of the first part, unchanged, plus (RW-2):
#   limits   claim identifier 64 characters, drug code 32, quantity 20, paid 16.
#            A longer value rejects its row. The length is checked straight
#            after "missing" and before any other check of that field.
#   raw text the raw text kept with a rejected row is its first 64 characters
#   NUL      a row with a NUL character in any of the seven named fields cannot
#            be read: it is rejected alone, with no claim identifier, no field
#            name and no raw text. It takes no part in the location check.
#            A NUL in a field that is not ours never gets past the door.
#   one bad row never stops its page: the other rows of the page are applied
# and (new fault words):
#   db_error@P   page P is not stored; the run ends 'incomplete' with the reason
#                'a database error stopped the run'; the importer exits with 12
#   held_open    an ordinary run, but kept open across the next stage; its
#                state is not read back after its own stage
# and (RW-3) nothing new: a restart begins at the page after the last one
# recorded as done, in whatever the feed serves at that moment.
#
# Output: expected/rw/stage_NN/{A,B}.{claims,history,runs,rejected}.csv,
#         expected/rw/importer_exits.csv, expected/rw/attacks.csv
# Usage: sh expected/make_expected_rw.sh [OUTPUT_DIR]
set -eu
LC_ALL=C; export LC_ALL
ROOT=$(cd "$(dirname "$0")/.." && pwd)
OUT=${1:-"$ROOT/expected"}/rw
rm -rf "$OUT"
mkdir -p "$OUT"
grep -v '^#' "$ROOT/fixtures/stages_rw.tsv" | awk -F'\t' -v FEED="$ROOT/fixtures/feed" -v OUT="$OUT" '
function q(v, isnull) {            # one CSV field, as psql --csv writes it
  if (isnull) return ""
  if (v == "") return "\"\""
  if (v ~ /[",\n]/) { gsub(/"/, "\"\"", v); return "\"" v "\"" }
  return v
}
function first64(s) { return substr(s, 1, 64) }
function normqty(s) { if (s ~ /\./) { sub(/0+$/, "", s); sub(/\.$/, "", s) } sub(/^0+/, "", s); if (s == "" || s ~ /^\./) s = "0" s; return s }
function cents(s,   p, d) {         # by text, so that fifteen digits stay exact in any awk
  d = "00"
  if (s ~ /\./) { split(s, p, "."); s = p[1]; d = p[2]; if (length(d) == 1) d = d "0" }
  s = s d; sub(/^0+/, "", s); if (s == "") s = "0"
  return s
}
function realdate(s,   y, m, d, n) {
  if (s !~ /^[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]$/) return 0
  y = substr(s, 1, 4) + 0; m = substr(s, 6, 2) + 0; d = substr(s, 9, 2) + 0
  if (m < 1 || m > 12 || d < 1) return 0
  n = (m == 2) ? ((y % 4 == 0 && (y % 100 != 0 || y % 400 == 0)) ? 29 : 28) : ((m == 4 || m == 6 || m == 9 || m == 11) ? 30 : 31)
  return d <= n
}
function has_nul(f,   i) { for (i = 2; i <= 8; i++) if (index(f[i], "<NUL>")) return 1; return 0 }
function load(ds, store, ws, we,   cmd, line, f, n) {      # rows of one store in the window, in feed order
  n = 0
  cmd = "grep -v \"^#\" \"" FEED "/" ds ".tsv\" | sort -t \"\t\" -k3,3 -k2,2"
  while ((cmd | getline line) > 0) {
    split(line, f, "\t")
    if (f[1] == store && (f[3] "") >= (ws "") && (f[3] "") <= (we "")) { n++; ROWS[n] = line }
  }
  close(cmd)
  return n
}
function reject(run, store, page, no, claim, hasclaim, reason, field, raw, rawnull) {
  NREJ[store]++
  REJ[store, NREJ[store]] = run "," page "," no "," q(claim, !hasclaim) "," q(reason, 0) "," q(field, field == "") "," q(first64(raw), rawnull)
  R_rej[run]++
}
function apply_row(run, store, page, no, f,   cid, mk, k, content) {
  if (has_nul(f)) { reject(run, store, page, no, "", 0, "row holds a value that cannot be stored as text", "", "", 1); return }
  cid = f[2]
  if (cid == ABS || cid == "") { reject(run, store, page, no, "", 0, "missing claim identifier", "claim_id", cid, cid == ABS); return }
  if (length(cid) > 64) { reject(run, store, page, no, "", 0, "claim identifier is longer than 64 characters", "claim_id", cid, 0); return }
  mk = f[7]
  if (mk == ABS || mk == "") { reject(run, store, page, no, cid, 1, "missing last-changed marker", "last_changed", mk, mk == ABS); return }
  if (mk !~ /^[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9]Z$/) { reject(run, store, page, no, cid, 1, "last-changed marker is not a UTC time", "last_changed", mk, 0); return }
  if (f[3] == ABS || f[3] == "") { reject(run, store, page, no, cid, 1, "missing fill date", "fill_date", f[3], f[3] == ABS); return }
  if (!realdate(f[3])) { reject(run, store, page, no, cid, 1, "impossible fill date", "fill_date", f[3], 0); return }
  if (f[4] == ABS || f[4] == "") { reject(run, store, page, no, cid, 1, "missing drug code", "drug_code", f[4], f[4] == ABS); return }
  if (length(f[4]) > 32) { reject(run, store, page, no, cid, 1, "drug code is longer than 32 characters", "drug_code", f[4], 0); return }
  if (f[5] == ABS || f[5] == "") { reject(run, store, page, no, cid, 1, "missing quantity", "quantity", f[5], f[5] == ABS); return }
  if (length(f[5]) > 20) { reject(run, store, page, no, cid, 1, "quantity is longer than 20 characters", "quantity", f[5], 0); return }
  if (f[5] ~ /^-[0-9]+(\.[0-9]+)?$/) { reject(run, store, page, no, cid, 1, "negative quantity", "quantity", f[5], 0); return }
  if (f[5] !~ /^[0-9]+(\.[0-9]+)?$/) { reject(run, store, page, no, cid, 1, "quantity is not a number", "quantity", f[5], 0); return }
  if (f[6] == ABS || f[6] == "") { reject(run, store, page, no, cid, 1, "missing paid amount", "paid", f[6], f[6] == ABS); return }
  if (length(f[6]) > 16) { reject(run, store, page, no, cid, 1, "paid amount is longer than 16 characters", "paid", f[6], 0); return }
  if (f[6] ~ /^-[0-9]+(\.[0-9]+)?$/) { reject(run, store, page, no, cid, 1, "negative paid amount", "paid", f[6], 0); return }
  if (f[6] ~ /^[0-9]+\.[0-9][0-9][0-9]+$/) { reject(run, store, page, no, cid, 1, "paid amount has more than two decimals", "paid", f[6], 0); return }
  if (f[6] !~ /^[0-9]+(\.[0-9][0-9]?)?$/) { reject(run, store, page, no, cid, 1, "paid amount is not a number", "paid", f[6], 0); return }
  k = store SUBSEP cid
  content = f[3] "," f[4] "," normqty(f[5]) "," cents(f[6])
  if (!(k in C_content)) {
    NCLAIM[store]++; C_id[store, NCLAIM[store]] = cid
    C_content[k] = content; C_marker[k] = mk; C_first[k] = run; C_last[k] = run; R_ins[run]++
  } else if ((mk "") > (C_marker[k] "")) {
    NHIST[store]++
    HIST[store, NHIST[store]] = cid "," C_content[k] "," C_marker[k] "," C_last[k] "," run
    C_content[k] = content; C_marker[k] = mk; C_last[k] = run; R_upd[run]++
  } else if ((mk "") < (C_marker[k] "")) { R_unch[run]++; R_stale[run]++ }
  else if (content == C_content[k]) R_unch[run]++
  else reject(run, store, page, no, cid, 1, "same last-changed marker, different content", "last_changed", mk, 0)
}
function unknown_text(run,   names, n, i, j, t, out, a2) {       # name=count;name=count in byte order
  n = 0
  for (t in UNK) { split(t, a2, SUBSEP); if (a2[1] == run) { n++; names[n] = a2[2] } }
  for (i = 1; i <= n; i++) for (j = i + 1; j <= n; j++) if ((names[j] "") < (names[i] "")) { t = names[i]; names[i] = names[j]; names[j] = t }
  out = ""
  for (i = 1; i <= n; i++) out = out (i > 1 ? ";" : "") names[i] "=" UNK[run, names[i]]
  return out
}
function dump(dir,   s, st, i, k, file, cmd, r) {
  system("mkdir -p \"" dir "\"")
  for (s = 1; s <= 2; s++) {
    st = (s == 1) ? "A" : "B"
    file = dir "/" st ".claims.csv"
    print "claim_id,fill_date,drug_code,quantity,paid_cents,last_changed,first_run,last_run" > file
    close(file)
    cmd = "sort -t, -k1,1 >> \"" file "\""
    for (i = 1; i <= NCLAIM[st]; i++) { k = st SUBSEP C_id[st, i]; print C_id[st, i] "," C_content[k] "," C_marker[k] "," C_first[k] "," C_last[k] | cmd }
    close(cmd)
    file = dir "/" st ".history.csv"
    print "claim_id,fill_date,drug_code,quantity,paid_cents,last_changed,stored_by_run,replaced_by_run" > file
    for (i = 1; i <= NHIST[st]; i++) print HIST[st, i] > file
    close(file)
    file = dir "/" st ".rejected.csv"
    print "run_id,page_no,row_no,claim_id,reason,field_name,raw_text" > file
    for (i = 1; i <= NREJ[st]; i++) print REJ[st, i] > file
    close(file)
    file = dir "/" st ".runs.csv"
    print "run_id,window_start,window_end,start_page,resumed_run,pages_stored,last_stored_page,progress_page,received,inserted,updated,unchanged,rejected,stale,unknown_fields,reached_last_page,status,end_reason" > file
    for (r = FIRST; r <= NRUN; r++) if (R_store[r] == st)
      print r "," R_ws[r] "," R_we[r] "," R_start[r] "," R_resumed[r] "," R_pages[r] + 0 "," R_laststored[r] "," R_progress[r] "," \
            R_recv[r] + 0 "," R_ins[r] + 0 "," R_upd[r] + 0 "," R_unch[r] + 0 "," R_rej[r] + 0 "," R_stale[r] + 0 "," q(unknown_text(r), unknown_text(r) == "") "," \
            (R_status[r] == "succeeded" ? "t" : "f") "," R_status[r] "," q(R_reason[r], R_reason[r] == "") > file
    close(file)
  }
}
BEGIN { ABS = "<absent>"; NPI["A"] = "9000000011"; NPI["B"] = "9000000029"; FIRST = 0
        EXITS = OUT "/importer_exits.csv"; print "stage,importer_exit_code,traceback_lines" > EXITS }
{
  run = $1 + 0; store = $4; ws = $5; we = $6; ds = $7; mode = $8; fault = $9; ps = $10 + 0; NRUN = run
  if (!FIRST) FIRST = run
  for (r = FIRST; r < run; r++) if (R_store[r] == store && R_status[r] == "running") { R_status[r] = "incomplete"; R_reason[r] = "the importer stopped without closing the run" }
  start = 1; resumed = ""
  if (mode == "resume") {
    for (r = run - 1; r >= FIRST; r--) if (R_store[r] == store && R_ws[r] == ws && R_we[r] == we) break
    if (r >= FIRST && (R_status[r] == "incomplete" || R_status[r] == "refused_location")) { start = R_progress[r] + 1; resumed = r }
  }
  R_store[run] = store; R_ws[run] = ws; R_we[run] = we; R_start[run] = start; R_resumed[run] = resumed
  R_laststored[run] = start - 1; R_progress[run] = start - 1; R_status[run] = "running"; R_reason[run] = ""
  kind = fault; fpage = 0
  if (fault ~ /@/) { split(fault, fa, "@"); kind = fa[1]; fpage = fa[2] + 0 }
  code = "-"
  if (kind == "open_close") { R_status[run] = "incomplete"; R_reason[run] = "stopped before the last page" }
  else {
    for (p = start; ; p++) {
      if (kind == "db_error" && p == fpage) { R_status[run] = "incomplete"; R_reason[run] = "a database error stopped the run"; code = 12; break }
      total = load(ds, store, ws, we)
      n = 0
      for (i = (p - 1) * ps + 1; i <= p * ps && i <= total; i++) { n++; PAGE[n] = ROWS[i] }
      if (kind == "kill_mid_page" && p == fpage) { code = -9; break }
      wrong = 0
      for (i = 1; i <= n; i++) { split(PAGE[i], f, "\t"); if (!has_nul(f) && f[8] != NPI[store]) wrong = 1 }
      R_recv[run] += n
      if (wrong) {
        for (i = 1; i <= n; i++) reject(run, store, p, i, "", 0, "page refused: a row names another location or none", "", "", 1)
        R_status[run] = "refused_location"; R_reason[run] = "page " p " refused for location; nothing from it was stored"; code = 11; break
      }
      for (i = 1; i <= n; i++) {
        split(PAGE[i], f, "\t")
        apply_row(run, store, p, i, f)
        if (f[9] != "") { nm = (f[9] ~ /^[A-Za-z0-9_]+$/ && length(f[9]) <= 64) ? f[9] : "unnamed field"; UNK[run, nm]++ }
      }
      R_pages[run]++; R_laststored[run] = p
      if (kind == "kill_after_store" && p == fpage) { code = -9; break }
      R_progress[run] = p
      if (n < ps) { R_status[run] = "succeeded"; R_reason[run] = "reached the last page"; code = 0; break }
    }
  }
  if (kind == "held_open") code = "-"                        # closed by the attack checks themselves, after the next stage
  else dump(sprintf("%s/stage_%02d", OUT, run))
  print run "," code "," (code == "-" ? "-" : 0) > EXITS
}'
# The attack checks (RW-1): what each must show. One line per check.
#   P0001 PLB02  the import function refuses: the run is not open in this session
#   42501        the database refuses for lack of privilege
#   exit 0       store B's import, started while the attacker holds locks, finishes and succeeds
{
  echo "check,expected"
  # a. a run left open by a session that ended; a NEW session takes the lock by hand, then tries to write
  for f in store_page record_progress close_run; do echo "a.importer.hand_lock_then_$f,P0001 PLB02"; done
  for r in a b; do for f in store_page record_progress close_run; do echo "a.reader_$r.hand_lock_then_$f,42501"; done; done
  # b. the same, from a session that holds its own open run for store A
  for f in store_page record_progress close_run; do echo "b.importer_with_own_run_for_A.hand_lock_then_$f,P0001 PLB02"; done
  echo "b.importer_with_own_run_for_A.own_run_still_usable,incomplete"
  # c. locks held by hand, and an uncommitted page held open for store A, do not stop store B
  echo "c.importer_holds_locks_and_an_uncommitted_page_for_A.store_B_import,exit 0"
  echo "c.importer_holds_locks_and_an_uncommitted_page_for_A.own_run_then_closes,succeeded"
  echo "c.reader_a_holds_locks.store_B_import,exit 0"
  # what no caller can do by hand
  for r in importer reader_a reader_b; do
    echo "hand.$r.read_run_session,42501"
    echo "hand.$r.write_run_session,42501"
    echo "hand.$r.call_run_is_mine,42501"
    echo "hand.$r.call_my_session_start,42501"
    echo "hand.$r.lock_table_store,42501"
    echo "hand.$r.lock_table_claim_share_mode,42501"
    echo "hand.$r.lock_claim_rows_for_update,42501"
  done
} > "$OUT/attacks.csv"
echo "rework expected results written: $(ls -d "$OUT"/stage_* | wc -l) stages, $(( $(wc -l < "$OUT/attacks.csv") - 1 )) attack checks"
