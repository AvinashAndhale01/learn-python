---
icon: lucide/server
description: "Python multiprocessing for CPU-bound work: ProcessPoolExecutor, Pool and Process, pickling costs, queues and shared memory, and what is new in 3.14."
---

# Multiprocessing

**Medium**{ .pri .pri-medium } · Python 3.14 · Docs: [multiprocessing](https://docs.python.org/3.14/library/multiprocessing.html) · [Start methods](https://docs.python.org/3.14/library/multiprocessing.html#contexts-and-start-methods) · [Safe importing of main](https://docs.python.org/3.14/library/multiprocessing.html#multiprocessing-safe-main-import)
{ .page-meta }

## In one line

!!! success ""

    `multiprocessing` and `ProcessPoolExecutor` run code in **separate processes**. Each has its own interpreter, memory and GIL, so CPU-bound Python runs **in parallel**. Arguments and results are **pickled** to travel between processes, memory is **not shared** by default, and on Windows and macOS (the `spawn` start method) your entry code must be protected by `if __name__ == "__main__":`.

## Simple explanation

- **Process**: an independent running program with its own memory. A crash in one does not take down the others.
- **Start method**: how a child process is created. **spawn** starts a fresh interpreter (the default on Windows and macOS). **fork** copies the parent (Linux). **forkserver** forks from a clean helper process (the Linux default since 3.14).
- **Pickling**: turning Python objects into bytes so they can be sent to another process (topic 28).
- **IPC** (Inter-Process Communication): ways for processes to exchange data, such as queues, pipes and shared memory.

**Analogy:** threads are coworkers at one shared desk. Processes are separate offices. Each office has its own copy of the files (no shared memory), so work happens truly in parallel. But every message between offices must be written down, put in an envelope and posted (pickling and IPC), which takes time.

## How it works internally

- **spawn** (Windows, macOS): the child starts a **new interpreter**, **imports your main module** (as `__mp_main__`), then receives the function and its arguments as pickles. Module-level code therefore **runs again in every child**, which is why the `__main__` guard is required.
- **fork** (old Linux default): the child is a copy-on-write clone of the parent. Starting is fast, but it is unsafe if the parent has threads. In **3.14**, the POSIX default became **forkserver**, to avoid those problems.
- Functions must be **importable by name** to be pickled: top-level `def`s work, but lambdas and nested functions do not.
- Results come back through pipes, so sending large data in either direction costs serialization time and memory.

```python
import multiprocessing as mp
from concurrent.futures import ProcessPoolExecutor

counter = 0                                      # each process has its own copy

def bump(_: int) -> int:
    global counter
    counter += 1
    return counter

if __name__ == "__main__":
    print("start method:", mp.get_start_method())
    with ProcessPoolExecutor(max_workers=2) as pool:
        print("workers saw:", sorted(pool.map(bump, range(4))))
    print("parent counter is still:", counter)
```

```text title="Output (varies)"
start method: spawn
workers saw: [1, 2, 3, 4]
parent counter is still: 0
```

## Key concepts

### `ProcessPoolExecutor` for CPU-bound work

Use the same API as thread pools (topic 36). `chunksize` sends items in batches, which reduces pickling overhead for many small tasks.

```python
import time
from concurrent.futures import ProcessPoolExecutor

def count_primes(limit: int) -> int:
    return sum(all(n % d for d in range(2, int(n ** 0.5) + 1)) for n in range(2, limit))

if __name__ == "__main__":
    jobs = [60_000] * 8
    start = time.perf_counter()
    serial = [count_primes(n) for n in jobs]
    serial_time = time.perf_counter() - start

    start = time.perf_counter()
    with ProcessPoolExecutor() as pool:
        parallel = list(pool.map(count_primes, jobs, chunksize=2))
    print("same results:", serial == parallel)
    print(f"speedup: x{serial_time / (time.perf_counter() - start):.1f}")
```

```text title="Output (varies)"
same results: True
speedup: x1.6
```

### `multiprocessing.Pool` and `Process`

The older `multiprocessing` API gives more control: `Pool.map`/`starmap`, and individual `Process` objects. `starmap` unpacks argument tuples.

```python
from multiprocessing import Pool, Process, current_process

def power(base: int, exp: int) -> int:
    return base ** exp

def hello() -> None:
    print("hello from", current_process().name)

if __name__ == "__main__":
    with Pool(processes=2) as pool:
        print(pool.starmap(power, [(2, 3), (3, 2), (10, 2)]))
    p = Process(target=hello, name="indexer")
    p.start()
    p.join()
    print("exit code:", p.exitcode)
```

```text title="Output"
[8, 9, 100]
hello from indexer
exit code: 0
```

### Communicating: `Queue` and shared memory

Processes do not share Python objects. They **send** them through a `multiprocessing.Queue` or `Pipe`. For big arrays, `shared_memory` exposes one block of raw bytes to several processes **without** copying.

```python
from multiprocessing import Process, Queue, shared_memory

def producer(q: Queue) -> None:
    for i in range(3):
        q.put({"chunk": i})
    q.put(None)                                  # sentinel: no more items

def doubler(name: str) -> None:
    block = shared_memory.SharedMemory(name=name)
    for i in range(4):
        block.buf[i] *= 2                        # writes straight into shared bytes
    block.close()

if __name__ == "__main__":
    q: Queue = Queue()
    sender = Process(target=producer, args=(q,))
    sender.start()
    print("received:", [item for item in iter(q.get, None)])
    sender.join()

    shm = shared_memory.SharedMemory(create=True, size=4)
    shm.buf[:4] = bytes([1, 2, 3, 4])
    p = Process(target=doubler, args=(shm.name,))
    p.start()
    p.join()
    print("shared memory now:", list(shm.buf[:4]))
    shm.close()
    shm.unlink()                                  # free the block
```

```text title="Output"
received: [{'chunk': 0}, {'chunk': 1}, {'chunk': 2}]
shared memory now: [2, 4, 6, 8]
```

### New in 3.14: stopping a pool's workers

`ProcessPoolExecutor.terminate_workers()` and `kill_workers()` (3.14) stop all living workers, for example to cancel a long batch job. `Executor.map()` also gained a `buffersize` option, to limit how many tasks are submitted ahead.

```python
import time
from concurrent.futures import ProcessPoolExecutor

def slow_task(seconds: float) -> float:
    time.sleep(seconds)
    return seconds

if __name__ == "__main__":
    start = time.perf_counter()
    pool = ProcessPoolExecutor(max_workers=2)
    futures = [pool.submit(slow_task, 5) for _ in range(2)]   # 5-second tasks
    time.sleep(0.5)
    pool.terminate_workers()                      # new in 3.14
    pool.shutdown()
    print("stopped without waiting 5s:", time.perf_counter() - start < 5)
```

```text title="Output"
stopped without waiting 5s: True
```

## Real-world example

**Parallel CPU-heavy text preprocessing for a corpus.** Cleaning and chunking thousands of documents is pure-Python CPU work, a good fit for processes. Each worker gets a **batch** of documents (fewer, larger messages) and returns only small results (chunk counts), so pickling overhead stays low.

```python
import re
import time
from concurrent.futures import ProcessPoolExecutor
from itertools import batched

def chunk_docs(docs: tuple[str, ...]) -> list[int]:
    counts = []
    for doc in docs:
        text = re.sub(r"\s+", " ", doc.lower()).strip()           # cleaning
        words = text.split()
        chunks = [" ".join(words[i:i + 50]) for i in range(0, len(words), 40)]  # overlap
        counts.append(len(chunks))
    return counts

if __name__ == "__main__":
    corpus = [("Python makes RAG pipelines easy. " * (1500 + i % 50)) for i in range(2000)]
    start = time.perf_counter()
    serial = chunk_docs(tuple(corpus))
    serial_time = time.perf_counter() - start

    start = time.perf_counter()
    with ProcessPoolExecutor() as pool:
        parallel = [n for batch in pool.map(chunk_docs, batched(corpus, 100)) for n in batch]
    print("chunks:", sum(parallel), "| same as serial:", parallel == serial)
    print(f"speedup: x{serial_time / (time.perf_counter() - start):.1f}")
```

```text title="Output (varies)"
chunks: 382000 | same as serial: True
speedup: x2.6
```

- Send **batches** and return **small** results. Moving big objects between processes can cost more than the work itself.
- Processes are also crash-isolated: a worker that segfaults inside a C library does not take down the main process (you get `BrokenProcessPool`).

## Common mistakes

### 1. No `if __name__ == "__main__":` guard

**❌ Wrong**: with spawn, every child re-imports the main module. Without the guard, each child tries to start its **own** pool, and Python stops it with a `RuntimeError`. Here a separate script shows the failure.

```python
import subprocess
import sys
from pathlib import Path

Path("no_guard.py").write_text(
    "from concurrent.futures import ProcessPoolExecutor\n"
    "def square(x):\n    return x * x\n"
    "with ProcessPoolExecutor(max_workers=2) as pool:\n"
    "    print(list(pool.map(square, range(3))))\n"
)
result = subprocess.run([sys.executable, "no_guard.py"], capture_output=True, text=True, timeout=60)
error_lines = result.stderr.splitlines()
start = error_lines.index("RuntimeError: ")
print("exit code:", result.returncode)
print(error_lines[start], error_lines[start + 1].strip())
```

```text title="Output"
exit code: 1
RuntimeError:  An attempt has been made to start a new process before the
```

**✅ Correct**: put process-starting code under the guard, ideally in a `main()` function.

```python
from concurrent.futures import ProcessPoolExecutor

def square(x: int) -> int:
    return x * x

def main() -> None:
    with ProcessPoolExecutor(max_workers=2) as pool:
        print(list(pool.map(square, range(3))))

if __name__ == "__main__":
    main()
```

```text title="Output"
[0, 1, 4]
```

### 2. Sending lambdas or nested functions

**❌ Wrong**: functions are pickled **by name**, and a lambda has no importable name.

```python
from concurrent.futures import ProcessPoolExecutor

if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=1) as pool:
        try:
            list(pool.map(lambda x: x * 2, range(3)))
        except Exception as error:
            print(type(error).__name__, "->", str(error).split(">: ")[-1])
```

```text title="Output"
PicklingError -> it's not found as __main__.<lambda>
```

**✅ Correct**: use a top-level function (or `functools.partial` of one).

```python
from concurrent.futures import ProcessPoolExecutor
from functools import partial

def scale(x: int, factor: int) -> int:
    return x * factor

if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=1) as pool:
        print(list(pool.map(partial(scale, factor=2), range(3))))
```

```text title="Output"
[0, 2, 4]
```

### 3. Expecting workers to update the parent's variables

**❌ Wrong**: each worker changes **its own copy** of the global, and the parent never sees it.

```python
from concurrent.futures import ProcessPoolExecutor

results: list[int] = []

def collect(x: int) -> None:
    results.append(x * x)                         # the worker's own copy

if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=2) as pool:
        list(pool.map(collect, range(4)))
    print("parent results:", results)
```

```text title="Output"
parent results: []
```

**✅ Correct**: **return** results and collect them in the parent (or use a `Queue` or a `Manager`).

```python
from concurrent.futures import ProcessPoolExecutor

def square(x: int) -> int:
    return x * x

if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(square, range(4)))
    print("parent results:", results)
```

```text title="Output"
parent results: [0, 1, 4, 9]
```

## When to use it (and when not to)

| Use processes when | Avoid them when |
|---|---|
| CPU-bound pure Python must use several cores | The work is I/O-bound (use threads or asyncio) |
| Each task is big enough to outweigh start-up and pickling | Tasks are tiny, or need huge inputs or outputs |
| You want crash isolation from risky C libraries | You need lots of shared mutable state |
| NumPy or vectorization is not an option | A free-threaded build or `InterpreterPoolExecutor` fits better (lighter) |

For very large shared arrays, use `shared_memory` (or memory-mapped files) instead of pickling copies.

## Common questions

??? question "How does multiprocessing get around the GIL?"

    Each process runs its own Python interpreter with its own GIL. The operating system runs the processes on different cores at the same time, so CPU-bound Python code executes in parallel.

??? question "What are the start methods, and what are the defaults?"

    `spawn` starts a fresh interpreter. It is the default on Windows and macOS. `fork` clones the parent, which is fast but unsafe with threads. `forkserver` forks from a clean server process. Since 3.14 it is the default on Linux and other POSIX systems, replacing `fork`.

??? question "Why is `if __name__ == \"__main__\":` required?"

    With `spawn` (and `forkserver`), child processes import your main module to find functions. Without the guard, the process-starting code would run again in every child. Python detects this and raises `RuntimeError` instead of starting processes endlessly.

??? question "Why can't you send a lambda to a process pool?"

    Arguments and functions travel as pickles, and functions are pickled as references to an importable name. A lambda or a nested function has no such name, so pickling fails. Use top-level functions or `functools.partial`.

??? question "How do processes share data?"

    By default they do not: each has separate memory. They exchange data by message passing (`Queue`, `Pipe`, return values), share raw buffers (`shared_memory`, `Value`, `Array`), or use a `Manager` that proxies objects (convenient, but slower).

??? question "What is the difference between Pool and ProcessPoolExecutor?"

    Both manage worker processes. `ProcessPoolExecutor` follows the standard `concurrent.futures` API (Futures, `as_completed`, easy swapping with threads). `multiprocessing.Pool` offers extra methods (`starmap`, `imap_unordered`, `apply_async`) and older options.

??? question "Why is a process pool sometimes slower than a plain loop?"

    Starting processes, pickling arguments and results, and IPC all cost time. For tiny tasks or huge data transfers, that overhead is bigger than the parallel gain. Batch the work (`chunksize`) and keep messages small.

??? question "What changed for multiprocessing in 3.14?"

    The default start method on POSIX (except macOS) changed from `fork` to `forkserver`. `ProcessPoolExecutor` gained `terminate_workers()` and `kill_workers()`, and `Executor.map()` gained `buffersize`. `InterpreterPoolExecutor` offers a lighter alternative.

## 30-second revision

!!! abstract "Remember"

    - Processes mean separate memory and separate GILs, which gives real parallelism for CPU-bound Python.
    - spawn (Windows and macOS) re-imports `__main__`, so always use the `if __name__ == "__main__":` guard.
    - 3.14: `forkserver` is the POSIX default. `terminate_workers()`, `kill_workers()` and `map(buffersize=...)` are new.
    - Everything sent is pickled: top-level functions only (no lambdas). Return results, do not mutate globals.
    - Batch work (`chunksize`, `batched`) and keep payloads small. Use `shared_memory` for big buffers.
    - Use processes for heavy CPU work, and threads or async for I/O.
