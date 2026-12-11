#!/bin/sh
# Writes the expected results from the fixtures, BEFORE the importer runs.
#
# Method: POSIX shell, awk and sort only. No Python, no SQL. It shares no code
# with the importer (Python and PL/pgSQL), the simulated feed (Python) or the
# checker (Python). It reads fixtures/stages.tsv and fixtures/feed/*.tsv and
# works out, stage by stage, what each store must hold.
#
# Rules applied here, from the contract and Addendum 01:
#   feed     rows of the store whose fill_date text lies in the window (ends
#            included), ordered by fill_date then claim_id (byte order), cut
#            into pages of page_size; the last page is the first short one
#   page     if any row names another location or none: the whole page is
#            refused, nothing is stored, the run stops as refused_location
#   row      rejected for the first of: no claim id; marker missing or not a
#            UTC time; fill date missing or impossible; no drug code; quantity
#            missing, negative or not a number; paid missing, negative, more
#            than two decimals or not a number
#   claim    new -> inserted; newer marker -> updated, old version to history;
#            older marker -> unchanged (stale); same marker and same content ->
#            unchanged; same marker, different content -> rejected
#   restart  starts at the page after the last one recorded as done
#   faults   feed_error@P, cut_short@P: page P is not stored, run incomplete
#            kill_mid_page@P: page P is not stored, run left 'running'
#            kill_after_store@P: page P is stored, progress stays at P-1, 'running'
#            shift_after@P:DS: pages after P come from dataset DS
#            a run left 'running' becomes incomplete when the next run of that store opens
#
# Output: expected/stage_NN/{A,B}.{claims,history,runs,rejected}.csv and
#         expected/final/* (after the five two-at-once trials).
# Usage: sh expected/make_expected.sh [OUTPUT_DIR]     (from anywhere)
set -eu
LC_ALL=C; export LC_ALL
ROOT=$(cd "$(dirname "$0")/.." && pwd)
OUT=${1:-"$ROOT/expected"}
mkdir -p "$OUT"
rm -rf "$OUT"/stage_* "$OUT/final"
grep -v '^#' "$ROOT/fixtures/stages.tsv" | awk -F'\t' -v FEED="$ROOT/fixtures/feed" -v OUT="$OUT" '
function q(v, isnull) {            # one CSV field, as psql --csv writes it
  if (isnull) return ""
  if (v == "") return "\"\""
  if (v ~ /[",\n]/) { gsub(/"/, "\"\"", v); return "\"" v "\"" }
  return v
}
function normqty(s) { if (s ~ /\./) { sub(/0+$/, "", s); sub(/\.$/, "", s) } sub(/^0+/, "", s); if (s == "" || s ~ /^\./) s = "0" s; return s }
function cents(s,   p) { if (s !~ /\./) return s * 100; split(s, p, "."); if (length(p[2]) == 1) p[2] = p[2] "0"; return p[1] * 100 + p[2] }
function realdate(s,   y, m, d, n) {
  if (s !~ /^[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]$/) return 0
  y = substr(s, 1, 4) + 0; m = substr(s, 6, 2) + 0; d = substr(s, 9, 2) + 0
  if (m < 1 || m > 12 || d < 1) return 0
  n = (m == 2) ? ((y % 4 == 0 && (y % 100 != 0 || y % 400 == 0)) ? 29 : 28) : ((m == 4 || m == 6 || m == 9 || m == 11) ? 30 : 31)
  return d <= n
}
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
  REJ[store, NREJ[store]] = run "," page "," no "," q(claim, !hasclaim) "," q(reason, 0) "," q(field, field == "") "," q(raw, rawnull)
  R_rej[run]++
}
function apply_row(run, store, page, no, f,   cid, mk, k, c, content, a) {
  cid = f[2]
  if (cid == ABS || cid == "") { reject(run, store, page, no, "", 0, "missing claim identifier", "claim_id", cid, cid == ABS); return }
  mk = f[7]
  if (mk == ABS || mk == "") { reject(run, store, page, no, cid, 1, "missing last-changed marker", "last_changed", mk, mk == ABS); return }
  if (mk !~ /^[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9]Z$/) { reject(run, store, page, no, cid, 1, "last-changed marker is not a UTC time", "last_changed", mk, 0); return }
  if (f[3] == ABS || f[3] == "") { reject(run, store, page, no, cid, 1, "missing fill date", "fill_date", f[3], f[3] == ABS); return }
  if (!realdate(f[3])) { reject(run, store, page, no, cid, 1, "impossible fill date", "fill_date", f[3], 0); return }
  if (f[4] == ABS || f[4] == "") { reject(run, store, page, no, cid, 1, "missing drug code", "drug_code", f[4], f[4] == ABS); return }
  if (f[5] == ABS || f[5] == "") { reject(run, store, page, no, cid, 1, "missing quantity", "quantity", f[5], f[5] == ABS); return }
  if (f[5] ~ /^-[0-9]+(\.[0-9]+)?$/) { reject(run, store, page, no, cid, 1, "negative quantity", "quantity", f[5], 0); return }
  if (f[5] !~ /^[0-9]+(\.[0-9]+)?$/) { reject(run, store, page, no, cid, 1, "quantity is not a number", "quantity", f[5], 0); return }
  if (f[6] == ABS || f[6] == "") { reject(run, store, page, no, cid, 1, "missing paid amount", "paid", f[6], f[6] == ABS); return }
  if (f[6] ~ /^-[0-9]+(\.[0-9]+)?$/) { reject(run, store, page, no, cid, 1, "negative paid amount", "paid", f[6], 0); return }
  if (f[6] ~ /^[0-9]+\.[0-9][0-9][0-9]+$/) { reject(run, store, page, no, cid, 1, "paid amount has more than two decimals", "paid", f[6], 0); return }
  if (f[6] !~ /^[0-9]+(\.[0-9][0-9]?)?$/) { reject(run, store, page, no, cid, 1, "paid amount is not a number", "paid", f[6], 0); return }
  k = store SUBSEP cid
  c = sprintf("%d", cents(f[6]))
  content = f[3] "," f[4] "," normqty(f[5]) "," c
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
function unknown_text(run,   names, n, i, j, t, out) {       # name=count;name=count in byte order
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
    for (r = 1; r <= NRUN; r++) if (R_store[r] == st)
      print r "," R_ws[r] "," R_we[r] "," R_start[r] "," R_resumed[r] "," R_pages[r] + 0 "," R_laststored[r] "," R_progress[r] "," \
            R_recv[r] + 0 "," R_ins[r] + 0 "," R_upd[r] + 0 "," R_unch[r] + 0 "," R_rej[r] + 0 "," R_stale[r] + 0 "," q(unknown_text(r), unknown_text(r) == "") "," \
            (R_status[r] == "succeeded" ? "t" : "f") "," R_status[r] "," q(R_reason[r], R_reason[r] == "") > file
    close(file)
  }
}
BEGIN { ABS = "<absent>"; NPI["A"] = "9000000011"; NPI["B"] = "9000000029" }
{
  run = $1; store = $4; ws = $5; we = $6; ds = $7; mode = $8; fault = $9; ps = $10 + 0; NRUN = run
  for (r = 1; r < run; r++) if (R_store[r] == store && R_status[r] == "running") { R_status[r] = "incomplete"; R_reason[r] = "the importer stopped without closing the run" }
  start = 1; resumed = ""
  if (mode == "resume") {
    for (r = run - 1; r >= 1; r--) if (R_store[r] == store && R_ws[r] == ws && R_we[r] == we) break
    if (r >= 1 && (R_status[r] == "incomplete" || R_status[r] == "refused_location")) { start = R_progress[r] + 1; resumed = r }
  }
  R_store[run] = store; R_ws[run] = ws; R_we[run] = we; R_start[run] = start; R_resumed[run] = resumed
  R_laststored[run] = start - 1; R_progress[run] = start - 1; R_status[run] = "running"; R_reason[run] = ""
  kind = fault; fpage = 0; ds2 = ""
  if (fault ~ /@/) { split(fault, fa, "@"); kind = fa[1]; split(fa[2], fb, ":"); fpage = fb[1] + 0; ds2 = fb[2] }
  if (kind == "open_close") { R_status[run] = "incomplete"; R_reason[run] = "stopped before the last page" }
  else {
    cur = ds
    for (p = start; ; p++) {
      if ((kind == "feed_error" || kind == "cut_short") && p == fpage) {
        R_status[run] = "incomplete"; R_reason[run] = (kind == "feed_error") ? "the feed returned an error" : "a page arrived cut short"; break
      }
      total = load(cur, store, ws, we)
      if (kind == "shift_after" && p == fpage) cur = ds2
      n = 0
      for (i = (p - 1) * ps + 1; i <= p * ps && i <= total; i++) { n++; PAGE[n] = ROWS[i] }
      if (kind == "kill_mid_page" && p == fpage) break
      wrong = 0
      for (i = 1; i <= n; i++) { split(PAGE[i], f, "\t"); if (f[8] != NPI[store]) wrong = 1 }
      R_recv[run] += n
      if (wrong) {
        for (i = 1; i <= n; i++) reject(run, store, p, i, "", 0, "page refused: a row names another location or none", "", "", 1)
        R_status[run] = "refused_location"; R_reason[run] = "page " p " refused for location; nothing from it was stored"; break
      }
      for (i = 1; i <= n; i++) {
        split(PAGE[i], f, "\t")
        apply_row(run, store, p, i, f)
        if (f[9] != "") { nm = (f[9] ~ /^[A-Za-z0-9_]+$/ && length(f[9]) <= 64) ? f[9] : "unnamed field"; UNK[run, nm]++ }
      }
      R_pages[run]++; R_laststored[run] = p
      if (kind == "kill_after_store" && p == fpage) break
      R_progress[run] = p
      if (n < ps) { R_status[run] = "succeeded"; R_reason[run] = "reached the last page"; break }
    }
  }
  dump(sprintf("%s/stage_%02d", OUT, run))
}
END {
  # Two imports at once (five trials): only the end state can be predicted. Run numbers are written as "-".
  for (s = 1; s <= 2; s++) {
    st = (s == 1) ? "A" : "B"
    total = load("g5", st, "2024-01-01", "2024-12-31")
    for (i = 1; i <= total; i++) { split(ROWS[i], f, "\t"); R_ins["x"] = 0; apply_row("-", st, 0, i, f) }
  }
  dump(OUT "/final")
}'
# The five trials: what each must show, per store.
{
  echo "trial,store,window_start,window_end,runs,every_run_succeeded,claims_in_window,received_all_runs,inserted_all_runs,unchanged_all_runs,rejected_all_runs"
  for t in 1 2 3 4 5; do
    for st in A B; do
      n=$(grep -v '^#' "$ROOT/fixtures/feed/g5.tsv" | awk -F'\t' -v st="$st" -v m="2024-0$t" '$1 == st && substr($3, 1, 7) == m' | wc -l)
      runs=2; [ "$st" = B ] && runs=1
      last=$(awk -v t="$t" 'BEGIN { split("31 29 31 30 31", d, " "); print d[t] }')
      echo "$t,$st,2024-0$t-01,2024-0$t-$last,$runs,t,$n,$((n * runs)),$n,$((n * (runs - 1))),0"
    done
  done
} > "$OUT/final/trials.csv"
echo "expected results written: $(ls -d "$OUT"/stage_* | wc -l) stages and the final state"
