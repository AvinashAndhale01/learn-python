---
icon: lucide/scroll-text
description: "Python logging done right: log levels, getLogger(__name__), lazy formatting, logger.exception() for tracebacks, handlers and dictConfig."
---

# Logging

**Medium**{ .pri .pri-medium } · Python 3.14 · Docs: [Logging HOWTO](https://docs.python.org/3.14/howto/logging.html#logging-basic-tutorial) · [Logging flow](https://docs.python.org/3.14/howto/logging.html#logging-flow) · [Logging for a library](https://docs.python.org/3.14/howto/logging.html#configuring-logging-for-a-library) · [dictConfig](https://docs.python.org/3.14/library/logging.config.html#logging.config.dictConfig)
{ .page-meta }

## In one line

!!! success ""

    Use the `logging` module instead of `print`. Get a logger per module with `logging.getLogger(__name__)`, log with lazy `%s` arguments at the right level, and use `logger.exception()` inside `except` blocks to keep the traceback. Configure handlers and formats **once**, at the application's entry point, never inside libraries.

## Simple explanation

- **Logger**: the object your code calls (`logger.info(...)`). Loggers are named and form a tree: `app.rag` is a child of `app`.
- **Level**: how serious a message is: DEBUG < INFO < WARNING < ERROR < CRITICAL. Messages below the threshold are dropped. The default threshold is WARNING.
- **Handler**: **where** records go: the console, a file, or a log service. **Formatter**: **how** they look.
- **Filter**: a rule that can drop or modify records, for example to redact secrets.

**Analogy:** logging is a building's announcement system. Each department (logger) speaks into its own microphone. Speakers (handlers) decide which rooms hear it, and volume rules (levels) decide what is loud enough to broadcast. `print` is shouting in the corridor: everyone hears everything, and you cannot turn it down.

## How it works internally

```mermaid
flowchart LR
    A["logger.info(msg, *args)"] --> B{"level enabled?"}
    B -- no --> X["dropped: args never formatted"]
    B -- yes --> C["create a LogRecord"]
    C --> D["logger filters"]
    D --> E["each handler: level, filters, formatter, output"]
    E --> F{"propagate?"}
    F -- yes --> G["parent logger's handlers"]
```

- A disabled call returns early, **before** the message is formatted, as long as you pass `%s` arguments instead of an f-string.
- A logger with no level of its own uses its **effective level**, inherited from the nearest ancestor that has one. The root logger defaults to WARNING.
- With `propagate=True` (the default), records also go to the **parent's** handlers. That is why adding handlers in several places prints duplicates.

```python
import logging
import sys

handler = logging.StreamHandler(sys.stdout)
handler.setFormatter(logging.Formatter("%(levelname)s %(name)s: %(message)s"))
app_logger = logging.getLogger("app")
app_logger.addHandler(handler)
app_logger.setLevel(logging.INFO)

child = logging.getLogger("app.rag.retriever")       # no handler of its own
child.info("retrieved 3 chunks")                     # propagates to "app"
print(child.getEffectiveLevel() == logging.INFO, logging.getLogger().level == logging.WARNING)
```

```text title="Output"
INFO app.rag.retriever: retrieved 3 chunks
True True
```

## Key concepts

### Levels and `basicConfig`

`logging.basicConfig()` sets up the root logger once: a level, a format and a destination. It is fine for scripts. Messages below the level are skipped.

```python
import logging
import sys

logging.basicConfig(level=logging.INFO, stream=sys.stdout,
                    format="%(levelname)-8s %(message)s")
log = logging.getLogger(__name__)
log.debug("hidden: below INFO")
log.info("index built")
log.warning("slow response: %.1fs", 3.2)
log.error("request failed")
```

```text title="Output"
INFO     index built
WARNING  slow response: 3.2s
ERROR    request failed
```

### `getLogger(__name__)` and the hierarchy

`__name__` gives each module a logger named after it, such as `myapp.rag.retriever`. You can then tune verbosity per package, for example silencing a noisy dependency.

```python
import logging
import sys

logging.basicConfig(level=logging.INFO, stream=sys.stdout, format="%(name)s: %(message)s")
logging.getLogger("noisy_sdk").setLevel(logging.WARNING)      # quiet a dependency

logging.getLogger("myapp.rag").info("retrieval done")
logging.getLogger("noisy_sdk.http").info("connection pool stats...")   # filtered out
logging.getLogger("noisy_sdk.http").warning("retrying request")
```

```text title="Output"
myapp.rag: retrieval done
noisy_sdk.http: retrying request
```

### `logger.exception()` keeps the traceback

Inside an `except` block, `logger.exception(msg)` logs at ERROR level **and** appends the full traceback. `logger.error(error)` logs only the message, and the stack is lost.

```python
import logging
import sys

logging.basicConfig(stream=sys.stdout, format="%(levelname)s %(message)s")
log = logging.getLogger("app")

try:
    {"model": "small"}["api_key"]
except KeyError:
    log.exception("config is missing a key")
```

```text title="Output"
ERROR config is missing a key
Traceback (most recent call last):
  File "example.py", line 8, in <module>
    {"model": "small"}["api_key"]
    ~~~~~~~~~~~~~~~~~~^^^^^^^^^^^
KeyError: 'api_key'
```

### `dictConfig`: configuration in one place

Real applications configure logging once, at startup, from a dict (often loaded from YAML or JSON). It defines formatters, handlers and per-logger levels.

```python
import logging
import logging.config

logging.config.dictConfig({
    "version": 1,
    "formatters": {"short": {"format": "[%(levelname)s] %(name)s - %(message)s"}},
    "handlers": {"console": {"class": "logging.StreamHandler", "stream": "ext://sys.stdout",
                             "formatter": "short"}},
    "loggers": {"app": {"level": "DEBUG", "handlers": ["console"]}},
})
logging.getLogger("app.llm").debug("prompt has %d tokens", 412)
```

```text title="Output"
[DEBUG] app.llm - prompt has 412 tokens
```

## Real-world example

**Structured, redacted logs for LLM calls.** Log one JSON object per line, so log tools can search and aggregate by field. A **filter** masks anything that looks like an API key before it reaches any output. `extra=` attaches fields to the record.

```python
import json
import logging
import re
import sys

class RedactKeys(logging.Filter):
    PATTERN = re.compile(r"(sk|key)-[A-Za-z0-9-]{6,}")

    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = self.PATTERN.sub("[REDACTED]", str(record.msg))
        return True                                   # keep the record

class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {"level": record.levelname, "logger": record.name, "msg": record.getMessage()}
        payload |= getattr(record, "fields", {})
        return json.dumps(payload)

handler = logging.StreamHandler(sys.stdout)
handler.setFormatter(JsonFormatter())
handler.addFilter(RedactKeys())
log = logging.getLogger("app.llm")
log.addHandler(handler)
log.setLevel(logging.INFO)

log.info("calling model with key-abc123456789",
         extra={"fields": {"model": "small", "tokens": 512, "latency_ms": 840}})
log.warning("rate limited", extra={"fields": {"retry_after_s": 2}})
```

```text title="Output"
{"level": "INFO", "logger": "app.llm", "msg": "calling model with [REDACTED]", "model": "small", "tokens": 512, "latency_ms": 840}
{"level": "WARNING", "logger": "app.llm", "msg": "rate limited", "retry_after_s": 2}
```

- JSON lines can be ingested directly by log platforms, and you can query them by `model` or `latency_ms`.
- Never log full prompts that contain personal data or secrets without redaction. Logs are often kept for a long time and widely accessible.

## Common mistakes

### 1. Formatting messages eagerly with f-strings

**❌ Wrong**: the f-string is built **before** `debug()` checks the level, so expensive conversions run even when DEBUG is off.

```python
import logging

class Expensive:
    calls = 0

    def __str__(self) -> str:
        Expensive.calls += 1
        return "huge object dump"

log = logging.getLogger("app")
log.setLevel(logging.INFO)
log.debug(f"state={Expensive()}")
print("str() calls:", Expensive.calls)
```

```text title="Output"
str() calls: 1
```

**✅ Correct**: pass the values as arguments. They are formatted only if the record is actually emitted.

```python
import logging

class Expensive:
    calls = 0

    def __str__(self) -> str:
        Expensive.calls += 1
        return "huge object dump"

log = logging.getLogger("app")
log.setLevel(logging.INFO)
log.debug("state=%s", Expensive())
print("str() calls:", Expensive.calls)
```

```text title="Output"
str() calls: 0
```

### 2. Adding handlers more than once

**❌ Wrong**: a setup function called twice (or a child logger with its own handler that also propagates) prints every line twice.

```python
import logging
import sys

def setup() -> logging.Logger:
    log = logging.getLogger("app")
    log.addHandler(logging.StreamHandler(sys.stdout))   # adds a new handler each call
    log.setLevel(logging.INFO)
    return log

setup()
setup().info("request handled")
```

```text title="Output"
request handled
request handled
```

**✅ Correct**: configure logging once, at the entry point, or guard against existing handlers.

```python
import logging
import sys

def setup() -> logging.Logger:
    log = logging.getLogger("app")
    if not log.handlers:                                # idempotent
        log.addHandler(logging.StreamHandler(sys.stdout))
        log.setLevel(logging.INFO)
    return log

setup()
setup().info("request handled")
```

```text title="Output"
request handled
```

### 3. `logger.error(error)` in an `except` block

**❌ Wrong**: you only get the message. The traceback that shows where it failed is lost.

```python
import logging
import sys

logging.basicConfig(stream=sys.stdout, format="%(levelname)s %(message)s")
log = logging.getLogger("app")
try:
    int("abc")
except ValueError as error:
    log.error(error)
```

```text title="Output"
ERROR invalid literal for int() with base 10: 'abc'
```

**✅ Correct**: use `log.exception(...)`, or `log.error(..., exc_info=True)`.

```python
import logging
import sys

logging.basicConfig(stream=sys.stdout, format="%(levelname)s %(message)s")
log = logging.getLogger("app")
try:
    int("abc")
except ValueError:
    log.exception("could not parse token count")
```

```text title="Output"
ERROR could not parse token count
Traceback (most recent call last):
  File "example.py", line 7, in <module>
    int("abc")
    ~~~^^^^^^^
ValueError: invalid literal for int() with base 10: 'abc'
```

## When to use it (and when not to)

| Level | Use for |
|---|---|
| DEBUG | Detailed diagnostics: prompts (redacted), intermediate values |
| INFO | Normal milestones: request handled, index built |
| WARNING | Something unexpected, but the app continues (retries, fallbacks) |
| ERROR | An operation failed (use `logger.exception` in `except`) |
| CRITICAL | The app cannot continue |

`print` is fine for CLI output meant for the user, and for quick experiments. Libraries should only call `getLogger(__name__)` and may add a `NullHandler`. They should never call `basicConfig` or add real handlers.

## Common questions

??? question "Why use logging instead of print?"

    Logging gives levels, timestamps, logger names, many destinations (console, file, log services) and per-module control. You can turn verbosity up or down without editing code, and libraries can log without forcing output on applications.

??? question "What are the log levels, and what is the default?"

    DEBUG (10), INFO (20), WARNING (30), ERROR (40) and CRITICAL (50). The root logger defaults to WARNING, so `debug()` and `info()` are dropped until you configure a lower level.

??? question "Why use getLogger(__name__)?"

    It names the logger after the module (`package.module`), which places it in the dotted hierarchy. You can see where each message came from, and you can configure whole packages at once.

??? question "What is the difference between loggers, handlers, formatters and filters?"

    Loggers are the API your code calls, organized in a hierarchy. Handlers send records to destinations. Formatters turn records into text. Filters decide whether a record passes, and can modify it. One logger can have many handlers, each with its own level and format.

??? question "Why pass `%s` arguments instead of using an f-string?"

    With `logger.debug("x=%s", x)`, formatting happens only if the record is emitted. An f-string is always evaluated, even when the level is disabled, which wastes time. It also prevents log tools from grouping messages by their template.

??? question "How do you log an exception with its traceback?"

    Inside an `except` block, call `logger.exception("message")`. It logs at ERROR and adds the traceback. Elsewhere, use `logger.error("message", exc_info=True)` or pass `exc_info=error`.

??? question "Why do I see every log line twice?"

    Usually because handlers were added more than once: setup code ran twice, or both a child logger and its ancestor have handlers and the record propagates to both. Configure once at the entry point, or set `propagate = False` on the child.

??? question "How should a library configure logging?"

    It should not. Use `logging.getLogger(__name__)` and, optionally, add `logging.NullHandler()` to the package's top-level logger. Leave handlers, formats and levels to the application.

## 30-second revision

!!! abstract "Remember"

    - `logger = logging.getLogger(__name__)`. Loggers form a dotted tree and propagate to their parents.
    - Levels: DEBUG < INFO < WARNING (the default) < ERROR < CRITICAL.
    - Logger, then handlers (where), then formatters (how). Filters can drop or redact records.
    - Use `logger.info("x=%s", x)`, which is lazy. f-strings are always evaluated.
    - Use `logger.exception()` inside `except` to keep the traceback.
    - Configure once at the entry point (`basicConfig` or `dictConfig`). Libraries add no handlers. Redact secrets.
