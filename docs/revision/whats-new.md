---
icon: lucide/calendar-clock
description: "What is new in Python 3.10 to 3.15: pattern matching, faster CPython, exception groups, new generics syntax, free-threading, the JIT, t-strings and more."
---

# What's New: Python 3.10 → 3.15

**Medium**{ .pri .pri-medium } · Python 3.14 (3.15 code run on 3.15.0) · Docs: [What's New index](https://docs.python.org/3.14/whatsnew/index.html) · [Status of Python versions](https://devguide.python.org/versions/) · [What's New in 3.15](https://docs.python.org/3.15/whatsnew/3.15.html)
{ .page-meta }

## In one line

!!! success ""

    Python ships a new version **every October**, and supports each one for **5 years** (about 2 years of bug fixes, then security fixes only). The headlines:

    - **3.10**: pattern matching.
    - **3.11**: a big speed-up, plus exception groups and `TaskGroup`.
    - **3.12**: new generics syntax and formalized f-strings.
    - **3.13**: experimental free-threading and JIT.
    - **3.14**: lazy annotations, t-strings, officially supported free-threading, multiple interpreters.
    - **3.15**: `lazy import`, `frozendict`, `sentinel` and UTF-8 by default.

## Simple explanation

- **PEP** (Python Enhancement Proposal): the design document behind each language change, such as PEP 634 for pattern matching.
- **Bugfix phase**: regular maintenance releases (3.14.1, 3.14.2, and so on). **Security phase**: only security fixes. **End of life (EOL)**: no fixes at all, so you should upgrade.
- **Feature freeze**: from beta 1 (around May), a release gets no new features, only fixes.

**Analogy:** Python versions are like phone OS releases: one major update every year, regular patches for the first couple of years, then security patches only, then no support at all. Running an end-of-life version is like using a phone that no longer gets security updates.

## How it works internally

Status of Python versions in **December 2026**, from the official devguide:

| Version | Released | Status | End of life |
|---|---|---|---|
| 3.15 | 2026-10-09 | bugfix | 2031-10 |
| 3.14 | 2025-10-07 | bugfix | 2030-10 |
| 3.13 | 2024-10-07 | security | 2029-10 |
| 3.12 | 2023-10-02 | security | 2028-10 |
| 3.11 | 2022-10-24 | security | 2027-10 |
| 3.10 | 2021-10-04 | **end of life** | 2026-10-01 |

```python
import sys

EOL = {(3, 10): "2026-10-01", (3, 11): "2027-10", (3, 12): "2028-10", (3, 13): "2029-10", (3, 14): "2030-10"}
version = sys.version_info[:2]
print(f"running Python {version[0]}.{version[1]}, supported until {EOL.get(version, 'unknown')}")
```

```text title="Output"
running Python 3.14, supported until 2030-10
```

## Key concepts

### 3.10: structural pattern matching and `X | Y`

`match`/`case` (topic 9), `int | None` union syntax, parenthesized context managers, `zip(strict=True)`, `aiter`/`anext`, and much better error messages.

```python
def describe(event: dict | str) -> str:          # X | Y union syntax (3.10)
    match event:                                  # pattern matching (3.10)
        case {"type": "error", "code": int(code)}:
            return f"error {code}"
        case str(text):
            return f"text: {text}"
        case _:
            return "unknown"

print(describe({"type": "error", "code": 429}), "|", describe("hi"))
print(list(zip([1, 2], "ab", strict=True)))
```

```text title="Output"
error 429 | text: hi
[(1, 'a'), (2, 'b')]
```

### 3.11: faster CPython, exception groups, `TaskGroup`

On average **25% faster** than 3.10 (topic 1). Also new: `ExceptionGroup` and `except*` (topic 25), `add_note()`, `asyncio.TaskGroup` and `asyncio.timeout` (topic 39), `tomllib`, `typing.Self`, and finer error locations in tracebacks.

```python
import asyncio

async def fetch(i: int) -> int:
    if i == 2:
        raise ValueError(f"doc {i} failed")
    return i

async def main() -> None:
    try:
        async with asyncio.TaskGroup() as tg:         # 3.11
            for i in range(3):
                tg.create_task(fetch(i))
    except* ValueError as group:                       # 3.11
        print("failed:", [str(e) for e in group.exceptions])

asyncio.run(main())
```

```text title="Output"
failed: ['doc 2 failed']
```

### 3.12: generics syntax, f-strings, faster comprehensions

PEP 695 brings `def f[T]`, `class Box[T]` and `type Alias = ...` (topic 31). PEP 701 formalizes f-strings, so the same quotes can be reused inside them (topic 5). Comprehensions are inlined (topic 8). Also new: `@override`, `itertools.batched`, the more accurate `sum()` for floats, and immortal objects.

```python
from itertools import batched

type Batch[T] = tuple[T, ...]                       # 3.12 type alias

def first[T](items: list[T]) -> T:                  # 3.12 generic syntax
    return items[0]

user = {"name": "Sam"}
print(first([3, 1, 2]), f"{user["name"]}")         # same quotes inside: 3.12
print(list(batched("abcde", 2)), sum([0.1] * 10))
```

```text title="Output"
3 Sam
[('a', 'b'), ('c', 'd'), ('e',)] 1.0
```

### 3.13: free-threading and JIT (experimental), new REPL

An optional **free-threaded build** with no GIL (topic 34), an experimental **JIT** build option (topic 1), and a new interactive shell with color. Also new: `copy.replace()`, `Queue.shutdown()`, `batched(strict=True)`, defined `locals()` semantics, and many "dead batteries" removed from the standard library (PEP 594).

```python
import copy
import queue
from dataclasses import dataclass
from itertools import batched

@dataclass(frozen=True)
class Config:
    model: str
    temperature: float

print(copy.replace(Config("small", 0.7), temperature=0.0))   # 3.13
q: queue.Queue[int] = queue.Queue()
q.shutdown()                                                  # 3.13
try:
    list(batched(range(5), 2, strict=True))                   # strict: 3.13
except ValueError as error:
    print(f"ValueError: {error}")
```

```text title="Output"
Config(model='small', temperature=0.0)
ValueError: batched(): incomplete batch
```

### 3.14: lazy annotations, t-strings, free-threading supported

- Lazy (deferred) annotations, PEP 649 (topic 10).
- **t-strings** (`t"..."`), PEP 750 (topic 5).
- Free-threaded build **officially supported**, PEP 779.
- `concurrent.interpreters` and `InterpreterPoolExecutor`, PEP 734 (topic 36).
- `except A, B:` without brackets, and a warning for `return` in `finally`.
- `compression.zstd`, heapq max-heap functions, `Path.copy()`/`move()`, asyncio inspection tools, and the JIT in the official Windows and macOS installers.

```python
from string.templatelib import Template

def plan(task: Task) -> None:            # forward reference, no quotes: 3.14
    pass

class Task:
    pass

name = "Sam"
greeting = t"Hello {name}"               # t-string: 3.14
print(type(greeting).__name__, greeting.values, plan.__annotations__["task"].__name__)
try:
    int("x")
except ValueError, TypeError:            # no brackets needed: 3.14
    print("caught")
```

```text title="Output"
Template ('Sam',) Task
caught
```

### 3.15: lazy imports, `frozendict`, `sentinel`, UTF-8 by default

PEP 810 adds explicit `lazy import`, PEP 814 a built-in `frozendict`, PEP 661 a built-in `sentinel`, PEP 798 unpacking in comprehensions, and PEP 686 makes UTF-8 the default encoding. Also new: the `profiling` package with the **Tachyon** sampling profiler, and a significantly upgraded JIT. This code needs 3.15, so its output comes from a manual run on CPython 3.15.0:

```{ .python .no-check title="new_in_315.py (needs Python 3.15)" }
import sys

lazy import json                                     # loaded on first use
print("json loaded yet?", "json" in sys.modules)
print(json.dumps({"lazy": True}), "| now loaded:", "json" in sys.modules)

config = frozendict(model="small", temperature=0.2)  # immutable, hashable dict
print(config, hash(config) == hash(frozendict(temperature=0.2, model="small")))

print([*row for row in [[1, 2], [3], [4, 5]]])       # unpacking in comprehensions
MISSING = sentinel("MISSING")                         # built-in sentinel type
print(MISSING, "| UTF-8 mode:", sys.flags.utf8_mode)
```

```text title="Output (manual run on Python 3.15.0)"
json loaded yet? False
{"lazy": true} | now loaded: True
frozendict({'model': 'small', 'temperature': 0.2}) True
[1, 2, 3, 4, 5]
MISSING | UTF-8 mode: 1
```

## Real-world example

**What is the minimum Python version this code needs?** Before setting `requires-python` (topic 48), check which grammar version first accepts each piece of syntax. `ast.parse(..., feature_version=...)` does this check.

```python
import ast

snippets = {
    "walrus": "if (n := 10) > 5: pass",
    "match": "match x:\n    case 1: pass",
    "except*": "try:\n    pass\nexcept* ValueError:\n    pass",
    "generic def": "def first[T](x: T) -> T: return x",
    "t-string": 'name = "x"\nt"hi {name}"',
    "except no brackets": "try:\n    pass\nexcept ValueError, TypeError:\n    pass",
}

def minimum_version(source: str) -> str:
    for minor in range(7, 15):
        try:
            ast.parse(source, feature_version=(3, minor))
            return f"3.{minor}"
        except SyntaxError:
            continue
    return "newer than 3.14"

for feature, source in snippets.items():
    print(f"{feature:<20} needs Python {minimum_version(source)}")
```

```text title="Output"
walrus               needs Python 3.8
match                needs Python 3.10
except*              needs Python 3.11
generic def          needs Python 3.12
t-string             needs Python 3.14
except no brackets   needs Python 3.14
```

- `feature_version` is **best effort**. For example, it does not flag 3.12's f-string quote reuse. So always run your test suite (CI) on the oldest version you claim to support.
- Library APIs change too (removed modules, deprecations), and syntax checks cannot see that. Read "Porting to Python 3.X" in each What's New page before upgrading.

## Common mistakes

### 1. Importing a module that was removed

**❌ Wrong**: 3.13 removed 19 old "dead battery" modules (PEP 594), such as `imghdr`, `cgi` and `telnetlib`. Code that still imports them crashes after an upgrade.

```python
try:
    import imghdr
    print(imghdr.what("photo.png"))
except ModuleNotFoundError as error:
    print(f"ModuleNotFoundError: {error}")
```

```text title="Output"
ModuleNotFoundError: No module named 'imghdr'
```

**✅ Correct**: use the documented replacement, here a tiny check of the file's "magic bytes" (or a maintained third-party package).

```python
from pathlib import Path

Path("photo.png").write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00" * 8)

def image_type(path: str) -> str | None:
    header = Path(path).read_bytes()[:8]
    if header.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if header[:3] == b"\xff\xd8\xff":
        return "jpeg"
    return None

print(image_type("photo.png"))
```

```text title="Output"
png
```

### 2. `asyncio.get_event_loop()` outside a running loop

**❌ Wrong**: older code called `get_event_loop()` at the top level to create a loop. Since 3.14 that raises an error instead of quietly creating one.

```python
import asyncio

async def main() -> str:
    return "done"

try:
    loop = asyncio.get_event_loop()
    print(loop.run_until_complete(main()))
except RuntimeError as error:
    print(f"RuntimeError: {error}")
```

```text title="Output"
RuntimeError: There is no current event loop in thread 'MainThread'.
```

**✅ Correct**: use `asyncio.run()` as the entry point (or `asyncio.Runner` / `new_event_loop()` when you need manual control).

```python
import asyncio

async def main() -> str:
    return "done"

print(asyncio.run(main()))
```

```text title="Output"
done
```

### 3. Using deprecated APIs like `datetime.utcnow()`

**❌ Wrong**: `utcnow()` returns a **naive** datetime, with no timezone attached. It is deprecated since 3.12 and scheduled for removal.

```python
import warnings
from datetime import datetime

with warnings.catch_warnings(record=True) as caught:
    warnings.simplefilter("always")
    now = datetime.utcnow()
print(now.tzinfo, "|", caught[0].category.__name__)
```

```text title="Output"
None | DeprecationWarning
```

**✅ Correct**: use timezone-aware datetimes. Run your tests with `-W error::DeprecationWarning` to catch these before an upgrade breaks them.

```python
from datetime import UTC, datetime

now = datetime.now(UTC)
print(now.tzinfo)
```

```text title="Output"
UTC
```

## When to use it (and when not to)

| Situation (late 2026) | Recommendation |
|---|---|
| New application | Python 3.14 (mature ecosystem) or 3.15 if all your dependencies support it |
| New library | Support the oldest version still maintained by your users, usually 3.11 or 3.12+, and test them all in CI |
| Still on 3.10 or older | Upgrade: 3.10 reached end of life on 2026-10-01 |
| Trying free-threading or the JIT | Test with `python3.14t` / `PYTHON_JIT=1` on real workloads before production |

Upgrade one version at a time, read each "Porting to" section, and turn deprecation warnings into errors in CI.

## Common questions

??? question "How often is Python released, and how long is each version supported?"

    Once a year, in October (PEP 602). Each version gets about 2 years of bugfix releases, then security-only releases, until it reaches end of life 5 years after its first release.

??? question "What was the headline feature of Python 3.10?"

    Structural pattern matching (`match`/`case`, PEP 634). It also brought `X | Y` union types, parenthesized context managers, `zip(strict=True)` and much better error messages.

??? question "Why was Python 3.11 a big deal?"

    Speed: the Faster CPython project (specializing adaptive interpreter, cheaper frames, zero-cost exceptions) made it about 25% faster than 3.10 on average. It also added exception groups and `except*`, `TaskGroup`, `asyncio.timeout`, `tomllib` and `typing.Self`.

??? question "What changed in Python 3.12?"

    The type-parameter syntax (`def f[T]`, `class C[T]`, `type X = ...`, PEP 695), formalized f-strings (PEP 701), inlined comprehensions (PEP 709), `@override`, `itertools.batched`, a per-interpreter GIL in the C API, and immortal objects.

??? question "What did Python 3.13 introduce?"

    An experimental free-threaded build without the GIL (PEP 703), an experimental JIT compiler (PEP 744), a new colorful REPL, defined `locals()` behavior (PEP 667), and the removal of 19 deprecated standard library modules (PEP 594).

??? question "What are the highlights of Python 3.14?"

    Deferred annotations (PEP 649/749), template strings (t-strings, PEP 750), official support for free-threading (PEP 779), multiple interpreters in the standard library (PEP 734), `except A, B:` without brackets, Zstandard support, and JIT-enabled official Windows and macOS binaries.

??? question "What is new in Python 3.15?"

    Explicit lazy imports (`lazy import`, PEP 810), a built-in `frozendict` (PEP 814), a built-in `sentinel` type (PEP 661), unpacking in comprehensions (PEP 798), UTF-8 as the default encoding (PEP 686), the new `profiling` package with the Tachyon sampling profiler, and a significantly upgraded JIT.

??? question "Which Python version should a new project use today?"

    In late 2026, Python 3.14 is the safe default: mature, fast, and fully supported by the ecosystem. Choose 3.15 if every key dependency already supports it. Avoid end-of-life versions such as 3.10. Pin the version and test upgrades in CI.

## 30-second revision

!!! abstract "Remember"

    - Yearly October releases, 5 years of support. As of December 2026, 3.10 is end of life.
    - **3.10**: `match`, `X | Y`. **3.11**: about 25% faster, `except*`, `TaskGroup`, `tomllib`.
    - **3.12**: `def f[T]`, `type X = ...`, f-string formalization, inlined comprehensions, `batched`.
    - **3.13**: free-threading and the JIT (experimental), new REPL, `copy.replace`, dead batteries removed.
    - **3.14**: lazy annotations, t-strings, free-threading supported, interpreter pools, `except A, B:`.
    - **3.15**: `lazy import`, `frozendict`, `sentinel`, `[*x for x in xs]`, UTF-8 default, Tachyon profiler.
