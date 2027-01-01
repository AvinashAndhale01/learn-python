---
icon: lucide/table
description: "Python dataclasses, NamedTuple and __slots__: field() defaults, __post_init__, frozen, order and slots options, and when to pick each one."
---

# Dataclasses, NamedTuple & `__slots__`

**High**{ .pri .pri-high } · Python 3.14 · Docs: [dataclasses](https://docs.python.org/3.14/library/dataclasses.html) · [typing.NamedTuple](https://docs.python.org/3.14/library/typing.html#typing.NamedTuple) · [`__slots__`](https://docs.python.org/3.14/reference/datamodel.html#slots)
{ .page-meta }

## In one line

!!! success ""

    `@dataclass` writes the boring methods for you, such as `__init__`, `__repr__` and `__eq__`, from your type-annotated fields. Options add immutability (`frozen=True`), ordering, keyword-only fields and `slots=True`. `NamedTuple` gives you a light, immutable, tuple-based record. `__slots__` replaces the per-instance `__dict__` with fixed slots, which saves memory and blocks attribute typos.

## Simple explanation

- **Dataclass**: a class mainly for holding data. You list the fields, and Python generates the standard methods.
- **Field**: one annotated class attribute, like `name: str`, that becomes an `__init__` parameter.
- **Frozen**: the instance cannot be changed after creation, so it is hashable and safe to share.
- **`__slots__`**: a fixed list of allowed attribute names, stored compactly with no `__dict__`.

**Analogy:** writing a data class by hand is like filling in the same paperwork every time: name, address, signature. `@dataclass` is a form generator. You list the fields once, and it prints the complete form. `__slots__` is a form with a fixed number of boxes: there is no blank space to scribble extra notes, so it is smaller and stricter.

## How it works internally

- `@dataclass` is a **class decorator** (topic 13). It reads the class's `__annotations__`, builds the source code for `__init__`, `__repr__`, `__eq__` and others, and attaches them to the class.
- Defaults are checked when the class is created: an unhashable default such as a list raises `ValueError`, which forces `field(default_factory=list)`.
- `frozen=True` generates a `__setattr__` that raises `FrozenInstanceError`, plus a `__hash__` based on the fields.
- `__slots__` makes the class store attributes in fixed **descriptors** (topic 23) instead of a dict. Since 3.11 normal objects already create their `__dict__` lazily, so the saving is smaller than it used to be, but it is still real.

```python
from dataclasses import dataclass, field

@dataclass
class Document:
    doc_id: str
    text: str
    tags: list[str] = field(default_factory=list)   # a new list per instance

doc = Document("a1", "hello")
print(doc)                                          # generated __repr__
print(doc == Document("a1", "hello"))               # generated __eq__
print(Document.__match_args__)                      # also generated
```

```text title="Output"
Document(doc_id='a1', text='hello', tags=[])
True
('doc_id', 'text', 'tags')
```

## Key concepts

### `field()`, defaults and `__post_init__`

`field()` customizes one field: `default_factory` for mutable defaults, `init=False` for computed fields, `repr=False` to hide secrets, and `compare=False` to leave a field out of equality. `__post_init__` runs after the generated `__init__`, for validation and derived values.

```python
from dataclasses import dataclass, field

@dataclass
class LineItem:
    price: float
    qty: int
    total: float = field(init=False)
    api_key: str = field(default="", repr=False)    # hidden in repr

    def __post_init__(self) -> None:
        if self.qty < 0:
            raise ValueError("qty must be >= 0")
        self.total = self.price * self.qty

print(LineItem(2.5, 4, api_key="fake-key-123"))
try:
    LineItem(1.0, -1)
except ValueError as error:
    print(f"ValueError: {error}")
```

```text title="Output"
LineItem(price=2.5, qty=4, total=10.0)
ValueError: qty must be >= 0
```

### `frozen=True`: immutable and hashable

A frozen dataclass cannot be changed, so it is safe as a dict key or set member, and safe to share between threads. To "change" one, make a modified copy with `dataclasses.replace()`, or `copy.replace()` (3.13+).

```python
import copy
from dataclasses import dataclass, FrozenInstanceError

@dataclass(frozen=True)
class ModelConfig:
    name: str
    temperature: float = 0.7

cfg = ModelConfig("small")
try:
    cfg.temperature = 0.0
except FrozenInstanceError as error:
    print(f"FrozenInstanceError: {error}")
print(copy.replace(cfg, temperature=0.0))
print({cfg: "cached result"}[ModelConfig("small")])  # hashable by value
```

```text title="Output"
FrozenInstanceError: cannot assign to field 'temperature'
ModelConfig(name='small', temperature=0.0)
cached result
```

### `order=True`, `kw_only=True` and `slots=True`

- `order=True` generates `<`, `<=`, `>` and `>=`, comparing the fields as a tuple, in order.
- `kw_only=True` (3.10+) forces keyword arguments, which makes calls clearer.
- `slots=True` (3.10+) generates `__slots__`.

```python
from dataclasses import dataclass, field

@dataclass(order=True)
class Task:
    priority: int
    name: str = field(compare=False)                # not used for sorting

@dataclass(kw_only=True, slots=True)
class Request:
    model: str
    max_tokens: int = 256

print(sorted([Task(2, "summarize"), Task(1, "embed")]))
print(Request(model="small"))
try:
    Request("small")
except TypeError as error:
    print(f"TypeError: {error}")
```

```text title="Output"
[Task(priority=1, name='embed'), Task(priority=2, name='summarize')]
Request(model='small', max_tokens=256)
TypeError: Request.__init__() takes 1 positional argument but 2 were given
```

### `NamedTuple`: an immutable, tuple-based record

`typing.NamedTuple` creates a tuple subclass with named fields. It is immutable, hashable, can be unpacked and indexed, and is very light. Choose it for small fixed records, especially values returned from functions.

```python
from typing import NamedTuple

class Hit(NamedTuple):
    doc_id: str
    score: float = 0.0

hit = Hit("a1", 0.92)
doc_id, score = hit                                 # unpacks like a tuple
print(hit, hit.score, hit[0], Hit._fields)
print(hit._replace(score=0.5))
```

```text title="Output"
Hit(doc_id='a1', score=0.92) 0.92 a1 ('doc_id', 'score')
Hit(doc_id='a1', score=0.5)
```

### `__slots__`: less memory, no surprise attributes

With `__slots__`, instances have no `__dict__`. They take less memory, attribute access is a little faster, and assigning an attribute that is not listed raises an error. That catches typos.

```python
import tracemalloc

class Plain:
    def __init__(self) -> None:
        self.x, self.y = 1, 2

class Slotted:
    __slots__ = ("x", "y")

    def __init__(self) -> None:
        self.x, self.y = 1, 2

for cls in (Plain, Slotted):
    tracemalloc.start()
    objects = [cls() for _ in range(10_000)]
    used, _ = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    print(f"{cls.__name__:<8} ~{used // 10_000} bytes per object")

try:
    Slotted().z = 3
except AttributeError as error:
    print(f"AttributeError: {error}")
```

```text title="Output"
Plain    ~96 bytes per object
Slotted  ~56 bytes per object
AttributeError: 'Slotted' object has no attribute 'z' and no __dict__ for setting new attributes
```

## Real-world example

**Typed records for a RAG pipeline.** A frozen chunk (safe to cache and deduplicate), a mutable result object that collects metrics, and `asdict()` to turn everything into JSON-ready dicts for logging or an API response.

```python
import json
from dataclasses import asdict, dataclass, field

@dataclass(frozen=True, slots=True)
class Chunk:
    doc_id: str
    text: str
    position: int

@dataclass(kw_only=True)
class RetrievalResult:
    query: str
    chunks: list[Chunk] = field(default_factory=list)
    latency_ms: float = 0.0

    @property
    def doc_ids(self) -> list[str]:
        return sorted({c.doc_id for c in self.chunks})

c1 = Chunk("guide", "RAG retrieves first.", 0)
c2 = Chunk("guide", "RAG retrieves first.", 0)     # same content: equal
result = RetrievalResult(query="what is RAG?", chunks=[c1], latency_ms=12.5)
print(c1 == c2, len({c1, c2}))                     # dedup works
print(result.doc_ids)
print(json.dumps(asdict(result)))
```

```text title="Output"
True 1
['guide']
{"query": "what is RAG?", "chunks": [{"doc_id": "guide", "text": "RAG retrieves first.", "position": 0}], "latency_ms": 12.5}
```

- Frozen chunks can be used as set members and cache keys. A mutable result can be filled in step by step.
- Dataclasses do **not** validate types at run time. For data from users, APIs or LLM output, use Pydantic (topic 32).

## Common mistakes

### 1. A mutable default without `default_factory`

**❌ Wrong**: dataclasses reject an unhashable default such as `[]` when the class is created, to stop the shared-list bug (topic 10).

```python
from dataclasses import dataclass

try:
    @dataclass
    class Conversation:
        messages: list[str] = []
except ValueError as error:
    print(f"ValueError: {error}")
```

```text title="Output"
ValueError: mutable default <class 'list'> for field messages is not allowed: use default_factory
```

**✅ Correct**: use `field(default_factory=list)`, which calls `list()` for every new instance.

```python
from dataclasses import dataclass, field

@dataclass
class Conversation:
    messages: list[str] = field(default_factory=list)

a, b = Conversation(), Conversation()
a.messages.append("hi")
print(a.messages, b.messages)
```

```text title="Output"
['hi'] []
```

### 2. Expecting type hints to be enforced

**❌ Wrong**: a dataclass happily accepts a wrong type. The annotation is just a hint.

```python
from dataclasses import dataclass

@dataclass
class Settings:
    max_tokens: int

s = Settings(max_tokens="lots")                    # no error!
print(s, type(s.max_tokens).__name__)
```

```text title="Output"
Settings(max_tokens='lots') str
```

**✅ Correct**: validate in `__post_init__` (or use Pydantic for untrusted input).

```python
from dataclasses import dataclass

@dataclass
class Settings:
    max_tokens: int

    def __post_init__(self) -> None:
        if not isinstance(self.max_tokens, int):
            raise TypeError(f"max_tokens must be int, got {type(self.max_tokens).__name__}")

try:
    Settings(max_tokens="lots")
except TypeError as error:
    print(f"TypeError: {error}")
```

```text title="Output"
TypeError: max_tokens must be int, got str
```

### 3. Mutating an object that is already in a set or dict

**❌ Wrong**: `unsafe_hash=True` forces a hash on a **mutable** dataclass. If you change it after adding it to a set, the set looks in the wrong place and cannot find it.

```python
from dataclasses import dataclass

@dataclass(unsafe_hash=True)
class Key:
    name: str

k = Key("a")
seen = {k}
k.name = "b"                                       # hash changes after insert
print(k in seen, Key("b") in seen)
```

```text title="Output"
False False
```

**✅ Correct**: use `frozen=True` for anything you hash, so it cannot change.

```python
from dataclasses import dataclass, FrozenInstanceError

@dataclass(frozen=True)
class Key:
    name: str

k = Key("a")
seen = {k}
try:
    k.name = "b"
except FrozenInstanceError:
    print("cannot mutate a hashed key")
print(k in seen)
```

```text title="Output"
cannot mutate a hashed key
True
```

## When to use it (and when not to)

| Use | When |
|---|---|
| `@dataclass` | Internal data objects with defaults and methods, built by your own code |
| `@dataclass(frozen=True)` | Values, config and cache keys that must not change |
| `NamedTuple` | Small immutable records, multiple return values, tuple compatibility |
| `slots=True` / `__slots__` | Millions of instances, or when you want to block attribute typos |
| Pydantic `BaseModel` | Untrusted input (JSON, APIs, LLM output) that needs validation and parsing |

Avoid `__slots__` on classes that need dynamic attributes, or that use multiple inheritance with several slotted bases.

## Common questions

??? question "What does @dataclass generate?"

    By default: `__init__`, `__repr__` and `__eq__`, built from the annotated fields, plus `__match_args__`. With options it also adds ordering methods (`order=True`), `__hash__` (`frozen=True` or `unsafe_hash=True`) and `__slots__` (`slots=True`).

??? question "Why does a dataclass reject `tags: list = []`?"

    Default values are shared by all instances, so a mutable default would leak data between them. The dataclass decorator raises `ValueError` for unhashable defaults. Use `field(default_factory=list)` to create a new list per instance.

??? question "What does frozen=True do?"

    It blocks attribute assignment after `__init__` (raising `FrozenInstanceError`) and generates a field-based `__hash__`, so instances can be dict keys and set members. Use `dataclasses.replace()` or `copy.replace()` (3.13+) to make modified copies.

??? question "Dataclass, NamedTuple or Pydantic: when to use which?"

    Use a NamedTuple for tiny immutable records that behave like tuples. Use a dataclass for internal objects with defaults, methods and optional mutability. Use Pydantic when data comes from outside and must be validated and parsed, such as API payloads or LLM JSON.

??? question "What are `__slots__`, and what do they give you?"

    A class attribute listing the allowed instance attributes. Instances then store values in fixed slots instead of a `__dict__`. That uses less memory and gives slightly faster attribute access, and assigning a name that is not listed raises `AttributeError`.

??? question "What are the downsides of __slots__?"

    No dynamic attributes, and no `__dict__` unless you add it to the slots. Each subclass must define its own `__slots__` to keep the benefit. Multiple inheritance from several classes with non-empty slots fails. Weak references need `__weakref__` in the slots.

??? question "Are dataclass type hints enforced?"

    No. They are used to discover the fields, but Python does not check value types at run time. Validate in `__post_init__`, or use Pydantic, which validates and converts types.

??? question "How does `__post_init__` work?"

    The generated `__init__` calls it after assigning all the fields. Use it for validation, for computing `field(init=False)` values, or for normalizing inputs. In a frozen dataclass, set attributes with `object.__setattr__`.

## 30-second revision

!!! abstract "Remember"

    - `@dataclass` generates `__init__`, `__repr__`, `__eq__` and `__match_args__` from annotated fields.
    - Mutable defaults need `field(default_factory=...)`. Validate in `__post_init__`.
    - `frozen=True` makes instances immutable and hashable. Copy with `replace()` or `copy.replace()` (3.13+).
    - `kw_only` and `slots` (3.10+), and `order=True` for sorting.
    - `NamedTuple` is a light immutable tuple record. Pydantic is for validating untrusted data.
    - `__slots__` means no `__dict__`: less memory and no attribute typos. Do not mutate anything that is in a set.
