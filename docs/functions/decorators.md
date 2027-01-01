---
icon: lucide/gift
description: "Python decorators explained: how @ works, functools.wraps, typed decorators with ParamSpec, decorators with arguments, stacking order and registries."
---

# Decorators

**High**{ .pri .pri-high } · Python 3.14 · Docs: [Glossary: decorator](https://docs.python.org/3.14/glossary.html#term-decorator) · [functools.wraps](https://docs.python.org/3.14/library/functools.html#functools.wraps) · [typing.ParamSpec](https://docs.python.org/3.14/library/typing.html#typing.ParamSpec)
{ .page-meta }

## In one line

!!! success ""

    A **decorator** is a function that takes a function and returns a replacement, usually a **wrapper** that adds behavior before and after the original call. `@dec` above a `def` is just shorthand for `f = dec(f)`, and it runs **once, at definition time**. Always use `functools.wraps`, so the wrapper keeps the original name and docstring.

## Simple explanation

- **Decorator**: a function that changes or extends another function without editing its code.
- **Wrapper**: the new inner function that runs extra code around a call to the original function.
- **Decorator factory**: a function that takes settings, such as `@retry(times=3)`, and **returns** a decorator.
- Common built-in decorators: `@property`, `@staticmethod`, `@classmethod`, `@functools.cache` and `@dataclass`.

**Analogy:** a decorator is gift wrapping. The gift (your function) stays the same, but the wrapping adds something around it: a card that is read first (logging), a timer, or a "try again if it falls" rule (retry). `functools.wraps` copies the gift's label onto the wrapping paper, so everyone still knows what is inside.

## How it works internally

- `@decorator` above `def f` runs `f = decorator(f)` right after the function is created, which is often at **import time**.
- The wrapper is a **closure** (topic 11): it remembers `func` from the enclosing decorator call.
- `functools.wraps(func)` copies `__name__`, `__doc__`, `__module__`, `__qualname__` and the annotations onto the wrapper, and sets `wrapper.__wrapped__ = func`. Tools such as `inspect.signature`, pytest, FastAPI and LLM tool registries rely on this.
- Stacked decorators are applied **bottom-up**, the one nearest the `def` first. When called, the **outermost** wrapper runs first.

```python
import functools

def announce(func):
    print(f"decorating {func.__name__}")         # runs at definition time
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        print(f"calling {func.__name__}")
        return func(*args, **kwargs)
    return wrapper

@announce                                         # same as: greet = announce(greet)
def greet(name: str) -> str:
    return f"Hello, {name}"

print("--- now calling")
print(greet("Sam"))
print(greet.__name__, greet.__wrapped__.__name__)
```

```text title="Output"
decorating greet
--- now calling
calling greet
Hello, Sam
greet greet
```

## Key concepts

### A typed timing decorator

A decorator should accept any arguments (`*args`, `**kwargs`) and **return** the original function's result. With `ParamSpec` (3.10+) and the type-parameter syntax of 3.12+ (`[**P, R]`), type checkers know that the wrapper has exactly the same signature as the original.

```python
import functools
import time
from collections.abc import Callable

def timed[**P, R](func: Callable[P, R]) -> Callable[P, R]:
    @functools.wraps(func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        start = time.perf_counter()
        try:
            return func(*args, **kwargs)
        finally:
            print(f"{func.__name__} took {time.perf_counter() - start:.1f}s")
    return wrapper

@timed
def embed(text: str) -> list[float]:
    time.sleep(0.1)                              # pretend to call an API
    return [0.1, 0.2]

print(embed("hello"))
```

```text title="Output"
embed took 0.1s
[0.1, 0.2]
```

### Decorators with arguments

To pass settings, add one more level: a **factory** takes the settings and returns the real decorator. So `@repeat(times=2)` first calls `repeat(times=2)`, then applies the decorator it returns.

```python
import functools

def repeat(times: int):
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            return [func(*args, **kwargs) for _ in range(times)]
        return wrapper
    return decorator

@repeat(times=3)
def sample() -> str:
    return "token"

print(sample())
```

```text title="Output"
['token', 'token', 'token']
```

### Stacking order

Decorators apply bottom-up, but at call time the outermost wrapper runs first, so its output is on the outside.

```python
import functools

def tag(name: str):
    def decorator(func):
        @functools.wraps(func)
        def wrapper() -> str:
            return f"<{name}>{func()}</{name}>"
        return wrapper
    return decorator

@tag("b")          # applied second, so it is the outermost
@tag("i")          # applied first
def hello() -> str:
    return "hi"

print(hello())
```

```text title="Output"
<b><i>hi</i></b>
```

### Registering decorators

A decorator does not have to wrap anything. It can **register** the function somewhere and return it unchanged. This is how web frameworks map routes, and how agent frameworks collect tools.

```python
from collections.abc import Callable

TOOLS: dict[str, Callable[..., str]] = {}

def tool(func: Callable[..., str]) -> Callable[..., str]:
    TOOLS[func.__name__] = func                  # register, no wrapper
    return func

@tool
def get_weather(city: str) -> str:
    """Return the weather for a city."""
    return f"Sunny in {city}"

print(list(TOOLS), TOOLS["get_weather"]("Pune"))
print(TOOLS["get_weather"].__doc__)
```

```text title="Output"
['get_weather'] Sunny in Pune
Return the weather for a city.
```

## Real-world example

**Retrying flaky LLM calls with exponential backoff.** APIs sometimes return 429 (rate limit) errors. A `@retry` decorator retries only the errors worth retrying, waits longer after each failure, and keeps business code clean. The API is mocked: it fails twice, then succeeds. The delays are tiny so the example runs fast.

```python
import functools
import time

class RateLimitError(Exception):
    pass

def retry(times: int = 3, base_delay: float = 0.01,
          retry_on: tuple[type[Exception], ...] = (RateLimitError,)):
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            for attempt in range(1, times + 1):
                try:
                    return func(*args, **kwargs)
                except retry_on as error:
                    if attempt == times:
                        raise                            # give up
                    delay = base_delay * 2 ** (attempt - 1)
                    print(f"attempt {attempt} failed ({error}), retrying in {delay:.2f}s")
                    time.sleep(delay)
        return wrapper
    return decorator

responses = iter([RateLimitError("HTTP 429"), RateLimitError("HTTP 429"), "Paris"])

@retry(times=3)
def ask_llm(question: str) -> str:
    """Mock LLM call: fails twice with 429, then answers."""
    result = next(responses)
    if isinstance(result, Exception):
        raise result
    return result

print(ask_llm("Capital of France?"))
print(ask_llm.__name__, "|", ask_llm.__doc__)
```

```text title="Output"
attempt 1 failed (HTTP 429), retrying in 0.01s
attempt 2 failed (HTTP 429), retrying in 0.02s
Paris
ask_llm | Mock LLM call: fails twice with 429, then answers.
```

- Retry only **temporary** errors, such as 429 and 503. Never retry bad requests, like a 400 error or an invalid API key.
- Production code adds **jitter** (a small random extra delay) and a maximum delay. Libraries such as `tenacity` provide all of this (topic 41).

## Common mistakes

### 1. Forgetting `functools.wraps`

**❌ Wrong**: the wrapper replaces the function's name and docstring. A tool registry or an API framework then sees `wrapper` with no description.

```python
def logged(func):
    def wrapper(*args, **kwargs):
        return func(*args, **kwargs)
    return wrapper

@logged
def search_docs(query: str) -> str:
    """Search the knowledge base."""
    return query

print(search_docs.__name__, search_docs.__doc__)
```

```text title="Output"
wrapper None
```

**✅ Correct**: decorate the wrapper with `@functools.wraps(func)`.

```python
import functools

def logged(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        return func(*args, **kwargs)
    return wrapper

@logged
def search_docs(query: str) -> str:
    """Search the knowledge base."""
    return query

print(search_docs.__name__, search_docs.__doc__)
```

```text title="Output"
search_docs Search the knowledge base.
```

### 2. Forgetting to return the result

**❌ Wrong**: the wrapper calls the function but drops its return value, so every call now returns `None`.

```python
import functools

def logged(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        print(f"calling {func.__name__}")
        func(*args, **kwargs)                    # result is lost
    return wrapper

@logged
def add(a: int, b: int) -> int:
    return a + b

print(add(2, 3))
```

```text title="Output"
calling add
None
```

**✅ Correct**: `return func(*args, **kwargs)`.

```python
import functools

def logged(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        print(f"calling {func.__name__}")
        return func(*args, **kwargs)
    return wrapper

@logged
def add(a: int, b: int) -> int:
    return a + b

print(add(2, 3))
```

```text title="Output"
calling add
5
```

### 3. Wrapping an `async` function with a sync wrapper

**❌ Wrong**: calling an `async def` function only **creates** a coroutine, which finishes instantly. The timer measures that, not the real work.

```python
import asyncio
import functools
import time

def timed(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        result = func(*args, **kwargs)           # just a coroutine object
        print(f"took {time.perf_counter() - start:.1f}s")
        return result
    return wrapper

@timed
async def fetch() -> str:
    await asyncio.sleep(0.1)
    return "data"

print(asyncio.run(fetch()))
```

```text title="Output"
took 0.0s
data
```

**✅ Correct**: make the wrapper `async` and `await` the function inside it.

```python
import asyncio
import functools
import time

def timed(func):
    @functools.wraps(func)
    async def wrapper(*args, **kwargs):
        start = time.perf_counter()
        result = await func(*args, **kwargs)     # wait for the real work
        print(f"took {time.perf_counter() - start:.1f}s")
        return result
    return wrapper

@timed
async def fetch() -> str:
    await asyncio.sleep(0.1)
    return "data"

print(asyncio.run(fetch()))
```

```text title="Output"
took 0.1s
data
```

## When to use it (and when not to)

| Use a decorator for | Avoid it when |
|---|---|
| Cross-cutting concerns: logging, timing, retries, caching, auth checks | The behavior applies to only one function (just write it inline) |
| Registering functions: routes, tools, plugins, event handlers | It hides important control flow that readers must see |
| Enforcing rules before or after calls (validation, rate limits) | Several stacked decorators make debugging painful |

Keep decorators small and focused, and always use `functools.wraps`.

## Common questions

??? question "What is a decorator?"

    A callable that takes a function (or a class) and returns a replacement. Usually it returns a wrapper that adds behavior around the original call. `@dec` above `def f` is syntax sugar for `f = dec(f)`.

??? question "When does a decorator run?"

    The decorator itself runs once, when the decorated function is defined, which is often at import time. The wrapper it returns runs on every call.

??? question "Why use functools.wraps?"

    Without it, the decorated function's `__name__`, `__doc__` and signature become the wrapper's. That breaks logging, debugging, documentation tools and frameworks that read function metadata. `wraps` copies the metadata and sets `__wrapped__` to the original function.

??? question "How do you write a decorator that takes arguments?"

    Add a third level: an outer factory function takes the arguments and returns the actual decorator, which returns the wrapper. So `@retry(times=3)` calls `retry(times=3)` first, then applies the decorator it returns.

??? question "In what order are stacked decorators applied?"

    Bottom-up: the decorator closest to `def` is applied first. At call time the order reverses: the outermost (top) wrapper runs first, and its code surrounds all the others.

??? question "How do you decorate an async function?"

    Make the wrapper `async def` and `await func(*args, **kwargs)`. A sync wrapper only sees the coroutine object, so timing, retries or error handling would not cover the real work.

??? question "Can a decorator be a class, or be applied to a class?"

    Yes to both. Any callable works as a decorator, including a class with `__call__`. Decorators can also be applied to classes: `@dataclass` takes a class and returns it with generated methods added.

??? question "How do you type-hint a decorator correctly?"

    Use `ParamSpec` (3.10+) and a type variable for the return type, so the wrapper keeps the original signature. In 3.12+ you can write `def deco[**P, R](func: Callable[P, R]) -> Callable[P, R]`.

## 30-second revision

!!! abstract "Remember"

    - `@dec` means `f = dec(f)`. It runs **once** at definition time, and the wrapper runs on every call.
    - The wrapper is a closure: accept `*args, **kwargs` and **return** the result.
    - Always use `@functools.wraps(func)` to keep the name, docstring and `__wrapped__`.
    - A decorator with arguments needs three levels: factory, then decorator, then wrapper.
    - Stacking applies bottom-up, and the outermost wrapper runs first.
    - Use an `async` wrapper for `async` functions. Type decorators with `[**P, R]` (3.12+).
