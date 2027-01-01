---
icon: lucide/rocket
description: "FastAPI for LLM backends: request validation with Pydantic, dependency injection, async def vs def endpoints, streaming tokens, and lifespan for shared clients."
---

# FastAPI for LLM Backends

**Medium**{ .pri .pri-medium } · FastAPI 0.170 on Python 3.14 · Docs: [FastAPI](https://fastapi.tiangolo.com/) · [async vs def](https://fastapi.tiangolo.com/async/) · [Dependencies](https://fastapi.tiangolo.com/tutorial/dependencies/) · [Lifespan events](https://fastapi.tiangolo.com/advanced/events/) · [Testing](https://fastapi.tiangolo.com/tutorial/testing/)
{ .page-meta }

## In one line

!!! success ""

    FastAPI is an **ASGI** web framework built on Starlette and Pydantic. It reads your **type hints** to validate requests (bad input returns 422 automatically), serialize responses, inject **dependencies** and generate OpenAPI docs. For LLM backends: use `async def` with async clients (never block the event loop), share clients through **lifespan**, stream tokens with `StreamingResponse`, and test in-process with `TestClient`.

## Simple explanation

- **ASGI** (Asynchronous Server Gateway Interface): the standard interface between async Python web apps and servers such as Uvicorn. **WSGI** is the older, synchronous standard (Flask, Django's classic mode).
- **Path operation**: a function bound to an HTTP method and URL, such as `@app.post("/chat")`.
- **Dependency** (`Depends`): a function FastAPI calls for you before the endpoint, for auth, settings or database sessions. Its result is injected as a parameter.
- **Lifespan**: code that runs once at startup and once at shutdown, to create and close shared resources.

**Analogy:** FastAPI is a well-run restaurant front desk. It checks every order against the menu (validation), rejects wrong orders politely (422), assigns a waiter (dependency injection), and keeps shared equipment, like the coffee machine, set up once a day (lifespan), instead of rebuilding it for every customer.

## How it works internally

- At startup, FastAPI **introspects** each endpoint's signature (topic 44). Parameters typed with Pydantic models become JSON bodies, simple types become query or path parameters, and `Depends(...)` becomes injected dependencies. It builds validators and an **OpenAPI** schema from this.
- **`async def` endpoints** run directly on the event loop: great with `await` (async HTTP and database clients), and disastrous with blocking calls. **`def` endpoints** run in a **thread pool**, so blocking code is safe there.
- Responses are validated and filtered through `response_model`, then serialized to JSON.
- `StreamingResponse` sends chunks as a generator yields them, which is ideal for Server-Sent Events (topic 41).

```python
from fastapi import FastAPI
from pydantic import BaseModel, Field

app = FastAPI()

class ChatIn(BaseModel):
    prompt: str = Field(min_length=1)
    temperature: float = Field(0.7, ge=0, le=2)

@app.post("/chat")
def chat(body: ChatIn) -> dict:
    return {"answer": body.prompt.upper()}

schema = app.openapi()                            # generated from the type hints
print(list(schema["paths"]))
print(schema["components"]["schemas"]["ChatIn"]["required"],
      list(schema["components"]["schemas"]["ChatIn"]["properties"]))
```

```text title="Output"
['/chat']
['prompt'] ['prompt', 'temperature']
```

## Key concepts

### Request validation and 422 errors

A Pydantic body model validates every request. Invalid input never reaches your code: FastAPI returns **422** with a list of exactly what is wrong.

```python
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field

app = FastAPI()

class ChatIn(BaseModel):
    prompt: str = Field(min_length=1)
    temperature: float = Field(0.7, ge=0, le=2)

@app.post("/chat")
def chat(body: ChatIn) -> dict:
    return {"answer": body.prompt.upper(), "temperature": body.temperature}

client = TestClient(app)
print(client.post("/chat", json={"prompt": "hi"}).json())
bad = client.post("/chat", json={"prompt": "", "temperature": 3})
print(bad.status_code, [(e["loc"][-1], e["msg"]) for e in bad.json()["detail"]])
```

```text title="Output"
{'answer': 'HI', 'temperature': 0.7}
422 [('prompt', 'String should have at least 1 character'), ('temperature', 'Input should be less than or equal to 2')]
```

### Dependencies: auth, settings, shared logic

`Depends(fn)` runs `fn` before the endpoint and injects its result. Dependencies can read headers, raise `HTTPException`, and depend on other dependencies. Tests can override them.

```python
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.testclient import TestClient

app = FastAPI()
VALID_KEYS = {"fake-key-123": "team-a"}

def current_team(x_api_key: str = Header()) -> str:
    team = VALID_KEYS.get(x_api_key)
    if team is None:
        raise HTTPException(status_code=401, detail="invalid API key")
    return team

@app.get("/usage")
def usage(team: str = Depends(current_team)) -> dict:
    return {"team": team, "tokens_today": 1234}

client = TestClient(app)
print(client.get("/usage", headers={"x-api-key": "wrong"}).json())
print(client.get("/usage", headers={"x-api-key": "fake-key-123"}).json())
```

```text title="Output"
{'detail': 'invalid API key'}
{'team': 'team-a', 'tokens_today': 1234}
```

### `async def` vs `def` endpoints

Four concurrent requests to each endpoint:

- `async def` + `time.sleep` **blocks the loop**, so the requests run one after another.
- `def` + `time.sleep` runs in the **thread pool**, so the requests overlap.
- `async def` + `await asyncio.sleep` is the **non-blocking** async path.

```python
import asyncio
import time

import httpx
from fastapi import FastAPI

app = FastAPI()

@app.get("/async-blocking")
async def async_blocking() -> dict:
    time.sleep(0.2)                               # blocks the event loop!
    return {}

@app.get("/sync")
def sync_endpoint() -> dict:
    time.sleep(0.2)                               # runs in the thread pool
    return {}

@app.get("/async-await")
async def async_await() -> dict:
    await asyncio.sleep(0.2)                      # non-blocking
    return {}

async def main() -> None:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        for path in ["/async-blocking", "/sync", "/async-await"]:
            start = time.perf_counter()
            await asyncio.gather(*(client.get(path) for _ in range(4)))
            elapsed = round((time.perf_counter() - start) / 0.2) * 0.2   # in 0.2s steps
            print(f"{path:<16} 4 requests in about {elapsed:.1f}s")

asyncio.run(main())
```

```text title="Output"
/async-blocking  4 requests in about 0.8s
/sync            4 requests in about 0.2s
/async-await     4 requests in about 0.2s
```

### Streaming tokens with `StreamingResponse`

Return a generator (sync or async) wrapped in `StreamingResponse`. With `media_type="text/event-stream"`, browsers and SDKs read it as Server-Sent Events, token by token.

```python
import asyncio

from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from fastapi.testclient import TestClient

app = FastAPI()

async def fake_llm_tokens(prompt: str):
    for token in ["Fast", "API", " streams", "!"]:
        await asyncio.sleep(0.01)                 # mock model latency
        yield f"data: {token}\n\n"
    yield "data: [DONE]\n\n"

@app.get("/stream")
async def stream(prompt: str) -> StreamingResponse:
    return StreamingResponse(fake_llm_tokens(prompt), media_type="text/event-stream")

with TestClient(app) as client:
    with client.stream("GET", "/stream", params={"prompt": "hi"}) as response:
        print(response.headers["content-type"])
        print([line for line in response.iter_lines() if line])
```

```text title="Output"
text/event-stream; charset=utf-8
['data: Fast', 'data: API', 'data:  streams', 'data: !', 'data: [DONE]']
```

### Lifespan: create shared clients once

Create expensive shared objects, such as HTTP clients, model clients and database pools, once at startup, and close them at shutdown. Store them on `app.state`, and read them in endpoints through `request.app.state`.

```python
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient

@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.http = httpx.AsyncClient(timeout=30)     # one pooled client
    print("startup: client created")
    yield
    await app.state.http.aclose()
    print("shutdown: client closed")

app = FastAPI(lifespan=lifespan)

@app.get("/health")
async def health(request: Request) -> dict:
    return {"client_ready": not request.app.state.http.is_closed}

with TestClient(app) as client:                    # runs startup and shutdown
    print(client.get("/health").json())
```

```text title="Output"
startup: client created
{'client_ready': True}
shutdown: client closed
```

## Real-world example

**A `/v1/chat` endpoint** with API-key auth, a validated request, a shared (mocked) LLM client from lifespan, a plain JSON mode, and a streaming SSE mode.

```python
import asyncio
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import StreamingResponse
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field

class FakeLLM:                                         # stands in for a real SDK client
    async def stream(self, prompt: str):
        for token in f"Echo: {prompt}".split():
            await asyncio.sleep(0.01)
            yield token + " "

@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.llm = FakeLLM()
    yield

app = FastAPI(lifespan=lifespan)

class ChatRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=4000)
    stream: bool = False

class ChatResponse(BaseModel):
    answer: str

def require_key(x_api_key: str = Header()) -> None:
    if x_api_key != "fake-key-123":
        raise HTTPException(status_code=401, detail="invalid API key")

@app.post("/v1/chat", response_model=ChatResponse, dependencies=[Depends(require_key)])
async def chat(body: ChatRequest, request: Request):
    llm: FakeLLM = request.app.state.llm
    if body.stream:
        async def sse():
            async for token in llm.stream(body.prompt):
                yield f"data: {token.strip()}\n\n"
            yield "data: [DONE]\n\n"
        return StreamingResponse(sse(), media_type="text/event-stream")
    return ChatResponse(answer="".join([t async for t in llm.stream(body.prompt)]).strip())

headers = {"x-api-key": "fake-key-123"}
with TestClient(app) as client:
    print(client.post("/v1/chat", json={"prompt": "What is RAG?"}, headers=headers).json())
    with client.stream("POST", "/v1/chat", json={"prompt": "hi there", "stream": True}, headers=headers) as r:
        print([line for line in r.iter_lines() if line])
    print(client.post("/v1/chat", json={"prompt": "x"}).status_code)          # header missing: 422 (a wrong key gives 401)
```

```text title="Output"
{'answer': 'Echo: What is RAG?'}
['data: Echo:', 'data: hi', 'data: there', 'data: [DONE]']
422
```

- Run it for real with `uvicorn app:app --workers 4`, or behind a process manager. The async endpoint plus an async LLM client handles many concurrent chats per worker.
- In production, add rate limiting per key, request IDs, timeouts on the LLM call, and structured logs (topics 30, 40 and 41).

## Common mistakes

### 1. Blocking calls inside `async def` endpoints

**❌ Wrong**: a sync SDK call or `time.sleep` in an `async def` endpoint freezes the event loop, so **every** request waits (see the timing example above: 0.8 s instead of 0.2 s).

```python
import asyncio
import time

import httpx
from fastapi import FastAPI

app = FastAPI()

@app.get("/summarize")
async def summarize() -> dict:
    time.sleep(0.2)                               # e.g. a blocking LLM SDK call
    return {"summary": "..."}

async def main() -> None:
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as client:
        start = time.perf_counter()
        await asyncio.gather(*(client.get("/summarize") for _ in range(4)))
        print(f"4 requests: about {round((time.perf_counter() - start) / 0.2) * 0.2:.1f}s")   # in 0.2s steps

asyncio.run(main())
```

```text title="Output"
4 requests: about 0.8s
```

**✅ Correct**: use an async client and `await` it. For blocking-only libraries, use a plain `def` endpoint (thread pool) or `await asyncio.to_thread(...)`.

```python
import asyncio
import time

import httpx
from fastapi import FastAPI

app = FastAPI()

def blocking_sdk_call() -> str:
    time.sleep(0.2)
    return "..."

@app.get("/summarize")
async def summarize() -> dict:
    return {"summary": await asyncio.to_thread(blocking_sdk_call)}

async def main() -> None:
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as client:
        start = time.perf_counter()
        await asyncio.gather(*(client.get("/summarize") for _ in range(4)))
        print(f"4 requests: {time.perf_counter() - start:.1f}s")

asyncio.run(main())
```

```text title="Output"
4 requests: 0.2s
```

### 2. Creating a client per request

**❌ Wrong**: building an HTTP or LLM client inside the endpoint (or inside a dependency that runs per request) throws away connection pooling, and adds set-up cost to every call.

```python
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

created = 0

class LLMClient:
    def __init__(self) -> None:
        global created
        created += 1                              # imagine TLS handshakes, auth, pools

def get_client() -> LLMClient:
    return LLMClient()                            # a new client on every request

app = FastAPI()

@app.get("/ask")
def ask(client: LLMClient = Depends(get_client)) -> dict:
    return {"ok": True}

with TestClient(app) as http:
    for _ in range(5):
        http.get("/ask")
print("clients created:", created)
```

```text title="Output"
clients created: 5
```

**✅ Correct**: create it once in `lifespan`, and hand out the shared instance.

```python
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request
from fastapi.testclient import TestClient

created = 0

class LLMClient:
    def __init__(self) -> None:
        global created
        created += 1

@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.llm = LLMClient()
    yield

app = FastAPI(lifespan=lifespan)

def get_client(request: Request) -> LLMClient:
    return request.app.state.llm

@app.get("/ask")
def ask(client: LLMClient = Depends(get_client)) -> dict:
    return {"ok": True}

with TestClient(app) as http:
    for _ in range(5):
        http.get("/ask")
print("clients created:", created)
```

```text title="Output"
clients created: 1
```

### 3. Returning internal fields to clients

**❌ Wrong**: returning an internal dict exposes everything in it: costs, prompts, keys.

```python
from fastapi import FastAPI
from fastapi.testclient import TestClient

app = FastAPI()

@app.get("/answer")
def answer() -> dict:
    return {"answer": "Paris", "system_prompt": "You are...", "cost_usd": 0.0021}

print(TestClient(app).get("/answer").json())
```

```text title="Output"
{'answer': 'Paris', 'system_prompt': 'You are...', 'cost_usd': 0.0021}
```

**✅ Correct**: declare a `response_model`. FastAPI filters the output down to the declared fields.

```python
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel

app = FastAPI()

class AnswerOut(BaseModel):
    answer: str

@app.get("/answer", response_model=AnswerOut)
def answer() -> dict:
    return {"answer": "Paris", "system_prompt": "You are...", "cost_usd": 0.0021}

print(TestClient(app).get("/answer").json())
```

```text title="Output"
{'answer': 'Paris'}
```

## When to use it (and when not to)

| Use | For |
|---|---|
| `async def` endpoints | Async LLM SDKs, `httpx.AsyncClient`, async databases, streaming |
| `def` endpoints | Code that uses blocking libraries (it runs in the thread pool) |
| `Depends` | Auth, settings, per-request context, swapping fakes in tests |
| `lifespan` | Shared clients, model loading, connection pools |
| `StreamingResponse` | Token streaming (SSE) |
| `response_model` | Controlling exactly what leaves your API |

For heavy CPU work (local model inference, big batch jobs), use a separate worker service or a task queue, not the web request path.

## Common questions

??? question "What is FastAPI, and why is it popular for LLM backends?"

    An ASGI framework built on Starlette and Pydantic that uses type hints for validation, serialization, dependency injection and automatic OpenAPI docs. Native async support and streaming make it a natural fit for serving LLM calls, which spend most of their time waiting on I/O.

??? question "What is the difference between ASGI and WSGI?"

    WSGI is a synchronous interface: one request per worker thread or process at a time. ASGI is asynchronous: one worker can handle many concurrent requests with `async`/`await`, and it supports websockets and streaming. FastAPI runs on ASGI servers such as Uvicorn.

??? question "When should an endpoint be `async def` versus `def`?"

    Use `async def` when everything inside is non-blocking (awaitable clients). Use `def` when you call blocking libraries: FastAPI runs it in a thread pool, so it does not block the event loop. Never call blocking code directly inside `async def`.

??? question "How does request validation work?"

    FastAPI reads the endpoint's type hints and Pydantic models, parses the body, query and path parameters, and validates them. Invalid input returns a 422 response listing each error's location and message, before your function runs.

??? question "What is dependency injection in FastAPI?"

    Declaring `param = Depends(fn)` makes FastAPI call `fn` (resolving its own dependencies) and pass in the result. It is used for auth, settings, database sessions and shared clients, and tests can replace them with `app.dependency_overrides`.

??? question "How do you stream LLM tokens from FastAPI?"

    Return `StreamingResponse(generator, media_type="text/event-stream")`, where the (async) generator yields `data: ...\n\n` lines as tokens arrive from the model. Clients read them incrementally as Server-Sent Events.

??? question "How do you test FastAPI apps?"

    With `TestClient(app)`, which calls the ASGI app in-process (no network) and runs lifespan events when used as a context manager. Or with `httpx.AsyncClient(transport=ASGITransport(app=app))` for async tests. Override dependencies to inject fakes.

??? question "Where should you create HTTP clients or load models?"

    In the `lifespan` handler, once at startup, stored on `app.state` and closed at shutdown. Creating them per request loses connection pooling, and adds latency and load.

## 30-second revision

!!! abstract "Remember"

    - FastAPI = Starlette (ASGI) + Pydantic: type hints drive validation (422), serialization and OpenAPI docs.
    - `async def` runs on the event loop, so never block it. `def` runs in a thread pool. Offload blocking work with `asyncio.to_thread`.
    - `Depends` for auth, settings and clients (easy to override in tests). `response_model` filters the output.
    - `lifespan` creates shared clients once. `StreamingResponse` with `text/event-stream` streams tokens.
    - Test in-process with `TestClient` or `httpx.ASGITransport`.
    - Keep heavy CPU work out of request handlers.
