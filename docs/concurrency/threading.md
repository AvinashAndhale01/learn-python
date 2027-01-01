---
icon: lucide/workflow
description: "Python threading and synchronization: Thread, Lock vs RLock, Event, Semaphore, queue.Queue for producer/consumer work, and how to avoid deadlocks."
---

# Threading & Synchronization

**Medium**{ .pri .pri-medium } · Python 3.14 · Docs: [threading](https://docs.python.org/3.14/library/threading.html#thread-objects) · [Lock objects](https://docs.python.org/3.14/library/threading.html#lock-objects) · [queue](https://docs.python.org/3.14/library/queue.html)
{ .page-meta }

## In one line

!!! success ""

    A `threading.Thread` runs a function concurrently in the same process, sharing all memory. Shared data needs **synchronization**: `Lock` and `RLock` for mutual exclusion, `Event` for signals, `Semaphore` to limit concurrent access, and `queue.Queue` for safe producer/consumer hand-off. Avoid deadlocks by always taking locks in the same order.

## Simple explanation

- **Race condition**: the result depends on the timing of threads, for example two threads updating the same counter.
- **Lock (mutex)**: only one thread at a time may hold it. Code inside `with lock:` is a **critical section**.
- **Deadlock**: two threads each wait forever for a lock the other one holds.
- **Producer/consumer**: some threads make work items and put them in a queue, and others take them out and process them.

**Analogy:** threads are cooks sharing one kitchen. A lock is the single key to the spice cabinet: whoever holds it uses the cabinet, and others wait. A deadlock is two cooks, each holding the key the other needs, both waiting forever. A queue is the order rail: cooks clip tickets on, and others take them off, in order, without bumping into each other.

## How it works internally

- Python threads are **real OS threads**. In the standard build, the GIL lets only one run Python bytecode at a time (topic 34). In the free-threaded build, they truly run in parallel.
- The OS can switch threads **between any two bytecodes**, so a multi-step operation like `read → compute → write` can be interrupted halfway. A lock makes that sequence exclusive.
- Built-in containers stay internally consistent (the GIL or per-object locks), but **compound** operations ("check, then insert") still need your own lock.
- `queue.Queue` is built from a `deque` plus a condition variable, so `put()` and `get()` are thread-safe and block when needed.

```python
import threading

def work(name: str) -> None:
    print(f"{name} running in {threading.current_thread().name}")

t = threading.Thread(target=work, args=("job",), name="worker-1")
t.start()                      # begin running work() in a new thread
t.join()                       # wait until it finishes
print("main thread:", threading.current_thread().name, "| alive after join:", t.is_alive())
```

```text title="Output"
job running in worker-1
main thread: MainThread | alive after join: False
```

## Key concepts

### `Lock` vs `RLock`

A `Lock` cannot be acquired twice by the same thread. A second `acquire()` would wait forever (here a timeout shows it). An `RLock` (re-entrant lock) can be re-acquired by the thread that holds it, which is useful when a locked method calls another locked method.

```python
import threading

lock = threading.Lock()
with lock:
    print("Lock re-acquire:", lock.acquire(timeout=0.1))     # would deadlock

rlock = threading.RLock()
with rlock:
    print("RLock re-acquire:", rlock.acquire(timeout=0.1))   # same thread: allowed
    rlock.release()
```

```text title="Output"
Lock re-acquire: False
RLock re-acquire: True
```

### `Event`: signal between threads

An `Event` is a flag that threads can wait on. It is the clean way to tell worker threads to stop, instead of killing them.

```python
import threading
import time

stop = threading.Event()
ticks: list[int] = []

def heartbeat() -> None:
    while not stop.is_set():
        ticks.append(1)
        stop.wait(0.05)                 # sleep, but wake up early on stop

t = threading.Thread(target=heartbeat)
t.start()
time.sleep(0.2)
stop.set()                              # ask it to finish
t.join()
print("stopped cleanly:", not t.is_alive(), "| ticks > 1:", len(ticks) > 1)
```

```text title="Output"
stopped cleanly: True | ticks > 1: True
```

### `Semaphore`: limit concurrent access

A semaphore holds N permits, so at most N threads can be inside the block at once. Use it to cap simultaneous API calls or database connections.

```python
import threading
import time

permits = threading.Semaphore(2)        # at most 2 calls at once
active = peak = 0
counter_lock = threading.Lock()

def call_api() -> None:
    global active, peak
    with permits:
        with counter_lock:
            active += 1
            peak = max(peak, active)
        time.sleep(0.05)
        with counter_lock:
            active -= 1

threads = [threading.Thread(target=call_api) for _ in range(6)]
for t in threads:
    t.start()
for t in threads:
    t.join()
print("peak concurrent calls:", peak)
```

```text title="Output"
peak concurrent calls: 2
```

### `queue.Queue`: producer/consumer

Queues hand data safely between threads. Workers block on `get()` until an item arrives. Since 3.13, `queue.shutdown()` stops the queue cleanly: after the remaining items are taken, `get()` raises `queue.ShutDown`, so workers know to exit.

```python
import queue
import threading

tasks: queue.Queue[str] = queue.Queue()
results: list[str] = []

def worker() -> None:
    while True:
        try:
            item = tasks.get()
        except queue.ShutDown:           # 3.13+: queue closed and empty
            return
        results.append(item.upper())

workers = [threading.Thread(target=worker) for _ in range(3)]
for w in workers:
    w.start()
for word in ["rag", "llm", "agents", "embeddings"]:
    tasks.put(word)
tasks.shutdown()                        # no more items
for w in workers:
    w.join()
print(sorted(results))
```

```text title="Output"
['AGENTS', 'EMBEDDINGS', 'LLM', 'RAG']
```

## Real-world example

**An embedding pipeline with a bounded queue.** One producer thread reads documents, and several worker threads call the (mocked) embedding API. `Queue(maxsize=...)` gives **backpressure**: a fast producer waits when the queue is full, instead of filling memory.

```python
import queue
import threading
import time

docs: queue.Queue[str] = queue.Queue(maxsize=4)          # backpressure
vectors: dict[str, list[float]] = {}
store_lock = threading.Lock()

def fake_embed(text: str) -> list[float]:
    time.sleep(0.02)                                      # mock API latency
    return [len(text) / 10]

def producer() -> None:
    for i in range(12):
        docs.put(f"document number {i}")                  # blocks if full
    docs.shutdown()

def worker() -> None:
    while True:
        try:
            text = docs.get()
        except queue.ShutDown:
            return
        vector = fake_embed(text)
        with store_lock:                                   # shared dict update
            vectors[text] = vector

threads = [threading.Thread(target=producer)] + [threading.Thread(target=worker) for _ in range(4)]
start = time.perf_counter()
for t in threads:
    t.start()
for t in threads:
    t.join()
print(f"embedded {len(vectors)} docs with 4 workers")
print("faster than sequential (12 x 0.02s):", time.perf_counter() - start < 12 * 0.02)
```

```text title="Output"
embedded 12 docs with 4 workers
faster than sequential (12 x 0.02s): True
```

- The queue decouples reading from embedding, so each side runs at its own speed.
- In async code, the same pattern uses `asyncio.Queue` (topic 40).

## Common mistakes

### 1. Taking locks in different orders (deadlock)

**❌ Wrong**: thread 1 holds A and wants B, while thread 2 holds B and wants A. Each waits for the other. Timeouts are used here so the demo ends; without them, both threads would hang forever.

```python
import threading

lock_a, lock_b = threading.Lock(), threading.Lock()
outcome: dict[str, bool] = {}
both_holding = threading.Barrier(2)

def transfer(first: threading.Lock, second: threading.Lock, name: str) -> None:
    with first:
        both_holding.wait()                 # each thread now holds its first lock
        got = second.acquire(timeout=0.5)
        outcome[name] = got
        if got:
            second.release()
        both_holding.wait()                 # keep holding until both have tried

t1 = threading.Thread(target=transfer, args=(lock_a, lock_b, "t1"))
t2 = threading.Thread(target=transfer, args=(lock_b, lock_a, "t2"))
t1.start(); t2.start(); t1.join(); t2.join()
print("got the second lock:", dict(sorted(outcome.items())))
```

```text title="Output"
got the second lock: {'t1': False, 't2': False}
```

**✅ Correct**: always acquire locks in one global order (here, A before B).

```python
import threading
import time

lock_a, lock_b = threading.Lock(), threading.Lock()
outcome: dict[str, bool] = {}

def transfer(name: str) -> None:
    with lock_a:                        # same order in every thread
        time.sleep(0.1)
        got = lock_b.acquire(timeout=0.5)
        outcome[name] = got
        if got:
            lock_b.release()

t1 = threading.Thread(target=transfer, args=("t1",))
t2 = threading.Thread(target=transfer, args=("t2",))
t1.start(); t2.start(); t1.join(); t2.join()
print("got the second lock:", dict(sorted(outcome.items())))
```

```text title="Output"
got the second lock: {'t1': True, 't2': True}
```

### 2. Calling `run()` instead of `start()`

**❌ Wrong**: `run()` just calls the target function **in the current thread**, so nothing runs concurrently.

```python
import threading

def work() -> None:
    print("running in:", threading.current_thread().name)

threading.Thread(target=work, name="worker").run()
```

```text title="Output"
running in: MainThread
```

**✅ Correct**: `start()` creates the new thread, which then calls `run()`.

```python
import threading

def work() -> None:
    print("running in:", threading.current_thread().name)

t = threading.Thread(target=work, name="worker")
t.start()
t.join()
```

```text title="Output"
running in: worker
```

### 3. Using a daemon thread for work that must finish

**❌ Wrong**: daemon threads are **stopped abruptly** when the program exits, so their work, such as saving results, may never happen.

```python
import threading
import time

def save_results() -> None:
    time.sleep(0.2)
    print("results saved")              # never printed

threading.Thread(target=save_results, daemon=True).start()
print("main exits")
```

```text title="Output"
main exits
```

**✅ Correct**: use a normal thread and `join()` it (or signal it with an `Event`) before exiting.

```python
import threading
import time

def save_results() -> None:
    time.sleep(0.2)
    print("results saved")

t = threading.Thread(target=save_results)
t.start()
t.join()
print("main exits")
```

```text title="Output"
results saved
main exits
```

## When to use it (and when not to)

| Primitive | Use for |
|---|---|
| `Lock` | Protecting a shared read-modify-write (counters, dicts, files) |
| `RLock` | Locked methods that call other locked methods on the same object |
| `Event` | Start or stop signals and "ready" flags |
| `Semaphore` | Limiting concurrency (API calls, connections) |
| `queue.Queue` | Passing work between threads (the safest design) |
| `ThreadPoolExecutor` | Most everyday needs: simpler than managing threads yourself (topic 36) |

Prefer **message passing** (queues) and **immutable data** over shared mutable state. For CPU-bound work, use processes instead (topic 38).

## Common questions

??? question "How do you create and start a thread? What is start() vs run()?"

    Create `threading.Thread(target=fn, args=(...))`, call `start()` to launch a new OS thread, and `join()` to wait for it. `run()` is the method the new thread executes. Calling it directly runs the function in the current thread.

??? question "What is a race condition, and how do you prevent one?"

    A bug where the result depends on how threads interleave, for example two threads both reading and then writing a counter. Prevent it by protecting the critical section with a `Lock`, by using thread-safe queues, or by avoiding shared mutable state.

??? question "What is the difference between Lock and RLock?"

    A `Lock` can be held only once, and acquiring it again from the same thread deadlocks. An `RLock` counts acquisitions by its owner thread, so the owner can re-acquire it. It is released when every acquisition has been released.

??? question "What is a deadlock, and how do you avoid one?"

    Threads waiting forever for locks held by each other. Avoid it by acquiring locks in a consistent global order, holding locks briefly, never calling unknown code while holding a lock, and using timeouts or higher-level tools like queues.

??? question "Why is queue.Queue thread-safe, and why use it?"

    It protects its internal `deque` with a lock and condition variables, so `put()` and `get()` work safely from any thread, blocking when it is empty or full. It turns shared-state problems into simple message passing. `shutdown()` (3.13+) closes it cleanly.

??? question "What are daemon threads?"

    Background threads that do not keep the program alive: when only daemon threads remain, Python exits and kills them abruptly, without cleanup. Use them only for disposable background work. Signal and join normal threads for anything important.

??? question "When would you use a Semaphore?"

    To cap how many threads use a resource at once: a maximum number of concurrent API requests, database connections or file handles. `BoundedSemaphore` also catches releasing more often than acquiring.

??? question "Is list.append thread-safe?"

    The single operation is safe: the list's internal state will not be corrupted, thanks to the GIL or, on free-threaded builds, internal locks. But compound operations, such as checking whether an item is in a list and then appending it, are not atomic. The docs recommend explicit locks rather than relying on these internals.

## 30-second revision

!!! abstract "Remember"

    - Use `Thread(target=..., args=...)`, then `.start()` and `.join()`. Never call `.run()` directly.
    - Protect read-modify-write sequences with `with lock:`. `RLock` allows re-entry by the same thread.
    - Deadlocks come from mismatched lock order. Use one global order, hold locks briefly, and use timeouts.
    - `Event` for signals, `Semaphore` to limit concurrency, `Queue` (with `maxsize` for backpressure, and `shutdown()` in 3.13+) for hand-offs.
    - Daemon threads die abruptly at exit, so use them only for disposable work.
    - Prefer message passing and thread pools over raw threads and shared state.
