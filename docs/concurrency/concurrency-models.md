---
icon: lucide/layers
description: "Python concurrency models compared: threads, processes and asyncio, concurrency vs parallelism, I/O-bound vs CPU-bound work, and concurrent.futures."
---

# Concurrency Models: Threads vs Processes vs Async

**High**{ .pri .pri-high } · Python 3.14 · Docs: [concurrent.futures](https://docs.python.org/3.14/library/concurrent.futures.html) · [asyncio](https://docs.python.org/3.14/library/asyncio.html) · [Multiple interpreters (3.14)](https://docs.python.org/3.14/whatsnew/3.14.html#whatsnew314-multiple-interpreters)
{ .page-meta }

## In one line

!!! success ""

    **Concurrency** is making progress on several tasks by interleaving them. **Parallelism** is running them at the same instant on several cores. In Python, use **asyncio** or **threads** for I/O-bound work (waiting on networks or disks), and **processes** (or 3.14's interpreter pools, or the free-threaded build) for CPU-bound work. `concurrent.futures` gives threads, processes and interpreters one common API.

## Simple explanation

- **I/O-bound**: the program mostly **waits** (API calls, database queries, file reads). **CPU-bound**: the program mostly **computes** (parsing, math, image work).
- **Thread**: lightweight, shares memory with others in the process, and is switched by the operating system. Limited by the GIL for CPU work.
- **Process**: a separate program with its own memory and its own GIL. True parallelism, but more expensive to start and to send data to.
- **asyncio**: one thread, many **tasks** that voluntarily pause at `await` while they wait. Very cheap, which makes it great for thousands of connections.

**Analogy:** one waiter serving many tables, taking the next order while the kitchen cooks, is **asyncio**. Several waiters in one restaurant sharing one order pad (and taking turns with the only pen) are **threads**. Separate restaurants, each with its own staff and kitchen, are **processes**: real parallel cooking, but costly to open and slow to pass dishes between.

## How it works internally

| | Threads | Processes | asyncio |
|---|---|---|---|
| Runs on | Several OS threads, one process | Several OS processes | One thread, an event loop |
| Switching | Preemptive: the OS can switch anywhere | The OS schedules each process | Cooperative: only at `await` |
| Parallel CPU work | No (the GIL), except on free-threaded builds | Yes | No |
| Memory | Shared (needs locks) | Separate (data is pickled between them) | Shared, single thread (fewer races) |
| Cost per unit | About MBs of stack | Much higher, slow start | About KBs per task |
| Best for | Blocking I/O, and blocking libraries | CPU-heavy pure Python | Many concurrent network calls |

New in 3.14: `concurrent.futures.InterpreterPoolExecutor` runs work in **isolated interpreters inside one process**. Each has its own GIL, so they run in parallel ([PEP 734](https://peps.python.org/pep-0734/)).

```mermaid
flowchart TD
    A["What is slow?"] --> B{"Waiting on I/O?"}
    B -- "yes, many connections" --> C["asyncio"]
    B -- "yes, blocking libraries" --> D["ThreadPoolExecutor"]
    B -- "no, computing" --> E{"NumPy or a C library?"}
    E -- yes --> F["vectorize (it releases the GIL)"]
    E -- no --> G["ProcessPoolExecutor / InterpreterPoolExecutor"]
```

You can tell the two kinds apart by comparing **wall time** with **CPU time**:

```python
import time

def measure(label: str, work) -> None:
    wall, cpu = time.perf_counter(), time.process_time()
    work()
    wall, cpu = time.perf_counter() - wall, time.process_time() - cpu
    print(f"{label}: mostly {'waiting (I/O-bound)' if cpu < wall / 2 else 'computing (CPU-bound)'}")

measure("api call", lambda: time.sleep(0.3))
measure("tokenize", lambda: sum(i * i for i in range(3_000_000)))
```

```text title="Output"
api call: mostly waiting (I/O-bound)
tokenize: mostly computing (CPU-bound)
```

## Key concepts

### `concurrent.futures`: one API, several engines

`submit()` returns a **Future**: a placeholder for a result that arrives later. `as_completed()` yields futures as they finish, and `map()` returns results in input order. Switching between threads, processes and interpreters is a one-word change.

```python
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

def fetch(doc_id: int) -> str:
    time.sleep(0.1 * (3 - doc_id))           # later docs finish first
    return f"doc-{doc_id}"

with ThreadPoolExecutor(max_workers=3) as pool:
    futures = [pool.submit(fetch, i) for i in range(3)]
    print("completion order:", [f.result() for f in as_completed(futures)])
    print("input order:     ", list(pool.map(fetch, range(3))))
```

```text title="Output"
completion order: ['doc-2', 'doc-1', 'doc-0']
input order:      ['doc-0', 'doc-1', 'doc-2']
```

### Processes and interpreter pools for CPU work

Both give real parallelism for pure-Python computation. Processes are fully isolated. Interpreter pools (3.14) are isolated interpreters in **one** process, which are cheaper. Both need the `if __name__ == "__main__":` guard on Windows and macOS.

```python
import time
from concurrent.futures import InterpreterPoolExecutor, ProcessPoolExecutor

def work(n: int) -> int:
    return sum(i * i for i in range(n))

if __name__ == "__main__":
    jobs = [2_000_000] * 4
    start = time.perf_counter()
    serial = [work(n) for n in jobs]
    serial_time = time.perf_counter() - start
    for pool_cls in (ProcessPoolExecutor, InterpreterPoolExecutor):
        start = time.perf_counter()
        with pool_cls(max_workers=4) as pool:
            assert list(pool.map(work, jobs)) == serial
        print(f"{pool_cls.__name__}: x{serial_time / (time.perf_counter() - start):.1f} vs serial")
```

```text title="Output (varies)"
ProcessPoolExecutor: x1.7 vs serial
InterpreterPoolExecutor: x1.7 vs serial
```

### asyncio: cooperative concurrency in one thread

Each `await` on I/O hands control back to the **event loop**, which runs another task. Three 0.2 s waits overlap into about 0.2 s in total, with no threads (topic 39).

```python
import asyncio
import time

async def call_api(i: int) -> str:
    await asyncio.sleep(0.2)                  # non-blocking wait
    return f"reply {i}"

async def main() -> None:
    start = time.perf_counter()
    replies = await asyncio.gather(*(call_api(i) for i in range(3)))
    print(replies, f"in {time.perf_counter() - start:.1f}s")

asyncio.run(main())
```

```text title="Output"
['reply 0', 'reply 1', 'reply 2'] in 0.2s
```

## Real-world example

**Choosing a model for a RAG ingestion job.** Fetching 20 documents is I/O-bound, so async calls overlap. Hashing and chunking them is CPU work, done here in a process pool. Each stage uses the model that fits it. Network and work are mocked.

```python
import asyncio
import hashlib
import time
from concurrent.futures import ProcessPoolExecutor

async def fetch(doc_id: int) -> str:
    await asyncio.sleep(0.1)                         # mock HTTP download
    return f"document {doc_id} " * 2000

def fingerprint(text: str) -> str:                   # CPU work
    digest = text.encode()
    for _ in range(200):
        digest = hashlib.sha256(digest).digest()
    return digest.hex()[:8]

async def main() -> None:
    start = time.perf_counter()
    texts = await asyncio.gather(*(fetch(i) for i in range(20)))
    print(f"fetched {len(texts)} docs concurrently in {time.perf_counter() - start:.1f}s")
    loop = asyncio.get_running_loop()
    with ProcessPoolExecutor() as pool:              # CPU stage, in parallel
        prints = await asyncio.gather(*(loop.run_in_executor(pool, fingerprint, t) for t in texts))
    print("fingerprints:", len(set(prints)), "unique")

if __name__ == "__main__":
    asyncio.run(main())
```

```text title="Output (varies)"
fetched 20 docs concurrently in 0.1s
fingerprints: 20 unique
```

- `loop.run_in_executor()` (or `asyncio.to_thread()` for threads) lets async code hand blocking or CPU work to a pool without freezing the event loop.
- With real APIs, add a concurrency limit and retries (topic 40).

## Common mistakes

### 1. Blocking calls inside async code

**❌ Wrong**: `time.sleep()` (or `requests.get()`) blocks the **whole** event loop, so the "concurrent" tasks run one after another.

```python
import asyncio
import time

async def call_api() -> None:
    time.sleep(0.2)                           # blocks the event loop

async def main() -> None:
    start = time.perf_counter()
    await asyncio.gather(*(call_api() for _ in range(3)))
    print(f"took about {round((time.perf_counter() - start) / 0.2) * 0.2:.1f}s")   # in 0.2s steps

asyncio.run(main())
```

```text title="Output"
took about 0.6s
```

**✅ Correct**: use async libraries (`asyncio.sleep`, `httpx.AsyncClient`), or move blocking calls off the loop with `asyncio.to_thread()`.

```python
import asyncio
import time

def blocking_sdk_call() -> None:
    time.sleep(0.2)                           # a library with no async version

async def main() -> None:
    start = time.perf_counter()
    await asyncio.gather(*(asyncio.to_thread(blocking_sdk_call) for _ in range(3)))
    print(f"took {time.perf_counter() - start:.1f}s")

asyncio.run(main())
```

```text title="Output"
took 0.2s
```

### 2. Calling `asyncio.run()` inside a running loop

**❌ Wrong**: `asyncio.run()` starts a **new** event loop, which is not allowed inside async code. This also happens in notebooks, which already run a loop.

```python
import asyncio

async def fetch() -> str:
    return "data"

async def handler() -> None:
    coro = fetch()
    try:
        asyncio.run(coro)
    except RuntimeError as error:
        coro.close()                          # avoid a "never awaited" warning
        print(f"RuntimeError: {error}")

asyncio.run(handler())
```

```text title="Output"
RuntimeError: asyncio.run() cannot be called from a running event loop
```

**✅ Correct**: inside async code, just `await` the coroutine. Call `asyncio.run()` once, at the program's entry point.

```python
import asyncio

async def fetch() -> str:
    return "data"

async def handler() -> None:
    print(await fetch())

asyncio.run(handler())
```

```text title="Output"
data
```

### 3. Never checking a future's result

**❌ Wrong**: an exception inside a submitted task is **stored in the future**. If nobody calls `.result()`, the failure goes unnoticed.

```python
from concurrent.futures import ThreadPoolExecutor

def embed(text: str) -> list[float]:
    raise ValueError("embedding service rejected input")

with ThreadPoolExecutor() as pool:
    pool.submit(embed, "hello")               # result never checked
print("job finished... or did it?")
```

```text title="Output"
job finished... or did it?
```

**✅ Correct**: always collect results (`.result()` re-raises the error) and handle failures.

```python
from concurrent.futures import ThreadPoolExecutor, as_completed

def embed(text: str) -> list[float]:
    raise ValueError("embedding service rejected input")

with ThreadPoolExecutor() as pool:
    futures = [pool.submit(embed, t) for t in ["hello", "world"]]
    for future in as_completed(futures):
        try:
            future.result()
        except ValueError as error:
            print(f"task failed: {error}")
```

```text title="Output"
task failed: embedding service rejected input
task failed: embedding service rejected input
```

## When to use it (and when not to)

| Model | Choose when | Avoid when |
|---|---|---|
| asyncio | Hundreds or thousands of concurrent network calls, async frameworks (FastAPI) | Your libraries are blocking-only, or the work is CPU-bound |
| Threads | A moderate amount of I/O with blocking libraries, simple parallel calls | CPU-heavy pure Python (on the standard build) |
| Processes | CPU-heavy pure Python, isolation from crashes | Tiny tasks, or huge data that must be pickled across |
| Interpreter pool (3.14) | CPU-parallel work with less overhead than processes | Code needing C extensions not yet ready for subinterpreters |

You can combine them: async for I/O, and executors (`run_in_executor`, `to_thread`) for blocking or CPU work.

## Common questions

??? question "What is the difference between concurrency and parallelism?"

    Concurrency means dealing with several tasks at once by interleaving them, which can happen on one core. Parallelism means executing several tasks at the same instant on several cores. asyncio and GIL-bound threads give concurrency, while processes give parallelism.

??? question "When should you use threads, processes or asyncio?"

    asyncio for many concurrent I/O operations with async libraries. Threads for I/O with blocking libraries, or a moderate number of tasks. Processes (or interpreter pools) for CPU-bound pure Python that must run in parallel.

??? question "How do you tell if a task is CPU-bound or I/O-bound?"

    Compare wall-clock time with CPU time (`time.process_time()`). If the CPU time is much lower than the wall time, the task is mostly waiting (I/O-bound). If they are close, it is computing (CPU-bound). Profilers show the same thing.

??? question "What is concurrent.futures?"

    A high-level module that runs callables asynchronously through executors: `ThreadPoolExecutor`, `ProcessPoolExecutor`, and `InterpreterPoolExecutor` (3.14). `submit()` returns a Future, while `map()` and `as_completed()` collect results. You change the concurrency model by changing the executor class.

??? question "Why does asyncio scale better than threads for many connections?"

    A task is a small Python object, and switching between tasks happens in user code at `await` points. A thread needs an OS stack (megabytes) and kernel scheduling. Thousands of idle connections are therefore cheap as tasks, and expensive as threads.

??? question "Can you combine asyncio with threads or processes?"

    Yes. `asyncio.to_thread()` and `loop.run_in_executor(pool, fn, ...)` run blocking or CPU-bound functions in a thread or process pool and return an awaitable, so the event loop stays responsive.

??? question "What happens if you call blocking code inside a coroutine?"

    It blocks the entire event loop. Every other task stops until the call returns, so concurrency disappears. Use async libraries, or offload the call with `to_thread` or `run_in_executor`.

??? question "What is new for concurrency in Python 3.13 and 3.14?"

    3.13 added an experimental free-threaded build. 3.14 made it officially supported (PEP 779), added `concurrent.interpreters` and `InterpreterPoolExecutor` for multi-interpreter parallelism (PEP 734), and improved asyncio introspection tools.

## 30-second revision

!!! abstract "Remember"

    - Concurrency means interleaving, and parallelism means running at the same time on several cores.
    - I/O-bound: asyncio (many connections) or threads (blocking libraries). CPU-bound: processes or interpreter pools (3.14).
    - Threads share memory and are limited by the GIL. Processes are isolated, need pickling and are costly to start. asyncio is one thread that switches at `await`.
    - `concurrent.futures`: `submit`, `as_completed`, `map`, and swapping the executor changes the model.
    - Never block inside async code: use `to_thread` or `run_in_executor`. Call `asyncio.run()` once.
    - Always collect future results, or errors disappear silently.
