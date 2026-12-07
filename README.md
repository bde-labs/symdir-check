# symdir-check

Catch layout breaks, unknown codes and cross-file mismatches in saved Nasdaq Trader symbol directory files before they reach your reference data.

[![Checks](https://github.com/bde-labs/symdir-check/actions/workflows/checks.yml/badge.svg)](https://github.com/bde-labs/symdir-check/actions/workflows/checks.yml) ![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue) ![Zero Dependencies](https://img.shields.io/badge/dependencies-none-brightgreen) ![MIT License](https://img.shields.io/badge/license-MIT-green)

## Quickstart

Run directly with `uvx` or install with `pipx` (Python 3.9+, zero dependencies):

```sh
# Run without installing
uvx --from git+https://github.com/bde-labs/symdir-check symdir-check nasdaqlisted.txt otherlisted.txt nasdaqtraded.txt

# Or install as a CLI command
pipx install git+https://github.com/bde-labs/symdir-check
symdir-check nasdaqlisted.txt otherlisted.txt nasdaqtraded.txt

# Or clone the repository and run the module on the bundled synthetic samples
git clone https://github.com/bde-labs/symdir-check.git && cd symdir-check
python3 -B -m symdir_check samples/nasdaqlisted.txt samples/otherlisted.txt samples/nasdaqtraded.txt
python3 -B -m symdir_check samples/bad-nasdaqlisted.txt
bash check
```

The files in `samples/` are invented (every symbol starts with `QZ`); `bad-nasdaqlisted.txt` has an unknown Market Category and Financial Status.

Output of `python3 -B -m symdir_check samples/bad-nasdaqlisted.txt` (exit code 1):

```text
samples/bad-nasdaqlisted.txt - line-endings info: CRLF line endings; ends with a newline
samples/bad-nasdaqlisted.txt - kind info: nasdaqlisted layout, 8 columns
samples/bad-nasdaqlisted.txt 12 created info: File Creation Time 2026-12-04 03:02
samples/bad-nasdaqlisted.txt 3 code error: Market Category value "X" is not one of "Q", "G", "S"
samples/bad-nasdaqlisted.txt 5 code error: Financial Status value "Z" is not one of "D", "E", "Q", "N", "G", "H", "J", "K"
samples/bad-nasdaqlisted.txt - round-lot-mix info: round lot sizes: 100 on 8 rows, 10 on 1 row, 40 on 1 row
samples/bad-nasdaqlisted.txt - test-issue info: 0 of 10 rows are test issues (Test Issue = Y)
samples/bad-nasdaqlisted.txt - cross info: cross check not run: it needs exactly one nasdaqlisted, one otherlisted and one nasdaqtraded file
result files=1 rows=10 errors=2 warnings=0 infos=6
not checked: whether a symbol is listed, delisted or safe to trade today; what exchange codes missing from Nasdaq's definitions page mean; Nasdaq's symbology rules; the NextShares and Nasdaq Traded columns across files. Nasdaq's own files and definitions page win.
```

An offline checker for saved copies of the three Nasdaq Trader symbol directory
files: `nasdaqlisted.txt`, `otherlisted.txt` and `nasdaqtraded.txt`.

Engineering demo. It checks file shape and the values that Nasdaq's Symbol
Directory Definitions page publishes. It does not say whether a symbol is
listed, delisted or safe to trade today, and it gives no advice. Nasdaq's own
files and definitions page win.

## Run

    python3 -B -m symdir_check [--json] FILE [FILE ...]

Each file's kind comes from its header. Columns are read by name, never by
position. The tool only reads the files you give it. It never opens a network
connection and never writes a file.

Output: one line per finding, `<file> <line> <check-id> <severity>: <message>`
(`-` when a finding is about the whole file), then a `result` line and a
`not checked:` line. `--json` prints the same as one JSON object.

Exit codes: 0 no error finding, 1 at least one error, 2 a usage error or a
file that cannot be read (too large, not UTF-8, a NUL character, or a carriage
return that does not end a line).

## Checks

- `line-endings`, `kind`: line endings and the layout found.
- `layout`: an empty file, an unknown header, or no data rows.
- `row-width`: a data row with a different number of fields than the header.
- `trailer`, `trailer-misplaced`, `trailer-short`, `created`: the last row must
  be `File Creation Time: ` and a time as mmddyyyyhh:mm, with only empty fields
  after it. A shorter trailer is only noted.
- `code`, `exchange-undocumented`: Market Category, Test Issue, Financial
  Status, ETF, NextShares, Nasdaq Traded and Exchange values. A one-letter
  exchange code that is not on the definitions page is a warning with a count.
- `round-lot`, `round-lot-mix`: Round Lot Size must be 1 to 6 digits and not
  zero. The mix of sizes is counted.
- `symbol-empty`, `dup-symbol`, `symbol-length`, `symbol-char`: the primary
  symbol must be present and unique; any symbol over 14 characters is an
  error; characters outside each column's set are a warning.
- `symbol-spellings`: in `otherlisted.txt`, how often the ACT, CQS and NASDAQ
  spellings differ. CQS symbols can use lower-case letters, so never
  case-fold them.
- `name-space`: a Security Name with a leading or trailing space.
- `test-issue`: the count of test symbols.
- `cross`, `cross-missing`, `cross-both`, `cross-field`: with exactly one file
  of each kind and no layout, row or trailer errors, every `nasdaqtraded.txt`
  row must match one row of the two listed files, field by field.

## Test

    bash check

The tests build tiny made-up files in memory with invented symbols. No Nasdaq
file is included.

## Contributing

Bug reports, new made-up samples and rule fixes are welcome. Open an issue at https://github.com/bde-labs/symdir-check/issues or start a thread at https://github.com/bde-labs/symdir-check/discussions. Run `bash check` before you send a pull request.
