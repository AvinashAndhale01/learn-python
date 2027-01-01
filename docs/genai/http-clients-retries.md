---
icon: lucide/globe
description: "HTTP clients in Python with httpx: connection pooling, timeouts, raise_for_status(), retries with backoff and Retry-After, async calls and SSE streaming."
---

# HTTP Clients, Retries & Rate Limits

**High**{ .pri .pri-high } · httpx 0.29 on Python 3.14 · Docs: [httpx](https://www.python-httpx.org/) · [httpx clients](https://www.python-httpx.org/advanced/clients/) · [Mock transports](https://www.python-httpx.org/advanced/transports/) · [requests timeouts](https://requests.readthedocs.io/en/latest/user/quickstart/#timeouts)
{ .page-meta }

## In one line

!!! success ""

    Use one long-lived HTTP **client** per service (connection pooling), always set **timeouts**, check status codes with `raise_for_status()`, and retry only **transient** failures (429, 502/503/504, timeouts) with backoff, respecting `Retry-After`. `httpx` gives the same API for sync and async code, supports streaming such as Server-Sent Events, and `httpx.MockTransport` lets you test all of it without a network.

## Simple explanation

- **HTTP client**: the object that sends requests. A **connection pool** keeps TCP/TLS connections open, so later requests skip the slow handshake.
- **Status code**: 2xx means success, 4xx means your request was wrong (do not retry, except 429), and 5xx means the server had trouble (often worth retrying).
- **Timeout**: the maximum time to wait. Without one, a hung server can freeze your program forever.
- **Idempotent**: safe to repeat. GET is idempotent. A POST that charges money is not, unless you send an **idempotency key**.

**Analogy:** a client with a connection pool is like keeping a phone line open to a supplier you call all day, instead of dialing a new number for every question. A timeout is hanging up if nobody answers within a few seconds. Backoff is calling back later, waiting a bit longer each time, when they say "busy, try later" (429).

## How it works internally

- `httpx.Client` / `httpx.AsyncClient` hold a **transport** with a connection pool. Requests to the same host reuse open connections (keep-alive). Creating a new client per request throws all of that away.
- httpx has a **default timeout of 5 seconds** (for connect, read, write and pool). `requests` has **no** default timeout, and its docs warn that without one "your program [can] hang indefinitely".
- httpx does **not** raise exceptions for 4xx/5xx responses. Call `response.raise_for_status()`.
- The **transport** is pluggable: `httpx.MockTransport(handler)` swaps the network for a function that returns responses. That is ideal for unit tests and for these examples.

```python
import httpx

def fake_api(request: httpx.Request) -> httpx.Response:
    return httpx.Response(200, json={"models": ["small", "large"]})

print("default timeout:", httpx.Client().timeout)
with httpx.Client(base_url="https://api.example.com", transport=httpx.MockTransport(fake_api)) as client:
    response = client.get("/v1/models")
    print(response.status_code, response.json())
```

```text title="Output"
default timeout: Timeout(timeout=5.0)
200 {'models': ['small', 'large']}
```

## Key concepts

### Status codes and `raise_for_status()`

A 503 is a normal response object, not an exception. Check it explicitly. `raise_for_status()` raises `HTTPStatusError`, which carries the request and the response for logging.

```python
import httpx

def fake_api(request: httpx.Request) -> httpx.Response:
    return httpx.Response(503, json={"error": "overloaded"})

with httpx.Client(base_url="https://api.example.com", transport=httpx.MockTransport(fake_api)) as client:
    response = client.post("/v1/chat", json={"prompt": "hi"})
    print(response.status_code, response.is_success)
    try:
        response.raise_for_status()
    except httpx.HTTPStatusError as error:
        print("HTTPStatusError:", str(error).splitlines()[0])
```

```text title="Output"
503 False
HTTPStatusError: Server error '503 Service Unavailable' for url 'https://api.example.com/v1/chat'
```

### Timeouts

Set them per client, and override them per request when needed. `httpx.Timeout(10.0, connect=2.0)` lets you fail fast on unreachable hosts while allowing slow responses. Timeouts raise subclasses of `httpx.TimeoutException`.

```python
import httpx

def slow_api(request: httpx.Request) -> httpx.Response:
    raise httpx.ReadTimeout("no response in time", request=request)   # simulated

timeout = httpx.Timeout(10.0, connect=2.0)
print(timeout)
with httpx.Client(timeout=timeout, transport=httpx.MockTransport(slow_api)) as client:
    try:
        client.get("https://api.example.com/v1/slow")
    except httpx.TimeoutException as error:
        print(type(error).__name__, "| is a TransportError:", isinstance(error, httpx.TransportError))
```

```text title="Output"
Timeout(connect=2.0, read=10.0, write=10.0, pool=10.0)
ReadTimeout | is a TransportError: True
```

### Query parameters and JSON bodies

Pass `params=` and `json=` instead of building strings. httpx encodes special characters correctly (see mistake 2) and sets the `Content-Type` header.

```python
import httpx

def echo(request: httpx.Request) -> httpx.Response:
    return httpx.Response(200, json={"url": str(request.url), "body": request.content.decode(),
                                     "type": request.headers["content-type"]})

with httpx.Client(transport=httpx.MockTransport(echo)) as client:
    data = client.post("https://api.example.com/search", params={"q": "RAG & LLM?", "k": 3},
                       json={"filters": {"lang": "en"}}).json()
print(data["url"])
print(data["body"], "|", data["type"])
```

```text title="Output"
https://api.example.com/search?q=RAG+%26+LLM%3F&k=3
{"filters":{"lang":"en"}} | application/json
```

### Async client for concurrent calls

`httpx.AsyncClient` has the same API with `await`. Share **one** client across tasks, so they share its connection pool (topics 39 and 40).

```python
import asyncio
import httpx

def fake_api(request: httpx.Request) -> httpx.Response:
    return httpx.Response(200, json={"doc": request.url.params["id"]})

async def main() -> None:
    async with httpx.AsyncClient(transport=httpx.MockTransport(fake_api)) as client:
        responses = await asyncio.gather(
            *(client.get("https://api.example.com/docs", params={"id": i}) for i in range(3))
        )
        print([r.json()["doc"] for r in responses])

asyncio.run(main())
```

```text title="Output"
['0', '1', '2']
```

### Streaming responses (Server-Sent Events)

LLM APIs stream tokens as **SSE**: lines like `data: {...}` separated by blank lines, ending with a marker such as `data: [DONE]`. `client.stream()` plus `iter_lines()` reads them as they arrive, without loading the whole body.

```python
import json
import httpx

SSE_BODY = 'data: {"token": "Hel"}\n\ndata: {"token": "lo!"}\n\ndata: [DONE]\n\n'

def streaming_api(request: httpx.Request) -> httpx.Response:
    return httpx.Response(200, headers={"content-type": "text/event-stream"}, text=SSE_BODY)

with httpx.Client(transport=httpx.MockTransport(streaming_api)) as client:
    with client.stream("POST", "https://api.example.com/v1/chat", json={"stream": True}) as response:
        for line in response.iter_lines():
            if not line.startswith("data: "):
                continue                              # skip blank separator lines
            payload = line.removeprefix("data: ")
            if payload == "[DONE]":
                break
            print(json.loads(payload)["token"], end="")
print()
```

```text title="Output"
Hello!
```

## Real-world example

**A resilient LLM API call.** One client, timeouts, typed errors, and retries only for 429/5xx and timeouts. It honors `Retry-After` when the server sends one, and otherwise uses backoff with jitter. The mock server answers 429, then 503, then success.

```python
import random
import time
import httpx

RETRYABLE = {429, 502, 503, 504}
replies = iter([
    httpx.Response(429, headers={"Retry-After": "0.05"}, json={"error": "rate limited"}),
    httpx.Response(503, json={"error": "overloaded"}),
    httpx.Response(200, json={"answer": "Paris"}),
])

def mock_server(request: httpx.Request) -> httpx.Response:
    return next(replies)

def wait_time(response: httpx.Response | None, attempt: int, rng: random.Random) -> float:
    if response is not None and "Retry-After" in response.headers:
        return float(response.headers["Retry-After"])            # the server knows best
    return rng.uniform(0, 0.05 * 2 ** attempt)                    # backoff with jitter

def ask(client: httpx.Client, prompt: str, max_attempts: int = 4) -> dict:
    rng = random.Random(7)
    for attempt in range(max_attempts):
        response = None
        try:
            response = client.post("/v1/chat", json={"prompt": prompt})
            if response.status_code not in RETRYABLE:
                response.raise_for_status()                       # 4xx: fail fast
                return response.json()
            reason = f"HTTP {response.status_code}"
        except httpx.TimeoutException:
            reason = "timeout"
        delay = wait_time(response, attempt, rng)
        print(f"attempt {attempt + 1}: {reason}, retrying in {delay:.2f}s")
        time.sleep(delay)
    raise RuntimeError("LLM API unavailable after retries")

with httpx.Client(base_url="https://api.example.com", timeout=httpx.Timeout(30.0, connect=5.0),
                  transport=httpx.MockTransport(mock_server)) as client:
    print(ask(client, "Capital of France?"))
```

```text title="Output"
attempt 1: HTTP 429, retrying in 0.05s
attempt 2: HTTP 503, retrying in 0.03s
{'answer': 'Paris'}
```

- The same function works against the real API: remove `transport=`, and add the base URL and auth headers.
- In production, use a library such as `tenacity` (retry decorators) or your SDK's built-in retries, and log every retry.

## Common mistakes

### 1. Not checking the status code

**❌ Wrong**: the error body is parsed as if it were a success, and the bug shows up later as a confusing `KeyError`.

```python
import httpx

def failing_api(request: httpx.Request) -> httpx.Response:
    return httpx.Response(401, json={"error": "invalid API key"})

with httpx.Client(transport=httpx.MockTransport(failing_api)) as client:
    data = client.get("https://api.example.com/v1/models").json()
    try:
        print(data["models"])
    except KeyError as error:
        print(f"KeyError: {error} (the real problem was a 401)")
```

```text title="Output"
KeyError: 'models' (the real problem was a 401)
```

**✅ Correct**: call `raise_for_status()` before using the body.

```python
import httpx

def failing_api(request: httpx.Request) -> httpx.Response:
    return httpx.Response(401, json={"error": "invalid API key"})

with httpx.Client(transport=httpx.MockTransport(failing_api)) as client:
    response = client.get("https://api.example.com/v1/models")
    try:
        response.raise_for_status()
    except httpx.HTTPStatusError as error:
        print(f"{error.response.status_code}: {error.response.json()['error']}")
```

```text title="Output"
401: invalid API key
```

### 2. Building URLs with string formatting

**❌ Wrong**: the `&` in the user's query starts a **new** parameter, so the server receives a truncated query.

```python
import httpx

def echo(request: httpx.Request) -> httpx.Response:
    return httpx.Response(200, json=dict(request.url.params))

query = "RAG & LLM"
with httpx.Client(transport=httpx.MockTransport(echo)) as client:
    print(client.get(f"https://api.example.com/search?q={query}").json())
```

```text title="Output"
{'q': 'RAG ', ' LLM': ''}
```

**✅ Correct**: pass `params=`, so every value is encoded properly.

```python
import httpx

def echo(request: httpx.Request) -> httpx.Response:
    return httpx.Response(200, json=dict(request.url.params))

query = "RAG & LLM"
with httpx.Client(transport=httpx.MockTransport(echo)) as client:
    print(client.get("https://api.example.com/search", params={"q": query}).json())
```

```text title="Output"
{'q': 'RAG & LLM'}
```

### 3. Letting a timeout crash the whole job

**❌ Wrong**: one slow request raises an unhandled exception, and the results of a long batch are lost.

```python
import httpx

def sometimes_slow(request: httpx.Request) -> httpx.Response:
    if request.url.params["id"] == "2":
        raise httpx.ReadTimeout("timed out", request=request)
    return httpx.Response(200, json={"ok": request.url.params["id"]})

with httpx.Client(transport=httpx.MockTransport(sometimes_slow)) as client:
    try:
        results = [client.get("https://api.example.com/item", params={"id": i}).json() for i in range(4)]
    except httpx.ReadTimeout as error:
        print(f"whole batch failed: {error}")
```

```text title="Output"
whole batch failed: timed out
```

**✅ Correct**: handle `httpx.TimeoutException` per request. Record the failure (or retry it), and keep going.

```python
import httpx

def sometimes_slow(request: httpx.Request) -> httpx.Response:
    if request.url.params["id"] == "2":
        raise httpx.ReadTimeout("timed out", request=request)
    return httpx.Response(200, json={"ok": request.url.params["id"]})

results, failed = [], []
with httpx.Client(transport=httpx.MockTransport(sometimes_slow)) as client:
    for i in range(4):
        try:
            results.append(client.get("https://api.example.com/item", params={"id": i}).json())
        except httpx.TimeoutException:
            failed.append(i)
print(results, "| failed:", failed)
```

```text title="Output"
[{'ok': '0'}, {'ok': '1'}, {'ok': '3'}] | failed: [2]
```

## When to use it (and when not to)

| Do | Don't |
|---|---|
| Create one `Client`/`AsyncClient` per service and reuse it | Create a client per request (no pooling) |
| Set explicit timeouts, with a short `connect` | Rely on "it usually responds quickly" |
| Retry 429/5xx/timeouts with backoff, and honor `Retry-After` | Retry 400/401/403/422, or retry non-idempotent POSTs without an idempotency key |
| Use `params=` / `json=` | Build URLs or JSON with f-strings |
| Test with `MockTransport` | Hit real APIs in unit tests |

When an official SDK exists (most LLM providers have one), use it. It wraps exactly these patterns. Still configure its timeouts and retries.

`httpx2` is the next-generation successor of httpx, from the same author, now maintained under the Pydantic organization. Its core API (`Client`, `AsyncClient`, `MockTransport`) is the same, and Starlette's and FastAPI's `TestClient` now prefer it.

## Common questions

??? question "requests or httpx: which should you use?"

    `requests` is the classic, sync-only library. `httpx` has a very similar API, plus async support (`AsyncClient`), HTTP/2, a default timeout and pluggable transports for testing. Use httpx for new code, especially async services and LLM apps.

??? question "Why should you reuse a client or session?"

    It keeps a connection pool. Requests to the same host reuse open TCP/TLS connections, avoiding a new handshake each time, which is much faster and lighter on the server. It also centralizes configuration: base URL, headers, timeouts.

??? question "Why must you always set timeouts?"

    Without them, a server that never responds can block your program forever. `requests` has no default timeout. httpx defaults to 5 seconds, but you should choose values that fit each API, with a short connect timeout and a longer read timeout for LLM calls.

??? question "How should you handle HTTP 429 Too Many Requests?"

    Slow down and retry later: honor the `Retry-After` header if present, otherwise use exponential backoff with jitter. Also reduce concurrency (a semaphore), and stay under the provider's request and token limits.

??? question "Which requests are safe to retry?"

    Idempotent ones, which give the same result if repeated: GET, PUT, DELETE. Retry POSTs only when the API supports an **idempotency key**, or when the request has no side effects (like most LLM completions). Never blindly retry payments or other writes.

??? question "How does streaming an LLM response over HTTP work?"

    The server keeps the response open and sends Server-Sent Events: `data: <json>` lines separated by blank lines. The client reads them incrementally (`client.stream()` plus `iter_lines()`), parses each event and stops at the end marker.

??? question "How do you test HTTP code without calling real servers?"

    Inject `httpx.MockTransport(handler)`: the handler receives each request and returns a fake response or raises an error. Libraries like `respx` add route matching. That makes tests fast, deterministic and offline.

??? question "Does httpx raise an exception for 404 or 500 responses?"

    No. It returns a normal `Response`. Check `response.is_success` or `status_code`, or call `response.raise_for_status()`, which raises `httpx.HTTPStatusError` for 4xx and 5xx.

## 30-second revision

!!! abstract "Remember"

    - One reused `httpx.Client` / `AsyncClient` per service gives connection pooling and shared config.
    - Always set timeouts (`httpx.Timeout(read, connect=...)`). `requests` has none by default.
    - 4xx/5xx do not raise by themselves: call `raise_for_status()`.
    - Retry only 429/5xx/timeouts, with backoff and jitter, and honor `Retry-After`. Fail fast on other 4xx.
    - Use `params=`/`json=` instead of string building. Stream SSE with `client.stream()` plus `iter_lines()`.
    - Test offline with `httpx.MockTransport`.
