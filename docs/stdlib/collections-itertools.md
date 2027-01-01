---
icon: lucide/blocks
description: "Python collections, itertools, heapq and bisect: Counter, defaultdict, deque, ChainMap, priority queues, top-k and binary search on sorted data."
---

# collections, itertools, heapq & bisect

**Medium**{ .pri .pri-medium } · Python 3.14 · Docs: [collections](https://docs.python.org/3.14/library/collections.html) · [heapq](https://docs.python.org/3.14/library/heapq.html) · [bisect](https://docs.python.org/3.14/library/bisect.html) · [itertools](https://docs.python.org/3.14/library/itertools.html)
{ .page-meta }

## In one line

!!! success ""

    The standard library has specialized data structures for common jobs. `Counter` counts, `defaultdict` groups without `KeyError`, `deque` is a fast double-ended queue, and `ChainMap` layers dicts. `heapq` gives a priority queue and top-k in O(n log k). `bisect` does binary search on sorted lists. `itertools` offers fast, lazy building blocks for loops.

## Simple explanation

- **Counter**: a dict that counts things: `Counter(words).most_common(3)`.
- **defaultdict**: a dict that creates a default value for a missing key, such as an empty list.
- **deque** ("deck"): a queue with fast adds and removes at **both** ends, and an optional maximum length.
- **Heap**: a tree stored in a list where the smallest item is always at index 0. **Binary search**: find a position in a sorted list by halving the search range each step.

**Analogy:** these are specialized kitchen tools. You **can** do everything with a plain knife (list and dict), but a peeler (`Counter`), a sorting rack (`heapq`) and a measuring jug (`bisect`) do their one job faster, with fewer mistakes.

## How it works internally

| Tool | Built on | Key costs |
|---|---|---|
| `Counter`, `defaultdict` | `dict` subclasses. `defaultdict` fills a missing key in `__missing__` | Same as dict: O(1) average |
| `deque` | A doubly linked list of fixed-size blocks | Append or pop at either end: O(1). Indexing the middle: O(n) |
| `heapq` | Plain lists with the rule `heap[k] <= heap[2k+1]` and `heap[k] <= heap[2k+2]` | push/pop O(log n), `heapify` O(n), `nlargest(k)` O(n log k) |
| `bisect` | Binary search on a sorted list | Search O(log n). `insort` is O(n), because it shifts items |

A heap list is **not** sorted. Only `heap[0]` is guaranteed to be the smallest:

```python
import heapq

heap = [5, 1, 8, 3]
heapq.heapify(heap)
print(heap, "smallest:", heap[0])
print([heapq.heappop(heap) for _ in range(4)])   # pops come out in order
```

```text title="Output"
[1, 3, 8, 5] smallest: 1
[1, 3, 5, 8]
```

## Key concepts

### `Counter`: counting made easy

`Counter` counts hashable items. `most_common(n)` returns the top n, and a missing item counts as `0` (no `KeyError`). Counters also support `+` and `-`.

```python
from collections import Counter

words = "the cat and the hat and the bat".split()
counts = Counter(words)
print(counts.most_common(2))
print(counts["dog"], "dog" in counts)                # 0, but not added
print(counts + Counter(["cat"]))
```

```text title="Output"
[('the', 3), ('and', 2)]
0 False
Counter({'the': 3, 'cat': 2, 'and': 2, 'hat': 1, 'bat': 1})
```

### `defaultdict`: grouping without `KeyError`

`defaultdict(list)` creates an empty list the first time a key is used. It is the standard way to group items.

```python
from collections import defaultdict

chunks = [("faq", "c1"), ("guide", "c2"), ("faq", "c3")]
by_source: defaultdict[str, list[str]] = defaultdict(list)
for source, chunk_id in chunks:
    by_source[source].append(chunk_id)
print(dict(by_source))
```

```text title="Output"
{'faq': ['c1', 'c3'], 'guide': ['c2']}
```

### `deque`: fast at both ends, with an optional limit

`deque(maxlen=n)` keeps only the last n items. Old ones fall off automatically, which makes it a perfect sliding window. `appendleft()` and `popleft()` are O(1), unlike `list.insert(0)` and `list.pop(0)`.

```python
from collections import deque

window: deque[str] = deque(maxlen=3)
for message in ["m1", "m2", "m3", "m4", "m5"]:
    window.append(message)
print(window)
window.appendleft("m0")                              # m5 falls off the right
print(window)
```

```text title="Output"
deque(['m3', 'm4', 'm5'], maxlen=3)
deque(['m0', 'm3', 'm4'], maxlen=3)
```

### `heapq`: priority queues and top-k

`heappush` and `heappop` keep the smallest item first. `nlargest` and `nsmallest` find the top k without sorting everything. Since 3.14, `heapify_max()`, `heappush_max()` and `heappop_max()` support **max-heaps** directly.

```python
import heapq

scores = [0.42, 0.91, 0.13, 0.77, 0.88]
print(heapq.nlargest(2, scores), heapq.nsmallest(1, scores))

max_heap = [5, 1, 8, 3]
heapq.heapify_max(max_heap)                          # new in 3.14
print(heapq.heappop_max(max_heap), heapq.heappop_max(max_heap))
```

```text title="Output"
[0.91, 0.88] [0.13]
8 5
```

### `bisect`: binary search on sorted data

`bisect.bisect(sorted_list, x)` finds where `x` would go, in O(log n). It is great for mapping a number into ranges, such as grades or price tiers. A `key=` parameter was added in 3.10.

```python
import bisect

breakpoints = [60, 70, 80, 90]                       # must be sorted
grades = "FDCBA"
print([grades[bisect.bisect(breakpoints, score)] for score in [33, 77, 70, 90, 100]])

latencies = [12, 40, 95, 210]
bisect.insort(latencies, 60)                         # stays sorted
print(latencies)
```

```text title="Output"
['F', 'C', 'C', 'A', 'A']
[12, 40, 60, 95, 210]
```

### `itertools` highlights and `ChainMap`

- `groupby` groups **consecutive** equal keys. `pairwise` (3.10) gives overlapping pairs. `accumulate` gives running totals. `combinations` gives unordered pairs.
- `ChainMap` looks up keys in several dicts in order, which makes it ideal for layered config.

```python
from collections import ChainMap
from itertools import accumulate, combinations, pairwise

print(list(pairwise([10, 15, 30])), list(accumulate([1, 2, 3])))
print(list(combinations(["a", "b", "c"], 2)))

defaults = {"model": "small", "temperature": 0.7}
env = {"model": "large"}
cli = {"temperature": 0.0}
settings = ChainMap(cli, env, defaults)              # first match wins
print(settings["model"], settings["temperature"])
```

```text title="Output"
[(10, 15), (15, 30)] [1, 3, 6]
[('a', 'b'), ('a', 'c'), ('b', 'c')]
large 0.0
```

## Real-world example

**Hybrid search with Reciprocal Rank Fusion (RRF).** You get one ranking from a vector search and another from a keyword search. RRF gives each document `1 / (k + rank)` from every list it appears in. `defaultdict` adds up the scores, and `heapq.nlargest` picks the top results without a full sort.

```python
import heapq
from collections import defaultdict

def reciprocal_rank_fusion(rankings: list[list[str]], k: int = 60, top: int = 3) -> list[tuple[str, float]]:
    scores: defaultdict[str, float] = defaultdict(float)
    for ranking in rankings:
        for rank, doc_id in enumerate(ranking, start=1):
            scores[doc_id] += 1 / (k + rank)
    return heapq.nlargest(top, scores.items(), key=lambda item: item[1])

vector_hits = ["d3", "d1", "d7", "d2"]
keyword_hits = ["d1", "d9", "d3"]
for doc_id, score in reciprocal_rank_fusion([vector_hits, keyword_hits]):
    print(doc_id, round(score, 5))
```

```text title="Output"
d1 0.03252
d3 0.03227
d9 0.01613
```

- Documents found by **both** retrievers (`d1`, `d3`) rise to the top, which is the point of hybrid search.
- `nlargest(k)` costs O(n log k), much cheaper than sorting millions of candidates.

## Common mistakes

### 1. `groupby` on unsorted data

**❌ Wrong**: `groupby` only groups **consecutive** items, so the same key appears twice.

```python
from itertools import groupby

rows = [("faq", 1), ("guide", 2), ("faq", 3)]
print([(key, [n for _, n in group]) for key, group in groupby(rows, key=lambda r: r[0])])
```

```text title="Output"
[('faq', [1]), ('guide', [2]), ('faq', [3])]
```

**✅ Correct**: sort by the same key first (or use a `defaultdict(list)`).

```python
from itertools import groupby

rows = [("faq", 1), ("guide", 2), ("faq", 3)]
rows.sort(key=lambda r: r[0])
print([(key, [n for _, n in group]) for key, group in groupby(rows, key=lambda r: r[0])])
```

```text title="Output"
[('faq', [1, 3]), ('guide', [2])]
```

### 2. A priority queue with uncomparable items

**❌ Wrong**: when two priorities tie, `heapq` compares the **next** tuple items, and dicts cannot be compared.

```python
import heapq

queue: list = []
heapq.heappush(queue, (1, {"task": "summarize"}))
try:
    heapq.heappush(queue, (1, {"task": "embed"}))
except TypeError as error:
    print(f"TypeError: {error}")
```

```text title="Output"
TypeError: '<' not supported between instances of 'dict' and 'dict'
```

**✅ Correct**: add a tie-breaker counter between the priority and the payload. It also keeps first-in, first-out order for equal priorities.

```python
import heapq
from itertools import count

queue: list = []
order = count()
heapq.heappush(queue, (1, next(order), {"task": "summarize"}))
heapq.heappush(queue, (1, next(order), {"task": "embed"}))
print([heapq.heappop(queue)[2]["task"] for _ in range(2)])
```

```text title="Output"
['summarize', 'embed']
```

### 3. Reading a `defaultdict` with `[]`

**❌ Wrong**: just **reading** a missing key inserts it, so lookups quietly grow the dict.

```python
from collections import defaultdict

usage: defaultdict[str, int] = defaultdict(int)
if usage["unknown-user"] == 0:                     # inserts the key!
    pass
print(dict(usage))
```

```text title="Output"
{'unknown-user': 0}
```

**✅ Correct**: use `.get()` or `in` for read-only checks.

```python
from collections import defaultdict

usage: defaultdict[str, int] = defaultdict(int)
if usage.get("unknown-user", 0) == 0:
    pass
print(dict(usage))
```

```text title="Output"
{}
```

## When to use it (and when not to)

| Need | Use |
|---|---|
| Count things, find the most common | `Counter` |
| Group items by a key | `defaultdict(list)` |
| A queue, or the last N items (chat memory, sliding window) | `deque` / `deque(maxlen=n)` |
| A priority queue, or top-k from many items | `heapq` (`nlargest`/`nsmallest`) |
| Lookups or insertions in sorted data, numeric ranges | `bisect` |
| Layered config (CLI over env over defaults) | `ChainMap` |
| Fast lazy loop helpers | `itertools` |

If you need a full sort anyway, just use `sorted()`. If you need many middle insertions into huge sorted data, consider a dedicated library, because `insort` is O(n).

## Common questions

??? question "When would you use Counter?"

    To count hashable items: word or token frequencies, label distributions, error types. `most_common(n)` returns the top n, missing keys count as 0, and Counters support `+`, `-`, `&` and `|`.

??? question "defaultdict vs dict.get() and setdefault(): which should you use?"

    `defaultdict(factory)` automatically creates a value on first access, which is cleanest for grouping and counting. `dict.get(k, default)` reads without inserting. `setdefault()` inserts in a single call, but builds the default object even when the key exists.

??? question "Why use deque instead of a list for a queue?"

    A deque is a doubly linked list of blocks, so appending and popping at **both** ends is O(1). A list's `pop(0)` and `insert(0, x)` are O(n), because they shift every item. `deque(maxlen=n)` also gives an automatic sliding window.

??? question "How does heapq work, and what does it cost?"

    It keeps a plain list as a binary min-heap: each parent is at most its children, so `heap[0]` is the smallest. `heappush` and `heappop` are O(log n), and `heapify` is O(n). For a max-heap, 3.14 adds `heapify_max()` and related functions. Before that, people negated the numbers.

??? question "How do you get the top k items out of a million efficiently?"

    `heapq.nlargest(k, items, key=...)` keeps a heap of size k, which is O(n log k). That is much faster than sorting all n items (O(n log n)) when k is small.

??? question "What does bisect do, and what does it cost?"

    It binary-searches a **sorted** list for an insertion point, in O(log n). `insort` also inserts, but that is O(n), because the list must shift. It is typical for range lookups, such as grades or tiers, and for keeping a small list sorted.

??? question "Why does itertools.groupby need sorted input?"

    It groups only **consecutive** items with equal keys, streaming without remembering earlier groups. Unsorted input splits one logical group into several. Sort by the same key first, or use a `defaultdict(list)`.

??? question "What is ChainMap used for?"

    It is a view over several dicts that searches them in order and returns the first match. It suits layered configuration (CLI arguments over environment over defaults) and nested scopes, without copying or merging the dicts.

## 30-second revision

!!! abstract "Remember"

    - `Counter` counts (`most_common`), `defaultdict` groups, and `ChainMap` layers dicts.
    - `deque`: O(1) at both ends, and `maxlen` gives a sliding window. Use it instead of `list.pop(0)`.
    - `heapq` is a min-heap on a list: push/pop O(log n), top-k with `nlargest` in O(n log k). Max-heap helpers are new in 3.14.
    - `bisect` is O(log n) search in sorted lists (`insort` is O(n)). It has `key=` since 3.10.
    - `groupby` needs sorted input. `pairwise` (3.10), `accumulate`, `combinations`, `batched` (3.12).
    - Heap tuples need a tie-breaker. Read a `defaultdict` with `.get()`.
