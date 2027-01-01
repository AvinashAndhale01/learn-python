---
icon: lucide/file-json
description: "Python files and serialization: open() modes and encoding, streaming large files, pathlib, JSON and JSONL, CSV, and why pickle is for trusted data only."
---

# Files, pathlib & Serialization

**Medium**{ .pri .pri-medium } · Python 3.14 · Docs: [open()](https://docs.python.org/3.14/builtins/functions.html#open) · [pathlib](https://docs.python.org/3.14/library/pathlib.html) · [json](https://docs.python.org/3.14/library/json.html) · [pickle](https://docs.python.org/3.14/library/pickle.html)
{ .page-meta }

## In one line

!!! success ""

    Open files with `with open(path, mode, encoding="utf-8")`, so they are always closed. Use `pathlib.Path` for paths. Stream big files line by line instead of reading them whole. Use **JSON or JSONL** for data you exchange or store, `csv` (with `newline=""`) for tables, and `pickle` only for trusted Python-to-Python data, because unpickling can run arbitrary code.

## Simple explanation

- **Text mode** (`"r"`, `"w"`) reads and writes `str`, encoding and decoding for you. **Binary mode** (`"rb"`, `"wb"`) works with raw `bytes`.
- **Modes**: `r` reads, `w` creates or **truncates** (empties), `a` appends, `x` creates only if the file does not exist yet.
- **Serialization**: turning objects into bytes or text, so you can store or send them. **Deserialization**: the reverse.
- **JSONL** (JSON Lines): one JSON object per line. It is easy to stream and append, which is why it is common for datasets.

**Analogy:** a file object is a delivery van with a loading dock. You put boxes in the dock (the buffer), and the van drives to disk only when the dock is full or the shift ends (`close()`). Forgetting `close()` is like going home with boxes still in the dock.

## How it works internally

- `open()` in text mode returns **three layers**. A `TextIOWrapper` decodes and encodes text. A `BufferedReader` or `BufferedWriter` batches I/O in memory. A raw `FileIO` makes the actual OS calls.
- Writes go to the **buffer** first. Data reaches the OS on `flush()` or `close()`, and `with` guarantees the close, even on errors.
- Iterating a file (`for line in f`) reads one buffered chunk at a time, so memory stays flat for huge files.

```python
with open("demo.txt", "w", encoding="utf-8") as f:
    print(type(f).__name__, "->", type(f.buffer).__name__, "->", type(f.buffer.raw).__name__)
    f.write("buffered until flush/close\n")
with open("demo.txt", encoding="utf-8") as f:
    print(f.read().strip())
```

```text title="Output"
TextIOWrapper -> BufferedWriter -> FileIO
buffered until flush/close
```

## Key concepts

### File modes and `with`

Pick the mode by intent: `"a"` adds to the end of the file, and `"x"` refuses to overwrite an existing file. Always pass `encoding=` in text mode (topic 5).

```python
from pathlib import Path

with open("log.txt", "w", encoding="utf-8") as f:     # create / truncate
    f.write("line 1\n")
with open("log.txt", "a", encoding="utf-8") as f:     # append
    f.write("line 2\n")
print(Path("log.txt").read_text(encoding="utf-8").splitlines())
try:
    open("log.txt", "x", encoding="utf-8")             # exclusive create
except FileExistsError as error:
    print(f"FileExistsError: {error}")
```

```text title="Output"
['line 1', 'line 2']
FileExistsError: [Errno 17] File exists: 'log.txt'
```

### Streaming large files

`f.read()` loads the whole file into memory. Looping over the file reads it **line by line**, so a 10 GB log uses almost no memory.

```python
from pathlib import Path

Path("big.log").write_text("".join(f"INFO request {i}\n" for i in range(1000)) + "ERROR timeout\n",
                           encoding="utf-8")
with open("big.log", encoding="utf-8") as f:
    errors = [line.strip() for line in f if line.startswith("ERROR")]   # lazy
print(errors)
```

```text title="Output"
['ERROR timeout']
```

### `pathlib`: paths as objects

`Path` joins paths with `/`, gives you parts like `.name`, `.stem` and `.suffix`, globs, and reads or writes in one call. Python 3.14 added `Path.copy()`, `copy_into()`, `move()` and `move_into()`.

```python
from pathlib import Path

data_dir = Path("data") / "raw"
data_dir.mkdir(parents=True, exist_ok=True)
report = data_dir / "report.final.txt"
report.write_text("hello", encoding="utf-8")
print(report.as_posix(), "|", report.name, report.stem, report.suffix)
print(sorted(p.name for p in Path("data").rglob("*.txt")))
backup = report.copy(data_dir / "backup.txt")         # new in 3.14
print(backup.read_text(encoding="utf-8"))
```

```text title="Output"
data/raw/report.final.txt | report.final.txt report.final .txt
['report.final.txt']
hello
```

### JSON: what maps to what

JSON has objects, arrays, strings, numbers, booleans and null. When converting, tuples become lists and dict keys become strings, and `ensure_ascii=False` keeps non-English text readable. Types JSON cannot represent, such as `datetime` and `set`, need a `default=` function.

```python
import json
from datetime import date

record = {"id": 1, "coords": (2, 3), 7: "int key", "city": "Pune", "name": "café"}
text = json.dumps(record, ensure_ascii=False)
print(text)
print(json.loads(text)["coords"])                     # tuple came back as a list
print(json.dumps({"day": date(2026, 1, 2)}, default=str))
```

```text title="Output"
{"id": 1, "coords": [2, 3], "7": "int key", "city": "Pune", "name": "café"}
[2, 3]
{"day": "2026-01-02"}
```

### JSONL for datasets

One JSON object per line is the standard format for fine-tuning data, evaluation sets and logs. You can **append** without rewriting the file, and **stream** it without loading everything.

```python
import json
from pathlib import Path

examples = [{"prompt": "2+2?", "answer": "4"}, {"prompt": "Capital of France?", "answer": "Paris"}]
with open("train.jsonl", "w", encoding="utf-8") as f:
    for example in examples:
        f.write(json.dumps(example) + "\n")

with open("train.jsonl", encoding="utf-8") as f:
    for line_no, line in enumerate(f, start=1):
        row = json.loads(line)
        print(line_no, row["prompt"], "->", row["answer"])
```

```text title="Output"
1 2+2? -> 4
2 Capital of France? -> Paris
```

### `pickle`: Python objects, trusted data only

`pickle` saves almost any Python object, and loads it back as the same type. It is Python-only, version-sensitive and **not secure**: a pickle file can tell Python to call **any** function while loading. Here the call is a harmless `print`:

```python
import pickle

class Payload:
    def __reduce__(self):                             # controls unpickling
        return (print, ("!! this code ran during pickle.loads()",))

data = pickle.dumps(Payload())
pickle.loads(data)                                    # executes the call
```

```text title="Output"
!! this code ran during pickle.loads()
```

## Real-world example

**Cleaning a fine-tuning dataset safely.** Stream a JSONL file, skip broken or incomplete rows, and write the result **atomically**: write a temporary file first, then `replace()` the original. A crash halfway can then never leave a half-written dataset.

```python
import json
from pathlib import Path

raw = Path("chats.jsonl")
raw.write_text(
    '{"prompt": "Hi", "completion": "Hello!"}\n'
    'not json at all\n'
    '{"prompt": "Bye"}\n'
    '{"prompt": "Thanks", "completion": "You are welcome"}\n',
    encoding="utf-8",
)

def clean_jsonl(source: Path, target: Path) -> tuple[int, int]:
    kept = skipped = 0
    temp = target.with_suffix(".tmp")
    with open(source, encoding="utf-8") as src, open(temp, "w", encoding="utf-8") as out:
        for line in src:                                  # streaming
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                skipped += 1
                continue
            if not {"prompt", "completion"} <= row.keys():
                skipped += 1
                continue
            out.write(json.dumps(row, ensure_ascii=False) + "\n")
            kept += 1
    temp.replace(target)                                  # atomic rename
    return kept, skipped

print(clean_jsonl(raw, Path("clean.jsonl")))
print(Path("clean.jsonl").read_text(encoding="utf-8").count("\n"), "rows written")
```

```text title="Output"
(2, 2)
2 rows written
```

- `Path.replace()` is an atomic rename when both files are on the same filesystem. Readers see either the old file or the new one, never a partial file.
- Streaming keeps memory flat, even for multi-GB datasets.

## Common mistakes

### 1. Writing CSV without `newline=""`

**❌ Wrong**: on Windows, text mode turns `\n` into `\r\n`, and the `csv` module already writes `\r\n`, so you get `\r\r\n`. That shows up as blank lines between rows.

```python
import csv
from pathlib import Path

with open("bad.csv", "w", encoding="utf-8") as f:
    csv.writer(f).writerows([["id", "score"], ["a1", "0.9"]])
print(Path("bad.csv").read_bytes())                   # Windows output
```

```text title="Output"
b'id,score\r\r\na1,0.9\r\r\n'
```

**✅ Correct**: the `csv` docs say to always open with `newline=""`.

```python
import csv
from pathlib import Path

with open("good.csv", "w", encoding="utf-8", newline="") as f:
    csv.writer(f).writerows([["id", "score"], ["a1", "0.9"]])
print(Path("good.csv").read_bytes())
```

```text title="Output"
b'id,score\r\na1,0.9\r\n'
```

### 2. Dumping types that JSON does not support

**❌ Wrong**: `datetime` and `set` have no JSON form, so `json.dumps` fails.

```python
import json
from datetime import datetime

event = {"at": datetime(2026, 1, 2, 9, 30), "tags": {"rag"}}
try:
    json.dumps(event)
except TypeError as error:
    print(f"TypeError: {error}")
```

```text title="Output"
TypeError: Object of type datetime is not JSON serializable
```

**✅ Correct**: convert them explicitly, for example with a `default=` function.

```python
import json
from datetime import datetime

def to_json(value: object) -> object:
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, set):
        return sorted(value)
    raise TypeError(f"cannot serialize {type(value).__name__}")

event = {"at": datetime(2026, 1, 2, 9, 30), "tags": {"rag"}}
print(json.dumps(event, default=to_json))
```

```text title="Output"
{"at": "2026-01-02T09:30:00", "tags": ["rag"]}
```

### 3. Unpickling data you do not control

**❌ Wrong**: loading a pickle from a user upload, a shared cache or the internet lets its author run code on your server (see the `Payload` example above).

```python
import pickle

untrusted_bytes = pickle.dumps({"note": "imagine this came from an upload"})
data = pickle.loads(untrusted_bytes)        # never do this with untrusted input
print(type(data).__name__)
```

```text title="Output"
dict
```

**✅ Correct**: exchange untrusted data as JSON, and validate it (Pydantic, topic 32). Keep pickle for trusted internal caches.

```python
import json

untrusted_text = '{"note": "imagine this came from an upload"}'
data = json.loads(untrusted_text)           # JSON cannot execute code
print(data["note"])
```

```text title="Output"
imagine this came from an upload
```

## When to use it (and when not to)

| Format | Use for | Avoid for |
|---|---|---|
| JSON | APIs, config, small documents, anything shared across languages | Huge datasets in one blob, binary data |
| JSONL | Datasets, logs, streaming and appending records | Deeply nested single documents |
| CSV | Flat tables for spreadsheets and data tools | Nested data, or values that need types |
| pickle | Trusted, short-lived Python-only caches | Anything from users or the network, and long-term storage |

For large analytics data, columnar formats such as Parquet (through pandas or pyarrow) are better than CSV or JSON.

## Common questions

??? question "What is the difference between text and binary mode?"

    Text mode reads and writes `str`: it decodes and encodes with an encoding and translates newlines. Binary mode reads and writes raw `bytes` with no conversion. Use binary for images, PDFs and pickles, and text with `encoding="utf-8"` for text.

??? question "Why use `with open(...)`? What is buffering?"

    Writes are buffered in memory and reach the OS only on flush or close. `with` guarantees the file is closed, so the buffer is flushed and the handle released, even when an exception happens.

??? question "Why use pathlib instead of os.path?"

    `Path` objects are clearer and harder to misuse: `/` joins paths, and they offer `.name`, `.suffix`, `.parent`, `glob()`, `read_text()` and `mkdir(parents=True)`. They are cross-platform too. Since 3.14, `Path` can also copy and move files.

??? question "JSON or pickle: which should you use?"

    JSON is text, language-independent and safe to parse, but it supports only basic types. Pickle handles almost any Python object, but it is Python-only, can break across versions, and **executes code while loading**. So it must never be used with untrusted data.

??? question "What is JSONL, and why is it popular for ML datasets?"

    JSON Lines stores one JSON object per line. You can stream it line by line, append new records without rewriting the file, process it in parallel by line ranges, and skip bad lines. Fine-tuning and evaluation tools commonly use it.

??? question "How do you write a file safely so that a crash can't corrupt it?"

    Write to a temporary file in the same folder, flush and close it, then atomically rename it over the target with `Path.replace()` (or `os.replace()`). Readers see either the old file or the new one, never a partial file.

??? question "What can't JSON represent directly?"

    Tuples (they become lists), sets, `datetime`, `Decimal`, `bytes`, custom objects, and non-string dict keys (they become strings). Use a `default=` function, convert explicitly, or use a schema library like Pydantic.

??? question "Why open CSV files with newline=\"\"?"

    The `csv` module handles line endings itself. Without `newline=""`, text mode also translates them, which adds an extra `\r` on Windows (blank rows) and breaks quoted fields that contain newlines.

## 30-second revision

!!! abstract "Remember"

    - `with open(path, mode, encoding="utf-8")`. Modes: `r`, `w` (truncates), `a`, `x`, plus `b` for binary.
    - A file object has layers: text, then buffer, then raw. `with` flushes and closes.
    - Stream big files with `for line in f`. Use `pathlib.Path` (copy and move are new in 3.14).
    - JSON for data exchange (tuples become lists, keys become strings), JSONL for datasets, `csv` with `newline=""`.
    - `pickle` can run code while loading, so use it for trusted data only.
    - For atomic writes, write a temp file, then `replace()` the target.
