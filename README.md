# tokest-reporter

Estimate token counts for a tree of files with a pluggable, dependency-free
heuristic. There is no tokenizer download and no network call: every model is
a pure function of the file text, so two runs over the same tree always agree.

Handy before shipping an rpc endpoint dump, a docs tree or a prompt bundle to
a model with a fixed context budget.

## Quick start

```
python tokest.py docs/ --model heuristic-v1
```

## Models

| model | behaviour |
| --- | --- |
| `heuristic-v1` | four characters per token, floored by the word count |
| `heuristic-v2` | word count plus a penalty for identifiers over six characters |
| `words` | plain word count |
| `chars` | raw character count |

## Flags

| flag | default | meaning |
| --- | --- | --- |
| `paths` | required | files or directories to scan, repeats allowed |
| `--model` | `heuristic-v1` | one of the names above |
| `--json` | off | machine readable report instead of a table |
| `--top N` | all | keep only the N largest files |
| `--ext .py,.md` | built-in list | extension allow list |
| `--all` | off | ignore the extension filter |
| `--min-tokens N` | 0 | drop files below N estimated tokens |

## Sample run

```
$ python tokest.py docs/ --model heuristic-v1 --top 3
file              tokens    chars
----------------  ------  -------
docs/rpc.md          412     1633
docs/errors.md       208      821
docs/index.md         37      142
total                657     2596
```

Directories such as `.git`, `__pycache__`, `node_modules` and `.venv` are
skipped, and a path given twice is counted once.

## JSON output

```
python tokest.py docs/ --json
```

The payload carries `model`, a `files` list sorted by descending token count,
and `totals` with tokens, chars and file count.

## Exit codes

| code | meaning |
| --- | --- |
| 0 | report written |
| 1 | no file matched the filters |
| 2 | bad flag value, such as a negative `--top` |

## Tests

```
python -m unittest discover -s tests -v
```
