---
icon: lucide/lambda
description: "Python lambda, map, filter and reduce: lazy iterators, when comprehensions are clearer, the operator module, functools.partial and zip(strict=True)."
---

# Lambda, map, filter & reduce

**Medium**{ .pri .pri-medium } · Python 3.14 · Docs: [Lambdas](https://docs.python.org/3.14/reference/expressions.html#lambda) · [map](https://docs.python.org/3.14/builtins/functions.html#map) · [functools](https://docs.python.org/3.14/library/functools.html) · [operator](https://docs.python.org/3.14/library/operator.html)
{ .page-meta }

## In one line

!!! success ""

    A `lambda` is a small, unnamed function made of one expression. `map()` and `filter()` apply a function to every item and return **lazy iterators** (not lists). `functools.reduce()` folds a sequence into one value. In modern Python, comprehensions, `sum()`/`max()`, `operator` functions and `functools.partial` are usually clearer.

## Simple explanation

- **lambda**: `lambda x: x * 2` is a function with no name and a single expression as its body.
- **map(f, items)**: apply `f` to each item. **filter(f, items)**: keep only the items where `f(item)` is truthy.
- **reduce(f, items)**: combine items pairwise into one result, for example a running product.
- **partial(f, ...)**: a new function with some of `f`'s arguments already filled in.

**Analogy:** `map` is an assembly line where every item gets the same treatment. `filter` is a quality check that removes rejects. `reduce` is a packing machine that squeezes everything into one box. A `lambda` is a sticky note with a one-line instruction, attached to the machine instead of a full manual.

## How it works internally

- A `lambda` creates exactly the **same kind of function object** as `def`. The only differences are that its name is `'<lambda>'` and it can hold one expression only (no statements, no annotations).
- In Python 3, `map()`, `filter()` and `zip()` return **lazy iterator objects** written in C. They call your function only when the next item is requested, and they can be consumed **once**.
- `reduce()` moved from the built-ins to `functools` in Python 3.0. The 3.0 release notes say "99 percent of the time an explicit for loop is more readable."

```python
def double(x: int) -> int:
    return x * 2

triple = lambda x: x * 3                # same type of object as `double`
print(type(triple) is type(double), triple.__name__, double.__name__)

calls = map(lambda x: print(f"  called with {x}") or x * 2, [1, 2])
print(type(calls).__name__)             # nothing has run yet
print(list(calls))                      # the work happens here
```

```text title="Output"
True <lambda> double
map
  called with 1
  called with 2
[2, 4]
```

## Key concepts

### `lambda` for small inline functions

Lambdas shine as short arguments to other functions, such as `sorted(key=...)`, `max(key=...)` or callbacks. If the logic needs a name, several lines or a docstring, write a `def`.

```python
models = [("large", 0.92, 30), ("small", 0.85, 2), ("medium", 0.90, 9)]
print(min(models, key=lambda m: m[2]))          # cheapest
print(sorted(models, key=lambda m: -m[1])[0])   # most accurate
```

```text title="Output"
('small', 0.85, 2)
('large', 0.92, 30)
```

### `map()` and `filter()` return lazy iterators

They return iterator objects, not lists. Wrap them in `list()` if you need a list. `filter(None, items)` keeps only the truthy items.

```python
words = [" llm ", "rag", "  agents"]
print(list(map(str.strip, words)))
print(list(filter(lambda w: len(w.strip()) > 3, words)))
print(list(filter(None, [0, "", "x", None, 3])))      # keep truthy items
```

```text title="Output"
['llm', 'rag', 'agents']
['  agents']
['x', 3]
```

### Comprehensions vs `map` and `filter`

A comprehension does map and filter in one readable expression, so it is usually preferred. `map()` with an existing **named** function, such as `map(str.strip, items)`, is fine and sometimes faster.

```python
nums = [1, 2, 3, 4, 5]
print(list(map(lambda n: n * n, filter(lambda n: n % 2, nums))))
print([n * n for n in nums if n % 2])               # same, clearer
```

```text title="Output"
[1, 9, 25]
[1, 9, 25]
```

### `functools.reduce()`

`reduce(f, items, start)` repeatedly calls `f(accumulator, item)`. Most common reductions already have a built-in: `sum()`, `max()`, `min()`, `any()`, `all()` and `math.prod()`. Always pass a start value if the input might be empty.

```python
import math
from functools import reduce
from operator import mul

print(reduce(mul, [1, 2, 3, 4]), math.prod([1, 2, 3, 4]))
merged = reduce(lambda acc, d: acc | d, [{"a": 1}, {"b": 2}, {"a": 3}], {})
print(merged)
```

```text title="Output"
24 24
{'a': 3, 'b': 2}
```

### The `operator` module

`operator` provides fast, ready-made functions for common lambdas: `itemgetter("key")` instead of `lambda x: x["key"]`, `attrgetter("name")` for attributes, and `methodcaller("strip")` for method calls.

```python
from operator import itemgetter, methodcaller

hits = [{"id": "b", "score": 0.4}, {"id": "a", "score": 0.9}]
print(sorted(hits, key=itemgetter("score"), reverse=True))
print(list(map(methodcaller("upper"), ["rag", "llm"])))
```

```text title="Output"
[{'id': 'a', 'score': 0.9}, {'id': 'b', 'score': 0.4}]
['RAG', 'LLM']
```

### `functools.partial` and `zip(strict=True)`

`partial()` pre-fills some arguments and returns a new callable. `zip()` pairs items from several iterables. By default it **silently stops** at the shortest one. Since 3.10, `strict=True` raises an error when the lengths differ.

```python
from functools import partial

parse_binary = partial(int, base=2)
print(parse_binary("101"), parse_binary.keywords)

try:
    list(zip(["q1", "q2", "q3"], ["a1", "a2"], strict=True))
except ValueError as error:
    print(f"ValueError: {error}")
```

```text title="Output"
5 {'base': 2}
ValueError: zip() argument 2 is shorter than argument 1
```

## Real-world example

**Task-specific LLM callers.** One generic `call_llm()` function, pre-configured with `partial` for a deterministic classification task, then applied to many inputs with `map`. `zip(strict=True)` guarantees that every input is paired with exactly one output. The LLM is mocked.

```python
from functools import partial

def call_llm(prompt: str, *, model: str, temperature: float) -> str:
    """Mock LLM call that returns a fake label."""
    return f"[{model}, t={temperature}] label for {prompt!r}"

classify = partial(call_llm, model="small", temperature=0.0)

tickets = ["refund please", "app crashes on login", "love the new UI"]
labels = map(classify, tickets)              # lazy: no calls yet
for ticket, label in zip(tickets, labels, strict=True):
    print(label)
```

```text title="Output"
[small, t=0.0] label for 'refund please'
[small, t=0.0] label for 'app crashes on login'
[small, t=0.0] label for 'love the new UI'
```

- `classify` is a normal callable, so you can pass it anywhere a function is expected, for example to a thread pool's `map()` (topic 36).
- For real API calls, prefer an explicit loop or async code with error handling and retries (topics 40 and 41).

## Common mistakes

### 1. Assigning a lambda to a name

**❌ Wrong**: PEP 8 says to use `def` instead. A lambda's name is the generic `'<lambda>'`, which makes tracebacks and logs harder to read.

```python
normalize = lambda text: text.strip().lower()
print(normalize.__name__)
```

```text title="Output"
<lambda>
```

**✅ Correct**: use `def`. You also get a real name, a docstring and type hints.

```python
def normalize(text: str) -> str:
    """Trim and lowercase text."""
    return text.strip().lower()

print(normalize.__name__)
```

```text title="Output"
normalize
```

### 2. Treating a `map` object like a list

**❌ Wrong**: a `map` object has no `len()` and no indexing, and it can be used up only once.

```python
upper = map(str.upper, ["a", "b"])
try:
    print(len(upper))
except TypeError as error:
    print(f"TypeError: {error}")
```

```text title="Output"
TypeError: object of type 'map' has no len()
```

**✅ Correct**: build a list when you need list features.

```python
upper = list(map(str.upper, ["a", "b"]))
print(len(upper), upper[0])
```

```text title="Output"
2 A
```

### 3. Letting `zip()` silently drop items

**❌ Wrong**: if a batch call returns fewer results than inputs, plain `zip()` hides the problem.

```python
questions = ["q1", "q2", "q3"]
answers = ["a1", "a2"]                      # one answer is missing
print(list(zip(questions, answers)))
```

```text title="Output"
[('q1', 'a1'), ('q2', 'a2')]
```

**✅ Correct**: use `strict=True` (3.10+), so a mismatch fails loudly.

```python
questions = ["q1", "q2", "q3"]
answers = ["a1", "a2"]
try:
    print(list(zip(questions, answers, strict=True)))
except ValueError as error:
    print(f"ValueError: {error}")
```

```text title="Output"
ValueError: zip() argument 2 is shorter than argument 1
```

## When to use it (and when not to)

| Use | When | Prefer instead |
|---|---|---|
| `lambda` | A tiny inline `key=` or callback | A named `def` when it is reused or longer than one expression |
| `map` / `filter` | Applying an existing named function | A comprehension when you would otherwise need a lambda |
| `reduce` | A truly custom fold | `sum`, `max`, `min`, `any`, `all`, `math.prod` or a loop |
| `partial` | Pre-configuring a function you pass around | A small `def` wrapper if it adds logic |
| `operator.itemgetter` | Sort and group keys | A lambda for complex keys |

## Common questions

??? question "What is a lambda, and what are its limits?"

    An anonymous function defined in one expression: `lambda args: expression`. It cannot contain statements (no `return`, `if` blocks, `try` or assignments, apart from `:=`) and cannot have annotations. It creates the same function type as `def`.

??? question "What is the difference between lambda and def?"

    Both create function objects. `def` gives the function a real name, allows many statements, docstrings and type hints, and shows a clear name in tracebacks. `lambda` is an expression, meant for tiny inline functions.

??? question "What do map() and filter() return in Python 3?"

    Lazy iterator objects, not lists. They compute items one at a time when you iterate, can be consumed only once, and have no `len()`. In Python 2 they returned lists.

??? question "Should you use map/filter or a comprehension?"

    A comprehension is usually clearer, and faster when you would otherwise need a lambda. `map(existing_function, items)` is fine and readable when a named function already exists.

??? question "What does reduce() do, and why is it in functools?"

    It folds an iterable into one value by repeatedly calling `f(accumulator, item)`. It was moved out of the built-ins in Python 3.0, because most uses are clearer as `sum()`, `max()`, `math.prod()` or an explicit loop.

??? question "What is functools.partial?"

    It creates a new callable with some arguments of an existing function already fixed: `partial(int, base=2)` parses binary strings. It is useful for callbacks, `map()` and configuring a function once.

??? question "Why use operator.itemgetter instead of a lambda?"

    It is implemented in C, so it is slightly faster, and it says what it does: `key=itemgetter("score")`. It can also fetch several items at once and returns a tuple, which is handy for multi-key sorting.

??? question "What does zip(strict=True) do?"

    Added in Python 3.10, it raises `ValueError` if the iterables have different lengths, instead of silently stopping at the shortest one. Use it whenever the inputs must line up one-to-one.

## 30-second revision

!!! abstract "Remember"

    - `lambda` is a one-expression function, the same type as `def`, but named `'<lambda>'`. Do not assign it to a name.
    - `map`, `filter` and `zip` return **lazy, single-use iterators** in Python 3.
    - Prefer comprehensions over `map`/`filter` with lambdas, and built-ins over `reduce`.
    - `operator.itemgetter`, `attrgetter` and `methodcaller` are fast, clear key functions.
    - `functools.partial` pre-fills arguments.
    - Use `zip(strict=True)` (3.10+) when the lengths must match.
