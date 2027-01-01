---
icon: lucide/filter
description: "Python list, dict and set comprehensions and generator expressions: filtering, nested loops, lazy evaluation, scope rules and the walrus operator."
---

# Comprehensions & Generator Expressions

**High**{ .pri .pri-high } · Python 3.14 · Docs: [List comprehensions](https://docs.python.org/3.14/tutorial/datastructures.html#list-comprehensions) · [Displays (reference)](https://docs.python.org/3.14/reference/expressions.html#displays-for-lists-sets-and-dictionaries) · [Generator expressions](https://docs.python.org/3.14/reference/expressions.html#generator-expressions)
{ .page-meta }

## In one line

!!! success ""

    A **comprehension** builds a list, dict or set from a loop in one expression: `[f(x) for x in items if cond(x)]`. It is clearer and usually a little faster than a loop with `append()`. A **generator expression** uses `()` and produces items lazily instead. The loop variable never leaks out, and since 3.12, list, dict and set comprehensions are inlined for speed.

## Simple explanation

- **Comprehension**: a short way to write "for each item, maybe filter it, then transform it, and collect the results".
- **List / dict / set comprehension**: `[...]`, `{k: v ...}` and `{...}` build the whole collection at once.
- **Generator expression**: `(...)` builds nothing up front. It yields one item at a time (topic 15).
- **Scope**: where a name is visible. A comprehension's loop variable is visible only inside it.

**Analogy:** a comprehension is like a sentence that describes a whole recipe: "a bowl of chopped apples, only the red ones". A `for` loop with `append()` is the same recipe written as numbered steps. The sentence is shorter and easier to read, as long as it stays short.

## How it works internally

- A list comprehension compiles to a tight loop that adds each item with the special `LIST_APPEND` instruction. There is no `.append` method lookup on every round, which is one reason it beats a manual loop.
- Since 3.12 ([PEP 709](https://peps.python.org/pep-0709/)), list, dict and set comprehensions are **inlined** into the surrounding code instead of creating a hidden function each time. This makes them up to 2× faster than before. Their variables are still isolated, so they do not leak.
- **Generator expressions are not inlined**. They still create a function, because they need their own paused frame.

```python
import dis

def opcodes(source: str) -> list[str]:
    wanted = {"MAKE_FUNCTION", "LIST_APPEND", "RETURN_GENERATOR", "YIELD_VALUE"}
    found, codes = [], [compile(source, "<demo>", "exec")]
    while codes:                                   # walk nested code objects
        code = codes.pop()
        found += [i.opname for i in dis.get_instructions(code) if i.opname in wanted]
        codes += [c for c in code.co_consts if hasattr(c, "co_code")]
    return found

print("list comp:", opcodes("r = [x * 2 for x in data]"))
print("gen expr: ", opcodes("r = (x * 2 for x in data)"))
```

```text title="Output"
list comp: ['LIST_APPEND']
gen expr:  ['MAKE_FUNCTION', 'RETURN_GENERATOR', 'YIELD_VALUE']
```

## Key concepts

### Filtering vs choosing: two kinds of `if`

An `if` at the **end** filters items out. An `if ... else` at the **start** is a conditional expression that picks a value for every item. They can be combined.

```python
scores = [0.9, -0.2, 0.5]
print([s for s in scores if s > 0])               # filter: drop items
print([s if s > 0 else 0.0 for s in scores])      # choose: keep all items
```

```text title="Output"
[0.9, 0.5]
[0.9, 0.0, 0.5]
```

### Dict and set comprehensions

The same syntax with `{}` builds a dict (`key: value`) or a set.

```python
words = ["llm", "rag", "agent", "llm"]
lengths = {word: len(word) for word in words}
unique_upper = {word.upper() for word in words}
print(lengths)
print(sorted(unique_upper))
```

```text title="Output"
{'llm': 3, 'rag': 3, 'agent': 5}
['AGENT', 'LLM', 'RAG']
```

### Nested loops

Multiple `for` clauses run in the **same order** as nested loops: the first `for` is the outer loop. Putting a comprehension inside another one builds nested lists.

```python
matrix = [[1, 2, 3], [4, 5, 6]]
flat = [n for row in matrix for n in row]               # outer loop first
transposed = [[row[i] for row in matrix] for i in range(3)]
print(flat)
print(transposed)
```

```text title="Output"
[1, 2, 3, 4, 5, 6]
[[1, 4], [2, 5], [3, 6]]
```

Python 3.15 adds unpacking in comprehensions ([PEP 798](https://peps.python.org/pep-0798/)), so `[*row for row in matrix]` flattens directly.

### Generator expressions

With `()`, nothing is built up front, so memory stays flat even for huge inputs (topic 15). When a generator expression is the only argument to a function, you can drop its extra brackets.

```python
lines = ["ok", "error: timeout", "ok", "error: 429"]
print(sum(1 for line in lines if line.startswith("error")))
print(any("429" in line for line in lines))      # stops at the first match
```

```text title="Output"
2
True
```

### Scope: the loop variable does not leak

A comprehension's loop variable lives only inside it, so an outer variable with the same name is untouched. (In Python 2, list comprehensions did leak.)

```python
x = "outer"
squares = [x * x for x in range(3)]
print(x, squares)
```

```text title="Output"
outer [0, 1, 4]
```

### The walrus operator inside a comprehension

`:=` (the **walrus operator**, 3.8+) assigns a value inside an expression. In a comprehension, it lets you compute something once, then both filter on it and keep it. Unlike the loop variable, a walrus target **is** visible after the comprehension.

```python
raw = ["  python ", "", "  ai  "]
cleaned = [text for item in raw if (text := item.strip())]
print(cleaned, repr(text))       # text leaks: it holds the last value
```

```text title="Output"
['python', 'ai'] 'ai'
```

## Real-world example

**Preparing documents for an embedding call.** Before sending texts to an embedding API, you keep only the right language, strip whitespace, drop empty texts, and key everything by ID. One dict comprehension with a walrus does the whole job.

```python
documents = [
    {"id": "a1", "text": "  Python is great  ", "lang": "en"},
    {"id": "a2", "text": "   ", "lang": "en"},
    {"id": "a3", "text": "Hola mundo", "lang": "es"},
    {"id": "a4", "text": "Generators are lazy", "lang": "en"},
]

to_embed = {
    doc["id"]: text
    for doc in documents
    if doc["lang"] == "en" and (text := doc["text"].strip())
}
print(to_embed)
print(sum(len(text) for text in to_embed.values()), "characters to embed")
```

```text title="Output"
{'a1': 'Python is great', 'a4': 'Generators are lazy'}
34 characters to embed
```

- `strip()` runs once per document, thanks to the walrus, and an empty result is filtered out.
- The generator expression inside `sum()` counts characters without building a list.

## Common mistakes

### 1. Using a comprehension only for its side effects

**❌ Wrong**: this builds a useless list of `None` values, one for each `print()` call.

```python
results = [print(item) for item in ["a", "b"]]
print(results)
```

```text title="Output"
a
b
[None, None]
```

**✅ Correct**: when you only want the side effect, use a plain `for` loop.

```python
for item in ["a", "b"]:
    print(item)
```

```text title="Output"
a
b
```

### 2. Putting `if ... else` at the end

**❌ Wrong**: an `if` at the end is a filter, and a filter cannot have an `else`.

```python
scores = [0.9, -0.2]
print([s for s in scores if s > 0 else 0.0])
```

```text title="Output"
  File "example.py", line 2
    print([s for s in scores if s > 0 else 0.0])
                                      ^^^^
SyntaxError: invalid syntax
```

**✅ Correct**: move the `if ... else` before the `for`.

```python
scores = [0.9, -0.2]
print([s if s > 0 else 0.0 for s in scores])
```

```text title="Output"
[0.9, 0.0]
```

### 3. Using class variables in a comprehension inside a class body

**❌ Wrong**: a class body is not an enclosing scope for the code inside it, so the comprehension cannot see `prefix`.

```python
try:
    class Config:
        prefix = "doc"
        ids = [f"{prefix}-{i}" for i in range(3)]
except NameError as error:
    print(f"NameError: {error}")
```

```text title="Output"
NameError: name 'prefix' is not defined
```

**✅ Correct**: compute the value outside the class, or in a method or class method.

```python
PREFIX = "doc"

class Config:
    prefix = PREFIX
    ids = [f"{PREFIX}-{i}" for i in range(3)]   # module-level name works

print(Config.ids)
```

```text title="Output"
['doc-0', 'doc-1', 'doc-2']
```

## When to use it (and when not to)

| Use a comprehension when | Use a normal loop when |
|---|---|
| You build a new list, dict or set from an iterable | You only need side effects (print, save, send) |
| The logic fits on one or two readable lines | There are more than two `for` clauses or complex conditions |
| You transform or filter each item | You need `try`/`except`, `break` or several statements per item |

Use a generator expression instead of a list comprehension when the result is consumed once, such as in `sum()`, `any()`, `max()` or a `for` loop.

## Common questions

??? question "What is a list comprehension, and why is it faster than a for loop with append?"

    It is an expression that builds a list from a loop: `[f(x) for x in xs if cond]`. It is usually a little faster because it uses the special `LIST_APPEND` bytecode instead of looking up and calling `.append` on every round. Since 3.12 it is also inlined, so no hidden function call is made.

??? question "What is the difference between a list comprehension and a generator expression?"

    `[...]` builds the whole list in memory right away. `(...)` returns a lazy generator that produces one item at a time, uses almost no memory, and can be consumed only once.

??? question "Does a comprehension's loop variable leak into the outer scope?"

    No, not in Python 3. The loop variable is isolated. It leaked in Python 2's list comprehensions. A walrus (`:=`) target inside a comprehension, however, is bound in the enclosing scope.

??? question "What changed for comprehensions in Python 3.12?"

    PEP 709 inlined list, dict and set comprehensions: they no longer create a hidden function object each time, which makes them up to 2× faster. Tracebacks no longer show a separate comprehension frame. Generator expressions are not inlined.

??? question "In what order do nested `for` clauses run?"

    Left to right, outer to inner, exactly like nested `for` loops written top to bottom. `[n for row in matrix for n in row]` loops over rows first, then over the items in each row.

??? question "What is the difference between `if` at the end and `if ... else` at the start?"

    An `if` at the end is a filter that drops items. `a if cond else b` at the start is a conditional expression that picks a value for every item. A filter cannot have an `else`.

??? question "Why can't a comprehension in a class body see class variables?"

    A class body does not create an enclosing scope for nested code. Only the first iterable of the comprehension is evaluated in the class scope. Everything else runs in the comprehension's own scope, where class-level names are not visible.

??? question "When should you not use a comprehension?"

    When you only want side effects, when the logic needs several statements or `try`/`except`, or when nesting makes it hard to read. A clear loop beats a clever one-liner.

## 30-second revision

!!! abstract "Remember"

    - `[expr for x in it if cond]` builds a list. `{k: v ...}` and `{...}` build a dict and a set. `(...)` builds a lazy generator.
    - An `if` at the end filters. `a if c else b` at the start picks a value.
    - Nested `for` clauses run outer to inner, left to right.
    - Loop variables do not leak. Walrus targets do.
    - Since 3.12, list, dict and set comprehensions are inlined (PEP 709); generator expressions are not.
    - Do not use comprehensions for side effects or for complex logic.
