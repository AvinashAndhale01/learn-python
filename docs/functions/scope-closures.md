---
icon: lucide/box
description: "Python scope and closures: the LEGB lookup rule, global and nonlocal, how closures remember variables, and when to use a class instead."
---

# Scope, LEGB & Closures

**High**{ .pri .pri-high } · Python 3.14 · Docs: [Resolution of names](https://docs.python.org/3.14/reference/executionmodel.html#resolution-of-names) · [Scopes and namespaces](https://docs.python.org/3.14/tutorial/classes.html#python-scopes-and-namespaces) · [FAQ: UnboundLocalError](https://docs.python.org/3.14/faq/programming.html#why-am-i-getting-an-unboundlocalerror-when-the-variable-has-a-value)
{ .page-meta }

## In one line

!!! success ""

    Python looks up a name in **LEGB** order: Local, Enclosing function, Global (module), then Built-in. Assigning to a name anywhere in a function makes it **local** to the whole function, unless you declare it `global` or `nonlocal`. A **closure** is an inner function that remembers variables from its enclosing function, even after that function has returned.

## Simple explanation

- **Scope**: the region of code where a name is visible.
- **Local**: names created inside the current function. **Enclosing**: names in an outer function, when functions are nested. **Global**: names at the top level of the module. **Built-in**: names Python provides, such as `len` and `print`.
- **`global` / `nonlocal`**: keywords that let a function **rebind** a module-level or an enclosing-function name.
- **Closure**: a function plus the outer variables it remembers.

**Analogy:** looking for your keys, you check your pocket first (local), then your bag (enclosing), then your house (global), then the lost-and-found at the station (built-in). You stop at the first place you find them. A closure is like a backpack a function carries out of the house, holding the things it needs from home.

## How it works internally

- The **compiler** decides each name's scope **before** the code runs. If a function assigns to a name anywhere, that name is local everywhere in the function, and it is read with the fast `LOAD_FAST` instruction.
- A variable that an inner function uses is stored in a **cell**, a small box shared by both functions. The outer code object lists it in `co_cellvars`, the inner one in `co_freevars`, and the inner function keeps the cells in `__closure__`.
- Because the inner function shares the **cell**, not a copy of the value, it always sees the **current** value. That is why closures in loops "bind late".

```python
def make_counter():
    count = 0
    def increment() -> int:
        nonlocal count
        count += 1
        return count
    return increment

counter = make_counter()
print(make_counter.__code__.co_cellvars, counter.__code__.co_freevars)
counter()
counter()
print(counter.__closure__[0].cell_contents)   # the shared cell
```

```text title="Output"
('count',) ('count',)
2
```

## Key concepts

### The LEGB rule

Python searches these four places in order and uses the first match. An inner name **shadows** (hides) an outer one with the same name.

```python
x = "global"

def outer() -> None:
    x = "enclosing"
    def inner() -> None:
        x = "local"
        print(x)                 # L
    inner()
    print(x)                     # E (as seen from outer)

outer()
print(x)                         # G
print(len("abc"))                # B: len comes from builtins
```

```text title="Output"
local
enclosing
global
3
```

### `global`: rebinding a module-level name

`global name` lets a function assign to a module-level variable. It works, but it makes code harder to test and reason about. Prefer passing values in and returning results.

```python
request_count = 0

def record_request() -> None:
    global request_count
    request_count += 1

record_request()
record_request()
print(request_count)
```

```text title="Output"
2
```

### `nonlocal`: rebinding an enclosing name

`nonlocal name` lets an inner function rebind a variable of its enclosing function. You need it **only to rebind**. Mutating a captured list or dict works without it.

```python
def make_tracker():
    total = 0                    # rebound: needs nonlocal
    history: list[int] = []      # only mutated: no keyword needed
    def track(tokens: int) -> int:
        nonlocal total
        total += tokens
        history.append(tokens)
        return total
    return track, history

track, history = make_tracker()
track(100)
print(track(50), history)
```

```text title="Output"
150 [100, 50]
```

### Closures: functions that remember

A function factory returns an inner function that has "baked in" some settings from its enclosing function. Each call to the factory creates a new, independent closure.

```python
def make_prefixer(prefix: str):
    def add_prefix(text: str) -> str:
        return f"{prefix}: {text}"
    return add_prefix

system = make_prefixer("SYSTEM")
user = make_prefixer("USER")
print(system("be concise"))
print(user("what is RAG?"))
```

```text title="Output"
SYSTEM: be concise
USER: what is RAG?
```

### Closures vs classes

A closure is a lightweight object with one behavior. A class is better when you need several methods, readable state, or inheritance. Both of these keep a running count:

```python
def make_counter():
    count = 0
    def increment() -> int:
        nonlocal count
        count += 1
        return count
    return increment

class Counter:
    def __init__(self) -> None:
        self.count = 0

    def increment(self) -> int:
        self.count += 1
        return self.count

closure_counter, object_counter = make_counter(), Counter()
print(closure_counter(), closure_counter(), object_counter.increment(), object_counter.count)
```

```text title="Output"
1 2 1 1
```

## Real-world example

**A per-client rate limiter.** LLM providers limit requests per time window. A closure keeps the timestamps of recent calls private, with no class and no global needed. The captured deque is only mutated, so it needs no `nonlocal`.

```python
import time
from collections import deque

def make_rate_limiter(max_calls: int, per_seconds: float):
    calls: deque[float] = deque()            # captured by the closure

    def allow() -> bool:
        now = time.monotonic()
        while calls and now - calls[0] > per_seconds:
            calls.popleft()                  # forget calls outside the window
        if len(calls) < max_calls:
            calls.append(now)
            return True
        return False

    return allow

allow = make_rate_limiter(max_calls=3, per_seconds=1.0)
print([allow() for _ in range(5)])
```

```text title="Output"
[True, True, True, False, False]
```

- Each call to `make_rate_limiter()` creates an independent limiter, for example one per API key.
- Nothing outside the closure can touch `calls`, so the state stays encapsulated.

## Common mistakes

### 1. Assigning to a global name inside a function

**❌ Wrong**: `total += n` assigns to `total`, so the compiler makes `total` **local** to the whole function. Reading it before the assignment then fails.

```python
total = 0

def track(n: int) -> None:
    total += n

try:
    track(5)
except UnboundLocalError as error:
    print(f"UnboundLocalError: {error}")
```

```text title="Output"
UnboundLocalError: cannot access local variable 'total' where it is not associated with a value
```

**✅ Correct**: pass the state in and return the new value. (`global total` also works, but it hides the data flow.)

```python
def track(total: int, n: int) -> int:
    return total + n

total = 0
total = track(total, 5)
print(total)
```

```text title="Output"
5
```

### 2. Creating closures in a loop

**❌ Wrong**: every lambda shares the same variable `i`, and reads it only when called, after the loop has finished.

```python
callbacks = [lambda: i for i in range(3)]
print([callback() for callback in callbacks])
```

```text title="Output"
[2, 2, 2]
```

**✅ Correct**: bind the current value now, with a default argument (or `functools.partial`).

```python
callbacks = [lambda i=i: i for i in range(3)]
print([callback() for callback in callbacks])
```

```text title="Output"
[0, 1, 2]
```

### 3. Shadowing a built-in name

**❌ Wrong**: a global named `list` hides the built-in `list` for the rest of the module.

```python
list = ["doc-1", "doc-2"]        # shadows the built-in
try:
    print(list("abc"))
except TypeError as error:
    print(f"TypeError: {error}")
```

```text title="Output"
TypeError: 'list' object is not callable
```

**✅ Correct**: use descriptive names that do not clash with built-ins, such as `list`, `dict`, `id`, `type`, `input` or `max`.

```python
doc_ids = ["doc-1", "doc-2"]
print(list("abc"), doc_ids)
```

```text title="Output"
['a', 'b', 'c'] ['doc-1', 'doc-2']
```

## When to use it (and when not to)

| Use | When | Avoid when |
|---|---|---|
| Closure | Small factories, callbacks, decorators, private state with one behavior | You need several methods or inspectable state (use a class) |
| `nonlocal` | An inner function must rebind an enclosing counter or flag | Mutating a captured list or dict is enough |
| `global` | Rarely: scripts, or module-level caches set once | Almost always. Pass values in and return results instead |

## Common questions

??? question "What is the LEGB rule?"

    It is the order Python searches for a name: Local, then Enclosing functions, then Global (the module), then Built-in. The first match wins. Class bodies are not part of this chain for the functions defined inside them.

??? question "What is a closure, and how does Python implement it?"

    A closure is an inner function that remembers variables from its enclosing function after that function returns. CPython stores those variables in cell objects, shared between the outer and inner functions. The inner function keeps them in `__closure__`.

??? question "What is the difference between `global` and `nonlocal`?"

    `global x` makes assignments to `x` target the module-level name. `nonlocal x` makes them target the nearest enclosing function's `x`. Both are needed only for rebinding, not for reading or mutating.

??? question "Why do I get UnboundLocalError when the variable exists globally?"

    Assigning to a name anywhere in a function makes it local for the whole function. This is decided at compile time. So a read before the assignment, as in `x += 1`, finds an empty local variable. Use `global` or `nonlocal`, or better, pass the value in and return it.

??? question "Why do lambdas created in a loop all return the last value?"

    Closures capture variables (cells), not values, and they read them when called. By then, the loop has finished and the variable holds its last value. Bind the value at creation time with a default argument (`lambda i=i: i`) or `functools.partial`.

??? question "When should you use a closure instead of a class?"

    Use a closure for one small behavior with private state, such as a counter, a rate limiter or a configured callback. Use a class when you need several methods, state you can inspect, or inheritance.

??? question "Does a closure copy the variables it uses?"

    No. It references the shared cell. If the enclosing function changes the variable later, the closure sees the new value, and the closure can change it with `nonlocal`.

??? question "Is a name's scope decided at run time or at compile time?"

    For functions, at compile time. The compiler sees every assignment in the function body and marks those names as local. That is why `UnboundLocalError` can happen even when a global with the same name exists.

## 30-second revision

!!! abstract "Remember"

    - LEGB: Local, then Enclosing, then Global, then Built-in. The first match wins.
    - Any assignment in a function makes the name local for the **whole** function (decided at compile time).
    - `nonlocal` and `global` are needed only to **rebind**. Mutating works without them.
    - A closure keeps enclosing variables in shared **cells** (`__closure__`) and binds late.
    - In loops, freeze values with `lambda i=i: ...` or `functools.partial`.
    - Do not shadow built-ins like `list`, `id` or `type`. Avoid `global` state.
