import json
from typing import Callable, Dict, List, TextIO
from .checks import check_files
from .load import InputError, MAX_BYTES
from .model import Report

USAGE = 'usage: python3 -B -m symdir_check [--json] FILE [FILE ...]'
FOOTER = "not checked: whether a symbol is listed, delisted or safe to trade today; what exchange codes missing from Nasdaq's definitions page mean; Nasdaq's symbology rules; the NextShares and Nasdaq Traded columns across files. Nasdaq's own files and definitions page win."


def read_file(path: str) -> bytes:
    try:
        with open(path, 'rb') as source:
            return source.read(MAX_BYTES + 1)
    except OSError:
        raise InputError('cannot read the file', path)


def render(report: Report) -> str:
    lines = [f'{f.file} {f.line} {f.check_id} {f.severity}: {f.message}' for f in report.findings]
    lines.append(f'result files={report.files} rows={report.rows} errors={report.count("error")} warnings={report.count("warning")} infos={report.count("info")}')
    lines.append(FOOTER)
    return '\n'.join(lines) + '\n'


def to_json(names: List[str], report: Report) -> Dict:
    return {'files': names, 'rows': report.rows,
            'findings': [{'file': f.file, 'line': f.line, 'check': f.check_id, 'severity': f.severity, 'message': f.message} for f in report.findings],
            'errors': report.count('error'), 'warnings': report.count('warning'), 'infos': report.count('info'), 'not_checked': FOOTER}


def main(argv: List[str], stdout: TextIO, stderr: TextIO, reader: Callable[[str], bytes] = read_file) -> int:
    names = []
    json_output = False
    problem = ''
    for arg in argv:
        if arg == '--json':
            if json_output:
                problem = '--json given twice'
                break
            json_output = True
        elif arg.startswith('-'):
            problem = f'unknown option {arg}'
            break
        elif arg in names:
            problem = f'{arg} is named twice'
            break
        else:
            names.append(arg)
    if not problem and not names:
        problem = 'give at least one FILE'
    if problem:
        stderr.write(f'error: {problem}\n{USAGE}\n')
        return 2
    try:
        files = [(name, reader(name)) for name in names]
        report = check_files(files)
    except InputError as error:
        stderr.write(f'{error.file}: input error: {error.message}\n')
        return 2
    stdout.write(json.dumps(to_json(names, report), indent=2) + '\n' if json_output else render(report))
    return 1 if report.has_error else 0
