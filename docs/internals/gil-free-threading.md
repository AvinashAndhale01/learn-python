---
icon: lucide/lock
description: "The Python GIL explained: why threads do not speed up CPU-bound code, why I/O-bound threads still help, and free-threaded Python in 3.13 and 3.14."
---

# The GIL & Free-Threaded Python

**High**{ .pri .pri-high } · Python 3.14 · Docs: [Glossary: GIL](https://docs.python.org/3.14/glossary.html#term-global-interpreter-lock) · [Free-threading HOWTO](https://docs.python.org/3.14/howto/free-threading-python.html) · [sys._is_gil_enabled](https://docs.python.org/3.14/library/sys.html#sys._is_gil_enabled) · [PEP 703](https://peps.python.org/pep-0703/)
{ .page-meta }

## In one line

!!! success ""

    The **GIL** (Global Interpreter Lock) is a lock in CPython that lets only **one thread run Python bytecode at a time**. So threads speed up I/O-bound work (the GIL is released while waiting), but **not** CPU-bound pure-Python work. Since 3.13 there is an optional **free-threaded** build without a GIL, and Python 3.14 made it officially supported (PEP 779), though the default build still has the GIL.

## Simple explanation

- **Thread**: an independent line of execution inside one process, sharing the same memory.
- **CPU-bound**: limited by computation (parsing, math, tokenizing). **I/O-bound**: limited by waiting (network, disk, LLM API calls).
- **Concurrency**: making progress on several tasks by taking turns. **Parallelism**: running several tasks at the same instant on different CPU cores.
- **Free-threaded build** (`python3.14t`): a separate CPython build where the GIL is disabled, so threads can run in parallel.

**Analogy:** a kitchen with many cooks (threads) but only **one knife** (the GIL). Only the cook holding the knife can chop. While a cook waits for water to boil (I/O), they put the knife down and someone else chops. That is why waiting-heavy work goes faster with more cooks, but chopping-heavy work does not. A free-threaded build gives every cook a knife, but now they must not grab the same vegetable at once (locks).

## How it works internally

- A thread must **hold the GIL** to run bytecode. It **releases** it during blocking I/O and `time.sleep()`, and many C extensions (`hashlib`, `zlib`, NumPy) release it during heavy work.
- A running thread is asked to drop the GIL every **switch interval** (5 ms by default), so that other threads get a turn.
- **Why it exists:** CPython's reference counts (topic 33) and internal structures are not safe for simultaneous updates. One global lock made the interpreter simple, single-threaded code fast, and C extensions easy to write.
- The **free-threaded build** replaces the GIL with finer-grained techniques (biased reference counting, per-object locks, the mimalloc allocator). In 3.14, single-threaded code runs about 5–10% slower on it. A C extension that is not marked as safe **turns the GIL back on**.

```mermaid
sequenceDiagram
    participant T1 as Thread 1
    participant G as GIL
    participant T2 as Thread 2
    T1->>G: acquire, run bytecode
    Note over T1: switch interval (5 ms) or blocking I/O
    T1->>G: release
    T2->>G: acquire, run bytecode
    Note over T2: waits for the network...
    T2->>G: release during I/O
    T1->>G: acquire again
```

```python
import sys
import sysconfig

print("switch interval:", sys.getswitchinterval(), "seconds")
print("free-threaded build:", bool(sysconfig.get_config_var("Py_GIL_DISABLED")))
print("GIL enabled right now:", sys._is_gil_enabled())
```

```text title="Output"
switch interval: 0.005 seconds
free-threaded build: False
GIL enabled right now: True
```

## Key concepts

### CPU-bound threads do not run in parallel (with the GIL)

Four threads computing primes take about as long as one thread doing the same total work, because only one thread runs Python code at any moment.

```python
import time
from concurrent.futures import ThreadPoolExecutor

def count_primes(limit: int) -> int:
    return sum(all(n % d for d in range(2, int(n ** 0.5) + 1)) for n in range(2, limit))

def run(workers: int) -> float:
    start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        list(pool.map(count_primes, [60_000] * 4))
    return time.perf_counter() - start

one, four = run(1), run(4)
print(f"1 thread: {one:.2f}s | 4 threads: {four:.2f}s | speedup x{one / four:.1f}")
```

```text title="Output (varies)"
1 thread: 0.42s | 4 threads: 0.45s | speedup x0.9
```

### I/O-bound threads do overlap

While a thread waits on I/O (simulated here with `sleep`), it releases the GIL, so the waits overlap. That is why threads work well for many parallel API calls.

```python
import time
from concurrent.futures import ThreadPoolExecutor

def fake_api_call(i: int) -> int:
    time.sleep(0.2)                       # waiting releases the GIL
    return i

start = time.perf_counter()
with ThreadPoolExecutor(max_workers=5) as pool:
    results = list(pool.map(fake_api_call, range(5)))
print(results, f"5 calls x 0.2s took {time.perf_counter() - start:.1f}s")
```

```text title="Output (varies)"
[0, 1, 2, 3, 4] 5 calls x 0.2s took 0.2s
```

### The free-threaded build: real parallelism

The same prime benchmark, run with `python3.14t` (installed with `uv python install 3.14t`) on a 12-core machine, compared with the normal build:

```text title="Output on the normal build vs the free-threaded build (varies)"
== normal build (python 3.14)
free-threaded build: False, GIL enabled: True
1 thread:  0.32s
4 threads: 0.31s  (speedup x1.0)
== free-threaded build (python 3.14t)
free-threaded build: True, GIL enabled: False
1 thread:  0.32s
4 threads: 0.10s  (speedup x3.3)
```

Without the GIL, CPU-bound threads finally use several cores. The trade-offs: slightly slower single-threaded code, more memory, and every C extension you use must support it.

### The GIL is not a lock for **your** data

The GIL protects CPython's internals, not your program's logic. A read-modify-write sequence can be interrupted between the read and the write, and updates get lost.

```python
import threading
import time

counter = 0

def add(n: int) -> None:
    global counter
    for _ in range(n):
        value = counter
        time.sleep(0)                     # a thread switch can happen here
        counter = value + 1

threads = [threading.Thread(target=add, args=(2_000,)) for _ in range(4)]
for t in threads:
    t.start()
for t in threads:
    t.join()
print(f"expected 8000, got {counter}")
```

```text title="Output (varies)"
expected 8000, got 2262
```

Even a plain `counter += 1` loop, which **happened** to give the right total under the GIL in tests on this machine, lost about 68% of its updates on the free-threaded build (`expected 4000000, got 1282525`). Code that is correct only "thanks to the GIL" breaks without it.

## Real-world example

**Calling an LLM API for many documents at once.** Waiting for API responses is I/O-bound, so a thread pool gives a large speedup even with the GIL. Heavy CPU post-processing is different: move it to processes or vectorized libraries. The API is mocked with a 0.3 s delay.

```python
import time
from concurrent.futures import ThreadPoolExecutor

def summarize(doc: str) -> str:
    time.sleep(0.3)                       # mock network wait for the LLM
    return f"summary of {doc}"

docs = [f"doc-{i}" for i in range(8)]

start = time.perf_counter()
sequential = [summarize(d) for d in docs]
print(f"sequential: {time.perf_counter() - start:.1f}s")

start = time.perf_counter()
with ThreadPoolExecutor(max_workers=8) as pool:
    parallel = list(pool.map(summarize, docs))
print(f"threaded:   {time.perf_counter() - start:.1f}s, same results: {parallel == sequential}")
```

```text title="Output (varies)"
sequential: 2.4s
threaded:   0.3s, same results: True
```

- `pool.map` keeps the results in input order. Real code also needs rate limits and retries (topics 40 and 41).
- For thousands of concurrent calls, `asyncio` uses fewer resources than threads (topic 39).

## Common mistakes

### 1. Using threads to speed up CPU-bound Python

**❌ Wrong**: as shown above, threads give no speedup for pure-Python computation on the standard build.

```python
import time
from concurrent.futures import ThreadPoolExecutor

def work(n: int) -> int:
    return sum(i * i for i in range(n))

start = time.perf_counter()
with ThreadPoolExecutor(max_workers=4) as pool:
    list(pool.map(work, [3_000_000] * 4))
print(f"threads:   {time.perf_counter() - start:.2f}s")
```

```text title="Output (varies)"
threads:   0.81s
```

**✅ Correct**: use processes. Each has its own interpreter and its own GIL, so they run on separate cores (topic 38). Process start-up has a cost, so this pays off only for real work.

```python
import time
from concurrent.futures import ProcessPoolExecutor

def work(n: int) -> int:
    return sum(i * i for i in range(n))

if __name__ == "__main__":                 # required for processes on Windows
    start = time.perf_counter()
    with ProcessPoolExecutor(max_workers=4) as pool:
        list(pool.map(work, [3_000_000] * 4))
    print(f"processes: {time.perf_counter() - start:.2f}s")
```

```text title="Output (varies)"
processes: 0.51s
```

### 2. Relying on the GIL instead of locks

**❌ Wrong**: the lost-update race shown above. Shared state changed by several threads without a lock gives wrong totals.

```python
import threading
import time

balance = 0

def deposit(times: int) -> None:
    global balance
    for _ in range(times):
        current = balance
        time.sleep(0)
        balance = current + 1

threads = [threading.Thread(target=deposit, args=(1_000,)) for _ in range(4)]
for t in threads:
    t.start()
for t in threads:
    t.join()
print("balance:", balance, "(expected 4000)")
```

```text title="Output (varies)"
balance: 1000 (expected 4000)
```

**✅ Correct**: protect the whole read-modify-write with a `threading.Lock` (topic 37).

```python
import threading
import time

balance = 0
lock = threading.Lock()

def deposit(times: int) -> None:
    global balance
    for _ in range(times):
        with lock:                        # only one thread at a time in here
            current = balance
            time.sleep(0)
            balance = current + 1

threads = [threading.Thread(target=deposit, args=(1_000,)) for _ in range(4)]
for t in threads:
    t.start()
for t in threads:
    t.join()
print("balance:", balance, "(expected 4000)")
```

```text title="Output"
balance: 4000 (expected 4000)
```

### 3. Assuming "Python 3.13+" means "no GIL"

**❌ Wrong**: the version number says nothing about the GIL. The standard 3.13 and 3.14 builds still have it.

```python
import sys

no_gil = sys.version_info >= (3, 13)        # wrong assumption
print(f"Python {sys.version_info.major}.{sys.version_info.minor}, assumed no GIL: {no_gil}")
```

```text title="Output"
Python 3.14, assumed no GIL: True
```

**✅ Correct**: check the build and the running state.

```python
import sys
import sysconfig

print("free-threaded build:", bool(sysconfig.get_config_var("Py_GIL_DISABLED")))
print("GIL enabled now:", sys._is_gil_enabled())
```

```text title="Output"
free-threaded build: False
GIL enabled now: True
```

## When to use it (and when not to)

| Workload | Best tool (standard build) |
|---|---|
| Many network or API calls, file I/O | Threads (`ThreadPoolExecutor`) or `asyncio` |
| CPU-heavy pure Python | Processes (`ProcessPoolExecutor`) |
| Number crunching on arrays | NumPy or other C extensions (they release the GIL internally) |
| CPU-heavy threads, if all your dependencies support it | The free-threaded build (`python3.14t`), after careful testing |

Even without a GIL, shared mutable state needs locks. Free-threading removes a speed limit, not the need for synchronization.

## Common questions

??? question "What is the GIL?"

    The Global Interpreter Lock: a mutex in CPython that allows only one thread to execute Python bytecode at a time. Threads still exist and switch often, but in the standard build they do not execute Python code in parallel.

??? question "Why does CPython have a GIL?"

    It makes reference counting and other internal state safe without fine-grained locks. That keeps single-threaded code fast and C extensions simple. The cost is no parallelism for CPU-bound threads.

??? question "Does the GIL make my code thread-safe?"

    No. It protects the interpreter's internals, not your program's invariants. Thread switches can happen between the read and the write of `x += 1` or any multi-step update. Use locks, queues or atomic designs. On free-threaded builds, races happen even more often.

??? question "When is the GIL released?"

    During blocking I/O (sockets, files, `time.sleep`), inside many C extensions doing heavy work (compression, hashing, NumPy operations), and periodically, at the switch interval (5 ms by default), so other threads can run.

??? question "Should you use threads for CPU-bound or I/O-bound work?"

    For I/O-bound work: threads overlap the waiting, because the GIL is released. For CPU-bound pure Python on the standard build, threads give no speedup, so use processes or vectorized libraries.

??? question "How do you get parallelism for CPU-bound Python code?"

    Use `multiprocessing` or `ProcessPoolExecutor` (one interpreter and GIL per process), move hot loops into C, Rust or NumPy code that releases the GIL, or use the free-threaded build when your dependencies support it.

??? question "What is free-threaded Python, and what is its status?"

    A CPython build with the GIL disabled (PEP 703), added experimentally in 3.13. Python 3.14 made it officially supported (PEP 779), but it is still a separate, optional build (`python3.14t`). Whether it becomes the default is undecided.

??? question "What are the downsides of the free-threaded build?"

    Single-threaded code is about 5–10% slower in 3.14, memory use is higher, and C extensions must be updated to be thread-safe (unsafe ones re-enable the GIL). Hidden race conditions in code that relied on the GIL also show up.

## 30-second revision

!!! abstract "Remember"

    - The GIL means one thread runs Python bytecode at a time (standard CPython).
    - It is released on I/O, `sleep` and inside many C extensions, and switched every 5 ms.
    - Threads help **I/O-bound** work. For CPU-bound pure Python, use **processes** or NumPy.
    - The GIL does **not** protect your data. Use locks for shared state.
    - The free-threaded build (`3.14t`) gives real parallel threads: experimental in 3.13, officially supported in 3.14, still optional.
    - Check with `sys._is_gil_enabled()`, not the version number.
