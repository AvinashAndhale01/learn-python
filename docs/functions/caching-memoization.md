---
icon: lucide/database-zap
description: "Caching and memoization in Python: functools.cache and lru_cache, hashable argument keys, cached_property, and a simple time-based (TTL) cache."
---

# Caching & Memoization

**Medium**{ .pri .pri-medium } · Python 3.14 · Docs: [functools.lru_cache](https://docs.python.org/3.14/library/functools.html#functools.lru_cache) · [functools.cached_property](https://docs.python.org/3.14/library/functools.html#functools.cached_property) · [FAQ: caching method calls](https://docs.python.org/3.14/faq/programming.html#how-do-i-cache-method-calls)
{ .page-meta }

## In one line

!!! success ""

    **Memoization** means storing a function's result for each input, so a repeated call returns the stored answer instantly. `@functools.cache` and `@lru_cache(maxsize=N)` do this with a dict keyed by the (hashable) arguments, and `lru_cache` evicts the **least recently used** entry when it is full. `@cached_property` computes a value once per object.

## Simple explanation

- **Cache**: a fast store of results you have already computed or fetched.
- **Cache hit / miss**: the answer was in the cache, or it had to be computed.
- **LRU (Least Recently Used)**: when the cache is full, drop the entry that has not been used for the longest time.
- **TTL (Time To Live)**: how long a cached entry stays valid before it must be fetched again.

**Analogy:** a student solving homework writes each answer on a sticky note. When the same question appears again, they read the note instead of solving it again. With limited space on the desk (`maxsize`), they throw away the note they have not looked at for the longest time (LRU).

## How it works internally

- `lru_cache` builds a **key** from the positional and keyword arguments, and looks it up in a **dict**. Every argument must therefore be **hashable**.
- It also keeps entries in a **doubly linked list** in order of use. A hit moves the entry to the front. When `maxsize` is exceeded, the entry at the back is evicted. Both operations are O(1).
- `@cache` (3.9+) is `lru_cache(maxsize=None)`: no eviction, just a dict, so it is slightly faster but can grow forever.
- The cache's data structure is thread-safe, but two threads can still both run the function for the same key at the same moment.

```mermaid
flowchart LR
    C["call f(args)"] --> K["key = args + kwargs"]
    K --> Q{"key in cache?"}
    Q -- hit --> R["move to front, return stored result"]
    Q -- miss --> F["run f, store result"]
    F --> E{"over maxsize?"}
    E -- yes --> D["evict least recently used"]
    E -- no --> RET["return result"]
    D --> RET
```

```python
from functools import lru_cache

@lru_cache(maxsize=2)
def square(x: int) -> int:
    print(f"  computing {x}")
    return x * x

for x in [1, 2, 1, 3, 2]:        # 3 evicts 2, which was used least recently
    square(x)
print(square.cache_info())
```

```text title="Output"
  computing 1
  computing 2
  computing 3
  computing 2
CacheInfo(hits=1, misses=4, maxsize=2, currsize=2)
```

## Key concepts

### `@cache` for pure recursive functions

A recursive function that repeats sub-problems, like Fibonacci, goes from exponential time to linear time with a cache. `cache_info()` shows hits and misses.

```python
from functools import cache

@cache
def fib(n: int) -> int:
    return n if n < 2 else fib(n - 1) + fib(n - 2)

print(fib(80))
print(fib.cache_info())
```

```text title="Output"
23416728348467685
CacheInfo(hits=78, misses=81, maxsize=None, currsize=81)
```

### Keys: hashable arguments, keyword order

Arguments become part of a dict key, so lists and dicts are rejected. Keyword arguments in a different order can also create **separate** entries.

```python
from functools import cache

@cache
def add(a: int, b: int) -> int:
    return a + b

add(a=1, b=2)
add(b=2, a=1)                    # same values, different order
print(add.cache_info())
try:
    add([1], [2])
except TypeError as error:
    print(f"TypeError: {error}")
```

```text title="Output"
CacheInfo(hits=0, misses=2, maxsize=None, currsize=2)
TypeError: unhashable type: 'list'
```

### `@cached_property`: compute once per object

`cached_property` (3.8+) runs the method the first time you read the attribute, then stores the result in the instance's `__dict__`. Later reads are plain attribute lookups. Delete the attribute to recompute it. Since 3.12 it no longer uses an internal lock, so two threads may compute the value at the same time.

```python
from functools import cached_property

class Document:
    def __init__(self, text: str) -> None:
        self.text = text

    @cached_property
    def word_count(self) -> int:
        print("  counting words...")
        return len(self.text.split())

doc = Document("generators are lazy and memory friendly")
print(doc.word_count, doc.word_count)          # computed only once
print("word_count" in vars(doc))               # stored on the instance
```

```text title="Output"
  counting words...
6 6
True
```

### A simple TTL cache

`lru_cache` never expires entries, so it is wrong for data that changes, such as API responses or prices. A small dict that stores a timestamp with each value adds a **time to live**.

```python
import time

class TTLCache:
    def __init__(self, ttl_seconds: float) -> None:
        self.ttl = ttl_seconds
        self.store: dict[str, tuple[float, str]] = {}

    def get(self, key: str) -> str | None:
        item = self.store.get(key)
        if item is None or time.monotonic() - item[0] > self.ttl:
            return None                           # missing or expired
        return item[1]

    def set(self, key: str, value: str) -> None:
        self.store[key] = (time.monotonic(), value)

cache = TTLCache(ttl_seconds=0.05)
cache.set("weather:pune", "sunny")
print(cache.get("weather:pune"))
time.sleep(0.06)
print(cache.get("weather:pune"))                  # expired
```

```text title="Output"
sunny
None
```

## Real-world example

**An embedding cache keyed by a stable hash.** Embedding the same text twice wastes money and time. Normalize the text, include the model name, and hash both with **SHA-256**. Unlike `hash()`, SHA-256 gives the same key in every process (topic 7), so the cache can live in Redis or on disk.

```python
import hashlib
from collections.abc import Callable

class EmbeddingCache:
    def __init__(self, embed_fn: Callable[[str], list[float]], model: str) -> None:
        self.embed_fn = embed_fn
        self.model = model
        self.store: dict[str, list[float]] = {}
        self.hits = self.misses = 0

    def key(self, text: str) -> str:
        normalized = " ".join(text.split()).lower()     # same meaning, same key
        return hashlib.sha256(f"{self.model}:{normalized}".encode()).hexdigest()

    def embed(self, text: str) -> list[float]:
        key = self.key(text)
        if key in self.store:
            self.hits += 1
        else:
            self.misses += 1
            self.store[key] = self.embed_fn(text)       # the paid API call
        return self.store[key]

def fake_embed(text: str) -> list[float]:               # mock of an embedding API
    return [len(text) / 10, text.count(" ") / 10]

cache = EmbeddingCache(fake_embed, model="embed-small")
for text in ["What is RAG?", "what is   RAG?", "Define LLM", "What is RAG?"]:
    cache.embed(text)
print(f"hits={cache.hits} misses={cache.misses} stored={len(cache.store)}")
print(cache.key("What is RAG?")[:16])
```

```text title="Output"
hits=2 misses=2 stored=2
988cbe15f85510c4
```

- Include **everything that changes the output** in the key: the model name, and also parameters such as dimensions.
- For LLM completions, cache only deterministic requests (`temperature=0`), and add a TTL when the underlying data can change.

## Common mistakes

### 1. Using `lru_cache` on methods

**❌ Wrong**: `self` becomes part of the cache key, so the class-level cache keeps every instance alive. That is a memory leak.

```python
import gc
import weakref
from functools import lru_cache

class Model:
    def __init__(self, name: str) -> None:
        self.name = name

    @lru_cache(maxsize=None)
    def describe(self) -> str:
        return f"model {self.name}"

model = Model("small")
ref = weakref.ref(model)
model.describe()
del model
gc.collect()
print("still alive:", ref() is not None)
```

```text title="Output"
still alive: True
```

**✅ Correct**: for values computed once per object, use `cached_property`, which stores the value on the instance and holds no extra reference.

```python
import gc
import weakref
from functools import cached_property

class Model:
    def __init__(self, name: str) -> None:
        self.name = name

    @cached_property
    def description(self) -> str:
        return f"model {self.name}"

model = Model("small")
ref = weakref.ref(model)
model.description
del model
gc.collect()
print("still alive:", ref() is not None)
```

```text title="Output"
still alive: False
```

### 2. Returning a mutable object from a cached function

**❌ Wrong**: every caller gets the **same** cached list. One caller's change corrupts it for everyone.

```python
from functools import cache

@cache
def stopwords() -> list[str]:
    return ["a", "the"]

stopwords().append("python")     # one caller mutates the cached list
print(stopwords())
```

```text title="Output"
['a', 'the', 'python']
```

**✅ Correct**: return an immutable type (a tuple or frozenset), or a copy.

```python
from functools import cache

@cache
def stopwords() -> frozenset[str]:
    return frozenset({"a", "the"})

print(sorted(stopwords()))
```

```text title="Output"
['a', 'the']
```

### 3. Passing unhashable arguments

**❌ Wrong**: lists and dicts cannot be part of a cache key.

```python
from functools import cache

@cache
def total_tokens(counts: list[int]) -> int:
    return sum(counts)

try:
    total_tokens([10, 20])
except TypeError as error:
    print(f"TypeError: {error}")
```

```text title="Output"
TypeError: unhashable type: 'list'
```

**✅ Correct**: convert the arguments to hashable types, such as a tuple, at the call site.

```python
from functools import cache

@cache
def total_tokens(counts: tuple[int, ...]) -> int:
    return sum(counts)

print(total_tokens((10, 20)), total_tokens.cache_info().misses)
```

```text title="Output"
30 1
```

## When to use it (and when not to)

| Use caching when | Avoid it when |
|---|---|
| The function is **pure**: same input, same output, no side effects | The result depends on time, randomness or external state (unless you add a TTL) |
| Calls are expensive (API calls, embeddings, heavy math) and repeat | Inputs rarely repeat. The cache only costs memory |
| Arguments are small and hashable | The results are huge (memory) or mutable (shared-state bugs) |

Use `@cache` for small pure helpers, `lru_cache(maxsize=N)` when memory must stay bounded, `cached_property` for per-object values, and an external store such as Redis for caches shared across processes.

## Common questions

??? question "What is memoization?"

    Caching a function's return value for each set of arguments, so repeated calls with the same arguments return instantly. It turns repeated sub-problems, like recursive Fibonacci, from exponential to linear time.

??? question "What is the difference between `@cache` and `@lru_cache`?"

    `@cache` (3.9+) is `lru_cache(maxsize=None)`: it never evicts anything, so it is simpler and slightly faster, but it can grow without limit. `lru_cache(maxsize=N)` keeps at most N entries and evicts the least recently used one. Its default `maxsize` is 128.

??? question "How does lru_cache work internally?"

    It builds a key from the arguments and stores results in a dict. It also keeps a doubly linked list in usage order, so it can move an entry to the front on a hit and evict from the back when full. Both are O(1). The C implementation is thread-safe for its own data structure.

??? question "Why must the arguments be hashable?"

    Because they form the dict key. Mutable objects such as lists and dicts are unhashable: if they changed after being stored, the cache could return wrong results. Convert them to tuples or frozensets first.

??? question "What is cached_property, and how is it different from property?"

    `@property` runs its method on every access. `@cached_property` runs it once and stores the result in the instance's `__dict__`, so later reads skip the method. It suits expensive values that do not change during the object's life.

??? question "Why is lru_cache on a method a problem?"

    The cache lives on the class and stores `self` in its keys, so it keeps every instance alive as long as the cache exists. That is a memory leak. Use `cached_property`, a per-instance cache, or a module-level function with explicit arguments.

??? question "Is lru_cache thread-safe?"

    Its internal data structure stays consistent across threads. But the wrapped function may run more than once for the same key, if two threads miss at the same moment. For expensive calls that must not repeat, add a lock.

??? question "How would you cache LLM or embedding responses across processes?"

    Build a deterministic key from a stable hash (such as SHA-256, never `hash()`) of the normalized input plus the model and parameters. Store the results in a shared store such as Redis or a database, with a TTL where data can change. Cache only deterministic requests.

## 30-second revision

!!! abstract "Remember"

    - Memoization: store results per input. `@cache` is unbounded, `@lru_cache(maxsize=N)` evicts the least recently used.
    - Internally: a dict plus a linked list, so lookup, update and eviction are O(1). Arguments must be hashable.
    - Keyword order can create separate entries. `cache_info()` shows hits and misses.
    - `@cached_property` computes once per instance and stores the result in `__dict__`.
    - Do not use `lru_cache` on methods (memory leak). Do not cache mutable results or time-dependent data without a TTL.
    - For cross-process caches, use stable hashes (SHA-256) plus an external store.
