---
icon: lucide/tag
description: "Python type hints and static typing with mypy and pyright: optional values and narrowing, Literal, TypedDict, generics with 3.12 syntax and @override."
---

# Type Hints & Static Typing

**High**{ .pri .pri-high } · Python 3.14 · Docs: [typing](https://docs.python.org/3.14/library/typing.html) · [Generics](https://docs.python.org/3.14/library/typing.html#generics) · [TypedDict](https://docs.python.org/3.14/library/typing.html#typing.TypedDict) · [mypy docs](https://mypy.readthedocs.io/)
{ .page-meta }

## In one line

!!! success ""

    Type hints describe the expected types of variables, parameters and return values. Python **does not enforce them at run time**: tools such as mypy and pyright check them **before** you run the code, and editors use them for autocomplete. Modern syntax: `list[int]`, `str | None` (3.10), generics with `def f[T](...)` and `type Alias = ...` (3.12), and lazily evaluated annotations (3.14).

## Simple explanation

- **Type hint (annotation)**: a note like `count: int` or `-> str` that says what a value should be.
- **Static type checker**: a tool that reads your code without running it and reports type mistakes. Examples: mypy and pyright.
- **Gradual typing**: you can add hints step by step. Code without hints, or typed `Any`, is not checked.
- **Generic**: a type with a parameter, like `list[str]`. "A list **of strings**."

**Analogy:** type hints are labels on storage boxes ("cables", "books"). Python itself never opens the boxes to check, so you can still put books in the cable box. A type checker is an inspector who reads every label and every "put X in box Y" instruction **before** moving day, and flags the mistakes.

## How it works internally

- Annotations are stored on functions and classes, and the interpreter **ignores** them when running code. Since 3.14 they are evaluated **lazily**, only when someone reads them (topic 10).
- `list[int]` and `int | None` are ordinary runtime objects, used by tools and by libraries like Pydantic and FastAPI that read hints at run time.
- Type checkers analyze the source, infer the types of expressions, and **narrow** types after checks like `if x is not None`.

```python
import typing

def to_label(count: int) -> str:
    return count                       # wrong, but Python does not care

print(to_label(5), type(to_label(5)).__name__)          # runs fine!
print(type(list[int]).__name__, typing.get_type_hints(to_label))
```

```text title="Output"
5 int
GenericAlias {'count': <class 'int'>, 'return': <class 'str'>}
```

## Key concepts

### A checker catches what the runtime ignores

The same kind of bug, caught by mypy **before** running anything. These examples write a small file and run mypy on it, so the output below is mypy's real report.

```python
import subprocess
import sys
from pathlib import Path

Path("app.py").write_text('''
def add_tokens(total: int, new: int) -> int:
    return total + new

add_tokens(10, "5")
''')
result = subprocess.run([sys.executable, "-m", "mypy", "app.py"], capture_output=True, text=True)
print(result.stdout.strip())
```

```text title="Output"
app.py:5: error: Argument 2 to "add_tokens" has incompatible type "str"; expected "int"  [arg-type]
Found 1 error in 1 file (checked 1 source file)
```

### Optional values and narrowing

`str | None` (3.10+; `Optional[str]` is the old spelling) forces you to handle `None` before using the value. After `if name is not None`, the checker **narrows** the type to `str`.

```python
import subprocess
import sys
from pathlib import Path

Path("app.py").write_text('''
def find_user(user_id: int) -> str | None:
    return None if user_id < 0 else "sam"

name = find_user(1)
print(name.upper())            # error: name may be None
if name is not None:
    print(name.upper())        # fine: narrowed to str
''')
result = subprocess.run([sys.executable, "-m", "mypy", "app.py"], capture_output=True, text=True)
print(result.stdout.strip())
```

```text title="Output"
app.py:6: error: Item "None" of "str | None" has no attribute "upper"  [union-attr]
Found 1 error in 1 file (checked 1 source file)
```

### `Literal` and `TypedDict` for JSON-shaped data

`Literal["a", "b"]` allows only those exact values. `TypedDict` describes the keys and value types of a plain dict, which fits JSON payloads like chat messages. Both are checked statically, while the values stay plain dicts at run time.

```python
import subprocess
import sys
from pathlib import Path

Path("app.py").write_text('''
from typing import Literal, NotRequired, TypedDict

class Message(TypedDict):
    role: Literal["system", "user", "assistant"]
    content: str
    name: NotRequired[str]

ok: Message = {"role": "user", "content": "hi"}
bad_role: Message = {"role": "admin", "content": "hi"}
missing: Message = {"role": "user"}
''')
result = subprocess.run([sys.executable, "-m", "mypy", "app.py"], capture_output=True, text=True)
print(result.stdout.strip())
```

```text title="Output"
app.py:10: error: Incompatible types (expression has type "Literal['admin']", TypedDict item "role" has type "Literal['system', 'user', 'assistant']")  [typeddict-item]
app.py:11: error: Missing key "content" for TypedDict "Message"  [typeddict-item]
Found 2 errors in 1 file (checked 1 source file)
```

### Generics and type aliases (3.12 syntax)

Since 3.12 ([PEP 695](https://peps.python.org/pep-0695/)), you declare type parameters right in the definition: `def first[T](items: list[T]) -> T`, or `class Box[T]`. `type Vector = list[float]` creates a named alias. `reveal_type()` asks the checker what it inferred.

```python
import subprocess
import sys
from pathlib import Path

Path("app.py").write_text('''
def first[T](items: list[T]) -> T:
    return items[0]

type Vector = list[float]

def norm(v: Vector) -> float:
    return sum(x * x for x in v) ** 0.5

reveal_type(first([1, 2, 3]))
reveal_type(first(["a", "b"]))
norm(["1.0"])
''')
result = subprocess.run([sys.executable, "-m", "mypy", "app.py"], capture_output=True, text=True)
print(result.stdout.strip())
```

```text title="Output"
app.py:10: note: Revealed type is "int"
app.py:11: note: Revealed type is "str"
app.py:12: error: List item 0 has incompatible type "str"; expected "float"  [list-item]
Found 1 error in 1 file (checked 1 source file)
```

### `@override`: catch renamed methods (3.12)

`@typing.override` marks a method that must override a base-class method. If the name is misspelled, or the base method is renamed later, the checker reports it, instead of silently adding a new method that nothing calls.

```python
import subprocess
import sys
from pathlib import Path

Path("app.py").write_text('''
from typing import override

class BaseLLM:
    def generate(self, prompt: str) -> str:
        return ""

class FakeLLM(BaseLLM):
    @override
    def generat(self, prompt: str) -> str:      # typo
        return "never called"
''')
result = subprocess.run([sys.executable, "-m", "mypy", "app.py"], capture_output=True, text=True)
print(result.stdout.strip())
```

```text title="Output"
app.py:10: error: Method "generat" is marked as an override, but no base method was found with this name  [misc]
Found 1 error in 1 file (checked 1 source file)
```

## Real-world example

**Exhaustive handling of LLM finish reasons.** Model the provider's `finish_reason` as a `Literal`, handle each case in `match`, and end with `assert_never()`. When the provider adds a new reason and you add it to the `Literal`, the checker points to every place that does not handle it yet.

```python
import subprocess
import sys
from pathlib import Path

Path("app.py").write_text('''
from typing import Literal, assert_never

FinishReason = Literal["stop", "length", "tool_calls", "content_filter"]   # new value added

def handle(reason: FinishReason) -> str:
    match reason:
        case "stop":
            return "done"
        case "length":
            return "truncated: ask the model to continue"
        case "tool_calls":
            return "run the requested tools"
        case _:
            assert_never(reason)      # unreachable only if every case is handled
''')
result = subprocess.run([sys.executable, "-m", "mypy", "app.py"], capture_output=True, text=True)
print(result.stdout.strip())
```

```text title="Output"
app.py:15: error: Argument 1 to "assert_never" has incompatible type "Literal['content_filter']"; expected "Never"  [arg-type]
Found 1 error in 1 file (checked 1 source file)
```

- The error names the exact case you forgot (`content_filter`), before any user hits it in production.
- Type hints check **your code**. To validate **data** that arrives at run time (API responses, LLM JSON), use Pydantic (topic 32).

## Common mistakes

### 1. Expecting mypy to check unannotated functions

**❌ Wrong**: by default, mypy does **not** check the body of a function without annotations, so this obvious bug passes.

```python
import subprocess
import sys
from pathlib import Path

Path("app.py").write_text('''
def price_label(price):
    return price + " USD"
''')
result = subprocess.run([sys.executable, "-m", "mypy", "app.py"], capture_output=True, text=True)
print(result.stdout.strip())
```

```text title="Output"
Success: no issues found in 1 source file
```

**✅ Correct**: annotate the function (and consider `mypy --strict` for new projects).

```python
import subprocess
import sys
from pathlib import Path

Path("app.py").write_text('''
def price_label(price: float) -> str:
    return price + " USD"
''')
result = subprocess.run([sys.executable, "-m", "mypy", "app.py"], capture_output=True, text=True)
print(result.stdout.strip())
```

```text title="Output"
app.py:3: error: Incompatible return value type (got "float", expected "str")  [return-value]
app.py:3: error: Unsupported operand types for + ("float" and "str")  [operator]
Found 2 errors in 1 file (checked 1 source file)
```

### 2. Using `list[float]` for read-only parameters

**❌ Wrong**: `list` is **invariant**: a `list[int]` is not accepted where a `list[float]` is expected, because the function could append a float to it.

```python
import subprocess
import sys
from pathlib import Path

Path("app.py").write_text('''
def average(scores: list[float]) -> float:
    return sum(scores) / len(scores)

counts: list[int] = [1, 2, 3]
average(counts)
''')
result = subprocess.run([sys.executable, "-m", "mypy", "app.py"], capture_output=True, text=True)
print(result.stdout.strip())
```

```text title="Output"
app.py:6: error: Argument 1 to "average" has incompatible type "list[int]"; expected "list[float]"  [arg-type]
app.py:6: note: "list" is invariant -- see https://mypy.readthedocs.io/en/stable/common_issues.html#variance
app.py:6: note: Consider using "Sequence" instead, which is covariant
Found 1 error in 1 file (checked 1 source file)
```

**✅ Correct**: accept the most general read-only type you need, such as `Sequence` or `Iterable`. These are **covariant**, so a sequence of ints is a valid sequence of floats.

```python
import subprocess
import sys
from pathlib import Path

Path("app.py").write_text('''
from collections.abc import Sequence

def average(scores: Sequence[float]) -> float:
    return sum(scores) / len(scores)

counts: list[int] = [1, 2, 3]
average(counts)
''')
result = subprocess.run([sys.executable, "-m", "mypy", "app.py"], capture_output=True, text=True)
print(result.stdout.strip())
```

```text title="Output"
Success: no issues found in 1 source file
```

### 3. Using a generic type in `isinstance()`

**❌ Wrong**: at run time Python cannot check the item types of a container, so `isinstance()` rejects parameterized generics.

```python
data = [1, 2, 3]
try:
    print(isinstance(data, list[int]))
except TypeError as error:
    print(f"TypeError: {error}")
```

```text title="Output"
TypeError: isinstance() argument 2 cannot be a parameterized generic
```

**✅ Correct**: check the container type and the items separately (or validate with Pydantic).

```python
data = [1, 2, 3]
print(isinstance(data, list) and all(isinstance(x, int) for x in data))
```

```text title="Output"
True
```

## When to use it (and when not to)

| Use | For |
|---|---|
| Hints on all public functions and methods | Documentation, IDE help and catching bugs early |
| `X \| None` | Anything that may be missing, checked with `is None` |
| `Literal` / `TypedDict` | Fixed string options and JSON-shaped dicts |
| `Sequence` / `Iterable` / `Mapping` in parameters | Accepting many container types (concrete types in return values) |
| `Protocol` | Structural interfaces (topic 21) |
| Pydantic | Validating real data at run time (topic 32) |

Avoid `Any` unless you must: it switches checking off for everything it touches.

## Common questions

??? question "Does Python enforce type hints at run time?"

    No. The interpreter stores annotations but ignores them when running code. Checking happens in static tools (mypy, pyright, IDEs), or in libraries that read hints on purpose to validate data (Pydantic, FastAPI).

??? question "What is the difference between `Optional[str]` and `str | None`?"

    They mean the same: the value is either a `str` or `None`. `str | None` is the modern syntax (3.10+). Neither makes the parameter optional to pass: that needs a default value.

??? question "What is TypedDict, and when do you use it?"

    A way to describe a dict with fixed keys and value types, for type checkers only. At run time it is still a plain dict. It is ideal for JSON-like structures, such as API payloads or chat messages, where you want to keep dicts but catch wrong keys and types.

??? question "What changed for generics in Python 3.12?"

    PEP 695 added a type-parameter syntax: `def f[T](x: T) -> T`, `class Box[T]`, and the `type Alias = ...` statement. You no longer have to declare `TypeVar`s separately. 3.13 added defaults for type parameters (PEP 696).

??? question "What does variance mean (why is list invariant)?"

    It describes whether `Container[Sub]` can be used where `Container[Base]` is expected. `list` is invariant, because a function could insert a `Base` into your `list[Sub]`. Read-only types like `Sequence` are covariant, so `Sequence[int]` works where `Sequence[float]` is expected.

??? question "What is gradual typing, and what does Any do?"

    You can add types step by step: untyped code still runs, and checkers skip what is not annotated. `Any` is compatible with every type in both directions, so it disables checking wherever it flows. Use it sparingly.

??? question "Why use @override and assert_never?"

    `@override` (3.12) makes the checker verify that a method really overrides one in a base class, which catches typos and renames. `assert_never()` marks code that must be unreachable, so the checker reports any case of a `Literal` or enum that you forgot to handle.

??? question "How can you read type hints at run time?"

    Use `typing.get_type_hints(obj)`, which resolves forward references, or `annotationlib.get_annotations()` (3.14) with a chosen format. Frameworks like FastAPI and Pydantic do this to build validators and schemas.

## 30-second revision

!!! abstract "Remember"

    - Hints are not enforced at run time. mypy and pyright check them statically, and editors use them.
    - Modern syntax: `list[int]`, `dict[str, float]`, `str | None` (3.10), `def f[T]` and `type X = ...` (3.12).
    - `Literal` for fixed values, `TypedDict` for JSON-shaped dicts, `Protocol` for interfaces.
    - Checkers narrow types after `is None` and `isinstance` checks. `assert_never` enforces exhaustive handling.
    - Accept `Sequence` or `Iterable` (covariant), not `list` (invariant). Avoid `Any`.
    - Unannotated functions are not checked by default. For run-time data validation, use Pydantic.
