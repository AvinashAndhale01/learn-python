---
icon: lucide/repeat
description: "Python iterators and generators: the iterator protocol, yield and lazy evaluation, generator expressions, send() and yield from, and itertools basics."
---

# Iterators & Generators

**High**{ .pri .pri-high } · Python 3.14 · Docs: [Iterator types](https://docs.python.org/3.14/builtins/stdtypes.html#iterator-types) · [Yield expressions](https://docs.python.org/3.14/reference/expressions.html#yield-expressions) · [itertools](https://docs.python.org/3.14/library/itertools.html)
{ .page-meta }

## In one line

!!! success ""

    An **iterator** gives you one item at a time with `next()` and raises `StopIteration` when it runs out. A **generator** is a function with `yield` that builds an iterator for you. It pauses after each value and resumes later, so it uses very little memory.

## Simple explanation

- **Iterable**: anything you can loop over, such as a list, string, dict or file.
- **Iterator**: the object that walks through the items one at a time and remembers its position.
- **Generator**: a function that produces values one by one with `yield`.

**Analogy:** a book is an iterable. A bookmark is an iterator: it remembers your page and only moves forward. A generator is like a cook who makes the next dish only when you order it, instead of cooking everything in advance.

## How it works internally

A `for` loop only knows two calls. It calls `iter()` once, then calls `next()` again and again until `StopIteration`:

```python
words = ["hi", "there"]
iterator = iter(words)          # what `for word in words:` does first
while True:
    try:
        word = next(iterator)   # called once per loop round
    except StopIteration:       # "no more items" ends the loop
        break
    print(word)
```

```text title="Output"
hi
there
```

| Protocol | Methods it needs |
|---|---|
| Iterable | `__iter__()` returns an iterator |
| Iterator | `__next__()` returns the next item or raises `StopIteration`. `__iter__()` returns `self` |

A generator works by **pausing**:

1. Calling a generator function does **not** run its body. It returns a generator object.
2. Each `next()` runs the body up to the next `yield`, then pauses. The local variables and the current position are kept in the generator's **frame**, the object that stores a function's running state.
3. When the body ends, Python raises `StopIteration` and the loop stops.

```mermaid
sequenceDiagram
    participant L as for loop
    participant G as generator
    L->>G: next(gen)
    Note over G: runs until yield
    G-->>L: value 1 (paused)
    L->>G: next(gen)
    Note over G: resumes after yield
    G-->>L: value 2 (paused)
    L->>G: next(gen)
    G-->>L: StopIteration (loop ends)
```

## Key concepts

### Iterable vs iterator

A list is iterable, but it is not an iterator. `iter()` gives you an iterator over it. `next(it, default)` returns the default instead of raising `StopIteration`.

```python
numbers = [10, 20, 30]
it = iter(numbers)

print(next(it), next(it), next(it))
print(next(it, "done"))          # default instead of StopIteration

try:
    next(numbers)                # a list itself is not an iterator
except TypeError as error:
    print(f"TypeError: {error}")
```

```text title="Output"
10 20 30
done
TypeError: 'list' object is not an iterator
```

### Generator functions and `yield`

Calling a generator function only creates the generator. The body runs a little at a time, one `yield` per `next()`.

```python
def greetings():
    print("  [start]")
    yield "hello"
    print("  [resumed]")
    yield "world"

gen = greetings()                # nothing runs yet
print(next(gen))
print(next(gen))
print(next(gen, "no more"))
```

```text title="Output"
  [start]
hello
  [resumed]
world
no more
```

### Generator expressions save memory

A **generator expression** is like a list comprehension, but with `()` instead of `[]`. It builds nothing up front.

```python
import sys

squares_list = [n * n for n in range(1_000_000)]
squares_gen = (n * n for n in range(1_000_000))

print(f"list:      {sys.getsizeof(squares_list):>9,} bytes")
print(f"generator: {sys.getsizeof(squares_gen):>9,} bytes")
print(sum(squares_gen))          # same answer, one item at a time
```

```text title="Output"
list:      8,448,728 bytes
generator:       208 bytes
333332833333500000
```

### Making your own class iterable

The manual way is to write both `__iter__` and `__next__`. The easier way is to write `__iter__` as a generator. Each loop then gets a fresh generator, so the object can be looped many times.

```python
from collections.abc import Iterator

class Countdown:
    def __init__(self, start: int) -> None:
        self.start = start

    def __iter__(self) -> Iterator[int]:
        n = self.start
        while n > 0:
            yield n
            n -= 1

countdown = Countdown(3)
print(list(countdown))
print(list(countdown))           # works again: a new generator each time
```

```text title="Output"
[3, 2, 1]
[3, 2, 1]
```

### `send()`, `throw()` and `close()`

- `gen.send(value)`: resumes the generator and passes a value in. The paused `yield` expression returns that value.
- `gen.throw(exc)`: raises an exception inside the generator, at the paused `yield`.
- `gen.close()`: stops the generator early. Its `finally` blocks still run, which makes generators safe for resources such as connections.

```python
def stream_chunks():
    print("open connection")
    try:
        for i in range(1, 100):
            yield f"chunk-{i}"
    finally:
        print("close connection")

stream = stream_chunks()
print(next(stream))
stream.close()                   # stop early; cleanup still runs
```

```text title="Output"
open connection
chunk-1
close connection
```

### `yield from`

`yield from iterable` yields every item from another iterable or generator. It is shorter than writing a loop.

```python
from collections.abc import Iterator

def flatten(nested: list[list[int]]) -> Iterator[int]:
    for inner in nested:
        yield from inner         # same as: for x in inner: yield x

print(list(flatten([[1, 2], [3], [4, 5]])))
```

```text title="Output"
[1, 2, 3, 4, 5]
```

### `itertools` basics

The `itertools` module has fast, lazy tools for iterators. `islice()` slices an iterator, and `chain()` joins iterables. `batched()` groups items into tuples. It is new in 3.12, and 3.13 added `strict=True`.

```python
from itertools import batched, chain, count, islice

print(list(islice(count(1), 5)))           # first 5 of an endless counter
print(list(chain([1, 2], "ab")))           # join iterables
for batch in batched(["d1", "d2", "d3", "d4", "d5"], 2):
    print(batch)                           # e.g. 2 texts per embedding call
```

```text title="Output"
[1, 2, 3, 4, 5]
[1, 2, 'a', 'b']
('d1', 'd2')
('d3', 'd4')
('d5',)
```

## Real-world example

**Streaming an LLM answer sentence by sentence.** An LLM API streams its answer as small text pieces called **tokens**. A generator pipeline can turn those tokens into full sentences as they arrive, for example to send each sentence to text-to-speech. The LLM is mocked here, so no API key is needed.

```python
import time
from collections.abc import Iterable, Iterator

def fake_llm_stream(prompt: str) -> Iterator[str]:
    """Mock of an SDK streaming call: yields one token at a time."""
    answer = "Generators are lazy. They pause at each yield. That saves memory!"
    for word in answer.split():
        time.sleep(0.02)                     # simulate network delay
        yield word + " "

def sentences(tokens: Iterable[str]) -> Iterator[str]:
    """Group streamed tokens into complete sentences."""
    buffer = ""
    for token in tokens:
        buffer += token
        if buffer.rstrip().endswith((".", "!", "?")):
            yield buffer.strip()
            buffer = ""

stream = fake_llm_stream("Explain generators in 3 sentences")
for n, sentence in enumerate(sentences(stream), start=1):
    print(f"sentence {n}: {sentence}")
```

```text title="Output"
sentence 1: Generators are lazy.
sentence 2: They pause at each yield.
sentence 3: That saves memory!
```

- Sentence 1 is ready while the LLM is still generating the rest.
- Only the current sentence is held in memory.
- In async code, the same idea is an **async generator**, an `async def` function with `yield` that you loop over with `async for`. Topic 40 covers it.

## Common mistakes

### 1. Looping over the same generator twice

**❌ Wrong**: the second loop gets nothing. The generator is already used up.

```python
scores = (s for s in [70, 80, 90])
total = sum(scores)
count = sum(1 for _ in scores)   # already empty
print(total, count)
```

```text title="Output"
240 0
```

**✅ Correct**: use a list when you need more than one pass.

```python
scores = [70, 80, 90]
print(sum(scores) / len(scores))
```

```text title="Output"
80.0
```

### 2. Treating a generator like a list

**❌ Wrong**: generators have no length and no indexes.

```python
gen = (n * 2 for n in range(5))
try:
    print(len(gen))
except TypeError as error:
    print(f"TypeError: {error}")
```

```text title="Output"
TypeError: object of type 'generator' has no len()
```

**✅ Correct**: use `next()` for the first item and `islice()` for a slice.

```python
from itertools import islice

gen = (n * 2 for n in range(5))
print(next(gen))
print(list(islice(gen, 2)))
```

```text title="Output"
0
[2, 4]
```

### 3. Changing a list while looping over it

**❌ Wrong**: a list iterator only stores an index. Removing an item shifts the rest left, so the loop skips the next item.

```python
tokens = ["the", "the", "cat", "the", "sat"]
for token in tokens:
    if token == "the":
        tokens.remove(token)
print(tokens)
```

```text title="Output"
['cat', 'the', 'sat']
```

**✅ Correct**: build a new list instead.

```python
tokens = ["the", "the", "cat", "the", "sat"]
print([token for token in tokens if token != "the"])
```

```text title="Output"
['cat', 'sat']
```

## When to use it (and when not to)

| Use a generator when | Use a list when |
|---|---|
| Data is large or endless (big files, paginated APIs) | Data is small |
| You stream results (LLM tokens, file lines) | You need `len()`, indexing or slicing |
| You may stop early (take the first N) | You need to loop more than once |
| You chain processing steps | You need all results anyway (sorting) |

Generators are not always faster. Their real wins are **memory** and getting the **first item quickly**.

## Common questions

??? question "What is the difference between an iterable and an iterator?"

    An iterable has `__iter__()`, which returns an iterator. An iterator has `__next__()`, which returns the next item or raises `StopIteration`. A list is iterable but not an iterator.

??? question "How does a `for` loop work internally?"

    It calls `iter()` on the object once. Then it calls `next()` every round until `StopIteration` is raised, and the loop ends quietly.

??? question "How is a generator different from a normal function?"

    Calling a generator function does not run its body. It returns a generator object. Each `next()` runs up to the next `yield` and pauses there, keeping its local variables. A normal function runs to the end and loses its local state.

??? question "What is the difference between `yield` and `return`?"

    `return` ends the function and gives back one value. `yield` gives back a value and pauses, so the function can continue later.

??? question "Why use a generator instead of a list? Is it faster?"

    It saves memory. A generator holds one item at a time, so it works for huge or endless data. It is not always faster: for small data, a list comprehension is often a little faster.

??? question "Can you reuse a generator after it is exhausted?"

    No. Once it is finished, it stays empty. Call the generator function again to get a new one, or store the results in a list.

??? question "What do `send()`, `throw()` and `close()` do?"

    `send()` resumes the generator and passes a value in. `throw()` raises an exception inside it. `close()` stops it early, and its `finally` blocks still run.

??? question "Why does `StopIteration` inside a generator become `RuntimeError`?"

    Since Python 3.7 ([PEP 479](https://peps.python.org/pep-0479/)), Python makes this change on purpose. A stray `StopIteration` used to end the generator silently and hide bugs. To end a generator, use `return`.

## 30-second revision

!!! abstract "Remember"

    - **Iterable** has `__iter__()`. **Iterator** has `__next__()` and raises `StopIteration` at the end.
    - A `for` loop calls `iter()` once, then `next()` until `StopIteration`.
    - A function with `yield` is a generator. It pauses at each `yield` and keeps its local variables.
    - Generators are **lazy** and **single-use**: low memory, no `len()`, no indexing.
    - `yield from` delegates to another iterable. `close()` runs the `finally` cleanup.
    - Gen AI uses: streaming LLM tokens, reading big files, `itertools.batched` for embedding batches.
