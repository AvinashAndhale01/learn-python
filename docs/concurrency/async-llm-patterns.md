---
icon: lucide/bot
description: "Async patterns for LLM apps in Python: semaphores for rate limits, retries with exponential backoff and jitter, timeouts, token streaming and worker queues."
---

# Async Patterns for LLM Apps

**High**{ .pri .pri-high } · Python 3.14 · Docs: [asyncio.Semaphore](https://docs.python.org/3.14/library/asyncio-sync.html#asyncio.Semaphore) · [asyncio.Queue](https://docs.python.org/3.14/library/asyncio-queue.html#asyncio.Queue) · [as_completed](https://docs.python.org/3.14/library/asyncio-task.html#asyncio.as_completed) · [contextlib.aclosing](https://docs.python.org/3.14/library/contextlib.html#contextlib.aclosing)
{ .page-meta }

## In one line

!!! success ""

    Production LLM code combines a few async patterns. An `asyncio.Semaphore` limits how many requests run at once (rate limits). **Retries with exponential backoff and jitter** handle transient errors such as 429 and 503. **Timeouts** bound every call. **Async generators** stream tokens. `as_completed` handles results as they arrive, and an `asyncio.Queue` with worker tasks builds pipelines with backpressure.

## Simple explanation

- **Rate limit**: the provider allows only N requests (or tokens) per minute, and extra requests get HTTP 429 "Too Many Requests".
- **Exponential backoff**: wait 1 s, then 2 s, then 4 s... between retries, so a struggling service can recover.
- **Jitter**: a random part of the wait, so that thousands of clients do not all retry at the same instant.
- **Backpressure**: a fast producer is slowed down when consumers cannot keep up, for example with a bounded queue.

**Analogy:** a call centre with 3 phone lines (the semaphore). Callers wait for a free line instead of jamming the switchboard. If the line is busy (429), they call back after a growing, slightly random delay (backoff with jitter), not all at the same second. Each call has a maximum length (timeout).

## How it works internally

- `asyncio.Semaphore(n)` is a counter with a FIFO list of waiting tasks. `async with sem:` decrements it, or waits if it is at 0, and increments it on exit, waking one waiter.
- **Backoff with "full jitter"**: `delay = random.uniform(0, base * 2**attempt)`, capped at a maximum. It spreads retries widely and avoids thundering herds.
- An **async generator** (`async def` plus `yield`) is driven by `async for`. If you stop early, its cleanup (`finally`) runs only when it is closed, so use `contextlib.aclosing()`.
- `asyncio.Queue(maxsize=n)` suspends `put()` when full and `get()` when empty, which gives natural backpressure between producer and worker tasks.

```python
import asyncio

active = peak = 0

async def call_llm(i: int, limit: asyncio.Semaphore) -> int:
    global active, peak
    async with limit:                      # at most 3 inside at once
        active += 1
        peak = max(peak, active)
        await asyncio.sleep(0.05)          # mock request
        active -= 1
        return i

async def main() -> None:
    limit = asyncio.Semaphore(3)
    results = await asyncio.gather(*(call_llm(i, limit) for i in range(10)))
    print(results, "| peak concurrency:", peak)

asyncio.run(main())
```

```text title="Output"
[0, 1, 2, 3, 4, 5, 6, 7, 8, 9] | peak concurrency: 3
```

## Key concepts

### Retries with exponential backoff and jitter

Retry only **transient** errors. Each wait is a random value up to `base × 2^attempt`. A seeded random generator keeps this demo's output stable.

```python
import asyncio
import random

class RateLimitError(Exception): ...

async def with_retry(make_call, *, attempts: int = 4, base: float = 0.05, rng: random.Random) -> str:
    for attempt in range(attempts):
        try:
            return await make_call()
        except RateLimitError:
            if attempt == attempts - 1:
                raise
            delay = rng.uniform(0, base * 2 ** attempt)    # full jitter
            print(f"  attempt {attempt + 1} got 429, waiting {delay:.3f}s")
            await asyncio.sleep(delay)

outcomes = iter([RateLimitError(), RateLimitError(), "ok: summary"])

async def flaky_llm() -> str:
    result = next(outcomes)
    if isinstance(result, Exception):
        raise result
    return result

print(asyncio.run(with_retry(flaky_llm, rng=random.Random(42))))
```

```text title="Output"
  attempt 1 got 429, waiting 0.032s
  attempt 2 got 429, waiting 0.003s
ok: summary
```

### Streaming tokens with async generators

An async generator yields tokens as they arrive, so the user sees text immediately. `contextlib.aclosing()` guarantees that the stream is closed (connection released) the moment you stop reading.

```python
import asyncio
from contextlib import aclosing

async def stream_reply(prompt: str):
    try:
        for token in ["RAG", " combines", " retrieval", " with", " generation", "."]:
            await asyncio.sleep(0.01)      # mock token latency
            yield token
    finally:
        print("\n  [stream closed]")

async def main() -> None:
    async with aclosing(stream_reply("What is RAG?")) as tokens:
        async for token in tokens:
            print(token, end="", flush=True)
            if token == " retrieval":      # e.g. the user pressed stop
                break
    print("after the loop")

asyncio.run(main())
```

```text title="Output"
RAG combines retrieval
  [stream closed]
after the loop
```

### Handle results as they finish: `as_completed`

`as_completed` yields tasks **in completion order**, so fast results are shown or stored first. Since 3.13 it also works with `async for` and yields the original task objects.

```python
import asyncio

async def summarize(doc: str, seconds: float) -> str:
    await asyncio.sleep(seconds)
    return f"summary of {doc}"

async def main() -> None:
    tasks = [asyncio.create_task(summarize(d, s)) for d, s in [("long", 0.15), ("short", 0.05), ("mid", 0.1)]]
    async for task in asyncio.as_completed(tasks):        # 3.13+
        print(await task)

asyncio.run(main())
```

```text title="Output"
summary of short
summary of mid
summary of long
```

### Worker pools with `asyncio.Queue`

A bounded queue plus N worker tasks makes a pipeline with fixed concurrency and backpressure. Since 3.13, `queue.shutdown()` makes waiting workers get `QueueShutDown` once the queue is drained, so they exit cleanly.

```python
import asyncio

async def embed(text: str) -> list[float]:
    await asyncio.sleep(0.02)              # mock embedding API
    return [len(text) / 10]

async def worker(queue: asyncio.Queue, store: dict[str, list[float]]) -> None:
    while True:
        try:
            text = await queue.get()
        except asyncio.QueueShutDown:      # 3.13+
            return
        store[text] = await embed(text)

async def main() -> None:
    queue: asyncio.Queue[str] = asyncio.Queue(maxsize=5)
    store: dict[str, list[float]] = {}
    async with asyncio.TaskGroup() as tg:
        for _ in range(3):
            tg.create_task(worker(queue, store))
        for i in range(12):
            await queue.put(f"chunk {i}")  # waits if the queue is full
        queue.shutdown()
    print(f"embedded {len(store)} chunks with 3 workers")

asyncio.run(main())
```

```text title="Output"
embedded 12 chunks with 3 workers
```

## Real-world example

**Batch-processing prompts safely.** Thirty prompts go to a rate-limited, occasionally failing LLM. A semaphore caps concurrency, transient 429s are retried with backoff, every call has a timeout, and a `TaskGroup` keeps the results in input order. The mock server fails every 5th prompt once with a 429.

```python
import asyncio
import random
import time

class RateLimitError(Exception): ...

attempts: dict[int, int] = {}

async def mock_llm(i: int) -> str:
    attempts[i] = attempts.get(i, 0) + 1
    await asyncio.sleep(0.03)
    if i % 5 == 0 and attempts[i] == 1:
        raise RateLimitError("429")
    return f"answer {i}"

async def safe_call(i: int, limit: asyncio.Semaphore, rng: random.Random) -> str:
    for attempt in range(4):
        try:
            async with limit:                              # rate limit
                async with asyncio.timeout(2):             # per-call timeout
                    return await mock_llm(i)
        except RateLimitError:
            await asyncio.sleep(rng.uniform(0, 0.02 * 2 ** attempt))   # backoff with jitter
    raise RuntimeError(f"prompt {i} failed after retries")

async def run_batch(n: int) -> list[str]:
    limit, rng = asyncio.Semaphore(5), random.Random(0)
    async with asyncio.TaskGroup() as tg:
        tasks = [tg.create_task(safe_call(i, limit, rng)) for i in range(n)]
    return [t.result() for t in tasks]                     # input order kept

start = time.perf_counter()
answers = asyncio.run(run_batch(30))
print(answers[:3], "...", answers[-1])
print("retried prompts:", sorted(i for i, n in attempts.items() if n > 1))
print("faster than sequential:", time.perf_counter() - start < 30 * 0.03)
```

```text title="Output"
['answer 0', 'answer 1', 'answer 2'] ... answer 29
retried prompts: [0, 5, 10, 15, 20, 25]
faster than sequential: True
```

- The semaphore wraps only the request itself, so a task sleeping in backoff does not hold a slot.
- Production code usually also tracks **tokens per minute**, reads the `Retry-After` header, and uses a library such as `tenacity` (topic 41).

## Common mistakes

### 1. Firing every request at once

**❌ Wrong**: `gather` over hundreds of calls with no limit overwhelms the provider. This mock server rejects anything beyond 5 concurrent requests.

```python
import asyncio

in_flight = rejected = 0

async def provider() -> str:
    global in_flight, rejected
    in_flight += 1
    try:
        if in_flight > 5:
            rejected += 1
            return "429"
        await asyncio.sleep(0.02)
        return "ok"
    finally:
        in_flight -= 1

async def main() -> None:
    await asyncio.gather(*(provider() for _ in range(20)))
    print("rejected with 429:", rejected)

asyncio.run(main())
```

```text title="Output"
rejected with 429: 15
```

**✅ Correct**: wrap each request in a shared `Semaphore` that matches the provider's limit.

```python
import asyncio

in_flight = rejected = 0
limit = asyncio.Semaphore(5)

async def provider() -> str:
    global in_flight, rejected
    async with limit:
        in_flight += 1
        try:
            if in_flight > 5:
                rejected += 1
                return "429"
            await asyncio.sleep(0.02)
            return "ok"
        finally:
            in_flight -= 1

async def main() -> None:
    await asyncio.gather(*(provider() for _ in range(20)))
    print("rejected with 429:", rejected)

asyncio.run(main())
```

```text title="Output"
rejected with 429: 0
```

### 2. Retrying errors that will never succeed

**❌ Wrong**: retrying **every** exception wastes time and money on permanent failures, such as a bad API key or an invalid request.

```python
import asyncio

class AuthError(Exception): ...
calls = 0

async def call() -> str:
    global calls
    calls += 1
    raise AuthError("401: invalid API key")

async def retry_everything() -> None:
    for attempt in range(5):
        try:
            await call()
        except Exception:
            await asyncio.sleep(0.01)

asyncio.run(retry_everything())
print("calls made:", calls)
```

```text title="Output"
calls made: 5
```

**✅ Correct**: retry only transient errors (429, 503, timeouts), and fail fast on the rest.

```python
import asyncio

class AuthError(Exception): ...
class RateLimitError(Exception): ...
calls = 0

async def call() -> str:
    global calls
    calls += 1
    raise AuthError("401: invalid API key")

async def retry_transient() -> None:
    for attempt in range(5):
        try:
            await call()
            return
        except (RateLimitError, TimeoutError):
            await asyncio.sleep(0.01)

try:
    asyncio.run(retry_transient())
except AuthError as error:
    print(f"failed fast: {error} | calls made: {calls}")
```

```text title="Output"
failed fast: 401: invalid API key | calls made: 1
```

### 3. Leaving a stream open after stopping early

**❌ Wrong**: after `break`, the async generator is **not** closed right away. Its cleanup (closing the HTTP stream) runs later, when the event loop gets around to finalizing it.

```python
import asyncio

async def stream():
    try:
        for token in ["a", "b", "c"]:
            await asyncio.sleep(0.01)
            yield token
    finally:
        print("  stream closed")

async def main() -> None:
    async for token in stream():
        break
    print("handler finished")
    await asyncio.sleep(0.05)

asyncio.run(main())
```

```text title="Output"
handler finished
  stream closed
```

**✅ Correct**: wrap the stream in `contextlib.aclosing()`, so it closes the moment you leave the block.

```python
import asyncio
from contextlib import aclosing

async def stream():
    try:
        for token in ["a", "b", "c"]:
            await asyncio.sleep(0.01)
            yield token
    finally:
        print("  stream closed")

async def main() -> None:
    async with aclosing(stream()) as tokens:
        async for token in tokens:
            break
    print("handler finished")

asyncio.run(main())
```

```text title="Output"
  stream closed
handler finished
```

## When to use it (and when not to)

| Pattern | Use it for |
|---|---|
| `Semaphore` | Any fan-out to an API with concurrency or rate limits |
| Backoff with jitter | Transient errors: 429, 503, timeouts, connection resets |
| `asyncio.timeout` | Every network call, plus an overall deadline per request |
| Async generators + `aclosing` | Streaming LLM tokens to users (SSE, websockets) |
| `as_completed` | Showing or storing results as soon as each finishes |
| `Queue` + workers | Long pipelines (ingestion, embedding) with fixed concurrency and backpressure |

For simple scripts with a few calls, plain sequential code is fine. Add these patterns when volume or reliability matters.

## Common questions

??? question "How do you limit concurrency in asyncio?"

    Create one `asyncio.Semaphore(n)` shared by all tasks, and wrap each request in `async with sem:`. At most n requests run at once, and the rest wait in line. For per-minute limits, combine it with a token-bucket rate limiter.

??? question "What is exponential backoff, and why add jitter?"

    Waiting progressively longer between retries (base × 2^attempt) gives an overloaded service time to recover. Jitter randomizes each wait, so many clients that failed at the same moment do not all retry together (the "thundering herd").

??? question "Which errors should you retry?"

    Transient ones: 429 (rate limit), 5xx server errors such as 502, 503 and 504, timeouts and connection errors. Do not retry 400 (bad request), 401/403 (auth) or 422 (validation): they will fail again. Respect a `Retry-After` header when present.

??? question "How do you stream LLM tokens in async Python?"

    Wrap the provider's streaming response in an async generator that yields tokens, and consume it with `async for`, forwarding each token to the client. Use `aclosing()`, or make sure the stream is closed, when the client disconnects or stops early.

??? question "Why does the cleanup of an async generator run late?"

    Leaving an `async for` with `break` does not close the generator. It is finalized later, by the event loop's async-generator hooks or by garbage collection. `contextlib.aclosing()` (3.10+) closes it deterministically.

??? question "When do you use as_completed vs gather?"

    `gather` returns all results together, in input order, once everything is done. `as_completed` lets you process each result as soon as it finishes, for progress updates or early results. Since 3.13 it supports `async for` directly.

??? question "Why use an asyncio.Queue with workers instead of one big gather?"

    A queue with N workers gives fixed concurrency, backpressure (a bounded queue blocks a fast producer) and constant memory, even for millions of items. `gather` creates every task up front. 3.13 added `Queue.shutdown()` for clean termination.

??? question "How do you keep results in order while running concurrently?"

    Keep the task list in input order and read `task.result()` after the `TaskGroup` exits, or use `gather`, which preserves order. Use `as_completed` only when the completion order is what you want.

## 30-second revision

!!! abstract "Remember"

    - Wrap every API call in a shared `Semaphore` to respect concurrency and rate limits.
    - Retry only transient errors (429, 5xx, timeouts), with exponential backoff and **jitter**, and respect `Retry-After`.
    - Put an `asyncio.timeout` on every call, plus an overall deadline.
    - Stream with async generators, and close them with `aclosing()` when stopping early.
    - `as_completed` for first-come results (async iteration in 3.13+). `gather` or `TaskGroup` for ordered results.
    - Use `Queue(maxsize)` plus workers for big pipelines. `queue.shutdown()` (3.13+) ends workers cleanly.
