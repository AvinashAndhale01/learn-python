---
icon: lucide/flask-conical
description: "Testing Python with pytest and mocking: fixtures, parametrize, raises and approx, Mock and patch, AsyncMock for async code, and monkeypatch."
---

# Testing with pytest & Mocking

**High**{ .pri .pri-high } · pytest 9.2 on Python 3.14 · Docs: [pytest](https://docs.pytest.org/en/stable/) · [Fixtures](https://docs.pytest.org/en/stable/how-to/fixtures.html) · [Parametrize](https://docs.pytest.org/en/stable/how-to/parametrize.html) · [unittest.mock](https://docs.python.org/3.14/library/unittest.mock.html#where-to-patch)
{ .page-meta }

## In one line

!!! success ""

    **pytest** finds `test_*` functions, runs them, and explains failures in plain `assert` statements. **Fixtures** provide setup and teardown, `@pytest.mark.parametrize` runs one test over many inputs, and `unittest.mock` (`Mock`, `patch`, `AsyncMock`) or pytest's `monkeypatch` replace slow or external parts. For LLM code, mock the model client, so tests are fast, free and deterministic.

## Simple explanation

- **Unit test**: a small, automatic check that one piece of code behaves as expected.
- **Fixture**: reusable setup (and cleanup) that pytest passes into tests by **parameter name**.
- **Mock**: a fake object that stands in for a real dependency (an API client, a database) and records how it was called.
- **Patch**: temporarily replacing a name, such as `app.call_model`, with a mock while a test runs.

**Analogy:** testing a car's dashboard without driving on a real road: you plug the dashboard into a simulator (the mock) that feeds it exact speeds and fuel levels, and you check that the right lights turn on. A fixture is the test bench that is set up before each test and cleaned afterwards.

## How it works internally

- **Discovery**: pytest collects files named `test_*.py` (or `*_test.py`), functions named `test_*`, and `Test*` classes.
- **Assertion rewriting**: pytest rewrites the bytecode of `assert` statements in test modules at import time, so a failure can show the values of each sub-expression.
- **Fixtures** are matched by parameter name, created on demand, cached per **scope** (`function`, `module`, `session`...), and torn down after their `yield`.
- **`patch("a.b.name")`** replaces the attribute `name` on module `a.b` while the test runs, then restores it. You must patch the name **where it is looked up**, not where it was defined (see mistake 1).

The examples write a small test file, run real pytest on it, and print its report. Timings are stripped, because they change between runs.

```python
import re
import subprocess
import sys
from pathlib import Path

Path("test_tokens.py").write_text('''
def count_tokens(text: str) -> int:
    return len(text.split())

def test_count():
    assert count_tokens("hello big world") == 2
''')
result = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "test_tokens.py"],
                        capture_output=True, text=True)
print(re.sub(r" in [\d.]+s", "", result.stdout).strip())
```

```text title="Output"
F                                                                        [100%]
================================== FAILURES ===================================
_________________________________ test_count __________________________________

    def test_count():
>       assert count_tokens("hello big world") == 2
E       AssertionError: assert 3 == 2
E        +  where 3 = count_tokens('hello big world')

test_tokens.py:6: AssertionError
=========================== short test summary info ===========================
FAILED test_tokens.py::test_count - AssertionError: assert 3 == 2
1 failed
```

## Key concepts

### Fixtures: setup, teardown and built-ins

A fixture function provides a value to every test that names it as a parameter. Code after `yield` is the cleanup. Built-in fixtures include `tmp_path` (a fresh temporary directory), `monkeypatch` and `capsys`.

```python
import re
import subprocess
import sys
from pathlib import Path

Path("test_store.py").write_text('''
import pytest

@pytest.fixture
def store():
    data = {"doc-1": "hello"}        # setup: a fresh store for each test
    yield data
    data.clear()                     # teardown

def test_read(store):
    assert store["doc-1"] == "hello"

def test_write(store, tmp_path):
    store["doc-2"] = "world"
    (tmp_path / "out.txt").write_text(store["doc-2"])
    assert (tmp_path / "out.txt").read_text() == "world"
''')
result = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "test_store.py"],
                        capture_output=True, text=True)
print(re.sub(r" in [\d.]+s", "", result.stdout).strip())
```

```text title="Output"
..                                                                       [100%]
2 passed
```

### `parametrize`, `raises` and `approx`

`@pytest.mark.parametrize` turns one test into many cases, each reported separately. `pytest.raises` checks that an error is raised (and its message). `pytest.approx` compares floats safely (topic 4).

```python
import re
import subprocess
import sys
from pathlib import Path

Path("test_chunks.py").write_text('''
import pytest

def chunk(words: list[str], size: int) -> list[list[str]]:
    if size <= 0:
        raise ValueError("size must be positive")
    return [words[i:i + size] for i in range(0, len(words), size)]

@pytest.mark.parametrize("n_words, size, n_chunks", [(10, 3, 4), (6, 3, 2), (0, 5, 0)])
def test_chunk_count(n_words, size, n_chunks):
    assert len(chunk(["w"] * n_words, size)) == n_chunks

def test_invalid_size():
    with pytest.raises(ValueError, match="positive"):
        chunk(["w"], 0)

def test_score():
    assert 0.1 + 0.2 == pytest.approx(0.3)
''')
result = subprocess.run([sys.executable, "-m", "pytest", "-v", "-p", "no:cacheprovider", "test_chunks.py"],
                        capture_output=True, text=True)
print("\n".join(line.split(" PASSED")[0] + " PASSED" for line in result.stdout.splitlines() if "PASSED" in line))
```

```text title="Output"
test_chunks.py::test_chunk_count[10-3-4] PASSED
test_chunks.py::test_chunk_count[6-3-2] PASSED
test_chunks.py::test_chunk_count[0-5-0] PASSED
test_chunks.py::test_invalid_size PASSED
test_chunks.py::test_score PASSED
```

### `Mock`: return values, side effects and call checks

A `Mock` returns `return_value`. `side_effect` can raise errors or return a sequence of values, which is perfect for "fail, then succeed". Afterwards you can check how it was called.

```python
from unittest.mock import Mock

llm = Mock()
llm.complete.side_effect = [TimeoutError("slow"), "Paris"]   # first call fails, second works

try:
    llm.complete("Capital of France?")
except TimeoutError as error:
    print("first call:", error)
print("second call:", llm.complete("Capital of France?"))
print("calls:", llm.complete.call_count)
llm.complete.assert_called_with("Capital of France?")
```

```text title="Output"
first call: slow
second call: Paris
calls: 2
```

### `AsyncMock` for async code

`AsyncMock` returns an awaitable, so it can replace async clients. A sync test can drive async code with `asyncio.run()`. Plugins such as `pytest-asyncio` or `anyio` let you write `async def` tests directly.

```python
import asyncio
from unittest.mock import AsyncMock

async def summarize(client, text: str) -> str:
    reply = await client.complete(f"Summarize: {text}")
    return reply.strip()

client = AsyncMock()
client.complete.return_value = "  RAG retrieves first.  "
print(repr(asyncio.run(summarize(client, "long document"))))
client.complete.assert_awaited_once_with("Summarize: long document")
print("awaited:", client.complete.await_count)
```

```text title="Output"
'RAG retrieves first.'
awaited: 1
```

### `monkeypatch`: environment and attributes

pytest's `monkeypatch` fixture sets environment variables or attributes for one test, and undoes the change afterwards automatically. It is ideal for configuration (topic 42).

```python
import re
import subprocess
import sys
from pathlib import Path

Path("test_config.py").write_text('''
import os

def get_model() -> str:
    return os.environ.get("LLM_MODEL", "small")

def test_default(monkeypatch):
    monkeypatch.delenv("LLM_MODEL", raising=False)
    assert get_model() == "small"

def test_override(monkeypatch):
    monkeypatch.setenv("LLM_MODEL", "large")
    assert get_model() == "large"
''')
result = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "test_config.py"],
                        capture_output=True, text=True)
print(re.sub(r" in [\d.]+s", "", result.stdout).strip())
```

```text title="Output"
..                                                                       [100%]
2 passed
```

## Real-world example

**Testing LLM-dependent code without calling the LLM.** The function under test builds a prompt, calls the model, and retries once on a timeout. The test injects a mock client, simulates a timeout followed by a good answer, and checks the **prompt** that was sent, which is the part your code controls.

```python
import re
import subprocess
import sys
from pathlib import Path

Path("rag.py").write_text('''
def answer(question: str, context: list[str], client) -> str:
    prompt = "Use only this context:\\n" + "\\n".join(context) + f"\\n\\nQuestion: {question}"
    for attempt in range(2):
        try:
            return client.complete(prompt).strip()
        except TimeoutError:
            if attempt == 1:
                raise
''')
Path("test_rag.py").write_text('''
from unittest.mock import Mock
import pytest
from rag import answer

@pytest.fixture
def client():
    return Mock()

def test_retries_once_then_answers(client):
    client.complete.side_effect = [TimeoutError(), " Paris "]
    assert answer("Capital?", ["France's capital is Paris."], client) == "Paris"
    assert client.complete.call_count == 2

def test_prompt_contains_context_and_question(client):
    client.complete.return_value = "ok"
    answer("Capital?", ["doc A", "doc B"], client)
    prompt = client.complete.call_args.args[0]
    assert "doc A" in prompt and "doc B" in prompt and prompt.endswith("Question: Capital?")

def test_gives_up_after_two_timeouts(client):
    client.complete.side_effect = TimeoutError()
    with pytest.raises(TimeoutError):
        answer("Capital?", [], client)
''')
result = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "test_rag.py"],
                        capture_output=True, text=True)
print(re.sub(r" in [\d.]+s", "", result.stdout).strip())
```

```text title="Output"
...                                                                      [100%]
3 passed
```

- Passing the client **as a parameter** (dependency injection) makes mocking trivial, with no `patch` needed.
- Unit tests check **your** logic: prompts, parsing, retries and routing. Judge the model's answer quality separately, with an **evaluation** set.

## Common mistakes

### 1. Patching the name in the wrong module

**❌ Wrong**: `app.py` did `from llm import call_model`, so `app` has its **own** reference. Patching `llm.call_model` does not change it, and the real function runs.

```python
import re
import subprocess
import sys
from pathlib import Path

Path("llm.py").write_text('def call_model(prompt):\n    raise RuntimeError("real network call!")\n')
Path("app.py").write_text('from llm import call_model\n\ndef reply(q):\n    return call_model(f"Q: {q}")\n')
Path("test_app.py").write_text('''
from unittest.mock import patch
import app

def test_reply():
    with patch("llm.call_model", return_value="mocked"):
        assert app.reply("hi") == "mocked"
''')
result = subprocess.run([sys.executable, "-m", "pytest", "-q", "--tb=no", "-rf", "-p", "no:cacheprovider",
                         "test_app.py"], capture_output=True, text=True)
print(re.sub(r" in [\d.]+s", "", result.stdout).strip())
```

```text title="Output"
F                                                                        [100%]
=========================== short test summary info ===========================
FAILED test_app.py::test_reply - RuntimeError: real network call!
1 failed
```

**✅ Correct**: patch where the name is **looked up**: `app.call_model`.

```python
import re
import subprocess
import sys
from pathlib import Path

Path("llm.py").write_text('def call_model(prompt):\n    raise RuntimeError("real network call!")\n')
Path("app.py").write_text('from llm import call_model\n\ndef reply(q):\n    return call_model(f"Q: {q}")\n')
Path("test_app.py").write_text('''
from unittest.mock import patch
import app

def test_reply():
    with patch("app.call_model", return_value="mocked") as fake:
        assert app.reply("hi") == "mocked"
        fake.assert_called_once_with("Q: hi")
''')
result = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "test_app.py"],
                        capture_output=True, text=True)
print(re.sub(r" in [\d.]+s", "", result.stdout).strip())
```

```text title="Output"
.                                                                        [100%]
1 passed
```

### 2. A mock that accepts anything

**❌ Wrong**: a plain `Mock` invents any attribute you ask for. Code that calls a **misspelled** method still "works" in the test, and the bug ships.

```python
from unittest.mock import Mock

class LLMClient:
    def generate(self, prompt: str) -> str:
        return "real"

client = Mock()
result = client.generat("hi")              # typo: passes silently
print(type(result).__name__, "- the test would still pass")
```

```text title="Output"
Mock - the test would still pass
```

**✅ Correct**: give the mock a **spec** (`Mock(spec=...)` or `create_autospec`), so it rejects unknown attributes and wrong signatures.

```python
from unittest.mock import create_autospec

class LLMClient:
    def generate(self, prompt: str) -> str:
        return "real"

client = create_autospec(LLMClient, instance=True)
for call in (lambda: client.generat("hi"), lambda: client.generate()):
    try:
        call()
    except (AttributeError, TypeError) as error:
        print(f"{type(error).__name__}: {error}")
```

```text title="Output"
AttributeError: Mock object has no attribute 'generat'
TypeError: missing a required argument: 'prompt'
```

### 3. Tests that share state

**❌ Wrong**: a module-level list is shared by all tests, so each one depends on what the others did. The result changes with test order.

```python
import re
import subprocess
import sys
from pathlib import Path

Path("test_history.py").write_text('''
history = []                          # shared by every test

def test_add():
    history.append("hi")
    assert history == ["hi"]

def test_starts_empty():
    assert history == []              # fails: test_add already ran
''')
result = subprocess.run([sys.executable, "-m", "pytest", "-q", "--tb=no", "-rf", "-p", "no:cacheprovider",
                         "test_history.py"], capture_output=True, text=True)
print(re.sub(r" in [\d.]+s", "", result.stdout).strip())
```

```text title="Output"
.F                                                                       [100%]
=========================== short test summary info ===========================
FAILED test_history.py::test_starts_empty - AssertionError: assert ['hi'] == []
1 failed, 1 passed
```

**✅ Correct**: create fresh state in a fixture, so every test is independent.

```python
import re
import subprocess
import sys
from pathlib import Path

Path("test_history.py").write_text('''
import pytest

@pytest.fixture
def history():
    return []                         # new list for each test

def test_add(history):
    history.append("hi")
    assert history == ["hi"]

def test_starts_empty(history):
    assert history == []
''')
result = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "test_history.py"],
                        capture_output=True, text=True)
print(re.sub(r" in [\d.]+s", "", result.stdout).strip())
```

```text title="Output"
..                                                                       [100%]
2 passed
```

## When to use it (and when not to)

| Tool | Use for |
|---|---|
| Plain `assert` + pytest | All unit tests (clear failure output) |
| Fixtures | Shared setup: clients, temp files, test data, app instances |
| `parametrize` | Many input/output cases for one behavior |
| `Mock` / `AsyncMock` with a spec | Replacing external services (LLMs, HTTP, databases) |
| `patch` | Replacing a name you cannot inject (always patch where it is used) |
| `monkeypatch` | Environment variables and simple attribute swaps |
| `httpx.MockTransport` | Testing HTTP code at the transport level (topic 41) |

Do not mock what you own and can run cheaply (pure functions, data classes). Mock the **boundaries**: network, time, randomness and external APIs.

## Common questions

??? question "Why use pytest instead of unittest?"

    pytest needs no classes or `self.assertEqual`: plain `assert` gives detailed failure messages thanks to assertion rewriting. It adds fixtures with dependency injection and scopes, parametrization, and a large plugin ecosystem. It also runs existing `unittest` tests.

??? question "What are fixtures, and what are their scopes?"

    Functions decorated with `@pytest.fixture` that provide setup (and teardown after `yield`) to the tests that request them by parameter name. The scope controls how often they are created: `function` (the default), `class`, `module`, `package` or `session`.

??? question "What does parametrize do?"

    `@pytest.mark.parametrize("a, b", [...])` runs the same test function once for each set of arguments. Each case is reported as its own test, which removes duplicated tests and makes edge cases explicit.

??? question "How do you mock an external API call, and where should you patch?"

    Prefer injecting a fake client. Otherwise use `unittest.mock.patch("module.name")`, targeting the module where the name is **looked up** at run time. If `app.py` did `from llm import call_model`, patch `app.call_model`.

??? question "What is the difference between Mock, MagicMock, AsyncMock and autospec?"

    `Mock` creates attributes on demand. `MagicMock` also supports magic methods (`__len__`, `__iter__`...). `AsyncMock` returns awaitables, for async code. `create_autospec` (or `spec=`) restricts a mock to the real object's attributes and signatures, which catches typos and wrong calls.

??? question "How do you test async code?"

    Run it with `asyncio.run()` inside a normal test, or use a plugin (`pytest-asyncio`, `anyio`) to write `async def` tests. Replace async dependencies with `AsyncMock`, and assert with `assert_awaited_once_with`.

??? question "How do you test code that calls an LLM?"

    Mock the model client in unit tests, to test your prompt building, parsing, validation, retries and tool routing deterministically. Test real model behavior separately with evaluation datasets, golden answers and scoring (often run in CI on a schedule), using temperature 0 where possible.

??? question "What is the difference between monkeypatch and patch?"

    Both replace things temporarily. `monkeypatch` is a pytest fixture with simple methods (`setattr`, `setenv`, `delenv`) that undoes changes after the test. `unittest.mock.patch` also creates a `Mock` for you, and works as a decorator or context manager outside pytest too.

## 30-second revision

!!! abstract "Remember"

    - pytest: `test_*.py` and `test_*` functions, plain `assert` (rewritten for rich messages).
    - Fixtures provide setup and teardown (`yield`), with scopes. Built-ins: `tmp_path`, `monkeypatch`, `capsys`.
    - `parametrize` for many cases, `pytest.raises(..., match=)`, `pytest.approx` for floats.
    - `Mock` (`return_value`, `side_effect`, `assert_called_with`), `AsyncMock` for async code, and always a **spec** (`create_autospec`).
    - Patch where the name is **used** (`app.call_model`), or better, inject dependencies.
    - Mock LLMs in unit tests, and judge model quality with separate evaluations. Keep tests independent.
