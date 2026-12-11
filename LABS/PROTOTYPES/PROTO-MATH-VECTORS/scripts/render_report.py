#!/usr/bin/env python3
"""Formats one run directory's CSV results into REPORT.md.
Formatting only: every value is handled as text; nothing is parsed as a number."""
import csv, sys, os

out = sys.argv[1]
def rows(name):
    with open(os.path.join(out, name), newline='') as f:
        return list(csv.DictReader(f))
def table(rs, cols, heads=None):
    heads = heads or cols
    lines = ['| ' + ' | '.join(heads) + ' |', '|' + '---|' * len(cols)]
    for r in rs:
        lines.append('| ' + ' | '.join((r.get(c) or '').replace('|', '/') for c in cols) + ' |')
    return '\n'.join(lines)

man = open(os.path.join(out, 'manifest.txt')).read().strip()
ident = open(os.path.join(out, 'server_identity.txt')).read().strip()
fields, vectors = rows('results_fields.csv'), rows('results_vectors.csv')
doc = ['# PROTO-MATH-VECTORS run report', '',
       'Engineering output only. It is not a QA verdict; Friday reviews this evidence independently.', '',
       '## Run', '', '```', man, '```', '', '## PostgreSQL', '', '```', ident, '```', '',
       '## Counts by category', '',
       table(rows('counts.csv'), ['category', 'path', 'total', 'pass', 'fail']), '',
       'Open observations and not-applicable fields are never counted as passes.', '',
       '## Integrity and structural checks', '',
       table(rows('integrity.csv'), ['check_id', 'verdict', 'detail']), '',
       '## Half-to-even helper controls', '',
       table(rows('helper_controls.csv'),
             ['control_id', 'kind', 'input', 'expected', 'half_even_result', 'verdict', 'builtin_round_result', 'builtin_round_note']), '',
       '## Settled (GRADED) field assertions — both paths', '',
       table([r for r in fields if r['grade_mode'] == 'GRADED'],
             ['case_id', 'field', 'expected_value', 'row_value', 'row_verdict', 'set_value', 'set_verdict', 'source_ref'],
             ['case', 'field', 'fixture', 'row-wise', 'row verdict', 'set-based', 'set verdict', 'source']), '',
       '## Open observations (OBSERVED — not graded, no approval implied)', '',
       table([r for r in fields if r['grade_mode'] == 'OBSERVED'],
             ['case_id', 'field', 'row_value', 'set_value', 'expected_value', 'observed_vs_reference', 'open_dependency', 'source_ref'],
             ['case', 'field', 'row-wise', 'set-based', 'reference value', 'versus reference', 'open topic', 'source']), '',
       '## Not applicable fields', '',
       table([r for r in fields if r['grade_mode'] == 'NOT-APPLICABLE'],
             ['case_id', 'field', 'open_dependency', 'source_ref'], ['case', 'field', 'open topic', 'reason']), '',
       '## Per-vector comparison: row-wise NUMERIC, set-based NUMERIC, float8', '',
       table(vectors, ['case_id', 'origin', 'row_status', 'row_method', 'row_wac_unit_trunc', 'row_raw_rate', 'row_rate_rounded',
                       'row_qty_product', 'fee_added', 'row_amount_before_floor', 'fixture_expected', 'expected_grade_mode',
                       'row_expected', 'row_expected_vs_fixture', 'set_expected', 'set_expected_vs_fixture',
                       'row_minus_set_expected', 'paths_agree_all_fields', 'f8_expected', 'row_minus_float8_expected',
                       'set_minus_float8_expected'],
             ['case', 'origin', 'status', 'method', 'WAC unit (trunc 5)', 'raw rate', 'rate (half-even 5)', 'qty x rate', 'fee',
              'before floor', 'fixture expected', 'grade mode', 'row expected', 'row vs fixture', 'set expected', 'set vs fixture',
              'row - set', 'paths agree', 'float8 expected', 'row - float8', 'set - float8']), '',
       '### Owed', '',
       table([v for v in vectors if v['row_owed'] or v['fixture_owed'] or v['f8_owed']],
             ['case_id', 'paid_operand', 'fixture_owed', 'owed_grade_mode', 'row_owed', 'row_owed_vs_fixture', 'set_owed',
              'set_owed_vs_fixture', 'row_minus_set_owed', 'f8_owed', 'row_minus_float8_owed', 'set_minus_float8_owed'],
             ['case', 'paid operand', 'fixture owed', 'grade mode', 'row owed', 'row vs fixture', 'set owed', 'set vs fixture',
              'row - set', 'float8 owed', 'row - float8', 'set - float8']), '',
       '### float8 intermediates (diagnostic, never graded)', '',
       table([v for v in vectors if v['f8_expected'] or v['f8_rate']],
             ['case_id', 'f8_wac_unit', 'f8_raw_rate', 'f8_rate', 'f8_base', 'f8_scaled_pre_floor', 'f8_expected',
              'row_amount_before_floor', 'row_expected'],
             ['case', 'f8 WAC unit', 'f8 raw rate', 'f8 rate', 'f8 qty x rate', 'f8 (base+fee)x100', 'f8 expected',
              'NUMERIC before floor', 'NUMERIC expected']), '',
       '### NUMERIC versus float8 — nonzero differences', '',
       (table(rows('float8_differences.csv'),
              ['case_id', 'row_expected', 'set_expected', 'f8_expected', 'row_minus_float8_expected', 'row_owed', 'f8_owed',
               'row_minus_float8_owed', 'f8_rate', 'f8_base', 'f8_scaled_pre_floor', 'row_amount_before_floor'])
        if rows('float8_differences.csv') else 'None.'), '',
       '### Rounding-mode and precision diagnostics (not graded)', '',
       table([v for v in vectors if v['diag_half_away_expected']],
             ['case_id', 'row_raw_rate', 'row_rate_rounded', 'row_expected', 'diag_half_away_expected', 'diag_unrounded_rate_expected'],
             ['case', 'raw rate', 'half-even rate', 'expected (half-even)', 'expected if built-in round (half away)',
              'expected if rate not rounded']), '',
       '## Non-arithmetic and open-scenario notes', '',
       table([v for v in vectors if v['na_reason'] or v['declared_assumption'] or v['open_dependencies']],
             ['case_id', 'calc_kind', 'declared_assumption', 'open_dependencies', 'na_reason', 'note'],
             ['case', 'kind', 'declared scenario assumption', 'open topics', 'N/A reason', 'note']), '',
       '## WAC truncation cross-check', '',
       table(rows('wac_boundary.csv'), ['case_id', 'wac_package', 'denom', 'quotient', 'remainder', 'row_value', 'set_value', 'ok']), '',
       'Findings: see `FINDINGS.md` in the module root.', '']
open(os.path.join(out, 'REPORT.md'), 'w').write('\n'.join(doc))
