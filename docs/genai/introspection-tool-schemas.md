---
icon: lucide/scan-search
description: "Python introspection for LLM tools: getattr, inspect.signature, docstrings and type hints, turning functions into JSON tool schemas, and validating arguments."
---

# Introspection & Function-to-Tool Schemas

**Medium**{ .pri .pri-medium } · Python 3.14 · Docs: [inspect](https://docs.python.org/3.14/library/inspect.html) · [inspect.signature](https://docs.python.org/3.14/library/inspect.html#inspect.signature) · [typing.get_type_hints](https://docs.python.org/3.14/library/typing.html#typing.get_type_hints) · [Pydantic JSON Schema](https://docs.pydantic.dev/latest/concepts/json_schema/)
{ .page-meta }

## In one line

!!! success ""

    **Introspection** means examining objects at run time: their attributes (`dir`, `getattr`), signatures (`inspect.signature`), docstrings and type hints (`get_type_hints`). Agent frameworks use it to turn plain Python functions into **LLM tools**: the name, the docstring and the typed parameters become a JSON Schema the model can call. Your code then **validates** the model's arguments and dispatches only to **registered** functions.

## Simple explanation

- **Introspection**: a program asking questions about its own objects, such as "what parameters does this function take?"
- **Signature**: a function's parameters (names, kinds, defaults, types) and its return type.
- **Tool (function) calling**: the LLM receives descriptions of your functions, and replies with "call `search_docs` with `{"query": "RAG"}`". Your code runs it and sends back the result.
- **JSON Schema**: a standard JSON format for describing data shapes. LLM APIs use it to describe tool parameters.

**Analogy:** introspection is reading the label on a machine: its name, what it does, and which inputs it takes and of what kind. An agent framework copies those labels into a catalog (tool schemas) and gives the catalog to the LLM. When the LLM orders "machine X with these inputs", a clerk checks the order against the catalog (validation) before pressing any button.

## How it works internally

- A function object carries its own metadata: `__name__`, `__doc__`, `__defaults__`, `__kwdefaults__`, its annotations (evaluated lazily since 3.14), and `__code__`.
- `inspect.signature(fn)` builds a `Signature` of `Parameter` objects from that metadata. It **follows `__wrapped__`**, so functions decorated with `functools.wraps` still report their real parameters (topic 13).
- `typing.get_type_hints(fn)` resolves annotations into real type objects (`annotationlib` gives more control in 3.14).
- Tool frameworks convert parameter types into JSON Schema types (`str` → `"string"`, `int` → `"integer"`, `Literal` → `"enum"`), mark parameters without defaults as `required`, and use the docstring as the description.

```mermaid
sequenceDiagram
    participant App
    participant LLM
    participant Tool as Python function
    App->>LLM: prompt + tool schemas (name, description, JSON Schema)
    LLM-->>App: tool call: search_docs({"query": "RAG", "k": "2"})
    App->>App: look up the registry, validate the arguments
    App->>Tool: search_docs(query="RAG", k=2)
    Tool-->>App: result
    App->>LLM: tool result, so the model can write the final answer
```

```python
import inspect
from typing import Literal

def search_docs(query: str, k: int = 3, lang: Literal["en", "es"] = "en") -> list[str]:
    """Search the knowledge base and return the top-k passages."""
    return [query] * k

sig = inspect.signature(search_docs)
print(sig)
for name, param in sig.parameters.items():
    required = param.default is inspect.Parameter.empty
    print(f"  {name}: {param.annotation}, required={required}")
print(inspect.getdoc(search_docs))
```

```text title="Output"
(query: str, k: int = 3, lang: Literal['en', 'es'] = 'en') -> list[str]
  query: <class 'str'>, required=True
  k: <class 'int'>, required=False
  lang: typing.Literal['en', 'es'], required=False
Search the knowledge base and return the top-k passages.
```

## Key concepts

### Dynamic attribute access: `getattr`, `hasattr`, `setattr`, `vars`

These let code work with attribute names that are only known at run time (from config, user input or an LLM). `dir()` lists every attribute, including inherited ones. `vars()` shows only the object's own `__dict__`.

```python
class Config:
    model = "small"

    def __init__(self) -> None:
        self.temperature = 0.2

cfg = Config()
field = "temperature"                                   # known only at run time
print(getattr(cfg, field), getattr(cfg, "top_p", 1.0)) # default if missing
setattr(cfg, "top_p", 0.9)
print(hasattr(cfg, "model"), vars(cfg))
print([name for name in dir(cfg) if not name.startswith("_")])
```

```text title="Output"
0.2 1.0
True {'temperature': 0.2, 'top_p': 0.9}
['model', 'temperature', 'top_p']
```

### Docstrings and type hints

`inspect.getdoc()` returns a cleaned docstring, with indentation removed. `typing.get_type_hints()` returns the evaluated annotations, which is what schema builders need.

```python
import inspect
from typing import get_type_hints

def summarize(text: str, max_words: int = 50) -> str:
    """Summarize text.

        Keeps the summary under max_words words.
    """
    return text

print(repr(summarize.__doc__.splitlines()[2]))         # raw, still indented
print(inspect.getdoc(summarize).splitlines())          # cleaned
print(get_type_hints(summarize))
```

```text title="Output"
'Keeps the summary under max_words words.'
['Summarize text.', '', 'Keeps the summary under max_words words.']
{'text': <class 'str'>, 'max_words': <class 'int'>, 'return': <class 'str'>}
```

### Classifying objects with `inspect`

`inspect` answers questions like "is this a coroutine function, a class or a method?". Frameworks use these checks to call things correctly, for example `await` only for async tools.

```python
import inspect

async def fetch_url(url: str) -> str:
    return url

class Retriever:
    def search(self, q: str) -> list[str]:
        return [q]

for obj in (fetch_url, Retriever, Retriever().search, len):
    kinds = [check.__name__ for check in (inspect.iscoroutinefunction, inspect.isclass,
             inspect.ismethod, inspect.isbuiltin) if check(obj)]
    print(f"{getattr(obj, '__name__', obj)!s:<10} {kinds}")
```

```text title="Output"
fetch_url  ['iscoroutinefunction']
Retriever  ['isclass']
search     ['ismethod']
len        ['isbuiltin']
```

### From a signature to a JSON tool schema

This is the core trick of agent frameworks: build a Pydantic model from the signature's parameters, then ask it for its JSON Schema. Required parameters, defaults and `Literal` choices come out automatically.

```python
import inspect
import json
from typing import Literal

from pydantic import create_model

def search_docs(query: str, k: int = 3, lang: Literal["en", "es"] = "en") -> list[str]:
    """Search the knowledge base and return the top-k passages."""
    return [query] * k

def tool_schema(fn) -> dict:
    params = inspect.signature(fn).parameters
    fields = {name: (p.annotation, ... if p.default is p.empty else p.default) for name, p in params.items()}
    model = create_model(fn.__name__, **fields)
    return {"name": fn.__name__, "description": inspect.getdoc(fn), "parameters": model.model_json_schema()}

print(json.dumps(tool_schema(search_docs), indent=2))
```

```text title="Output"
{
  "name": "search_docs",
  "description": "Search the knowledge base and return the top-k passages.",
  "parameters": {
    "properties": {
      "query": {
        "title": "Query",
        "type": "string"
      },
      "k": {
        "default": 3,
        "title": "K",
        "type": "integer"
      },
      "lang": {
        "default": "en",
        "enum": [
          "en",
          "es"
        ],
        "title": "Lang",
        "type": "string"
      }
    },
    "required": [
      "query"
    ],
    "title": "search_docs",
    "type": "object"
  }
}
```

### Validating the LLM's arguments

LLM arguments are untrusted JSON: they may have wrong types, missing fields or invented values. `pydantic.validate_call` checks them against the same type hints, coercing safe cases (`"2"` → `2`) and rejecting the rest with clear errors that you can send back to the model.

```python
from typing import Literal

from pydantic import ValidationError, validate_call

@validate_call
def search_docs(query: str, k: int = 3, lang: Literal["en", "es"] = "en") -> list[str]:
    return [f"{query} ({lang})"] * k

print(search_docs(**{"query": "RAG", "k": "2"}))
try:
    search_docs(**{"query": "RAG", "lang": "fr"})
except ValidationError as error:
    print(error.errors()[0]["loc"], error.errors()[0]["msg"])
```

```text title="Output"
['RAG (en)', 'RAG (en)']
('lang',) Input should be 'en' or 'es'
```

## Real-world example

**A minimal tool-calling layer.** A `@tool` decorator registers functions, generates their schemas through introspection, and wraps them with validation. `dispatch()` executes a (mocked) LLM tool call, and returns either the result or an error message the model can use to correct itself.

```python
import inspect
import json
from typing import Literal

from pydantic import ValidationError, create_model, validate_call

TOOLS: dict[str, dict] = {}

def tool(fn):
    params = inspect.signature(fn).parameters
    fields = {n: (p.annotation, ... if p.default is p.empty else p.default) for n, p in params.items()}
    TOOLS[fn.__name__] = {
        "run": validate_call(fn),
        "schema": {"name": fn.__name__, "description": inspect.getdoc(fn),
                   "parameters": create_model(fn.__name__, **fields).model_json_schema()},
    }
    return fn

@tool
def get_weather(city: str, unit: Literal["c", "f"] = "c") -> str:
    """Get the current weather for a city."""
    return f"22 degrees {unit.upper()} in {city}"

@tool
def add(a: int, b: int) -> int:
    """Add two integers."""
    return a + b

def dispatch(call: dict) -> str:
    entry = TOOLS.get(call["name"])
    if entry is None:
        return f"error: unknown tool {call['name']!r}"
    try:
        return str(entry["run"](**json.loads(call["arguments"])))
    except ValidationError as error:
        return "error: " + "; ".join(f"{e['loc'][0]}: {e['msg']}" for e in error.errors())

print([t["schema"]["name"] for t in TOOLS.values()])
for call in [
    {"name": "get_weather", "arguments": '{"city": "Pune"}'},
    {"name": "add", "arguments": '{"a": "2", "b": 3}'},
    {"name": "add", "arguments": '{"a": "two", "b": 3}'},
    {"name": "delete_files", "arguments": "{}"},
]:
    print(f"{call['name']}: {dispatch(call)}")
```

```text title="Output"
['get_weather', 'add']
get_weather: 22 degrees C in Pune
add: 5
add: error: a: Input should be a valid integer, unable to parse string as an integer
delete_files: error: unknown tool 'delete_files'
```

- The schemas in `TOOLS[...]["schema"]` are what you pass to the LLM API's `tools` parameter.
- Only registered names can run (an allow-list), and every argument is validated before your code executes.

## Common mistakes

### 1. A decorator without `functools.wraps`

**❌ Wrong**: the wrapper hides the real signature and docstring, so the generated tool schema is empty and useless.

```python
import inspect

def logged(fn):
    def wrapper(*args, **kwargs):
        return fn(*args, **kwargs)
    return wrapper

@logged
def search_docs(query: str, k: int = 3) -> list[str]:
    """Search the knowledge base."""
    return [query] * k

print(search_docs.__name__, inspect.signature(search_docs), inspect.getdoc(search_docs))
```

```text title="Output"
wrapper (*args, **kwargs) None
```

**✅ Correct**: use `functools.wraps`. `inspect.signature` follows `__wrapped__` to the original function.

```python
import functools
import inspect

def logged(fn):
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        return fn(*args, **kwargs)
    return wrapper

@logged
def search_docs(query: str, k: int = 3) -> list[str]:
    """Search the knowledge base."""
    return [query] * k

print(search_docs.__name__, inspect.signature(search_docs), inspect.getdoc(search_docs))
```

```text title="Output"
search_docs (query: str, k: int = 3) -> list[str] Search the knowledge base.
```

### 2. Dispatching tool calls with `getattr` on a module

**❌ Wrong**: looking up **any** name the LLM sends lets it call helpers you never meant to expose. A prompt-injected document could trigger them.

```python
import types

toolbox = types.SimpleNamespace(
    get_weather=lambda city: f"sunny in {city}",
    _reset_database=lambda: "!! database wiped",      # internal helper
)

llm_call = {"name": "_reset_database", "arguments": {}}
print(getattr(toolbox, llm_call["name"])(**llm_call["arguments"]))
```

```text title="Output"
!! database wiped
```

**✅ Correct**: dispatch only through an explicit **registry** (an allow-list) of public tools.

```python
REGISTRY = {"get_weather": lambda city: f"sunny in {city}"}

def dispatch(call: dict) -> str:
    fn = REGISTRY.get(call["name"])
    if fn is None:
        return f"refused: {call['name']!r} is not an allowed tool"
    return fn(**call["arguments"])

print(dispatch({"name": "_reset_database", "arguments": {}}))
print(dispatch({"name": "get_weather", "arguments": {"city": "Pune"}}))
```

```text title="Output"
refused: '_reset_database' is not an allowed tool
sunny in Pune
```

### 3. Trusting the LLM's arguments

**❌ Wrong**: a wrong type flows deep into your code and fails with a confusing error, or worse, does not fail at all.

```python
import json

def add_days(date_offset: int, days: int) -> int:
    return date_offset + days

args = json.loads('{"date_offset": "10", "days": 5}')   # the model sent a string
try:
    print(add_days(**args))
except TypeError as error:
    print(f"TypeError: {error}")
```

```text title="Output"
TypeError: can only concatenate str (not "int") to str
```

**✅ Correct**: validate at the boundary (`validate_call` or a Pydantic model), converting safe cases and rejecting the rest with messages the LLM can act on.

```python
import json

from pydantic import ValidationError, validate_call

@validate_call
def add_days(date_offset: int, days: int) -> int:
    return date_offset + days

print(add_days(**json.loads('{"date_offset": "10", "days": 5}')))
try:
    add_days(**json.loads('{"date_offset": "ten", "days": 5}'))
except ValidationError as error:
    print("tell the model:", error.errors()[0]["msg"])
```

```text title="Output"
15
tell the model: Input should be a valid integer, unable to parse string as an integer
```

## When to use it (and when not to)

| Use introspection for | Avoid it for |
|---|---|
| Frameworks: tool registries, CLI generators, dependency injection, serializers | Normal business logic (call things directly) |
| Generating schemas and docs from code (one source of truth) | Looking up functions from untrusted names without an allow-list |
| Debugging and exploring objects in the REPL | Clever tricks that make control flow invisible |

Most LLM SDKs and agent frameworks already generate tool schemas from type hints and docstrings. Knowing how it works helps you write tool functions that produce good schemas.

## Common questions

??? question "What is introspection in Python?"

    The ability to examine objects at run time: their type, attributes, methods, signatures, docstrings and annotations. Tools include `type()`, `dir()`, `vars()`, `getattr()`, `hasattr()`, and the `inspect` and `typing` modules.

??? question "How do you get a function's parameters and defaults?"

    `inspect.signature(fn)` returns a `Signature` whose `.parameters` map names to `Parameter` objects, each with its kind, default (or `Parameter.empty`) and annotation. It also works on classes, methods and functions decorated with `functools.wraps`.

??? question "What are getattr, hasattr and setattr used for?"

    Reading, checking and setting attributes whose names are known only at run time, such as config keys or plugin names. `getattr(obj, name, default)` avoids an `AttributeError`. Never use them with untrusted names without an allow-list.

??? question "What is the difference between `__annotations__` and get_type_hints?"

    `__annotations__` gives the raw annotation dict (lazily evaluated in 3.14). `typing.get_type_hints()` resolves them into real type objects, handles string or forward references and inheritance, and is what schema generators should use. `annotationlib` (3.14) offers formats such as strings or forward references.

??? question "How do agent frameworks turn Python functions into LLM tools?"

    They introspect each function: the name becomes the tool name, the docstring the description, and `inspect.signature` plus the type hints become a JSON Schema for the parameters (required = no default). When the LLM returns a tool call, they validate the JSON arguments and invoke the function.

??? question "Why must you validate tool-call arguments?"

    LLM output is untrusted. Arguments may have wrong types, missing fields, invented enum values or malicious content from prompt injection. Validation (Pydantic, `validate_call`) rejects or safely converts them, and the error messages can be sent back so the model can retry.

??? question "Does inspect.signature work on decorated functions?"

    Yes, if the decorator used `functools.wraps`, which sets `__wrapped__`. `inspect.signature` follows that attribute to the original function. Without `wraps`, you only see the wrapper's `(*args, **kwargs)`.

??? question "What is the difference between dir() and vars()?"

    `dir(obj)` lists all attribute names reachable on the object, including those from its class and base classes, plus special methods. `vars(obj)` returns only the object's own `__dict__` (its instance attributes), and fails for objects without one, such as slotted ones.

## 30-second revision

!!! abstract "Remember"

    - Introspection: `type`, `dir`, `vars`, `getattr`/`hasattr`/`setattr`, `inspect`, `get_type_hints`.
    - `inspect.signature(fn).parameters` gives names, kinds, defaults and annotations. It follows `functools.wraps`.
    - Tool schema = name + docstring + JSON Schema of the parameters (Pydantic `create_model(...).model_json_schema()`).
    - Required = no default. `Literal` becomes `enum`. Good type hints and docstrings make good tools.
    - Validate LLM arguments (`validate_call`) and send errors back so the model can retry.
    - Dispatch only through an explicit allow-list registry, never `getattr` on untrusted names.
