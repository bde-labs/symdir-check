from collections import Counter
import re
from typing import Dict, List, Tuple
from .kinds import CODES, CROSS_FIELDS, MAX_SYMBOL, PRIMARY, SYMBOLS
from .load import InputError, endings, parse_file, quote, read_lines
from .model import Finding, Report, Row, Table


def rows_text(n: int) -> str:
    return f'{n} row' + ('' if n == 1 else 's')


def check_table(table: Table, findings: List[Finding]) -> None:
    name, kind = table.name, table.kind
    primary = PRIMARY[kind]
    exchanges = Counter()
    lots = Counter()
    seen = {}
    def add(line: str, check: str, severity: str, message: str) -> None:
        findings.append(Finding(name, line, check, severity, message))
    for row in table.rows:
        cells, line = row.cells, str(row.line)
        for column, allowed in CODES[kind]:
            value = cells[column]
            if value in allowed:
                continue
            if column in ('Exchange', 'Listing Exchange') and re.fullmatch('[A-Z]', value):
                exchanges[(column, value)] += 1
            else:
                values = ', '.join(quote(v) for v in allowed)
                add(line, 'code', 'error', f'{column} value {quote(value)} is not one of {values}')
        lot = cells['Round Lot Size']
        if not re.fullmatch('[0-9]{1,6}', lot):
            add(line, 'round-lot', 'error', f'Round Lot Size {quote(lot)} is not 1 to 6 digits')
        elif int(lot) == 0:
            add(line, 'round-lot', 'error', 'Round Lot Size is zero')
        else:
            lots[int(lot)] += 1
        for column, (allowed, description) in SYMBOLS[kind]:
            value = cells[column]
            if not value:
                if column == primary:
                    add(line, 'symbol-empty', 'error', f'{column} is empty')
                continue
            if len(value) > MAX_SYMBOL:
                add(line, 'symbol-length', 'error', f'{column} {quote(value)} has {len(value)} characters; the definitions allow up to 14')
            bad = sorted(set(value) - set(allowed))
            if bad:
                chars = ', '.join(quote(c) for c in bad)
                add(line, 'symbol-char', 'warning', f'{column} {quote(value)} has characters outside {description}: {chars}')
        symbol = cells[primary]
        if symbol:
            if symbol in seen:
                add(line, 'dup-symbol', 'error', f'{primary} {quote(symbol)} is already on line {seen[symbol]}')
            else:
                seen[symbol] = row.line
        security = cells['Security Name']
        leading, trailing = security.startswith(' '), security.endswith(' ')
        if leading or trailing:
            side = 'leading and trailing' if leading and trailing else 'leading' if leading else 'trailing'
            add(line, 'name-space', 'warning', f'Security Name {quote(security.strip(" "))} has a {side} space')
    for (column, value), count in sorted(exchanges.items()):
        add('-', 'exchange-undocumented', 'warning', f"{column} {quote(value)} on {rows_text(count)} is not on Nasdaq's definitions page; its meaning is not checked")
    if lots:
        mix = ', '.join(f'{size} on {rows_text(count)}' for size, count in sorted(lots.items(), key=lambda item: (-item[1], item[0])))
        add('-', 'round-lot-mix', 'info', 'round lot sizes: ' + mix)
    count = sum(row.cells['Test Issue'] == 'Y' for row in table.rows)
    add('-', 'test-issue', 'info', f'{count} of {len(table.rows)} rows are test issues (Test Issue = Y)')
    if kind == 'otherlisted':
        equal = diff_n = diff_c = lower = 0
        for row in table.rows:
            act, cqs, nasdaq = (row.cells[k] for k in ('ACT Symbol', 'CQS Symbol', 'NASDAQ Symbol'))
            equal += act == cqs == nasdaq
            diff_n += act != nasdaq
            diff_c += act != cqs.upper()
            lower += any('a' <= c <= 'z' for c in cqs)
        add('-', 'symbol-spellings', 'info', f'ACT, CQS and NASDAQ symbols are equal on {equal} of {len(table.rows)} rows; ACT differs from NASDAQ on {diff_n} and from upper-cased CQS on {diff_c}; {lower} CQS symbols have lower-case letters, so never case-fold them')


def first_rows(table: Table) -> Dict[str, Row]:
    result = {}
    for row in table.rows:
        symbol = row.cells[PRIMARY[table.kind]]
        if symbol and symbol not in result:
            result[symbol] = row
    return result


def cross(tables: List[Table], stopped: List[str], names: List[str], findings: List[Finding]) -> None:
    def add(name: str, line: str, check: str, severity: str, message: str) -> None:
        findings.append(Finding(name, line, check, severity, message))
    kinds = {t.kind: t for t in tables}
    if len(names) != 3 or len(tables) != 3 or set(kinds) != {'nasdaqlisted', 'otherlisted', 'nasdaqtraded'}:
        if names:
            add(names[-1], '-', 'cross', 'info', 'cross check not run: it needs exactly one nasdaqlisted, one otherlisted and one nasdaqtraded file')
        return
    if stopped:
        add(names[-1], '-', 'cross', 'info', 'cross check not run: layout, row or trailer errors in ' + ', '.join(stopped))
        return
    ml, ol, nt = (kinds[k] for k in ('nasdaqlisted', 'otherlisted', 'nasdaqtraded'))
    m, o, n = (first_rows(t) for t in (ml, ol, nt))
    for symbol, row in o.items():
        if symbol in m:
            add(ol.name, str(row.line), 'cross-both', 'error', f'symbol {quote(symbol)} is also in {ml.name} line {m[symbol].line}')
    matches = 0
    for symbol, row in n.items():
        source = ml if symbol in m else ol if symbol in o else None
        if source is None:
            add(nt.name, str(row.line), 'cross-missing', 'error', f'symbol {quote(symbol)} is in neither {ml.name} nor {ol.name}')
            continue
        original = m[symbol] if source is ml else o[symbol]
        expected = dict(original.cells)
        if source is ml:
            expected.update({'Listing Exchange': 'Q', 'CQS Symbol': '', 'NASDAQ Symbol': symbol})
        else:
            expected.update({'Listing Exchange': original.cells['Exchange'], 'Market Category': ' ', 'Financial Status': ''})
        matches += 1
        for column in CROSS_FIELDS:
            if row.cells[column] != expected[column]:
                add(nt.name, str(row.line), 'cross-field', 'error', f'{column} is {quote(row.cells[column])} here but {quote(expected[column])} from {source.name} line {original.line}')
    for table, entries in ((ml, m), (ol, o)):
        for symbol, row in entries.items():
            if symbol not in n:
                add(table.name, str(row.line), 'cross-missing', 'error', f'symbol {quote(symbol)} is not in {nt.name}')
    add(nt.name, '-', 'cross', 'info', f'{matches} rows matched, {matches * 9} fields compared (nine per row)')


def check_files(files: List[Tuple[str, bytes]]) -> Report:
    report = Report(files=len(files))
    tables = []
    stopped = []
    for name, data in files:
        try:
            lines, crlf, lf, ends = read_lines(data)
        except InputError as error:
            error.file = name
            raise
        report.findings.append(endings(name, crlf, lf, ends))
        findings, table, count = parse_file(name, lines)
        report.findings.extend(findings)
        report.rows += count
        if any(f.severity == 'error' and f.check_id in ('layout', 'row-width', 'trailer', 'trailer-misplaced') for f in findings):
            stopped.append(name)
        if table is not None:
            tables.append(table)
            check_table(table, report.findings)
    cross(tables, stopped, [name for name, _ in files], report.findings)
    return report
