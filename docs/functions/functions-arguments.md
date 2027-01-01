---
icon: lucide/parentheses
description: "Python functions and arguments: first-class functions, positional-only and keyword-only parameters, *args and **kwargs, and the mutable default trap."
---

# Functions & Arguments

**High**{ .pri .pri-high } · Python 3.14 · Docs: [Defining functions](https://docs.python.org/3.14/tutorial/controlflow.html#defining-functions) · [Special parameters](https://docs.python.org/3.14/tutorial/controlflow.html#special-parameters) · [Function definitions](https://docs.python.org/3.14/reference/compound_stmts.html#function-definitions)
{ .page-meta }

## In one line

!!! success ""

    Functions are **first-class objects**: you can store them, pass them and return them like any value. Parameters can be positional-only (`/`), positional-or-keyword, keyword-only (`*`), `*args` or `**kwargs`. Default values are evaluated **once**, when the `def` runs, so a mutable default is shared between calls.

## Simple explanation

- **Parameter**: the name in the function definition (`def greet(name)`). **Argument**: the value you pass in a call (`greet("Sam")`).
- **Positional argument**: matched by position. **Keyword argument**: matched by name, like `greet(name="Sam")`.
- **`*args`**: collects extra positional arguments into a tuple. **`**kwargs`**: collects extra keyword arguments into a dict.
- **First-class**: a function is a normal object, just like an int or a list.

**Analogy:** a function is a recipe card. Parameters are the blank lines on the card ("flour: ___"). Arguments are what you fill in each time you cook. A default value is a pre-printed answer. If that answer is a **shared bowl** (a mutable default), every cook adds to the same bowl.

## How it works internally

- `def` is a statement that **runs**. It creates a **function object**, which bundles the compiled code (`__code__`), the default values (`__defaults__`, `__kwdefaults__`), a reference to the module's globals, and any closure cells (topic 11).
- Default values are computed **once, at `def` time**, and stored on the function object. Every call that uses a default gets that **same object**.
- Each call creates a new **frame** and binds each parameter name to the argument object, without copying it (topic 3).
- Since 3.14 ([PEP 649](https://peps.python.org/pep-0649/)), annotations are **not** evaluated at `def` time. They are computed only when someone asks for them.

```python
def add(a: int, b: int = 2, *args: int, scale: float = 1.0, **extra: str) -> float:
    """Add numbers, then scale."""
    return (a + b + sum(args)) * scale

print(add.__name__, add.__doc__)
print(add.__defaults__, add.__kwdefaults__)       # stored at def time
print(add.__code__.co_varnames)                   # parameter names
```

```text title="Output"
add Add numbers, then scale.
(2,) {'scale': 1.0}
('a', 'b', 'scale', 'args', 'extra')
```

## Key concepts

### Functions are first-class objects

You can store functions in variables, lists and dicts, pass them as arguments, and return them from other functions. A **dispatch table** (a dict of functions) is a clean replacement for a long `if`/`elif` chain.

```python
def summarize(text: str) -> str:
    return text[:10] + "..."

def shout(text: str) -> str:
    return text.upper()

actions = {"summary": summarize, "shout": shout}   # dict of functions
print(actions["summary"]("Python functions are objects"))
print(actions["shout"]("hi"))
```

```text title="Output"
Python fun...
HI
```

### The five kinds of parameters

In a definition, the order is fixed: positional-only, then `/`, then normal parameters, then `*args` (or a bare `*`), then keyword-only parameters, then `**kwargs`.

- Parameters **before `/`** (3.8+) can only be passed by position.
- Parameters **after `*`** can only be passed by keyword.

```python
def g(a, b, /, c, *, d):
    return (a, b, c, d)

print(g(1, 2, 3, d=4))
print(g(1, 2, c=3, d=4))
for bad_call in (lambda: g(1, b=2, c=3, d=4), lambda: g(1, 2, 3, 4)):
    try:
        bad_call()
    except TypeError as error:
        print(f"TypeError: {error}")
```

```text title="Output"
(1, 2, 3, 4)
(1, 2, 3, 4)
TypeError: g() got some positional-only arguments passed as keyword arguments: 'b'
TypeError: g() takes 3 positional arguments but 4 were given
```

### `*args`, `**kwargs` and unpacking

In a definition, `*args` packs extra positional arguments into a tuple, and `**kwargs` packs extra keyword arguments into a dict. In a call, `*` and `**` **unpack** a sequence or a dict into separate arguments. Together they let you write wrappers that forward everything.

```python
def report(*args: object, **kwargs: object) -> None:
    print(f"args={args} kwargs={kwargs}")

report(1, 2, model="small")
values = [3, 4]
options = {"temperature": 0.2}
report(*values, **options)            # unpack into separate arguments
```

```text title="Output"
args=(1, 2) kwargs={'model': 'small'}
args=(3, 4) kwargs={'temperature': 0.2}
```

### Defaults are evaluated once

A default is computed when the `def` runs, not on each call. This matters for mutable objects (see mistake 1), and also for values like the current time:

```python
import time
from datetime import datetime

def log_entry(when: datetime = datetime.now()) -> datetime:   # frozen at def time
    return when

first = log_entry()
time.sleep(0.01)
second = log_entry()
print(first == second)                # same timestamp every call
```

```text title="Output"
True
```

The fix is the same as for lists: default to `None`, and compute the real value inside the function.

### Return values

A function without `return` returns `None`. "Returning several values" really returns **one tuple**, which the caller can unpack.

```python
def no_return() -> None:
    pass

def stats(values: list[int]) -> tuple[int, int, float]:
    return min(values), max(values), sum(values) / len(values)

print(no_return())
low, high, mean = stats([2, 4, 9])
print(low, high, mean)
```

```text title="Output"
None
2 9 5.0
```

### Deferred annotations (new in 3.14)

Annotations are no longer evaluated when the `def` runs. So a type hint can name a class that is defined **later**, with no quotes and no `from __future__ import annotations`. The annotation is evaluated when you read it.

```python
def plan(task: Task) -> None:        # Task does not exist yet: fine in 3.14
    pass

class Task:
    pass

print(plan.__annotations__)          # evaluated now, Task exists
```

```text title="Output"
{'task': <class '__main__.Task'>, 'return': None}
```

Before 3.14, this `def` raised `NameError`, unless you wrote the hint as a string (`"Task"`). The new `annotationlib` module can also read annotations as strings, or with placeholders for names that are not defined yet.

## Real-world example

**A clear LLM call wrapper.** Make the prompt positional-only and the settings keyword-only, so a call can never pass a model name in the wrong position. Forward provider-specific options with `**extra`.

```python
def chat(prompt: str, /, *, model: str = "small", temperature: float = 0.7,
         **extra: object) -> dict[str, object]:
    """Build a chat request. Settings must be passed by name."""
    return {"model": model, "prompt": prompt, "temperature": temperature, **extra}

print(chat("What is RAG?"))
print(chat("Summarize this", temperature=0.0, max_tokens=200))
try:
    chat("Hi", "large")              # model passed by position: rejected
except TypeError as error:
    print(f"TypeError: {error}")
```

```text title="Output"
{'model': 'small', 'prompt': 'What is RAG?', 'temperature': 0.7}
{'model': 'small', 'prompt': 'Summarize this', 'temperature': 0.0, 'max_tokens': 200}
TypeError: chat() takes 1 positional argument but 2 were given
```

- At the call site, `temperature=0.0` explains itself. A bare `0.0` in third position would not.
- Because `prompt` is positional-only, you can rename it later without breaking any caller.

## Common mistakes

### 1. Using a mutable default argument

**❌ Wrong**: the default list is created once and shared, so the chat history leaks between calls.

```python
def add_message(text: str, history: list[str] = []) -> list[str]:
    history.append(text)
    return history

print(add_message("Hi"))
print(add_message("New chat?"))       # still contains "Hi"!
```

```text title="Output"
['Hi']
['Hi', 'New chat?']
```

**✅ Correct**: default to `None`, and create a new list inside the function.

```python
def add_message(text: str, history: list[str] | None = None) -> list[str]:
    if history is None:
        history = []
    history.append(text)
    return history

print(add_message("Hi"))
print(add_message("New chat?"))
```

```text title="Output"
['Hi']
['New chat?']
```

### 2. Calling a function when you meant to pass it

**❌ Wrong**: `on_done()` runs immediately, so its **result** is registered, not the function.

```python
handlers = []

def on_done() -> str:
    return "done"

handlers.append(on_done())            # registers the string "done"
try:
    handlers[0]()
except TypeError as error:
    print(f"TypeError: {error}")
```

```text title="Output"
TypeError: 'str' object is not callable
```

**✅ Correct**: pass the function object, with no brackets.

```python
handlers = []

def on_done() -> str:
    return "done"

handlers.append(on_done)              # registers the function
print(handlers[0]())
```

```text title="Output"
done
```

### 3. Several numbers passed by position

**❌ Wrong**: two int arguments are easy to swap, and Python cannot detect the mistake.

```python
def create_index(name: str, dimensions: int, shards: int) -> str:
    return f"{name}: {dimensions} dims, {shards} shards"

print(create_index("docs", 3, 1536))  # swapped by mistake, no error
```

```text title="Output"
docs: 3 dims, 1536 shards
```

**✅ Correct**: make them keyword-only with `*`, so every call must name them.

```python
def create_index(name: str, *, dimensions: int, shards: int) -> str:
    return f"{name}: {dimensions} dims, {shards} shards"

print(create_index("docs", dimensions=1536, shards=3))
```

```text title="Output"
docs: 1536 dims, 3 shards
```

## When to use it (and when not to)

| Use | When |
|---|---|
| Keyword-only (`*`) | Booleans, numbers and options whose meaning is not obvious from position |
| Positional-only (`/`) | The parameter name is meaningless to callers, or you want to be free to rename it later |
| `*args` / `**kwargs` | Wrappers and decorators that forward arguments, or truly variable inputs |
| A `None` default | Any default that is mutable or must be fresh on each call |

Avoid `**kwargs` in normal business functions. Explicit parameters give you type hints, editor autocomplete and clear errors.

## Common questions

??? question "What does it mean that functions are first-class objects?"

    A function is an ordinary object. You can assign it to a variable, store it in a list or dict, pass it as an argument and return it from another function. Decorators, callbacks and dispatch tables all rely on this.

??? question "What are `*args` and `**kwargs`?"

    In a definition, `*args` collects extra positional arguments into a tuple, and `**kwargs` collects extra keyword arguments into a dict. In a call, `*` and `**` unpack a sequence or a dict into separate arguments.

??? question "What do `/` and `*` mean in a parameter list?"

    Parameters before `/` are positional-only (Python 3.8, PEP 570). Parameters after `*` (or after `*args`) are keyword-only. They let the function author control how callers pass each argument.

??? question "Why is a mutable default argument dangerous?"

    Default values are evaluated once, when the `def` statement runs, and stored on the function. A mutable default, such as a list or dict, is therefore shared across all calls, and changes pile up. Use `None` as the default and create the object inside the function.

??? question "In what order can parameter kinds appear?"

    Positional-only, then `/`, then positional-or-keyword, then `*args` or a bare `*`, then keyword-only, then `**kwargs`. For example: `def f(a, /, b, *args, c, **kwargs)`.

??? question "What does a function return without a return statement? Can it return several values?"

    It returns `None`. "Several values", as in `return a, b`, is really one tuple, which the caller usually unpacks: `x, y = f()`.

??? question "How are arguments passed to a function?"

    By object reference (call by sharing): each parameter name is bound to the caller's object, with no copy. Mutating a mutable argument affects the caller. Rebinding the parameter does not (topic 3).

??? question "What changed about annotations in Python 3.14?"

    PEP 649 and PEP 749 made annotations lazy: they are stored as code and evaluated only when accessed. Forward references no longer need quotes, defining annotated functions is cheaper, and `annotationlib` can read annotations as values, strings or forward references.

## 30-second revision

!!! abstract "Remember"

    - Functions are objects: store them, pass them, return them.
    - Parameter order: positional-only `/`, normal, `*args` or `*`, keyword-only, `**kwargs`.
    - Defaults are evaluated **once** at `def` time, so use `None` for mutable or time-based defaults.
    - `*` and `**` pack arguments in a definition and unpack them in a call.
    - With no `return`, a function returns `None`. "Several values" is one tuple.
    - Since 3.14, annotations are lazy (PEP 649), so forward references need no quotes.
