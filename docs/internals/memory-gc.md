---
icon: lucide/memory-stick
description: "Python memory management: reference counting, the cyclic garbage collector, weak references, and finding memory leaks with tracemalloc."
---

# Memory Management & Garbage Collection

**High**{ .pri .pri-high } · Python 3.14 · Docs: [gc](https://docs.python.org/3.14/library/gc.html) · [weakref](https://docs.python.org/3.14/library/weakref.html) · [tracemalloc](https://docs.python.org/3.14/library/tracemalloc.html) · [pymalloc](https://docs.python.org/3.14/c-api/memory.html#pymalloc)
{ .page-meta }

## In one line

!!! success ""

    CPython frees most objects through **reference counting**: when the last reference to an object disappears, it is freed **immediately**. A separate **cyclic garbage collector** finds groups of objects that only reference each other (cycles), which reference counting cannot free. Small objects come from Python's own allocator, **pymalloc**, so freed memory is often reused rather than returned to the operating system.

## Simple explanation

- **Reference count**: how many names, containers or other objects currently point to an object.
- **Garbage**: objects that nothing can reach any more.
- **Reference cycle**: objects that point at each other, like A → B → A. Their counts never reach zero on their own.
- **Weak reference**: a pointer that does **not** keep the object alive.

**Analogy:** every object is a balloon, and each reference is a person holding its string. When the last person lets go, the balloon floats away immediately (reference counting). Two balloons whose strings are tied **to each other** never float away by themselves, so a cleaner walks around now and then, finds such tangles that nobody is holding, and cuts them loose (the cyclic GC).

## How it works internally

- Every object has a reference count. Assigning a name, putting it in a list or passing it as an argument increases the count, and removing them decreases it. At **zero**, CPython destroys the object right away. Since 3.12, some core objects (`None`, small ints) are **immortal** and never counted down (topic 2).
- The **cyclic GC** only tracks **container** objects, those that can hold references (lists, dicts, class instances). It finds groups that are referenced only from inside themselves, and frees them. It runs automatically when allocations pass a threshold, or when you call `gc.collect()`.
- **3.14 detail:** CPython 3.14.0–3.14.4 shipped a new *incremental* GC with two generations. It was **reverted in 3.14.5** to the generational GC from 3.13, after reports of high memory use in production. That is the GC this page describes, running on 3.14.6.
- **pymalloc** serves small objects (512 bytes or less) from 1 MiB **arenas** (on 64-bit systems), split into pools and blocks. Freed blocks are reused for new objects. An arena goes back to the OS only when it is **completely** empty.

```mermaid
flowchart LR
    A["object created (refcount 1)"] --> B["references added and removed"]
    B --> C{"refcount == 0?"}
    C -- yes --> D["freed immediately"]
    C -- "no, but unreachable (cycle)" --> E["cyclic GC finds it later"]
    E --> D
```

```python
import gc
import sys

data = [1, 2, 3]
print(sys.getrefcount(data))          # +1 for the temporary argument (exact numbers are a CPython detail)
alias = data
print(sys.getrefcount(data))          # one more reference
print(gc.get_threshold(), gc.is_tracked(data), gc.is_tracked(42))
```

```text title="Output"
2
3
(2000, 10, 10) True False
```

## Key concepts

### Reference counting frees objects immediately

When the last reference goes away, the object is destroyed **at that line**. `weakref.finalize` registers a callback that runs at that moment, which makes the timing visible.

```python
import weakref

class Buffer:
    pass

buf = Buffer()
weakref.finalize(buf, print, "  buffer freed")
print("before del")
del buf                               # last reference: freed right here
print("after del")
```

```text title="Output"
before del
  buffer freed
after del
```

### Cycles need the garbage collector

Objects in a cycle keep each other's counts above zero, so deleting your names frees nothing. The cyclic GC detects that the group is unreachable and frees it. Here, automatic collection is turned off so you can watch it happen.

```python
import gc
import weakref

class Node:
    def __init__(self) -> None:
        self.other = None

gc.disable()                          # only for this demonstration
a, b = Node(), Node()
a.other, b.other = b, a               # a <-> b cycle
weakref.finalize(a, print, "  a freed")
weakref.finalize(b, print, "  b freed")
del a, b
print("names deleted: nothing freed yet")
print("unreachable objects found:", gc.collect() > 0)
gc.enable()
```

```text title="Output"
names deleted: nothing freed yet
  a freed
  b freed
unreachable objects found: True
```

### Weak references

A weak reference lets you refer to an object **without** keeping it alive. `WeakValueDictionary` makes a cache whose entries disappear automatically when the objects are no longer used anywhere else.

```python
import weakref

class Model:
    def __init__(self, name: str) -> None:
        self.name = name

cache: weakref.WeakValueDictionary[str, Model] = weakref.WeakValueDictionary()
model = Model("small")
cache["small"] = model
print(len(cache), cache["small"].name)
del model                             # the last strong reference is gone
print(len(cache))                     # the entry vanished
```

```text title="Output"
1 small
0
```

### Finding leaks with `tracemalloc`

`tracemalloc` records where each memory block was allocated. Comparing two snapshots shows which **line** allocated the most new memory: the usual way to find a leak.

```python
import tracemalloc

tracemalloc.start()
before = tracemalloc.take_snapshot()

leaky: list[str] = []
for i in range(1000):
    leaky.append("x" * 100 + str(i))      # this line allocates

after = tracemalloc.take_snapshot()
top = after.compare_to(before, "lineno")[0]
print(f"line {top.traceback[0].lineno}: +{top.count_diff} blocks, +{top.size_diff // 1024} KiB")
```

```text title="Output"
line 8: +1001 blocks, +149 KiB
```

## Real-world example

**A memory leak in a long-running chat server.** A service keeps each user's conversation history in a module-level dict, and never removes anything. Memory grows with every new session, forever. Bounding the history fixes it.

```python
import tracemalloc
from collections import deque

def measure(store_message, sessions: int = 2000) -> int:
    tracemalloc.start()
    for session in range(sessions):
        for turn in range(5):
            store_message(f"session-{session}", f"turn {turn}: " + "text " * 20)
    current, _ = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return current // 1024

leaky_store: dict[str, list[str]] = {}
def leaky(session_id: str, message: str) -> None:
    leaky_store.setdefault(session_id, []).append(message)     # never evicted

bounded_store: deque[tuple[str, str]] = deque(maxlen=500)       # last 500 messages total
def bounded(session_id: str, message: str) -> None:
    bounded_store.append((session_id, message))

print("unbounded KiB:", measure(leaky))
print("bounded KiB:  ", measure(bounded))
```

```text title="Output (varies)"
unbounded KiB: 1842
bounded KiB:   132
```

- In real servers, store sessions with a **TTL** or a **maximum size** (Redis expiry, an LRU, `deque(maxlen=...)`), or move them out of the process entirely.
- Watch the process memory over time. A line that only ever goes up is the classic sign of a leak.

## Common mistakes

### 1. Relying on `__del__` for cleanup

**❌ Wrong**: `__del__` runs only when the object is finally freed. With a cycle, that waits for the next GC run, which may be much later, so resources stay open.

```python
import gc

class Connection:
    def __init__(self) -> None:
        self.peer = self                  # a reference cycle (for example a callback)
        print("open")

    def __del__(self) -> None:
        print("close (from __del__)")

gc.disable()
conn = Connection()
del conn
print("work continues... connection still open")
gc.collect()
gc.enable()
```

```text title="Output"
open
work continues... connection still open
close (from __del__)
```

**✅ Correct**: release resources explicitly, with a context manager (topic 16).

```python
class Connection:
    def __enter__(self) -> "Connection":
        print("open")
        return self

    def __exit__(self, *exc_info) -> None:
        print("close (deterministic)")

with Connection():
    print("working")
print("work continues... connection already closed")
```

```text title="Output"
open
working
close (deterministic)
work continues... connection already closed
```

### 2. Registries that keep objects alive

**❌ Wrong**: a global list of callbacks holds **strong** references, so a subscriber object can never be freed, even after everyone else forgot it.

```python
import gc
import weakref

listeners: list = []

class Widget:
    def on_event(self) -> None:
        pass

w = Widget()
listeners.append(w.on_event)              # a bound method references w
ref = weakref.ref(w)
del w
gc.collect()
print("widget still alive:", ref() is not None)
```

```text title="Output"
widget still alive: True
```

**✅ Correct**: store **weak** references (`WeakMethod` for bound methods, `WeakSet` for objects) and skip the dead ones.

```python
import gc
import weakref

listeners: list[weakref.WeakMethod] = []

class Widget:
    def on_event(self) -> None:
        pass

w = Widget()
listeners.append(weakref.WeakMethod(w.on_event))
ref = weakref.ref(w)
del w
gc.collect()
print("widget still alive:", ref() is not None, "| live listeners:", sum(m() is not None for m in listeners))
```

```text title="Output"
widget still alive: False | live listeners: 0
```

### 3. Expecting `del` to free memory for everyone

**❌ Wrong**: `del name` only removes **one** reference. If another name or container still points at the object, it stays alive.

```python
import weakref

class Report:
    pass

report = Report()
archive = [report]                        # a second reference
ref = weakref.ref(report)
del report
print("freed:", ref() is None)
```

```text title="Output"
freed: False
```

**✅ Correct**: remove **every** reference (or design so that only one owner holds the object).

```python
import weakref

class Report:
    pass

report = Report()
archive = [report]
ref = weakref.ref(report)
del report
archive.clear()                           # the last reference is gone
print("freed:", ref() is None)
```

```text title="Output"
freed: True
```

## When to use it (and when not to)

| Tool | Use for |
|---|---|
| Context managers / `close()` | Releasing files, sockets and connections at a known time |
| `weakref` (`WeakValueDictionary`, `WeakSet`, `WeakMethod`) | Caches, registries and observers that must not keep objects alive |
| Bounded structures (`deque(maxlen)`, `lru_cache(maxsize)`, TTL) | Long-running services (avoids unbounded growth) |
| `tracemalloc` | Finding which lines allocate memory, and finding leaks |
| `gc.collect()` / `gc.freeze()` | Rare tuning, for example before forking workers. Do not call it routinely |

Never disable the GC in application code. Let reference counting and the default GC do their job.

## Common questions

??? question "How does Python manage memory?"

    CPython uses reference counting to free most objects as soon as they become unreachable, plus a cyclic garbage collector for reference cycles. Small objects are allocated by pymalloc from large arenas, and bigger ones by the system allocator.

??? question "What is reference counting? What are its pros and cons?"

    Each object counts the references pointing to it, and is freed when the count hits zero. The pros: memory is reclaimed immediately and predictably, with no long pauses. The cons: it cannot free cycles, and the count updates cost time. They are also why the GIL exists (topic 34).

??? question "Why does Python need a cyclic garbage collector?"

    Objects that reference each other (parent ↔ child, self-references, closures that capture themselves) keep their counts above zero even when nothing else can reach them. The cyclic GC periodically finds such unreachable groups among container objects and frees them.

??? question "When is an object freed? Is `__del__` guaranteed to run?"

    In CPython, usually the instant its reference count reaches zero, or during a GC run if it is in a cycle. `__del__` timing is not guaranteed: cycles delay it, other Python implementations differ, and at interpreter shutdown it may not run. Use context managers for cleanup.

??? question "What is a weak reference, and when do you use it?"

    A reference that does not increase the reference count, so it does not keep the object alive. Use one for caches, registries and observer lists that should not prevent objects from being freed. `WeakValueDictionary` and `WeakSet` remove entries automatically.

??? question "Why doesn't memory usage drop after deleting many objects?"

    pymalloc keeps freed small blocks in its arenas to reuse them, and returns an arena to the OS only when it is entirely empty. Fragmentation can keep arenas alive. The memory is reusable by Python, but the process size may not shrink.

??? question "How do you find a memory leak in Python?"

    Watch the process memory over time, then use `tracemalloc` snapshots and `compare_to()` to find which lines allocate the growing memory. `gc.get_referrers()` or tools like objgraph show what keeps objects alive. Typical causes are unbounded caches, global lists and registries.

??? question "What changed in CPython's garbage collector recently?"

    3.12 made some core objects immortal (PEP 683). 3.13 added an experimental free-threaded build, which uses a different reference-counting scheme. 3.14.0–3.14.4 shipped an incremental GC, but 3.14.5 reverted to the 3.13 generational GC because of production memory issues.

## 30-second revision

!!! abstract "Remember"

    - **Reference counting**: an object is freed the instant its count reaches 0. That is deterministic and immediate.
    - **Cyclic GC**: finds unreachable reference cycles among container objects. It runs on thresholds or `gc.collect()`.
    - 3.14.5+ uses the generational GC again (the incremental GC of 3.14.0–3.14.4 was reverted).
    - pymalloc serves small objects (≤512 bytes) from arenas, so freed memory is reused but not always returned to the OS.
    - Use `weakref` for caches and registries, and context managers for resources, not `__del__`.
    - Find leaks with `tracemalloc` snapshots. Bound caches and histories in long-running services.
