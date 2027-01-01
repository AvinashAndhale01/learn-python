---
icon: lucide/list
description: "Python lists and tuples: dynamic arrays and their Big-O costs, slicing, packing and unpacking, sort() vs sorted() with keys, and NamedTuple."
---

# Lists & Tuples

**High**{ .pri .pri-high } · Python 3.14 · Docs: [Sequence types](https://docs.python.org/3.14/builtins/stdtypes.html#sequence-types-list-tuple-range) · [FAQ: how lists are implemented](https://docs.python.org/3.14/faq/design.html#how-are-lists-implemented-in-cpython) · [Sorting HOWTO](https://docs.python.org/3.14/howto/sorting.html)
{ .page-meta }

## In one line

!!! success ""

    A **list** is a mutable, growable sequence, implemented as a **dynamic array** of references. Appending is O(1) on average, but inserting at the front is O(n). A **tuple** is an immutable, fixed-size sequence. It is smaller, can be a dict key, and is used for records whose fields have fixed positions.

## Simple explanation

- **Sequence**: an ordered collection you can index by position (`items[0]`).
- **Dynamic array**: a block of memory with spare slots at the end, so it can grow without moving every time.
- **O(1) / O(n)**: "Big-O" notation. O(1) means the cost stays the same however big the list is, and O(n) means the cost grows with the number of items.
- **Amortized O(1)**: usually instant, sometimes slow (when the array must grow), but O(1) on average.

**Analogy:** a list is a row of numbered lockers with some empty ones reserved at the end. Adding to the end is instant. Adding at locker 0 means everyone moves down one, which is slow. A tuple is a printed form with fixed boxes (name, age, city). The boxes cannot be added to or changed.

## How it works internally

- A CPython list holds a **contiguous array of pointers** to objects, plus its length and its **capacity**. That is why `items[i]` is O(1).
- When the array is full, CPython allocates a bigger one with **extra room** (over-allocation), so the next few appends need no resize. This makes `append()` amortized O(1).
- Inserting or deleting at the front shifts every pointer, which is O(n).
- A tuple stores its pointers in one fixed block with no spare capacity, so it is smaller. A tuple of constants is even built once at compile time.

The size jumps only at certain lengths, because each resize leaves spare slots:

```python
import sys

items: list[int] = []
last = sys.getsizeof(items)
print(f"len 0: {last} bytes")
for i in range(20):
    items.append(i)
    size = sys.getsizeof(items)
    if size != last:                 # print only when the array grows
        print(f"len {len(items)}: {size} bytes")
        last = size
```

```text title="Output"
len 0: 56 bytes
len 1: 88 bytes
len 5: 120 bytes
len 9: 184 bytes
len 17: 248 bytes
```

| Operation | List cost |
|---|---|
| `x[i]`, `x[i] = v`, `len(x)`, `append(v)`, `pop()` | O(1) (append is amortized) |
| `insert(0, v)`, `pop(0)`, `del x[0]` | O(n) |
| `v in x`, `x.index(v)`, `x.count(v)` | O(n) |
| `x[a:b]` (slice) | O(k), where k is the slice length |
| `sort()` / `sorted()` | O(n log n) |

## Key concepts

### Slicing makes a shallow copy

`x[start:stop:step]` returns a **new** list. Changing the slice does not change the original. The items inside are still shared, though (see topic 3). Negative indexes count from the end.

```python
nums = [1, 2, 3, 4, 5]
middle = nums[1:4]
middle[0] = 99                   # only the copy changes
print(nums, middle)
print(nums[-2:], nums[::-1], nums[::2])
```

```text title="Output"
[1, 2, 3, 4, 5] [99, 3, 4]
[4, 5] [5, 4, 3, 2, 1] [1, 3, 5]
```

### Tuples: smaller and built at compile time

A tuple has no spare capacity, so it uses less memory. A tuple made only of constants is created once by the compiler and stored as a single constant (`LOAD_CONST`). A list must be built fresh every time the line runs.

```python
import dis
import sys

print(sys.getsizeof([1, 2, 3]), sys.getsizeof((1, 2, 3)))
dis.dis(compile("(1, 2, 3)", "<demo>", "eval"))
dis.dis(compile("[1, 2, 3]", "<demo>", "eval"))
```

```text title="Output"
88 72
  0           RESUME                   0

  1           LOAD_CONST               1 ((1, 2, 3))
              RETURN_VALUE
  0           RESUME                   0

  1           BUILD_LIST               0
              LOAD_CONST               1 ((1, 2, 3))
              LIST_EXTEND              1
              RETURN_VALUE
```

### Packing and unpacking

Commas create a tuple (**packing**). Assigning a sequence to several names splits it (**unpacking**). A starred name collects "the rest" into a list. This is how a function "returns several values": it returns one tuple.

```python
def min_max(values: list[int]) -> tuple[int, int]:
    return min(values), max(values)      # packs a tuple

low, high = min_max([4, 1, 9])           # unpacks it
first, *rest = [1, 2, 3, 4]
*init, last = "abcd"
print(low, high, first, rest, init, last)
```

```text title="Output"
1 9 1 [2, 3, 4] ['a', 'b', 'c'] d
```

### Sorting: `sort()`, `sorted()` and keys

`list.sort()` sorts in place and returns `None`. `sorted()` returns a new list from any iterable. A `key` function decides what to compare. Python's sort (Timsort) is **stable**: items with equal keys keep their original order, even with `reverse=True`.

```python
people = [("Sam", 30), ("Lee", 25), ("Ana", 30)]
print(sorted(people, key=lambda p: p[1]))              # by age; ties keep order
print(sorted(people, key=lambda p: (-p[1], p[0])))     # age desc, then name
```

```text title="Output"
[('Lee', 25), ('Sam', 30), ('Ana', 30)]
[('Ana', 30), ('Sam', 30), ('Lee', 25)]
```

### `NamedTuple`: tuples with field names

`typing.NamedTuple` creates a tuple subclass whose fields have names. It is still immutable, hashable and as small as a tuple, but `p.x` is far easier to read than `p[0]`.

```python
from typing import NamedTuple

class Point(NamedTuple):
    x: int
    y: int

p = Point(1, 2)
print(p, p.x, p[1])
print(p._replace(x=5), p._asdict())
```

```text title="Output"
Point(x=1, y=2) 1 2
Point(x=5, y=2) {'x': 1, 'y': 2}
```

## Real-world example

**Ranking search results in a RAG pipeline.** A vector search returns hits with a score. You sort them by score and keep the top k. A `NamedTuple` makes each hit readable, and the stable sort keeps the original order for equal scores.

```python
from typing import NamedTuple

class SearchHit(NamedTuple):
    doc_id: str
    score: float

hits = [
    SearchHit("faq-2", 0.82),
    SearchHit("guide-7", 0.91),
    SearchHit("faq-9", 0.82),
    SearchHit("blog-1", 0.40),
]
top_k = sorted(hits, key=lambda hit: hit.score, reverse=True)[:3]
for rank, (doc_id, score) in enumerate(top_k, start=1):
    print(f"{rank}. {doc_id} ({score:.2f})")
```

```text title="Output"
1. guide-7 (0.91)
2. faq-2 (0.82)
3. faq-9 (0.82)
```

- `faq-2` stays ahead of `faq-9`, because their scores are equal and the sort is stable.
- For a very large list where you only need the top few, `heapq.nlargest()` avoids sorting everything (topic 27).

## Common mistakes

### 1. Building a grid with `*`

**❌ Wrong**: `[[0] * 3] * 3` repeats a reference to the **same** inner list three times.

```python
grid = [[0] * 3] * 3
grid[0][0] = 1
print(grid)
```

```text title="Output"
[[1, 0, 0], [1, 0, 0], [1, 0, 0]]
```

**✅ Correct**: use a comprehension, so each row is a new list.

```python
grid = [[0] * 3 for _ in range(3)]
grid[0][0] = 1
print(grid)
```

```text title="Output"
[[1, 0, 0], [0, 0, 0], [0, 0, 0]]
```

### 2. Using a list as a queue

**❌ Wrong**: `pop(0)` shifts every remaining item, so draining a big list this way is O(n²).

```python
import time

queue = list(range(30_000))
start = time.perf_counter()
while queue:
    queue.pop(0)
print(f"list.pop(0):     {time.perf_counter() - start:.3f}s")
```

```text title="Output (varies)"
list.pop(0):     0.941s
```

**✅ Correct**: `collections.deque` adds and removes at both ends in O(1).

```python
import time
from collections import deque

queue = deque(range(30_000))
start = time.perf_counter()
while queue:
    queue.popleft()
print(f"deque.popleft(): {time.perf_counter() - start:.3f}s")
```

```text title="Output (varies)"
deque.popleft(): 0.002s
```

### 3. Forgetting the comma in a one-item tuple

**❌ Wrong**: brackets alone do not make a tuple. The **comma** does. So this loops over the characters of a string.

```python
models = ("small")
for model in models:
    print(model, end=" ")
print(type(models).__name__)
```

```text title="Output"
s m a l l str
```

**✅ Correct**: add a trailing comma.

```python
models = ("small",)
for model in models:
    print(model, end=" ")
print(type(models).__name__)
```

```text title="Output"
small tuple
```

## When to use it (and when not to)

| Use a list when | Use a tuple when |
|---|---|
| Items will be added, removed or changed | The data is fixed after creation |
| You hold many items of the same kind | Each position has its own meaning (a record) |
| You need to sort in place | You need a dict key or set member |
| The size is unknown in advance | You return several values from a function |

If you need fast adds and removes at **both** ends, use `collections.deque` instead of a list.

## Common questions

??? question "What is the difference between a list and a tuple?"

    A list is mutable and can grow. A tuple is immutable and fixed-size. Tuples are smaller, slightly faster to create, and hashable when their items are. Use lists for collections of similar items, and tuples for fixed records.

??? question "How is a list implemented in CPython?"

    As a dynamic array: a contiguous block of pointers to objects, with spare capacity at the end. Indexing is O(1). When the array fills up, CPython allocates a larger one with extra room, so `append()` is amortized O(1).

??? question "Why is `append()` O(1) but `insert(0, x)` O(n)?"

    `append()` writes into a spare slot at the end, and only occasionally resizes. `insert(0, x)` must shift every existing pointer one place to the right, so the cost grows with the length.

??? question "Why are tuples smaller and faster than lists?"

    A tuple has no spare capacity and no methods that resize it, so it uses less memory. A tuple of constants is built once at compile time and stored as a constant, while a list literal is built every time it runs.

??? question "Does slicing copy a list?"

    Yes. A slice creates a new list, which is a shallow copy. The new list holds references to the same objects. It costs O(k) time and memory for a slice of length k.

??? question "What sorting algorithm does Python use? Is it stable?"

    Timsort, a hybrid of merge sort and insertion sort that is fast on data that is already partly ordered. It is stable: items with equal keys keep their original order, even with `reverse=True`. Its cost is O(n log n).

??? question "What is the difference between sort() and sorted()?"

    `list.sort()` sorts the list in place and returns `None`. It exists only on lists. `sorted()` accepts any iterable and returns a new list, leaving the original unchanged.

??? question "When would you use a NamedTuple instead of a plain tuple?"

    When the fields have meanings. `hit.score` is clearer than `hit[1]`. A NamedTuple is still an immutable tuple, so it stays cheap and hashable. For mutable records with defaults and validation, use a dataclass or Pydantic (topics 22 and 32).

## 30-second revision

!!! abstract "Remember"

    - A list is a **dynamic array** of pointers. Indexing and `append()` are O(1); inserting or popping at the front is O(n).
    - Over-allocation leaves spare slots, which makes `append()` amortized O(1).
    - A tuple is immutable, smaller, hashable when its items are, and can be built at compile time.
    - A slice is a new, shallow copy. `x[::-1]` reverses.
    - The sort is Timsort: stable, O(n log n). `sort()` works in place, `sorted()` returns a new list.
    - Use a `deque` for queues, a comprehension for grids, and a trailing comma for one-item tuples.
