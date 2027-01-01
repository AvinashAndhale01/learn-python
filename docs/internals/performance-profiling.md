---
icon: lucide/gauge
description: "Python performance and profiling: measure first with timeit and cProfile, find the real bottleneck, choose better algorithms, and vectorize numeric work."
---

# Performance & Profiling

**Medium**{ .pri .pri-medium } · Python 3.14 · Docs: [timeit](https://docs.python.org/3.14/library/timeit.html) · [cProfile](https://docs.python.org/3.14/library/profile.html#instant-user-s-manual) · [Deterministic profiling](https://docs.python.org/3.14/library/profile.html#what-is-deterministic-profiling) · [TimeComplexity (wiki)](https://wiki.python.org/moin/TimeComplexity)
{ .page-meta }

## In one line

!!! success ""

    **Measure first, then optimize the bottleneck.** Use `timeit` for small snippets and `cProfile` (or a sampling profiler) to find where a program really spends its time. The biggest wins usually come from a better **algorithm or data structure** (O(n²) → O(n)), from doing work in **C-implemented built-ins** instead of Python loops, from **caching** repeated work, and from **concurrency** for I/O.

## Simple explanation

- **Benchmark**: timing a small piece of code precisely, many times over.
- **Profiler**: a tool that records how much time each function takes in a real run.
- **Bottleneck** (hotspot): the small part of the code that takes most of the time.
- **Deterministic profiler**: records **every** call (exact, but slows the program). **Sampling profiler**: checks what is running every few milliseconds (approximate, very low overhead).

**Analogy:** a slow restaurant. Guessing that "the chef must be slow" and buying a faster stove is premature optimization. A profiler is standing in the kitchen with a stopwatch, which might show that 80% of the wait is the single person washing dishes. Fix **that** first.

## How it works internally

- **Why Python is slower than C**: every operation checks types at run time and dispatches dynamically. Numbers and other values are **objects on the heap**, not raw machine values. The interpreter also pays a cost for every bytecode it runs. Since 3.11, specialization (topic 1) removes some of this overhead.
- **Built-ins are fast** because their loops run in C: `sum()`, `sorted()`, `str.join()`, `set` operations, comprehensions (partly) and NumPy all avoid one bytecode step per item.
- **cProfile** hooks into every function call and return. It reports `ncalls`, `tottime` (time inside the function itself) and `cumtime` (including the functions it calls).
- **timeit** runs a snippet many times, disables the GC during timing, and uses a high-resolution clock. Report the **minimum** of several repeats: the timeit docs say higher values are usually caused by other processes, not by Python.

```python
import timeit

setup = "data = list(range(10_000))"
loop = "total = 0\nfor x in data:\n    total += x"
builtin = "total = sum(data)"

t_loop = min(timeit.repeat(loop, setup, number=200, repeat=5))
t_builtin = min(timeit.repeat(builtin, setup, number=200, repeat=5))
print(f"Python loop: {t_loop:.4f}s  sum(): {t_builtin:.4f}s")
print("sum() is at least 3x faster:", t_loop / t_builtin > 3)
```

```text title="Output (varies)"
Python loop: 0.0344s  sum(): 0.0057s
sum() is at least 3x faster: True
```

## Key concepts

### `timeit` for micro-benchmarks

Use `timeit.repeat` and take the minimum. From the command line, `python -m timeit "expression"` picks a sensible loop count automatically.

```python
import timeit

t_plus = min(timeit.repeat("s = ''\nfor w in words: s += w", setup="words = ['rag'] * 1000", number=500, repeat=5))
t_join = min(timeit.repeat("s = ''.join(words)", setup="words = ['rag'] * 1000", number=500, repeat=5))
print("join() is faster than += :", t_join < t_plus)
```

```text title="Output"
join() is faster than += : True
```

### `cProfile`: where does the time go?

Profile a real run, sort by cumulative time, and print the top entries. The function at the top with a large `tottime` is usually your target.

```python
import cProfile
import pstats

def tokenize(text: str) -> list[str]:
    return text.lower().split()

def slow_dedupe(tokens: list[str]) -> list[str]:
    seen: list[str] = []
    for t in tokens:
        if t not in seen:                       # O(n) scan: the hotspot
            seen.append(t)
    return seen

def pipeline() -> int:
    text = " ".join(f"word{i % 3000}" for i in range(30_000))
    return len(slow_dedupe(tokenize(text)))

profiler = cProfile.Profile()
profiler.enable()
pipeline()
profiler.disable()
stats = pstats.Stats(profiler).sort_stats("tottime")
top = stats.get_stats_profile().func_profiles
name = max(top, key=lambda f: top[f].tottime)
print("biggest tottime:", name)
```

```text title="Output"
biggest tottime: slow_dedupe
```

### Algorithms beat micro-optimizations

Changing a data structure often turns O(n²) into O(n), which is a speedup that grows with the data. No amount of tweaking the old loop can match it.

```python
import time

tokens = [f"word{i % 3000}" for i in range(30_000)]

start = time.perf_counter()
seen_list: list[str] = []
for t in tokens:
    if t not in seen_list:
        seen_list.append(t)
list_time = time.perf_counter() - start

start = time.perf_counter()
unique = list(dict.fromkeys(tokens))            # O(n), keeps order
dict_time = time.perf_counter() - start

print(seen_list == unique, "| dict.fromkeys is 50x+ faster:", list_time / dict_time > 50)
```

```text title="Output"
True | dict.fromkeys is 50x+ faster: True
```

### Vectorize numeric work

For numeric work, NumPy runs the whole loop in compiled code on contiguous memory (topic 46). It typically gives one to two orders of magnitude over Python loops.

```python
import time
import numpy as np

values = list(range(1_000_000))
array = np.arange(1_000_000, dtype=np.int64)

start = time.perf_counter()
python_sum = sum(v * v for v in values)
python_time = time.perf_counter() - start

start = time.perf_counter()
numpy_sum = int((array * array).sum())
numpy_time = time.perf_counter() - start

print(python_sum == numpy_sum, "| NumPy is 10x+ faster:", python_time / numpy_time > 10)
```

```text title="Output"
True | NumPy is 10x+ faster: True
```

## Real-world example

**Profiling a slow RAG ingestion step.** Ingestion "feels slow". Instead of guessing, profile it: the report shows the time going into a chunk-deduplication helper that rescans a list. Swapping the list for a set fixes it, and the profile confirms the fix.

```python
import cProfile
import pstats

def make_chunks(n: int) -> list[str]:
    return [f"chunk text {i % 2000}" for i in range(n)]

def dedupe_slow(chunks: list[str]) -> list[str]:
    kept: list[str] = []
    for c in chunks:
        if c not in kept:
            kept.append(c)
    return kept

def dedupe_fast(chunks: list[str]) -> list[str]:
    seen: set[str] = set()
    return [c for c in chunks if not (c in seen or seen.add(c))]

def ingest(dedupe) -> int:
    return len(dedupe(make_chunks(20_000)))

for fn in (dedupe_slow, dedupe_fast):
    profiler = cProfile.Profile()
    profiler.runcall(ingest, fn)
    stats = pstats.Stats(profiler).get_stats_profile()
    print(f"{fn.__name__}: {stats.total_tt:.3f}s total, kept {ingest(fn)} chunks")
```

```text title="Output (varies)"
dedupe_slow: 0.192s total, kept 2000 chunks
dedupe_fast: 0.003s total, kept 2000 chunks
```

- Profile **realistic** inputs. A tiny test dataset hides O(n²) problems.
- For production services, use a **sampling** profiler (py-spy, or Python 3.15's built-in `profiling.sampling`, "Tachyon"). It attaches to a running process with almost no overhead.

## Common mistakes

### 1. Timing once with `time.time()`

**❌ Wrong**: a single run is noisy (other processes, CPU frequency, caches), and `time.time()` is not meant for measuring durations.

```python
import time

start = time.time()
sum(range(100_000))
print(f"took {time.time() - start:.6f}s")       # one noisy sample
```

```text title="Output (varies)"
took 0.000970s
```

**✅ Correct**: use `timeit.repeat` (or `time.perf_counter()` for longer code), and report the minimum.

```python
import timeit

best = min(timeit.repeat("sum(range(100_000))", number=100, repeat=5)) / 100
print(f"best of 5: {best * 1e6:.0f} µs per call")
```

```text title="Output (varies)"
best of 5: 946 µs per call
```

### 2. Using processes for tiny tasks

**❌ Wrong**: starting worker processes and sending data to them costs far more than a few microseconds of work, so the "parallel" version is slower.

```python
import time
from concurrent.futures import ProcessPoolExecutor

def square(x: int) -> int:
    return x * x

if __name__ == "__main__":
    start = time.perf_counter()
    plain = [square(x) for x in range(1000)]
    plain_time = time.perf_counter() - start

    start = time.perf_counter()
    with ProcessPoolExecutor() as pool:
        pooled = list(pool.map(square, range(1000)))
    pool_time = time.perf_counter() - start
    print("process pool slower for tiny work:", pool_time > plain_time)
```

```text title="Output"
process pool slower for tiny work: True
```

**✅ Correct**: keep small work in-process. Use processes only for chunks big enough to beat the overhead, and pass a `chunksize` to batch the items.

```python
import time
from concurrent.futures import ProcessPoolExecutor

def heavy(n: int) -> int:
    return sum(i * i for i in range(n))

if __name__ == "__main__":
    jobs = [2_000_000] * 8
    start = time.perf_counter()
    serial = [heavy(n) for n in jobs]
    serial_time = time.perf_counter() - start

    start = time.perf_counter()
    with ProcessPoolExecutor() as pool:
        parallel = list(pool.map(heavy, jobs))
    print("same results:", serial == parallel, "| faster:", time.perf_counter() - start < serial_time)
```

```text title="Output (varies)"
same results: True | faster: True
```

### 3. Repeating expensive work inside a loop

**❌ Wrong**: the same regex is rebuilt, and the same lookup set recomputed, on every iteration.

```python
import re
import time

texts = ["Contact sam@example.com today"] * 20_000
banned = ["spam", "scam", "fraud"]

start = time.perf_counter()
hits = 0
for text in texts:
    if re.compile(r"[\w.]+@[\w.]+").search(text) and not set(banned) & set(text.split()):
        hits += 1
slow = time.perf_counter() - start
print(hits, f"{slow:.3f}s")
```

```text title="Output (varies)"
20000 0.033s
```

**✅ Correct**: hoist loop-invariant work out of the loop: compile once, build the set once.

```python
import re
import time

texts = ["Contact sam@example.com today"] * 20_000
EMAIL = re.compile(r"[\w.]+@[\w.]+")
BANNED = {"spam", "scam", "fraud"}

start = time.perf_counter()
hits = sum(1 for text in texts if EMAIL.search(text) and BANNED.isdisjoint(text.split()))
print(hits, f"{time.perf_counter() - start:.3f}s")
```

```text title="Output (varies)"
20000 0.025s
```

## When to use it (and when not to)

| Situation | Tool or fix |
|---|---|
| Is A faster than B for a small snippet? | `timeit` (minimum of repeats) |
| Why is my program slow? | `cProfile` + `pstats`, or a sampling profiler |
| Slow in production | Sampling profiler (py-spy, `profiling.sampling` in 3.15) |
| Memory grows | `tracemalloc` (topic 33) |
| Repeated membership checks or deduplication | `set` / `dict` instead of `list` |
| Numeric loops | NumPy or vectorized libraries |
| Waiting on I/O | Threads or `asyncio` (topics 36–40) |
| Pure CPU, still too slow | Processes, a free-threaded build, or C, Cython or Rust extensions |

Do not optimize code that is not a measured bottleneck. Readability usually matters more.

## Common questions

??? question "Why is Python slower than C or Java?"

    It is dynamically typed, so every operation checks types and dispatches at run time. Values are heap objects with reference counts, and the interpreter adds overhead per bytecode. It has no ahead-of-time compilation by default. 3.11+ specialization and the experimental JIT narrow the gap.

??? question "How do you find performance bottlenecks?"

    Measure first: reproduce with realistic data, then profile with `cProfile` (or a sampling profiler such as py-spy for production). Sort by `tottime` and `cumtime`, fix the top hotspot, and measure again.

??? question "Why use timeit instead of time.time()?"

    `timeit` repeats the snippet many times, uses the high-resolution `perf_counter`, and turns off the GC during timing, so results are far less noisy. Report the minimum of several repeats.

??? question "What is the difference between tottime and cumtime?"

    `tottime` is the time spent in the function's own code, excluding the functions it calls. `cumtime` includes all sub-calls. A high `tottime` marks a hotspot inside that function. A high `cumtime` with a low `tottime` means the cost is in its callees.

??? question "Deterministic vs sampling profilers: what is the difference?"

    Deterministic profilers (cProfile) record every function call and return. They are exact, but they add overhead and distort very short functions. Sampling profilers (py-spy, Python 3.15's Tachyon) record the current stack at intervals. They are approximate, but low-overhead and safe for production.

??? question "What are the most common Python performance wins?"

    Better algorithms and data structures (sets and dicts for lookups), moving work into built-ins and comprehensions, caching repeated results, hoisting work out of loops, batching I/O, concurrency for waiting, and vectorizing numeric work with NumPy.

??? question "When should you reach for C extensions, Cython or Rust?"

    When profiling shows a CPU-bound hotspot that remains after algorithmic fixes and vectorization, and the speed matters. Tools like Cython, PyO3 (Rust) or existing libraries move that inner loop to compiled code, which can also release the GIL.

??? question "Is it worth micro-optimizing things like local variable lookups?"

    Rarely. Such tricks give small constant-factor gains and hurt readability. Apply them only inside a proven hot loop, after algorithmic and data-structure improvements.

## 30-second revision

!!! abstract "Remember"

    - Measure, profile, fix the top hotspot, then measure again. Never guess.
    - `timeit.repeat` takes the **minimum**. `cProfile` shows `tottime` (own time) vs `cumtime` (with callees).
    - The biggest wins are algorithms and data structures (O(n²) → O(n)), then built-ins and C-level loops.
    - Hoist invariant work out of loops, cache repeats, vectorize numbers with NumPy.
    - Processes only for big chunks of CPU work. Threads or async for I/O.
    - Use sampling profilers in production (py-spy, `profiling.sampling` in 3.15).
