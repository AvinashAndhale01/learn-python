---
icon: lucide/triangle-alert
description: "Python exceptions and error handling: try/except/else/finally, custom exception hierarchies, raise from, add_note(), ExceptionGroup and except*, EAFP vs LBYL."
---

# Exceptions & Error Handling

**High**{ .pri .pri-high } · Python 3.14 · Docs: [Errors and exceptions](https://docs.python.org/3.14/tutorial/errors.html#handling-exceptions) · [Exception hierarchy](https://docs.python.org/3.14/builtins/exceptions.html#exception-hierarchy) · [Exception chaining](https://docs.python.org/3.14/tutorial/errors.html#exception-chaining)
{ .page-meta }

## In one line

!!! success ""

    An exception is an object that stops normal flow and **unwinds the call stack** until a matching `except` catches it. Use `try`/`except`/`else`/`finally`, catch specific subclasses of `Exception` (never bare `except:`), chain errors with `raise ... from`, and define your own exception classes. Since 3.11, `ExceptionGroup` with `except*` handles several errors at once.

## Simple explanation

- **Raise**: signal an error (`raise ValueError("bad input")`). **Catch**: handle it in an `except` block.
- **Traceback**: the report showing where the error happened and the chain of calls that led there.
- **EAFP**: "Easier to Ask Forgiveness than Permission". Try the action and handle the failure. **LBYL**: "Look Before You Leap". Check first. Python code usually prefers EAFP.
- **Exception chaining**: linking a new error to the original cause, so neither is lost.

**Analogy:** an exception is a fire alarm. When it rings in one room (a function), people leave room by room (stack frames) until they reach someone trained to handle it (an `except`). `finally` is the rule "always switch off the gas on your way out", whatever happened.

## How it works internally

- An exception is an **object** with `args`, a `__traceback__`, and links to other errors: `__cause__` (from `raise ... from`) and `__context__` (an error raised while handling another).
- When raised, Python unwinds frames one by one, looking for a matching `except` clause. A match means `isinstance(error, ExceptType)`, so catching a base class also catches its subclasses.
- Since 3.11, a `try` block is **"zero-cost"** when no error happens: CPython uses an exception table instead of setup instructions. Raising and catching still costs more than a normal `if`.
- `BaseException` is the root. `KeyboardInterrupt`, `SystemExit` and `GeneratorExit` sit **outside** `Exception`, so `except Exception` does not stop Ctrl+C or `sys.exit()`.

```python
print([cls.__name__ for cls in BaseException.__subclasses__()])
print(issubclass(KeyboardInterrupt, Exception), issubclass(ValueError, Exception))

try:
    int("abc")
except ValueError as error:
    print(type(error).__name__, error.args, type(error.__traceback__).__name__)
```

```text title="Output"
['BaseExceptionGroup', 'Exception', 'GeneratorExit', 'KeyboardInterrupt', 'SystemExit']
False True
ValueError ("invalid literal for int() with base 10: 'abc'",) traceback
```

## Key concepts

### `try` / `except` / `else` / `finally`

- `except` runs only if a matching error happened.
- `else` runs only if **no** error happened. Put the code that should run only after success here, outside the protected block.
- `finally` **always** runs, for cleanup.

Since 3.14 ([PEP 758](https://peps.python.org/pep-0758/)), several exception types can be listed without brackets, as long as there is no `as`.

```python
def parse(value: str) -> None:
    try:
        number = int(value)
    except ValueError, TypeError:               # 3.14+: brackets optional
        print(f"  {value!r}: invalid")
    else:
        print(f"  {value!r}: parsed {number}")
    finally:
        print(f"  {value!r}: done")

parse("42")
parse("oops")
```

```text title="Output"
  '42': parsed 42
  '42': done
  'oops': invalid
  'oops': done
```

### Custom exception hierarchies

Define one base exception for your package, and specific subclasses under it. Callers can then catch everything from your code (`except LLMError`) or just one case. Add useful data as attributes.

```python
class LLMError(Exception):
    """Base class for all errors from our LLM client."""

class RateLimitError(LLMError):
    def __init__(self, retry_after: float) -> None:
        super().__init__(f"rate limited, retry after {retry_after}s")
        self.retry_after = retry_after

class AuthError(LLMError):
    pass

try:
    raise RateLimitError(retry_after=2.5)
except LLMError as error:                       # catches any subclass
    print(type(error).__name__, "|", error, "|", error.retry_after)
```

```text title="Output"
RateLimitError | rate limited, retry after 2.5s | 2.5
```

### Chaining: `raise ... from`

`raise New(...) from original` stores the original in `__cause__`, and the traceback reads "The above exception was the direct cause...". Without `from`, Python still records it, in `__context__`, but presents it as an accident during handling. `from None` hides the original.

```python
import json

def load_config(text: str) -> dict:
    try:
        return json.loads(text)
    except json.JSONDecodeError as error:
        raise ValueError("config is not valid JSON") from error

try:
    load_config("{broken")
except ValueError as error:
    print(error, "<- caused by", type(error.__cause__).__name__)
```

```text title="Output"
config is not valid JSON <- caused by JSONDecodeError
```

### `add_note()`: add context on the way up (3.11+)

`error.add_note(text)` attaches extra lines to an exception, and the traceback shows them. Use it to add context such as which file or which request failed, without changing the exception's type.

```python
def process(doc_id: str) -> None:
    try:
        int("not-a-number")
    except ValueError as error:
        error.add_note(f"while processing document {doc_id}")
        raise

try:
    process("doc-42")
except ValueError as error:
    print(error, error.__notes__)
```

```text title="Output"
invalid literal for int() with base 10: 'not-a-number' ['while processing document doc-42']
```

### `ExceptionGroup` and `except*` (3.11+)

Concurrent work, such as several async tasks, can fail in several ways at once. An `ExceptionGroup` bundles them, and each `except*` clause handles **its** matching part of the group. `asyncio.TaskGroup` raises these (topic 39).

```python
try:
    raise ExceptionGroup("batch failed", [
        ValueError("bad doc 3"),
        TimeoutError("doc 7 timed out"),
        ValueError("bad doc 9"),
    ])
except* ValueError as group:
    print("invalid:", [str(e) for e in group.exceptions])
except* TimeoutError as group:
    print("timeouts:", [str(e) for e in group.exceptions])
```

```text title="Output"
invalid: ['bad doc 3', 'bad doc 9']
timeouts: ['doc 7 timed out']
```

### EAFP vs LBYL

**LBYL** checks first. **EAFP** tries and handles the failure. EAFP is usually cleaner in Python, and it avoids **race conditions**, where something changes between your check and your action (for example, a file is deleted).

```python
config = {"model": "small"}

if "temperature" in config:                       # LBYL
    temperature = config["temperature"]
else:
    temperature = 0.7

try:                                              # EAFP
    temperature = config["temperature"]
except KeyError:
    temperature = 0.7

print(temperature, config.get("temperature", 0.7))   # or simply .get()
```

```text title="Output"
0.7 0.7
```

## Real-world example

**Turning provider failures into clear, typed errors.** Translate raw HTTP status codes and bad LLM output into your own exceptions, keep the original cause, and add notes for debugging. Callers then decide simply: retry on `RateLimitError`, fail fast on `AuthError`. The HTTP layer is mocked.

```python
import json

class LLMError(Exception): ...
class RateLimitError(LLMError): ...
class AuthError(LLMError): ...
class BadOutputError(LLMError): ...

def check_status(status: int) -> None:
    if status == 429:
        raise RateLimitError("too many requests")
    if status in (401, 403):
        raise AuthError("invalid API key")

def parse_answer(status: int, body: str) -> dict:
    check_status(status)
    try:
        return json.loads(body)
    except json.JSONDecodeError as error:
        bad = BadOutputError("model did not return valid JSON")
        bad.add_note(f"first 30 chars: {body[:30]!r}")
        raise bad from error

for status, body in [(200, '{"answer": "Paris"}'), (429, ""), (200, "Sure! Here it is: {oops")]:
    try:
        print("ok:", parse_answer(status, body))
    except RateLimitError as error:
        print("retry later:", error)
    except LLMError as error:
        print(f"{type(error).__name__}: {error} | notes={getattr(error, '__notes__', [])}")
```

```text title="Output"
ok: {'answer': 'Paris'}
retry later: too many requests
BadOutputError: model did not return valid JSON | notes=["first 30 chars: 'Sure! Here it is: {oops'"]
```

- Catch the **specific** errors you can handle, and let the others propagate to a top-level handler that logs them.
- `from error` keeps the `JSONDecodeError` details in the traceback, so you can see exactly where the parsing broke.

## Common mistakes

### 1. A bare `except:` that catches everything

**❌ Wrong**: a bare `except:` also catches `SystemExit` and `KeyboardInterrupt`, so even an intentional exit is swallowed.

```python
import sys

try:
    sys.exit(1)                                   # we want to stop here
except:
    print("swallowed:", sys.exc_info()[0].__name__)
print("program keeps running")
```

```text title="Output"
swallowed: SystemExit
program keeps running
```

**✅ Correct**: catch specific exceptions. If you must catch broadly, use `except Exception`, and log or re-raise.

```python
import sys

try:
    sys.exit(1)
except Exception:
    print("not reached: SystemExit is not an Exception")
except SystemExit as exit_request:
    print("exiting with code", exit_request.code)
```

```text title="Output"
exiting with code 1
```

### 2. Raising a new error without `from`

**❌ Wrong**: the original is attached only as `__context__`, and the traceback suggests a **second bug** happened while handling the first.

```python
try:
    try:
        {}["api_key"]
    except KeyError:
        raise RuntimeError("missing configuration")
except RuntimeError as error:
    print("cause:", error.__cause__, "| context:", repr(error.__context__))
```

```text title="Output"
cause: None | context: KeyError('api_key')
```

**✅ Correct**: `raise ... from error` states that the new error was **caused** by the original one.

```python
try:
    try:
        {}["api_key"]
    except KeyError as error:
        raise RuntimeError("missing configuration") from error
except RuntimeError as error:
    print("cause:", repr(error.__cause__))
```

```text title="Output"
cause: KeyError('api_key')
```

### 3. `return` inside `finally`

**❌ Wrong**: a `return` in `finally` silently **discards** any exception in flight. Since 3.14 ([PEP 765](https://peps.python.org/pep-0765/)), the compiler warns about it.

```python
def save() -> str:
    try:
        raise IOError("disk full")
    finally:
        return "saved"                            # hides the error!

print(save())
```

```text title="Output"
example.py:5: SyntaxWarning: 'return' in a 'finally' block
  return "saved"                            # hides the error!
saved
```

**✅ Correct**: keep `finally` for cleanup only. Return from `try` or `else`.

```python
def save() -> str:
    try:
        raise IOError("disk full")
    finally:
        print("cleanup done")

try:
    save()
except OSError as error:
    print(f"error reached the caller: {error}")
```

```text title="Output"
cleanup done
error reached the caller: disk full
```

## When to use it (and when not to)

| Do | Don't |
|---|---|
| Catch the most specific exception you can handle | Use bare `except:` or `except Exception: pass` |
| Use `else` for code that must run only after success | Put large blocks of code inside `try` |
| Chain with `from`, and add notes for context | Lose the original error |
| Create a small hierarchy of custom exceptions | Use exceptions for normal, expected flow in hot loops |
| Use `finally` or `with` for cleanup | Use `return`, `break` or `continue` inside `finally` |

## Common questions

??? question "When do `except`, `else` and `finally` run?"

    `except` runs if a matching exception was raised in `try`. `else` runs only if `try` finished without an exception. `finally` always runs, after the others, even on `return` or an unhandled error.

??? question "What is the difference between Exception and BaseException?"

    `BaseException` is the root of all exceptions. `Exception` is the base for normal errors. `SystemExit`, `KeyboardInterrupt` and `GeneratorExit` inherit directly from `BaseException`, so `except Exception` does not stop Ctrl+C or `sys.exit()`. Application code should catch `Exception` or narrower classes.

??? question "What is the difference between `raise X from Y` and implicit chaining?"

    `from Y` sets `__cause__` and marks Y as the direct cause. Raising inside an `except` block without `from` still sets `__context__`, but the traceback reads "during handling of the above exception, another exception occurred". `from None` suppresses the context.

??? question "What are EAFP and LBYL?"

    EAFP ("Easier to Ask Forgiveness than Permission") means trying the operation and catching the exception. LBYL ("Look Before You Leap") means checking conditions first. Python favors EAFP: it is often cleaner, and it avoids race conditions between the check and the use.

??? question "How should you design custom exceptions?"

    Subclass `Exception` (never `BaseException`). Create one base exception per package, with specific subclasses under it. End the names with `Error`. Store useful data, such as `retry_after` or a status code, as attributes, and call `super().__init__(message)`.

??? question "What are ExceptionGroup and except*?"

    Added in 3.11 (PEP 654). An `ExceptionGroup` carries several exceptions at once, for example from concurrent tasks. Each `except*` clause handles the matching subset of the group. Any unmatched exceptions are re-raised in a new group.

??? question "Are exceptions expensive in Python?"

    Entering a `try` block is essentially free since 3.11 ("zero-cost" exceptions). Raising and catching costs more than an `if`, because it creates the exception object and its traceback. For rare failures, EAFP is fine. For conditions that are expected in hot loops, check first or use methods like `dict.get()`.

??? question "What happens if you return inside finally?"

    The return replaces any exception in flight, so the error is silently lost. It also overrides any return value from `try`. Python 3.14 (PEP 765) emits a `SyntaxWarning` for `return`, `break` or `continue` that leave a `finally` block.

## 30-second revision

!!! abstract "Remember"

    - `try` → `except` (on error) → `else` (on success) → `finally` (always).
    - Catch specific errors. Never bare `except:`. `KeyboardInterrupt` and `SystemExit` are not `Exception`s.
    - Use `raise New() from err` to chain causes, and `add_note()` (3.11+) to add context.
    - Build a custom hierarchy (`AppError` → `RateLimitError`...) and store data as attributes.
    - `ExceptionGroup` and `except*` (3.11+) handle many errors at once. `except A, B:` without brackets works since 3.14.
    - `try` costs nothing when no error happens (3.11+). Never `return` in `finally` (a warning since 3.14).
