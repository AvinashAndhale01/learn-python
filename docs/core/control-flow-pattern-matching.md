---
icon: lucide/git-branch
description: "Python control flow: for/else, the walrus operator, and structural pattern matching with match/case using literal, sequence, mapping and class patterns."
---

# Control Flow & Pattern Matching

**Medium**{ .pri .pri-medium } · Python 3.14 · Docs: [else clauses on loops](https://docs.python.org/3.14/tutorial/controlflow.html#else-clauses-on-loops) · [match statements (tutorial)](https://docs.python.org/3.14/tutorial/controlflow.html#match-statements) · [The match statement](https://docs.python.org/3.14/reference/compound_stmts.html#the-match-statement)
{ .page-meta }

## In one line

!!! success ""

    A loop's `else` block runs only when the loop ends **without** `break`. The walrus operator `:=` assigns a value inside an expression. `match`/`case` (3.10+) is **structural pattern matching**: it checks the **shape** of data (sequences, dicts, class instances) and pulls values out of it, all in one step.

## Simple explanation

- **`break` / `continue`**: `break` leaves the loop. `continue` skips to the next round.
- **Loop `else`**: "no break happened". It is useful for search loops.
- **Walrus (`:=`)**: assigns and returns a value in the middle of an expression, for example `while (line := read()):`.
- **Pattern matching**: compares a value against patterns, top to bottom. The first pattern that fits runs, and its names are filled in from the data.

**Analogy:** pattern matching is like a mail room sorting parcels by shape. "A small box with a red sticker goes to shelf A. Any envelope goes to shelf B. Anything else goes to the back." The clerk also reads the label while sorting, just as `case` captures values while matching.

## How it works internally

- `match` is **not** a jump table. Cases are tried **in order**, and the first match wins. There is no fall-through.
- **Sequence patterns** (`[a, b, *rest]`) match lists, tuples and other sequences, but **not** `str`, `bytes` or `bytearray`.
- **Mapping patterns** (`{"role": r}`) check that the keys exist. **Extra keys are ignored**.
- **Class patterns** (`Point(x, y)`) run an `isinstance()` check, then read attributes. Positional arguments are mapped to attributes through the class's `__match_args__`, which dataclasses generate for you.
- A **bare name** in a pattern is a **capture**: it matches anything and stores it. To compare against a constant, use a dotted name (`Status.OK`) or a literal.

```python
from dataclasses import dataclass

@dataclass
class Point:
    x: int
    y: int

print(Point.__match_args__)          # used for positional class patterns
```

```text title="Output"
('x', 'y')
```

## Key concepts

### `for` ... `else`: "no break happened"

The `else` block runs when the loop finishes normally. It is skipped when `break` exits the loop. It replaces the usual `found = False` flag.

```python
def find_doc(doc_ids: list[str], target: str) -> None:
    for doc_id in doc_ids:
        if doc_id == target:
            print(f"found {target}")
            break
    else:
        print(f"{target} not found")

find_doc(["a1", "b2"], "b2")
find_doc(["a1", "b2"], "z9")
```

```text title="Output"
found b2
z9 not found
```

### The walrus operator in loops

`:=` (3.8+) assigns a value and returns it in one expression. That makes "read, then test" loops shorter.

```python
chunks = iter(["Hello", " world", ""])    # "" means end of stream
while (chunk := next(chunks)):
    print(repr(chunk))
```

```text title="Output"
'Hello'
' world'
```

### Literal and OR patterns

`case 200:` compares with `==`. `|` means "any of these". `as` captures the value that matched. `_` is the wildcard that matches anything.

```python
def status_text(code: int) -> str:
    match code:
        case 200:
            return "ok"
        case 500 | 502 | 503 as server_error:
            return f"server error {server_error}"
        case _:
            return "other"

print(status_text(200), status_text(503), status_text(404))
```

```text title="Output"
ok server error 503 other
```

### Sequence and mapping patterns

Sequence patterns match by length and position, and `*rest` collects the rest. Mapping patterns match by key, ignore extra keys, and can check types with patterns like `str(text)`.

```python
def describe(value: object) -> str:
    match value:
        case [first, *rest]:
            return f"sequence starting with {first}, {len(rest)} more"
        case {"role": "user", "content": str(text)}:
            return f"user said {text!r}"
        case _:
            return "something else"

print(describe([1, 2, 3]))
print(describe({"role": "user", "content": "hi", "id": 7}))   # extra key ok
print(describe("hello"))                                      # str is not a sequence here
```

```text title="Output"
sequence starting with 1, 2 more
user said 'hi'
something else
```

### Class patterns and guards

`Point(x=0, y=y)` checks the type and the attributes. A **guard** (`if ...`) adds any extra condition after the pattern matches.

```python
from dataclasses import dataclass

@dataclass
class Point:
    x: int
    y: int

def where(point: Point) -> str:
    match point:
        case Point(0, 0):
            return "origin"
        case Point(x=0, y=y):
            return f"on the y-axis at {y}"
        case Point(x, y) if x == y:
            return "on the diagonal"
        case _:
            return "somewhere else"

print([where(p) for p in [Point(0, 0), Point(0, 5), Point(3, 3), Point(1, 2)]])
```

```text title="Output"
['origin', 'on the y-axis at 5', 'on the diagonal', 'somewhere else']
```

## Real-world example

**Routing LLM response events.** Chat APIs stream different event shapes: text, tool calls and errors. `match` handles each shape and extracts the fields in one readable block. Here the events are plain dicts, which is what JSON from an API gives you.

```python
def handle(event: dict) -> str:
    match event:
        case {"type": "text", "text": str(text)}:
            return f"show: {text}"
        case {"type": "tool_call", "name": "search", "arguments": {"query": str(q)}}:
            return f"run search({q!r})"
        case {"type": "tool_call", "name": str(name)}:
            return f"unknown tool: {name}"
        case {"type": "error", "code": 429 | 503 as code}:
            return f"retry later (HTTP {code})"
        case _:
            return "ignore"

events = [
    {"type": "text", "text": "Hello!"},
    {"type": "tool_call", "name": "search", "arguments": {"query": "RAG"}},
    {"type": "tool_call", "name": "delete_db", "arguments": {}},
    {"type": "error", "code": 429, "message": "Too many requests"},
    {"type": "ping"},
]
for event in events:
    print(handle(event))
```

```text title="Output"
show: Hello!
run search('RAG')
unknown tool: delete_db
retry later (HTTP 429)
ignore
```

- The order matters: the specific `search` case must come before the general `tool_call` case.
- A nested pattern (`"arguments": {"query": str(q)}`) checks the shape and the type in one line, with no chain of `.get()` calls.

## Common mistakes

### 1. Using a bare name to compare against a constant

**❌ Wrong**: `case RATE_LIMITED:` does **not** compare with the variable. It captures any value into a new name, so it always matches.

```python
RATE_LIMITED = 429

def describe(status: int) -> str:
    match status:
        case RATE_LIMITED:           # capture pattern: matches anything!
            return "rate limited"
    return "ok"

print(describe(200))
```

```text title="Output"
rate limited
```

**✅ Correct**: use a **dotted name**, such as an enum member, which is compared with `==`. Python even refuses to compile a bare capture that is followed by other cases (`SyntaxError: name capture ... makes remaining patterns unreachable`).

```python
from http import HTTPStatus

def describe(status: int) -> str:
    match status:
        case HTTPStatus.TOO_MANY_REQUESTS:   # value pattern: compares with ==
            return "rate limited"
        case _:
            return "ok"

print(describe(200), describe(429))
```

```text title="Output"
ok rate limited
```

### 2. Using loop `else` without `break`

**❌ Wrong**: without a `break`, the `else` block **always** runs, even when the item was found.

```python
for doc_id in ["a1", "b2"]:
    if doc_id == "a1":
        print("found a1")
else:
    print("not found")
```

```text title="Output"
found a1
not found
```

**✅ Correct**: `break` when the item is found, so the `else` block is skipped.

```python
for doc_id in ["a1", "b2"]:
    if doc_id == "a1":
        print("found a1")
        break
else:
    print("not found")
```

```text title="Output"
found a1
```

### 3. Expecting a string to match a sequence pattern

**❌ Wrong**: sequence patterns deliberately skip `str`, so a string falls through to the default case.

```python
def first_item(value: object) -> object:
    match value:
        case [first, *_]:
            return first
        case _:
            return None

print(first_item(["x", "y"]), first_item("hello"))
```

```text title="Output"
x None
```

**✅ Correct**: add a separate case for strings, with a guard.

```python
def first_item(value: object) -> object:
    match value:
        case str() as text if text:
            return text[0]
        case [first, *_]:
            return first
        case _:
            return None

print(first_item(["x", "y"]), first_item("hello"))
```

```text title="Output"
x h
```

## When to use it (and when not to)

| Use `match` when | Use `if`/`elif` or a dict when |
|---|---|
| You branch on the **shape** of nested data (JSON, events, ASTs) | You compare one value against a few simple conditions |
| You want to check structure **and** extract fields at once | You need to map a key to a function (a dict of handlers is simpler) |
| Each case has a different structure | You need to support Python versions before 3.10 |

Use loop `else` for "search, and do something if it was not found". Use the walrus operator only when it makes code shorter **and** clearer.

## Common questions

??? question "What does `else` on a for or while loop do?"

    It runs when the loop ends normally, meaning without `break`. If `break` exits the loop, `else` is skipped. It is useful for search loops and replaces a `found` flag.

??? question "What is structural pattern matching, and how is it different from a switch statement?"

    `match`/`case` (Python 3.10, PEP 634) tests a value against patterns that can describe the structure of sequences, mappings and objects, and it binds parts of the value to names. A classic switch only compares one value with constants and often falls through. `match` has no fall-through: the first matching case wins.

??? question "Which kinds of patterns are there?"

    Literal (`200`, `"text"`), capture (`name`), wildcard (`_`), value (`Color.RED`), OR (`a | b`), AS (`... as x`), sequence (`[a, *rest]`), mapping (`{"k": v}`) and class (`Point(x=0)`) patterns. Patterns can be nested, and a guard (`if cond`) adds extra conditions.

??? question "Why does `case NAME:` match everything?"

    A bare name is a capture pattern: it always matches and binds the value to that name. To compare against a constant, use a dotted name such as `Status.OK`, or a literal. Python raises a `SyntaxError` if a bare capture makes later cases unreachable.

??? question "Do mapping patterns require exactly the listed keys?"

    No. They check that the listed keys exist and match, and they ignore extra keys. Use `**rest` to capture the remaining keys.

??? question "How do positional class patterns like `Point(x, y)` work?"

    Python checks `isinstance(value, Point)`, then maps the positional sub-patterns to attribute names using `Point.__match_args__`. Dataclasses and named tuples generate `__match_args__` automatically.

??? question "What is the walrus operator, and when is it useful?"

    `:=` (Python 3.8, PEP 572) assigns a value inside an expression and returns it. It is useful in `while` loops (`while (chunk := read()):`) and in comprehensions, to compute a value once and reuse it.

??? question "Is `match` faster than `if`/`elif`?"

    Not in general. Cases are checked in order, much like an `if`/`elif` chain. Choose `match` for readability when you work with structured data, not for speed.

## 30-second revision

!!! abstract "Remember"

    - A loop's `else` runs only if the loop ended without `break`.
    - `:=` assigns inside an expression. It is handy in `while` loops and comprehensions.
    - `match`/`case` (3.10+) checks shape and extracts values. Cases run top to bottom, the first match wins, and there is no fall-through.
    - Sequence patterns skip `str`. Mapping patterns ignore extra keys. Class patterns use `__match_args__`.
    - A bare name **captures**. Use a dotted name (`Enum.MEMBER`) to compare with a constant.
    - Put specific cases before general ones, and end with `case _:`.
