---
icon: lucide/timer
description: "Python asyncio fundamentals: coroutines, await and the event loop, TaskGroup vs gather, timeouts, cancellation, and asyncio.to_thread for blocking code."
---

# Asyncio Fundamentals

**High**{ .pri .pri-high } · Python 3.14 · Docs: [Coroutines and tasks](https://docs.python.org/3.14/library/asyncio-task.html#coroutine) · [Task groups](https://docs.python.org/3.14/library/asyncio-task.html#task-groups) · [Timeouts](https://docs.python.org/3.14/library/asyncio-task.html#timeouts) · [Cancellation](https://docs.python.org/3.14/library/asyncio-task.html#task-cancellation)
{ .page-meta }

## In one line

!!! success ""

    `asyncio` runs many I/O-bound tasks **concurrently in one thread**. `async def` creates **coroutines**, `await` pauses one until its result is ready, and the **event loop** runs other tasks meanwhile. Run tasks concurrently with `asyncio.TaskGroup` (3.11+) or `gather`, bound waits with `asyncio.timeout()`, and never call blocking code inside a coroutine.

## Simple explanation

- **Coroutine**: the object returned by calling an `async def` function. It does nothing until it is awaited or scheduled.
- **`await`**: "pause me here until this is done, and let other tasks run".
- **Event loop**: the scheduler that runs tasks and wakes them when their I/O or timers are ready.
- **Task**: a coroutine scheduled to run concurrently on the loop (`asyncio.create_task`, or `TaskGroup.create_task`).

**Analogy:** a chess master playing 20 boards at once. They make a move on board 1 (run until `await`), and while that opponent thinks (waiting on I/O), they move on to board 2, board 3, and so on. One person, no clones (one thread), yet all games progress, because nobody stands idle waiting for an opponent.

## How it works internally

- A coroutine is built on the same pause/resume machinery as a generator (topic 15). A **Task** drives it, step by step, until it hits an `await` on something not ready yet. The task then **yields control** back to the loop.
- The loop keeps a queue of **ready** callbacks, a heap of **timers**, and asks the OS which sockets are ready (selectors on Unix, IOCP on Windows). It then resumes the matching tasks.
- Switching happens **only at `await`**. Code between two `await`s runs without interruption, which means fewer race conditions than threads. It also means a slow loop or a blocking call freezes **everything**.
- `CancelledError` is raised **inside** a task when it is cancelled, for example by a timeout or a sibling failing in a `TaskGroup`. It inherits from `BaseException`, so `except Exception` does not swallow it.

```mermaid
sequenceDiagram
    participant L as event loop
    participant A as task A
    participant B as task B
    L->>A: run
    A-->>L: await network (pauses)
    L->>B: run
    B-->>L: await timer (pauses)
    Note over L: waits for I/O or timers
    L->>A: network ready, resume
    A-->>L: done
    L->>B: timer fired, resume
```

```python
import asyncio

async def step(name: str, delay: float) -> str:
    print(f"{name}: start")
    await asyncio.sleep(delay)            # gives control back to the loop
    print(f"{name}: done")
    return name

async def main() -> None:
    coro = step("x", 0)
    print(type(coro).__name__, "(nothing ran yet)")
    await coro
    print(await asyncio.gather(step("A", 0.2), step("B", 0.1)))

asyncio.run(main())
```

```text title="Output"
coroutine (nothing ran yet)
x: start
x: done
A: start
B: start
B: done
A: done
['A', 'B']
```

## Key concepts

### Sequential `await` vs concurrent tasks

`await`ing coroutines one after another runs them **in sequence**. To overlap them, schedule them as tasks, for example with `gather` or a `TaskGroup`.

```python
import asyncio
import time

async def fetch(i: int) -> int:
    await asyncio.sleep(0.2)
    return i

async def main() -> None:
    start = time.perf_counter()
    for i in range(3):
        await fetch(i)                    # one at a time
    print(f"sequential: about {round((time.perf_counter() - start) / 0.2) * 0.2:.1f}s")   # in 0.2s steps

    start = time.perf_counter()
    await asyncio.gather(*(fetch(i) for i in range(3)))
    print(f"concurrent: {time.perf_counter() - start:.1f}s")

asyncio.run(main())
```

```text title="Output"
sequential: about 0.6s
concurrent: 0.2s
```

### `TaskGroup` vs `gather`

- `asyncio.TaskGroup` (3.11+) is **structured concurrency**: if one task fails, the others are **cancelled**, and the errors are raised as an `ExceptionGroup`, which you handle with `except*` (topic 25).
- `gather(..., return_exceptions=True)` instead collects errors as results and lets the other tasks finish.

```python
import asyncio

async def job(name: str, delay: float, fail: bool = False) -> str:
    try:
        await asyncio.sleep(delay)
        if fail:
            raise ValueError(f"{name} failed")
        return name
    except asyncio.CancelledError:
        print(f"  {name} was cancelled")
        raise                              # always re-raise cancellation

async def main() -> None:
    results = await asyncio.gather(job("a", 0.1), job("b", 0.05, fail=True), return_exceptions=True)
    print("gather:", results)
    try:
        async with asyncio.TaskGroup() as tg:
            tg.create_task(job("a", 0.2))
            tg.create_task(job("b", 0.05, fail=True))
    except* ValueError as group:
        print("TaskGroup:", [str(e) for e in group.exceptions])

asyncio.run(main())
```

```text title="Output"
gather: ['a', ValueError('b failed')]
  a was cancelled
TaskGroup: ['b failed']
```

### Timeouts

`async with asyncio.timeout(seconds):` (3.11+) cancels the work inside it when time runs out, and raises the built-in `TimeoutError`. `asyncio.wait_for(coro, timeout)` is the older single-call form.

```python
import asyncio

async def slow_llm_call() -> str:
    await asyncio.sleep(2)
    return "answer"

async def main() -> None:
    try:
        async with asyncio.timeout(0.1):
            print(await slow_llm_call())
    except TimeoutError:
        print("gave up after 0.1s")

asyncio.run(main())
```

```text title="Output"
gave up after 0.1s
```

### Cancellation and cleanup

`task.cancel()` raises `CancelledError` at the task's current `await`. Use `try`/`finally` to clean up, and let the error propagate, so the caller knows the task really stopped.

```python
import asyncio

async def stream_tokens() -> None:
    try:
        while True:
            await asyncio.sleep(0.05)      # pretend to receive tokens
    finally:
        print("closing the stream")

async def main() -> None:
    task = asyncio.create_task(stream_tokens())
    await asyncio.sleep(0.12)
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        print("task cancelled:", task.cancelled())

asyncio.run(main())
```

```text title="Output"
closing the stream
task cancelled: True
```

### Running blocking code: `asyncio.to_thread`

Some libraries are blocking only. `await asyncio.to_thread(fn, *args)` runs `fn` in a worker thread, so the loop keeps serving other tasks (topic 36).

```python
import asyncio
import time

def blocking_read() -> str:
    time.sleep(0.2)                        # e.g. a sync SDK or file parser
    return "file contents"

async def heartbeat() -> int:
    beats = 0
    for _ in range(4):
        await asyncio.sleep(0.05)
        beats += 1
    return beats

async def main() -> None:
    contents, beats = await asyncio.gather(asyncio.to_thread(blocking_read), heartbeat())
    print(contents, "| loop stayed responsive, heartbeats:", beats)

asyncio.run(main())
```

```text title="Output"
file contents | loop stayed responsive, heartbeats: 4
```

## Real-world example

**Fan out to several retrievers, with a deadline.** A RAG request queries a vector store, a keyword index and a slow web search concurrently. Each source gets its own timeout, so one slow source degrades the answer instead of failing it. A `TaskGroup` runs them together. The sources are mocked.

```python
import asyncio
import time

async def search(source: str, delay: float) -> list[str]:
    await asyncio.sleep(delay)             # mock network latency
    return [f"{source}-hit-1", f"{source}-hit-2"]

async def with_deadline(source: str, delay: float, seconds: float) -> list[str]:
    try:
        async with asyncio.timeout(seconds):
            return await search(source, delay)
    except TimeoutError:
        print(f"  {source}: timed out, skipping")
        return []

async def retrieve(query: str) -> list[str]:
    async with asyncio.TaskGroup() as tg:
        tasks = [
            tg.create_task(with_deadline("vector", 0.10, 0.3)),
            tg.create_task(with_deadline("keyword", 0.05, 0.3)),
            tg.create_task(with_deadline("web", 1.00, 0.3)),
        ]
    return [hit for task in tasks for hit in task.result()]

start = time.perf_counter()
hits = asyncio.run(retrieve("what is RAG?"))
print(hits)
print(f"finished in about {time.perf_counter() - start:.1f}s (not 1.15s)")
```

```text title="Output"
  web: timed out, skipping
['vector-hit-1', 'vector-hit-2', 'keyword-hit-1', 'keyword-hit-2']
finished in about 0.3s (not 1.15s)
```

- The total time is the slowest **allowed** wait (0.3 s), not the sum of all latencies.
- Topic 40 adds concurrency limits, retries and streaming on top of these basics.

## Common mistakes

### 1. Forgetting `await`

**❌ Wrong**: calling a coroutine function only creates a coroutine. Without `await`, it never runs, and Python warns at garbage collection.

```python
import asyncio

async def save(record: str) -> None:
    await asyncio.sleep(0)
    print(f"saved {record}")

async def main() -> None:
    save("order-1")                        # missing await: never runs
    print("done")

asyncio.run(main())
```

```text title="Output"
example.py:8: RuntimeWarning: coroutine 'save' was never awaited
  save("order-1")                        # missing await: never runs
RuntimeWarning: Enable tracemalloc to get the object allocation traceback
done
```

**✅ Correct**: `await` it (or schedule it as a task and keep a reference).

```python
import asyncio

async def save(record: str) -> None:
    await asyncio.sleep(0)
    print(f"saved {record}")

async def main() -> None:
    await save("order-1")
    print("done")

asyncio.run(main())
```

```text title="Output"
saved order-1
done
```

### 2. Fire-and-forget tasks without a reference

**❌ Wrong**: the loop keeps only **weak** references to tasks. If you drop the result of `create_task()`, nothing tracks the task, so you cannot wait for it, see its errors, or prevent it from being garbage-collected early.

```python
import asyncio

async def log_usage(tokens: int) -> None:
    await asyncio.sleep(0.1)
    print(f"logged {tokens} tokens")

async def main() -> None:
    asyncio.create_task(log_usage(512))    # reference dropped
    print("request finished")              # main returns before the task runs

asyncio.run(main())
```

```text title="Output"
request finished
```

**✅ Correct**: keep references (or use a `TaskGroup`), and await them before shutting down.

```python
import asyncio

async def log_usage(tokens: int) -> None:
    await asyncio.sleep(0.1)
    print(f"logged {tokens} tokens")

async def main() -> None:
    async with asyncio.TaskGroup() as tg:
        tg.create_task(log_usage(512))
        print("request finished")
    print("background work completed")

asyncio.run(main())
```

```text title="Output"
request finished
logged 512 tokens
background work completed
```

### 3. Swallowing `CancelledError`

**❌ Wrong**: catching everything (`except BaseException` or a bare `except:`) and carrying on hides cancellation, so a timeout cannot stop the task.

```python
import asyncio
import time

async def stubborn() -> str:
    for _ in range(5):
        try:
            await asyncio.sleep(0.1)
        except BaseException:              # also catches CancelledError!
            pass
    return "finished anyway"

async def main() -> None:
    start = time.perf_counter()
    try:
        async with asyncio.timeout(0.1):
            print(await stubborn())
    except TimeoutError:
        print("timed out")
    print(f"took about {round((time.perf_counter() - start) * 2) / 2:.1f}s instead of 0.1s")

asyncio.run(main())
```

```text title="Output"
finished anyway
took about 0.5s instead of 0.1s
```

**✅ Correct**: catch `Exception` (which excludes `CancelledError`), or re-raise `CancelledError` after cleanup.

```python
import asyncio
import time

async def polite() -> str:
    for _ in range(5):
        try:
            await asyncio.sleep(0.1)
        except Exception:                   # cancellation still propagates
            pass
    return "finished"

async def main() -> None:
    start = time.perf_counter()
    try:
        async with asyncio.timeout(0.1):
            print(await polite())
    except TimeoutError:
        print("timed out")
    print(f"took {time.perf_counter() - start:.1f}s")

asyncio.run(main())
```

```text title="Output"
timed out
took 0.1s
```

## When to use it (and when not to)

| Use asyncio when | Avoid it when |
|---|---|
| Many concurrent network calls (LLM APIs, HTTP, databases) | The work is CPU-bound (use processes) |
| Async frameworks (FastAPI) and streaming responses | Your key libraries are blocking-only and few calls happen (threads are simpler) |
| Long-lived connections (websockets, SSE) | A simple script makes a handful of sequential calls |

Use async libraries all the way down (`httpx.AsyncClient`, async database drivers). A single blocking call freezes the whole loop.

## Common questions

??? question "What is asyncio, and what is the event loop?"

    asyncio is Python's library for single-threaded concurrent I/O using `async`/`await`. The event loop schedules tasks, tracks timers, asks the OS which I/O is ready, and resumes the tasks waiting on it.

??? question "What is the difference between a coroutine, a task and a future?"

    A coroutine is the paused-able object created by calling an `async def` function. A Task wraps a coroutine and schedules it to run concurrently on the loop. A Future is a low-level placeholder for a result that will be set later. Task is a subclass of Future.

??? question "What does `await` actually do?"

    It suspends the current coroutine until the awaited object finishes, returning control to the event loop so that other tasks can run. When the result is ready, the loop resumes the coroutine right after the `await`.

??? question "What is the difference between gather and TaskGroup?"

    `TaskGroup` (3.11+) gives structured concurrency: on the first failure it cancels the remaining tasks, and raises all errors as an `ExceptionGroup`. `gather` runs awaitables concurrently and returns results in order. With `return_exceptions=True`, errors come back as values and nothing is cancelled.

??? question "How do timeouts and cancellation work?"

    `asyncio.timeout()` or `wait_for()` cancel the inner work when time is up. Cancelling raises `CancelledError` at the task's current `await`. The task can clean up in `finally` and should re-raise. The timeout then surfaces as `TimeoutError`.

??? question "Why must you never block the event loop?"

    Everything runs in one thread, and switching happens only at `await`. A blocking call such as `time.sleep`, `requests.get` or a heavy loop stops **all** tasks until it returns. Use async libraries, `asyncio.to_thread`, or a process pool.

??? question "Is asyncio parallel?"

    No. It is concurrent within a single thread, overlapping waits, not computation. For parallel CPU work, combine it with processes (`run_in_executor`) or use a free-threaded build with threads.

??? question "What are `async for` and `async with`?"

    `async for` iterates over an async iterator, such as an async generator streaming LLM tokens (topic 15). `async with` uses an async context manager whose setup and cleanup can `await`, such as an HTTP client session (topic 16).

## 30-second revision

!!! abstract "Remember"

    - `async def` creates coroutines. Nothing runs until it is awaited or scheduled. `asyncio.run()` is the entry point.
    - `await` pauses and lets the event loop run other tasks: one thread, switching only at `await`.
    - Concurrency comes from tasks: `TaskGroup` (cancels on failure, raises `ExceptionGroup`) or `gather`.
    - `asyncio.timeout()` limits waits. Cancellation raises `CancelledError` (a `BaseException`), so re-raise it.
    - Never block the loop: use `asyncio.to_thread` for blocking calls, and processes for CPU work.
    - Keep task references. 3.14 adds `python -m asyncio ps PID` and `pstree` to inspect running tasks.
