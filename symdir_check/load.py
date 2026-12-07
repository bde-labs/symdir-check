import datetime
import json
import re
from typing import List, Optional, Tuple
from .kinds import HEADERS
from .model import Finding, Row, Table

MAX_BYTES = 10_000_000


class InputError(Exception):
    def __init__(self, message: str, file: str = ''):
        super().__init__(message)
        self.message = message
        self.file = file


def quote(text: str) -> str:
    return json.dumps(text[:40])


def read_lines(data: bytes) -> Tuple[List[str], int, int, bool]:
    if len(data) > MAX_BYTES:
        raise InputError('larger than 10000000 bytes')
    try:
        text = data.decode('utf-8')
    except UnicodeDecodeError:
        raise InputError('not UTF-8')
    if '\x00' in text:
        raise InputError('contains a NUL character')
    crlf = text.count('\r\n')
    text = text.replace('\r\n', '\n')
    if '\r' in text:
        raise InputError('contains a carriage return that does not end a line')
    lf = text.count('\n') - crlf
    ends = text.endswith('\n')
    lines = text.split('\n')
    if ends:
        lines.pop()
    return lines, crlf, lf, ends


def endings(name: str, crlf: int, lf: int, ends: bool) -> Finding:
    tail = 'ends with a newline' if ends else 'no newline after the last row'
    if crlf and lf:
        return Finding(name, '-', 'line-endings', 'warning', f'mixed line endings: {crlf} CRLF and {lf} LF; {tail}')
    return Finding(name, '-', 'line-endings', 'info', f'{"LF" if lf else "CRLF"} line endings; {tail}')


def parse_file(name: str, lines: List[str]) -> Tuple[List[Finding], Optional[Table], int]:
    lines = list(lines)
    while lines and not lines[-1]:
        lines.pop()
    findings = []
    def add(line: str, check: str, severity: str, message: str) -> None:
        findings.append(Finding(name, line, check, severity, message))
    if not lines:
        add('-', 'layout', 'error', 'the file is empty')
        return findings, None, 0
    header = tuple(lines[0].split('|'))
    kind = next ( (k for k, h in HEADERS.items() if len(h) == len(header) and sorted(h) == sorted(header)), None)
    if kind is None:
        add('1', 'layout', 'error', f'header {quote(lines[0])} matches none of the nasdaqlisted, otherlisted and nasdaqtraded layouts')
        return findings, None, 0
    width = len(header)
    table = Table(name, kind, header)
    add('-', 'kind', 'info', f'{kind} layout, {width} columns')
    count = 0
    trailer = False
    for index, line in enumerate(lines[1:], 2):
        cells = line.split('|')
        if cells[0].startswith('File Creation Time'):
            if index != len(lines):
                add(str(index), 'trailer-misplaced', 'error', 'a File Creation Time row before the last row; it is not read as data')
                continue
            trailer = True
            match = re.fullmatch(r'File Creation Time: ([0-9]{2})([0-9]{2})([0-9]{4})([0-9]{2}):([0-9]{2})', cells[0])
            stamp = None
            if match:
                month, day, year, hour, minute = map(int, match.groups())
                try:
                    stamp = datetime.datetime(year, month, day, hour, minute)
                except ValueError:
                    pass
            if stamp is None:
                add(str(index), 'trailer', 'error', f'first field {quote(cells[0])} is not "File Creation Time: " and a time as mmddyyyyhh:mm')
            elif len(cells) > width:
                add(str(index), 'trailer', 'error', f"the trailer has {len(cells)} fields, more than the header's {width}")
            else:
                bad = next(((i, value) for i, value in enumerate(cells[1:], 2) if value), None)
                if bad:
                    add(str(index), 'trailer', 'error', f'trailer field {bad[0]} is {quote(bad[1])}, not empty')
                else:
                    add(str(index), 'created', 'info', f'File Creation Time {stamp.year:04d}-{stamp.month:02d}-{stamp.day:02d} {stamp.hour:02d}:{stamp.minute:02d}')
                    if len(cells) < width:
                        add(str(index), 'trailer-short', 'info', f'the trailer has {len(cells)} fields and the header {width}; a reader must not require a full-width last row')
        else:
            count += 1
            if len(cells) != width:
                add(str(index), 'row-width', 'error', f'expected {width} fields, found {len(cells)}')
            else:
                table.rows.append(Row(index, dict(zip(header, cells))))
    if not trailer:
        add('-', 'trailer', 'error', 'the last row is not a "File Creation Time: " row')
    if not count:
        add('-', 'layout', 'error', 'the file has no data rows')
        return findings, None, 0
    return findings, table, count
