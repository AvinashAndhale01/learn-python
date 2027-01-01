---
icon: lucide/plug
description: "Python abstract base classes vs Protocols: duck typing, abc.ABC and @abstractmethod, collections.abc, structural typing and @runtime_checkable."
---

# Abstract Base Classes & Protocols

**Medium**{ .pri .pri-medium } · Python 3.14 · Docs: [abc](https://docs.python.org/3.14/library/abc.html) · [collections.abc](https://docs.python.org/3.14/library/collections.abc.html) · [typing.Protocol](https://docs.python.org/3.14/library/typing.html#typing.Protocol) · [Duck typing](https://docs.python.org/3.14/glossary.html#term-duck-typing)
{ .page-meta }

## In one line

!!! success ""

    Python uses **duck typing**: if an object has the methods you need, you can use it. An **Abstract Base Class** (`abc.ABC` with `@abstractmethod`) declares an interface that subclasses **must** implement, and a class missing a method cannot even be instantiated. A **Protocol** (`typing.Protocol`) declares an interface that any class matches **by its shape**, with no inheritance. Type checkers verify it.

## Simple explanation

- **Interface**: the set of methods a piece of code expects an object to have.
- **Duck typing**: "if it walks like a duck and quacks like a duck, it is a duck". Check behavior, not the class name.
- **Nominal typing** (ABC): compatible only if you **inherit** from the base class.
- **Structural typing** (Protocol): compatible if you **have** the right methods, whatever your class is.

**Analogy:** an ABC is a job that requires a specific certificate. You must have formally trained (inherited) to be hired. A Protocol is a job that only needs the skills: anyone who can actually do the tasks (has the methods) qualifies, wherever they learned them.

## How it works internally

- `ABC` uses the metaclass `ABCMeta`. When the class is created, it records the methods that are still abstract in `__abstractmethods__`. Creating an instance checks this set and raises `TypeError` if it is not empty.
- ABCs can recognize classes **without inheritance** through `__subclasshook__`. For example, `collections.abc.Iterable` accepts any class that defines `__iter__`.
- `Protocol` is checked mainly by **static type checkers** (mypy, pyright). With `@runtime_checkable`, `isinstance()` also works, but it checks only that the **names exist**, not their signatures or types.

```python
from abc import ABC, abstractmethod
from collections.abc import Iterable

class VectorStore(ABC):
    @abstractmethod
    def add(self, text: str) -> None: ...

    @abstractmethod
    def search(self, query: str) -> list[str]: ...

print(sorted(VectorStore.__abstractmethods__))

class Bag:                                  # does not inherit from Iterable
    def __iter__(self):
        return iter([1, 2])

print(isinstance(Bag(), Iterable))          # recognized by __subclasshook__
```

```text title="Output"
['add', 'search']
True
```

## Key concepts

### Duck typing

Just call the method. Any object that provides it works. This is the default style in Python, and the reason for the EAFP habit: try it, and handle the error (topic 25).

```python
class FileSource:
    def read(self) -> str:
        return "text from a file"

class APISource:
    def read(self) -> str:
        return "text from an API"

def load(source) -> str:                    # no type check: it just calls read()
    return source.read().upper()

print(load(FileSource()), "|", load(APISource()))
```

```text title="Output"
TEXT FROM A FILE | TEXT FROM AN API
```

### `abc.ABC` and `@abstractmethod`

An ABC enforces the interface **at instantiation time**. A subclass that forgets a method fails immediately, with a clear message, instead of failing later deep inside a request. An ABC can also hold shared concrete code.

```python
from abc import ABC, abstractmethod

class VectorStore(ABC):
    @abstractmethod
    def add(self, text: str) -> None: ...

    @abstractmethod
    def search(self, query: str) -> list[str]: ...

    def add_many(self, texts: list[str]) -> None:   # concrete, shared
        for text in texts:
            self.add(text)

class InMemoryStore(VectorStore):
    def __init__(self) -> None:
        self.texts: list[str] = []

    def add(self, text: str) -> None:
        self.texts.append(text)

    def search(self, query: str) -> list[str]:
        return [t for t in self.texts if query in t]

store = InMemoryStore()
store.add_many(["rag basics", "python tips"])
print(store.search("rag"))
try:
    VectorStore()
except TypeError as error:
    print(f"TypeError: {error}")
```

```text title="Output"
['rag basics']
TypeError: Can't instantiate abstract class VectorStore without an implementation for abstract methods 'add', 'search'
```

### `collections.abc`: ready-made interfaces with free methods

Inherit from `collections.abc.Sequence`, implement only `__getitem__` and `__len__`, and you get `__contains__`, `__iter__`, `__reversed__`, `index()` and `count()` for free.

```python
from collections.abc import Sequence

class Docs(Sequence):
    def __init__(self, items: list[str]) -> None:
        self._items = items

    def __getitem__(self, index):
        return self._items[index]

    def __len__(self) -> int:
        return len(self._items)

docs = Docs(["a", "b", "a"])
print("b" in docs, docs.count("a"), docs.index("b"), list(reversed(docs)))
```

```text title="Output"
True 2 1 ['a', 'b', 'a']
```

### `typing.Protocol`: structural typing

A Protocol (3.8+) describes the methods a type needs. Any class with matching methods satisfies it, with no inheritance or registration. This is duck typing that a type checker can verify.

```python
from typing import Protocol

class Embedder(Protocol):
    def embed(self, text: str) -> list[float]: ...

class FakeEmbedder:                          # no inheritance from Embedder
    def embed(self, text: str) -> list[float]:
        return [float(len(text))]

def index_text(text: str, embedder: Embedder) -> list[float]:
    return embedder.embed(text)

print(index_text("hello", FakeEmbedder()))   # mypy also accepts this
```

```text title="Output"
[5.0]
```

### `@runtime_checkable`: what `isinstance` really checks

`@runtime_checkable` lets you call `isinstance()` with a Protocol. It only checks that the attribute **names** exist. It does not check signatures, return types, or even whether the attribute is callable.

```python
from typing import Protocol, runtime_checkable

@runtime_checkable
class LLM(Protocol):
    def generate(self, prompt: str) -> str: ...

class FakeLLM:
    def generate(self, prompt: str) -> str:
        return "ok"

class Broken:
    generate = "not even a method"

print(isinstance(FakeLLM(), LLM), isinstance(Broken(), LLM), isinstance(object(), LLM))
```

```text title="Output"
True True False
```

## Real-world example

**Swappable LLM providers, with a fake for tests.** Your pipeline depends on a small Protocol, not on any vendor SDK. Production passes a real client, and tests pass a fake. Neither needs to inherit from anything.

```python
from typing import Protocol

class ChatModel(Protocol):
    def complete(self, prompt: str) -> str: ...

class FakeChatModel:
    """Deterministic test double: no network, no API key."""
    def __init__(self, reply: str) -> None:
        self.reply = reply
        self.prompts: list[str] = []

    def complete(self, prompt: str) -> str:
        self.prompts.append(prompt)
        return self.reply

def answer_with_context(question: str, context: list[str], model: ChatModel) -> str:
    prompt = "Context:\n" + "\n".join(context) + f"\n\nQuestion: {question}"
    return model.complete(prompt)

fake = FakeChatModel(reply="RAG = retrieval + generation.")
print(answer_with_context("What is RAG?", ["RAG retrieves documents first."], fake))
print(fake.prompts[0].splitlines()[-1])       # the test can inspect the prompt
```

```text title="Output"
RAG = retrieval + generation.
Question: What is RAG?
```

- Swapping providers (cloud API, local model, cache wrapper) requires no change to `answer_with_context`.
- A type checker flags any class passed as `model` that lacks a matching `complete()` method.

## Common mistakes

### 1. Not implementing every abstract method

**❌ Wrong**: the subclass forgot `search()`, so it cannot be created at all.

```python
from abc import ABC, abstractmethod

class VectorStore(ABC):
    @abstractmethod
    def add(self, text: str) -> None: ...

    @abstractmethod
    def search(self, query: str) -> list[str]: ...

class HalfStore(VectorStore):
    def add(self, text: str) -> None:
        pass

try:
    HalfStore()
except TypeError as error:
    print(f"TypeError: {error}")
```

```text title="Output"
TypeError: Can't instantiate abstract class HalfStore without an implementation for abstract method 'search'
```

**✅ Correct**: implement all abstract methods. The early error is a feature: it catches the bug at startup.

```python
from abc import ABC, abstractmethod

class VectorStore(ABC):
    @abstractmethod
    def add(self, text: str) -> None: ...

    @abstractmethod
    def search(self, query: str) -> list[str]: ...

class FullStore(VectorStore):
    def add(self, text: str) -> None:
        pass

    def search(self, query: str) -> list[str]:
        return []

print(type(FullStore()).__name__, "created")
```

```text title="Output"
FullStore created
```

### 2. Trusting `isinstance()` with a runtime-checkable Protocol

**❌ Wrong**: the check passes, but the "method" is not even callable, so the real call fails later.

```python
from typing import Protocol, runtime_checkable

@runtime_checkable
class LLM(Protocol):
    def generate(self, prompt: str) -> str: ...

class Broken:
    generate = "oops"

model = Broken()
if isinstance(model, LLM):
    try:
        model.generate("hi")
    except TypeError as error:
        print(f"TypeError: {error}")
```

```text title="Output"
TypeError: 'str' object is not callable
```

**✅ Correct**: use Protocols mainly with a **static type checker** (mypy or pyright) and tests. Treat `isinstance()` with a Protocol only as a quick "has these names" check.

```python
from typing import Protocol

class LLM(Protocol):
    def generate(self, prompt: str) -> str: ...

class Working:
    def generate(self, prompt: str) -> str:
        return f"echo: {prompt}"

def run(model: LLM) -> str:                  # mypy verifies the signature here
    return model.generate("hi")

print(run(Working()))
```

```text title="Output"
echo: hi
```

### 3. Checking for a concrete type instead of an interface

**❌ Wrong**: `isinstance(x, list)` rejects tuples, generators and custom sequences, even though the function only needs to loop over them.

```python
def count_tokens(texts) -> int:
    if not isinstance(texts, list):
        raise TypeError("texts must be a list")
    return sum(len(t.split()) for t in texts)

try:
    count_tokens(("hello world", "hi"))
except TypeError as error:
    print(f"TypeError: {error}")
```

```text title="Output"
TypeError: texts must be a list
```

**✅ Correct**: ask for the abstract interface you actually use, such as `collections.abc.Iterable`, or just duck-type.

```python
from collections.abc import Iterable

def count_tokens(texts: Iterable[str]) -> int:
    return sum(len(t.split()) for t in texts)

print(count_tokens(("hello world", "hi")), count_tokens(t for t in ["a b c"]))
```

```text title="Output"
3 3
```

## When to use it (and when not to)

| Use | When |
|---|---|
| Duck typing | Small scripts and internal code: just call the method |
| `ABC` | You own the hierarchy, want shared base code, and want missing methods to fail at instantiation |
| `Protocol` | You want to accept **any** class with the right methods, including third-party ones, checked statically |
| `collections.abc` | Type hints for function parameters (`Iterable`, `Sequence`, `Mapping`), and building custom containers |

Avoid ABCs with a single implementation "just in case". Add the abstraction when a second implementation, or a test fake, actually appears.

## Common questions

??? question "What is duck typing?"

    Using an object according to what it can do, not what class it is. If it has the methods you call, it works. Python code usually calls methods directly and handles errors, instead of checking types first.

??? question "What is an abstract base class, and why use one?"

    A class that inherits from `abc.ABC` and marks methods with `@abstractmethod`. It cannot be instantiated, and neither can subclasses that leave any abstract method unimplemented. It documents and enforces an interface, and it can provide shared concrete methods.

??? question "What happens if a subclass doesn't implement an abstract method?"

    Creating an instance raises `TypeError: Can't instantiate abstract class ... without an implementation for abstract method ...`. The class itself can still be defined. The check happens at instantiation.

??? question "What is typing.Protocol? What is structural vs nominal typing?"

    A Protocol (PEP 544, Python 3.8) defines an interface by its methods and attributes. Any class with a matching shape is compatible, without inheriting from it. That is structural typing. Nominal typing (as with ABCs) requires explicit inheritance.

??? question "ABC or Protocol: which should you use?"

    Use an ABC when you control the class hierarchy and want runtime enforcement or shared base code. Use a Protocol when you want to accept any compatible object (third-party classes, test fakes) without coupling them to your base class, and you rely on a type checker.

??? question "What does @runtime_checkable do, and what are its limits?"

    It allows `isinstance()` and `issubclass()` with a Protocol. It only checks that the required attribute names exist, not their signatures, types or even whether they are callable. Since 3.12, these checks use `inspect.getattr_static`, so properties are not evaluated.

??? question "What are the collections.abc classes useful for?"

    As precise type hints (`Iterable`, `Sequence`, `Mapping`, `Callable`), for `isinstance()` checks by capability, and as mixins: inherit from `Sequence` or `Mapping`, implement a few core methods, and get the rest for free.

??? question "How can isinstance(x, Iterable) be True when x doesn't inherit from Iterable?"

    `collections.abc.Iterable` defines `__subclasshook__`, which reports any class with an `__iter__` method as a subclass. ABCs also support explicit "virtual subclasses" through `ABC.register()`.

## 30-second revision

!!! abstract "Remember"

    - Duck typing: use the methods, do not check the class name.
    - `ABC` with `@abstractmethod` is nominal: you must inherit, and missing methods raise `TypeError` at instantiation.
    - `Protocol` is structural: the right method shape is enough, and type checkers verify it.
    - `@runtime_checkable` `isinstance()` only checks that names exist, not signatures.
    - `collections.abc` gives interface type hints (`Iterable`, `Sequence`, `Mapping`) and free mixin methods.
    - Depend on small interfaces, so real clients and test fakes are interchangeable.
