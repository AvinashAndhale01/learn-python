---
icon: lucide/door-open
description: "Python context managers and the with statement: __enter__ and __exit__, @contextmanager, contextlib helpers, ExitStack and async with."
---

# Context Managers

**High**{ .pri .pri-high } · Python 3.14 · Docs: [The with statement](https://docs.python.org/3.14/reference/compound_stmts.html#the-with-statement) · [Context managers (data model)](https://docs.python.org/3.14/reference/datamodel.html#with-statement-context-managers) · [contextlib](https://docs.python.org/3.14/library/contextlib.html)
{ .page-meta }

## In one line

!!! success ""

    A **context manager** sets something up and **guarantees** cleanup, even when an error happens. The `with` statement calls `__enter__()` at the start and `__exit__()` at the end. `__exit__` receives any exception and can suppress it by returning `True`. `@contextlib.contextmanager` builds one from a generator, and `async with` is the asynchronous version.

## Simple explanation

- **Resource**: something you must give back when you are done: a file, a lock, a network connection, a database transaction.
- **`__enter__`**: runs at the start of the `with` block. Its return value goes to the `as` name.
- **`__exit__`**: runs at the end, **always**: after a normal finish, after `return` or `break`, and after an exception.
- **Suppress**: stop an exception from propagating. Context managers should rarely do this.

**Analogy:** a hotel stay. Check-in (`__enter__`) gives you a room key (the `as` value). Whatever happens during your stay, even if you leave in a hurry (an exception), check-out (`__exit__`) still happens, and the room is cleaned for the next guest.

## How it works internally

The language reference defines `with` as a `try`/`finally` pattern. Roughly:

```python
manager = EXPRESSION
enter = type(manager).__enter__           # special methods are looked up on the type
exit = type(manager).__exit__
value = enter(manager)
hit_except = False
try:
    TARGET = value
    SUITE
except BaseException:
    hit_except = True
    if not exit(manager, *sys.exc_info()):   # True would suppress the error
        raise
finally:
    if not hit_except:
        exit(manager, None, None, None)
```

- `__exit__` gets the exception's type, value and traceback, or three `None` values.
- Several items in one `with` behave like nested `with` statements, and they exit in **reverse** order.
- Since 3.11, using an object that is not a context manager raises `TypeError` instead of `AttributeError`.

```mermaid
sequenceDiagram
    participant W as with statement
    participant M as context manager
    W->>M: __enter__()
    M-->>W: value (bound to "as")
    Note over W: run the block
    alt block raised an exception
        W->>M: __exit__(type, value, traceback)
        M-->>W: True = suppress, False = re-raise
    else block finished normally
        W->>M: __exit__(None, None, None)
    end
```

## Key concepts

### A class-based context manager

Write `__enter__` and `__exit__`. Cleanup in `__exit__` runs even when the block fails, and returning `False` (or `None`) lets the exception continue.

```python
class Connection:
    def __init__(self, name: str) -> None:
        self.name = name

    def __enter__(self) -> "Connection":
        print(f"open {self.name}")
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        print(f"close {self.name} (error: {exc_type.__name__ if exc_type else None})")
        return False                       # do not suppress errors

with Connection("db") as conn:
    print(f"using {conn.name}")

try:
    with Connection("cache"):
        raise TimeoutError("slow")
except TimeoutError as error:
    print(f"caught: {error!r}")
```

```text title="Output"
open db
using db
close db (error: None)
open cache
close cache (error: TimeoutError)
caught: TimeoutError('slow')
```

### `@contextmanager`: a context manager from a generator

The code before `yield` is the setup, the yielded value goes to `as`, and the code after `yield` is the cleanup. If the block raises, the exception is thrown into the generator at the `yield`. So wrap the `yield` in `try`/`finally`.

```python
import time
from collections.abc import Iterator
from contextlib import contextmanager

@contextmanager
def timer(label: str) -> Iterator[None]:
    start = time.perf_counter()
    try:
        yield
    finally:
        print(f"{label}: {time.perf_counter() - start:.1f}s")

with timer("embedding batch"):
    time.sleep(0.1)
```

```text title="Output"
embedding batch: 0.1s
```

### Handy helpers in `contextlib`

- `suppress(Error)`: ignore one specific exception type.
- `nullcontext(value)` (3.7+): a do-nothing context manager, useful when a context is optional.
- `chdir(path)` (3.11+): change the working directory temporarily.

```python
from contextlib import nullcontext, suppress
from pathlib import Path

with suppress(FileNotFoundError):
    Path("missing.txt").unlink()                 # no error if absent
print("suppressed FileNotFoundError")

def process(lock=None) -> None:
    with lock if lock is not None else nullcontext():
        print("processing (with or without a lock)")

process()
```

```text title="Output"
suppressed FileNotFoundError
processing (with or without a lock)
```

### `ExitStack`: a dynamic number of contexts

When you do not know until run time how many resources you need, `ExitStack` registers each one as it is opened, and closes them all in reverse order at the end.

```python
from contextlib import ExitStack

names = ["part1.txt", "part2.txt", "part3.txt"]
with ExitStack() as stack:
    files = [stack.enter_context(open(n, "w", encoding="utf-8")) for n in names]
    for i, f in enumerate(files):
        f.write(f"chunk {i}")
    print("all open:", not any(f.closed for f in files))
print("all closed:", all(f.closed for f in files))
```

```text title="Output"
all open: True
all closed: True
```

### Several managers and `async with`

Several context managers can share one `with`. Brackets around them for multi-line layout are officially supported since 3.10. **Async context managers** (`__aenter__` and `__aexit__`, or `@asynccontextmanager`) await during setup and cleanup. Async HTTP clients and database sessions use them.

```python
import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

@asynccontextmanager
async def session(name: str) -> AsyncIterator[str]:
    await asyncio.sleep(0)                       # e.g. open a network connection
    print(f"open {name}")
    try:
        yield name
    finally:
        await asyncio.sleep(0)                   # e.g. close it gracefully
        print(f"close {name}")

async def main() -> None:
    async with (
        session("llm-api") as api,
        session("vector-db") as db,
    ):
        print(f"using {api} and {db}")

asyncio.run(main())
```

```text title="Output"
open llm-api
open vector-db
using llm-api and vector-db
close vector-db
close llm-api
```

## Real-world example

**Tracing LLM calls.** Observability tools record a **span** for every LLM call: its name, duration and status. A context manager makes the record reliable. The span is written in `finally`, so failures are recorded too, and the error is re-raised so the caller still sees it. The LLM call is mocked.

```python
import time
from collections.abc import Iterator
from contextlib import contextmanager

@contextmanager
def llm_span(name: str) -> Iterator[dict[str, object]]:
    span: dict[str, object] = {"name": name}
    start = time.perf_counter()
    try:
        yield span                               # the caller adds details
        span["status"] = "ok"
    except Exception as error:
        span["status"] = f"error: {type(error).__name__}"
        raise                                    # never hide the failure
    finally:
        span["seconds"] = round(time.perf_counter() - start, 1)
        print(f"[trace] {span}")

with llm_span("summarize") as span:
    time.sleep(0.12)                             # mock LLM call
    span["tokens"] = 42

try:
    with llm_span("classify"):
        raise TimeoutError("LLM did not answer")
except TimeoutError:
    print("caller handled the timeout")
```

```text title="Output"
[trace] {'name': 'summarize', 'tokens': 42, 'status': 'ok', 'seconds': 0.1}
[trace] {'name': 'classify', 'status': 'error: TimeoutError', 'seconds': 0.0}
caller handled the timeout
```

- The span is recorded on success and on failure, because the code is in `finally`.
- Tracing tools for LLM apps offer the same idea as `with tracer.span(...)`.

## Common mistakes

### 1. Opening resources without `with`

**❌ Wrong**: if an error happens before `close()`, the file stays open and its buffered data may never be written.

```python
f = open("log.txt", "w", encoding="utf-8")
try:
    f.write("start")
    raise ValueError("bad input")
    f.close()                                    # never reached
except ValueError:
    pass
print("closed:", f.closed)
```

```text title="Output"
closed: False
```

**✅ Correct**: `with` closes the file whatever happens.

```python
try:
    with open("log.txt", "w", encoding="utf-8") as f:
        f.write("start")
        raise ValueError("bad input")
except ValueError:
    pass
print("closed:", f.closed)
```

```text title="Output"
closed: True
```

### 2. Forgetting `try`/`finally` in `@contextmanager`

**❌ Wrong**: the exception is thrown into the generator at `yield`, so the cleanup line never runs.

```python
from contextlib import contextmanager

@contextmanager
def acquire():
    print("acquire")
    yield
    print("release")                             # skipped on error

try:
    with acquire():
        raise RuntimeError("boom")
except RuntimeError:
    print("error handled, but was the resource released?")
```

```text title="Output"
acquire
error handled, but was the resource released?
```

**✅ Correct**: put the `yield` in `try` and the cleanup in `finally`.

```python
from contextlib import contextmanager

@contextmanager
def acquire():
    print("acquire")
    try:
        yield
    finally:
        print("release")

try:
    with acquire():
        raise RuntimeError("boom")
except RuntimeError:
    print("error handled, resource released")
```

```text title="Output"
acquire
release
error handled, resource released
```

### 3. Returning `True` from `__exit__` by accident

**❌ Wrong**: a truthy return value **suppresses every exception**, so real bugs disappear silently.

```python
class Cleanup:
    def __enter__(self) -> "Cleanup":
        return self

    def __exit__(self, *exc_info) -> bool:
        print("cleanup")
        return True                              # swallows all errors!

with Cleanup():
    raise RuntimeError("payment failed")
print("program continues as if nothing happened")
```

```text title="Output"
cleanup
program continues as if nothing happened
```

**✅ Correct**: return `False` (or nothing), and suppress only specific errors, on purpose, with `contextlib.suppress`.

```python
class Cleanup:
    def __enter__(self) -> "Cleanup":
        return self

    def __exit__(self, *exc_info) -> bool:
        print("cleanup")
        return False

try:
    with Cleanup():
        raise RuntimeError("payment failed")
except RuntimeError as error:
    print(f"error reached the caller: {error}")
```

```text title="Output"
cleanup
error reached the caller: payment failed
```

## When to use it (and when not to)

| Use a context manager for | Notes |
|---|---|
| Files, sockets, HTTP clients, DB connections | Always: they release OS resources |
| Locks, semaphores, transactions | `with lock:` cannot forget to release |
| Temporary changes (directory, env vars, mocks, settings) | Restores the old state on exit |
| Timing, tracing and logging blocks of code | Records even on failure |

Use `@contextmanager` for simple setup and cleanup pairs. Use a class when the manager has state or methods, or is reused widely. Do not use context managers to hide errors.

## Common questions

??? question "What is a context manager, and what problem does it solve?"

    An object with `__enter__` and `__exit__` that the `with` statement uses to set up and clean up a resource. It guarantees the cleanup runs even if the block raises an exception, so you cannot forget to close files, release locks or roll back transactions.

??? question "What does the `with` statement do internally?"

    It evaluates the expression, calls `__enter__()` and binds the result to the `as` target, then runs the block inside a `try`. Afterwards it always calls `__exit__()`, passing the exception details if one occurred. If `__exit__` returns a false value, the exception is re-raised.

??? question "How does `__exit__` handle exceptions? How do you suppress one?"

    It receives `(exc_type, exc_value, traceback)`, or three `None` values on a normal exit. Returning `True` suppresses the exception. Returning `False` or `None` lets it propagate. Suppress only specific, expected errors.

??? question "How does `@contextmanager` work?"

    It turns a generator function into a context manager. The code before `yield` runs on enter, the yielded value is bound by `as`, and the code after `yield` runs on exit. An exception in the block is thrown into the generator at the `yield`, so put cleanup in `finally`.

??? question "What is ExitStack used for?"

    Managing a variable number of context managers, decided at run time. For example, opening N files, or entering a context only on some condition. It exits everything it entered, in reverse order, even if one cleanup fails.

??? question "What are async context managers?"

    Objects with `async def __aenter__` and `__aexit__`, used with `async with` inside coroutines. Setup and cleanup can then `await` I/O, which async HTTP clients, database sessions and connection pools need. `@asynccontextmanager` builds them from async generators.

??? question "Is `with` only for files?"

    No. It is for any setup and cleanup pair: locks, database transactions, HTTP sessions, temporary directories, `unittest.mock.patch`, `decimal.localcontext()`, timers and tracing spans.

??? question "When should you use @contextmanager versus writing a class?"

    Use `@contextmanager` for short, stateless setup and cleanup logic: it is less code and reads top to bottom. Write a class when the manager has configuration, state or extra methods, or must be reusable and re-entrant.

## 30-second revision

!!! abstract "Remember"

    - `with` calls `__enter__` (its value goes to `as`), runs the block, then **always** calls `__exit__`.
    - `__exit__(type, value, tb)` returning `True` suppresses the error. Normally return `False`/`None`.
    - `@contextmanager`: setup, then `yield`, then cleanup, and the `yield` must sit in `try`/`finally`.
    - The `contextlib` helpers: `suppress`, `nullcontext`, `chdir` (3.11), `ExitStack`.
    - Several managers in one `with` exit in reverse order. Brackets around them are officially supported since 3.10.
    - `async with` uses `__aenter__`/`__aexit__` for async resources.
