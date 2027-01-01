---
icon: lucide/book-key
description: "Python dicts and sets as hash tables: O(1) lookups, insertion order, get() and setdefault(), merging dicts, dict views, set operations and custom keys."
---

# Dictionaries & Sets

**High**{ .pri .pri-high } · Python 3.14 · Docs: [Mapping type dict](https://docs.python.org/3.14/builtins/stdtypes.html#mapping-types-dict) · [Set types](https://docs.python.org/3.14/builtins/stdtypes.html#set-types-set-frozenset) · [`__hash__`](https://docs.python.org/3.14/reference/datamodel.html#object.__hash__)
{ .page-meta }

## In one line

!!! success ""

    A `dict` is a **hash table** that maps keys to values, with O(1) average lookup. It keeps insertion order (guaranteed since 3.7). A `set` is a hash table of keys only, used for fast membership tests and for removing duplicates. Keys must be **hashable**: equal keys must have equal hashes, and the hash must never change.

## Simple explanation

- **Hash**: a number computed from a value by `hash()`. Python uses it to decide where to store the item.
- **Hashable**: an object whose hash never changes, such as an int, str or tuple of hashables. Only hashable objects can be dict keys or set members.
- **Collision**: two different keys that land on the same slot. Python then tries other slots.
- **Hash table**: an array where each item's position comes from its hash, so it can be found in one step instead of by searching.

**Analogy:** a library where every book's shelf number is computed from its title. To find a book, you compute the shelf number and walk straight there, with no need to scan every shelf. That is O(1). If the shelf is taken by a different book (a collision), you follow a fixed rule to the next shelf to try.

## How it works internally

- Since 3.6, CPython uses a **compact dict** with two arrays. A small **index table** holds the hash slots, and a dense **entries** array holds `(hash, key, value)` in insertion order. This made dicts 20–25% smaller and is why they keep insertion order. Since 3.7, that order is part of the language rules.
- **Lookup**: compute `hash(key)`, pick a slot, and compare the stored hash and then the key with `==`. On a collision, CPython probes other slots (**open addressing**).
- When the table gets about two-thirds full, CPython builds a bigger one and re-inserts everything. That is why adding is **amortized** O(1).
- A set uses the same hashing idea, but it stores only keys.

```mermaid
flowchart LR
    K["key"] --> H["hash(key)"]
    H --> S["slot = hash & mask"]
    S --> C{"slot holds an equal key?"}
    C -- yes --> F["found: O(1)"]
    C -- "different key" --> P["probe the next slot"]
    P --> C
    C -- empty --> M["missing: KeyError"]
```

Equal values must have equal hashes. That is why `1`, `1.0` and `True` all count as the **same** key:

```python
print(hash(1) == hash(1.0) == hash(True))
print({1: "int", 1.0: "float", True: "bool"})   # one key, last value wins
print(hash(42), hash(-1))                      # -1 is reserved inside CPython
```

```text title="Output"
True
{1: 'bool'}
42 -2
```

## Key concepts

### Insertion order and equality

Dicts remember insertion order, but two dicts are equal when they have the same key-value pairs, in any order. `OrderedDict` still exists for when the order itself must count in comparisons.

```python
from collections import OrderedDict

config = {"model": "small", "temperature": 0.2}
config["top_p"] = 0.9                     # new keys go to the end
print(list(config))
print({"a": 1, "b": 2} == {"b": 2, "a": 1})
print(OrderedDict(a=1, b=2) == OrderedDict(b=2, a=1))
```

```text title="Output"
['model', 'temperature', 'top_p']
True
False
```

### Safe access: `get()`, `in` and `setdefault()`

`d[key]` raises `KeyError` if the key is missing. `d.get(key, default)` returns the default instead. `key in d` is an O(1) check. `setdefault()` inserts a default only if the key is missing.

```python
usage = {"alice": 3}
print(usage.get("bob", 0))
print("alice" in usage)
usage.setdefault("bob", 0)
usage["bob"] += 1
print(usage)
```

```text title="Output"
0
True
{'alice': 3, 'bob': 1}
```

### Merging dicts

`a | b` (3.9+) returns a new merged dict, and `a |= b` updates `a` in place. When both have the same key, the right side wins. `{**a, **b}` does the same and works on older versions too.

```python
defaults = {"model": "small", "temperature": 0.7}
overrides = {"temperature": 0.2}
print(defaults | overrides)
print({**defaults, **overrides})
```

```text title="Output"
{'model': 'small', 'temperature': 0.2}
{'model': 'small', 'temperature': 0.2}
```

### Dict views

`keys()`, `values()` and `items()` return **views**, not copies. A view always shows the dict's current contents. Key views and item views also support set operations.

```python
prices = {"input": 0.15, "output": 0.60}
keys = prices.keys()
prices["cached"] = 0.05                   # the view sees the new key
print(keys)
print(keys & {"output", "batch"})         # set operations on keys
```

```text title="Output"
dict_keys(['input', 'output', 'cached'])
{'output'}
```

### Sets and set operations

A set stores unique, hashable items with O(1) membership tests. It supports union `|`, intersection `&`, difference `-` and symmetric difference `^`. A `frozenset` is an immutable set, so it is hashable and can itself be a dict key or set member.

```python
python_devs = {1, 2, 3, 4}
ai_devs = {3, 4, 5}
print(python_devs & ai_devs)              # in both
print(python_devs - ai_devs)              # only Python
print(python_devs ^ ai_devs)              # in exactly one
print(frozenset({1, 2}) in {frozenset({1, 2})})
```

```text title="Output"
{3, 4}
{1, 2}
{1, 2, 5}
True
```

### Custom objects as keys

If a class defines `__eq__` but not `__hash__`, Python sets `__hash__` to `None`, and instances become unhashable. To use them as keys, define `__hash__` from the same fields that `__eq__` compares. A frozen dataclass does this for you (topic 22).

```python
class Doc:
    def __init__(self, doc_id: str) -> None:
        self.doc_id = doc_id

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Doc) and other.doc_id == self.doc_id

print(Doc.__hash__)
try:
    {Doc("a")}
except TypeError as error:
    print(f"TypeError: {error}")
```

```text title="Output"
None
TypeError: cannot use 'Doc' as a set element (unhashable type: 'Doc')
```

## Real-world example

**Removing duplicate chunks in multi-query RAG.** When you search with several rewrites of one question, the same document comes back more than once, with different scores. A dict keyed by document ID keeps the best score for each, in O(1) per hit, and keeps first-seen order.

```python
hits = [
    ("doc-3", 0.71), ("doc-1", 0.92), ("doc-3", 0.88),
    ("doc-2", 0.65), ("doc-1", 0.80),
]

best: dict[str, float] = {}
for doc_id, score in hits:
    if score > best.get(doc_id, float("-inf")):
        best[doc_id] = score

print(best)
print(sorted(best.items(), key=lambda item: item[1], reverse=True))
```

```text title="Output"
{'doc-3': 0.88, 'doc-1': 0.92, 'doc-2': 0.65}
[('doc-1', 0.92), ('doc-3', 0.88), ('doc-2', 0.65)]
```

- Each `get()` and assignment is O(1), so this scales to thousands of hits.
- Searching a list of seen IDs instead would be O(n) per hit, which is O(n²) in total.

## Common mistakes

### 1. Reading a key that may be missing with `d[key]`

**❌ Wrong**: an optional field that is missing crashes the request.

```python
response = {"text": "Hi!"}
try:
    print(response["usage"])
except KeyError as error:
    print(f"KeyError: {error}")
```

```text title="Output"
KeyError: 'usage'
```

**✅ Correct**: use `.get()` with a default for optional keys.

```python
response = {"text": "Hi!"}
print(response.get("usage", {}))
```

```text title="Output"
{}
```

### 2. Relying on the order of a set

**❌ Wrong**: string hashes are **salted** with a random value in each process, to protect against hash-flooding attacks. So the order of a set of strings changes between runs. Here, two runs with different seeds print different orders:

```python
import os
import subprocess
import sys

code = 'print(list({"apple", "banana", "cherry", "date"}))'
for seed in ["1", "2"]:
    env = {**os.environ, "PYTHONHASHSEED": seed}
    result = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True)
    print(f"seed {seed}: {result.stdout.strip()}")
```

```text title="Output"
seed 1: ['cherry', 'date', 'apple', 'banana']
seed 2: ['apple', 'banana', 'date', 'cherry']
```

**✅ Correct**: use `dict.fromkeys()` to remove duplicates while keeping the order, or `sorted()` when you need a fixed order.

```python
tags = ["llm", "rag", "llm", "agents", "rag"]
print(list(dict.fromkeys(tags)))          # unique, first-seen order
print(sorted(set(tags)))                  # unique, sorted
```

```text title="Output"
['llm', 'rag', 'agents']
['agents', 'llm', 'rag']
```

### 3. Checking membership in a list inside a loop

**❌ Wrong**: `word in some_list` scans the list, which is O(n), and it runs for every word.

```python
import time

stopwords = [f"word{i}" for i in range(5_000)]
tokens = [f"word{i}" for i in range(0, 10_000, 2)]
start = time.perf_counter()
kept = [t for t in tokens if t not in stopwords]
print(f"list: {time.perf_counter() - start:.3f}s, kept {len(kept)}")
```

```text title="Output (varies)"
list: 0.146s, kept 2500
```

**✅ Correct**: convert it to a set once. Each check is then O(1).

```python
import time

stopwords = {f"word{i}" for i in range(5_000)}
tokens = [f"word{i}" for i in range(0, 10_000, 2)]
start = time.perf_counter()
kept = [t for t in tokens if t not in stopwords]
print(f"set:  {time.perf_counter() - start:.3f}s, kept {len(kept)}")
```

```text title="Output (varies)"
set:  0.000s, kept 2500
```

## When to use it (and when not to)

| Use a dict when | Use a set when |
|---|---|
| You map keys to values (ID → record, word → count) | You only need to know whether an item is present |
| You look things up by key many times | You need to remove duplicates |
| You need fast lookup **and** insertion order | You need union, intersection or difference |

Use a list instead when you need duplicates, positions, or items that are not hashable. Python 3.15 adds a built-in immutable `frozendict` ([PEP 814](https://peps.python.org/pep-0814/)).

## Common questions

??? question "How is a dict implemented in CPython?"

    As a hash table. Since 3.6 it is a compact dict: a small index table of hash slots, plus a dense entries array of `(hash, key, value)` in insertion order. Lookups use the key's hash to find a slot, handle collisions by probing other slots, and resize when the table is about two-thirds full.

??? question "What is the time complexity of a dict lookup?"

    O(1) on average for lookup, insert and delete. The worst case is O(n), when many keys collide, but good hash functions and string hash randomization make that very unlikely.

??? question "Are dicts ordered?"

    Yes. They keep insertion order. CPython 3.6 did this as an implementation detail, and Python 3.7 made it part of the language. Equality still ignores order. Sets are **not** ordered.

??? question "What can be a dict key, and why?"

    Any hashable object: one whose hash never changes and that defines equality consistently. Immutable built-ins (int, str, tuple of hashables, frozenset) qualify. Lists, dicts and sets do not, because a changed key would sit in the wrong slot and never be found.

??? question "What happens when two keys have the same hash?"

    That is a collision. Python probes other slots until it finds the matching key or an empty slot. It compares the stored hash first, then the key with `==`, so different keys with the same hash still work, just a little slower.

??? question "Why does `{1: 'a', True: 'b'}` have only one key?"

    Because `1 == True` and `hash(1) == hash(True)`, so they are the same key. The first key object is kept, and its value is overwritten. The same happens with `1.0`.

??? question "What is the difference between a set and a frozenset?"

    A set is mutable, so you can add and remove items, but it is unhashable. A frozenset is immutable and hashable, so it can be a dict key or an item inside another set.

??? question "Why does a set of strings print in a different order on each run?"

    String hashes are salted with a random value per process (hash randomization) to prevent hash-flooding denial-of-service attacks. The hashes change between runs, so the set's iteration order changes too. You can fix it for testing with `PYTHONHASHSEED`.

## 30-second revision

!!! abstract "Remember"

    - dict and set are **hash tables**: O(1) average lookup, insert and delete.
    - Dicts keep insertion order (a language guarantee since 3.7). Sets have no order.
    - Keys must be **hashable**, and equal objects must have equal hashes. `1`, `1.0` and `True` are the same key.
    - Use `.get()`, `in` and `setdefault()` for missing keys. Merge with `a | b` (3.9+).
    - Defining `__eq__` without `__hash__` makes a class unhashable.
    - Use a set for membership tests and removing duplicates, and `dict.fromkeys()` to remove duplicates while keeping order.
