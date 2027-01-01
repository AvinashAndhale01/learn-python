---
icon: lucide/network
description: "Python inheritance, MRO and super(): overriding methods, multiple inheritance and C3 linearization, cooperative super(), and composition over inheritance."
---

# Inheritance, MRO & super()

**High**{ .pri .pri-high } · Python 3.14 · Docs: [Inheritance](https://docs.python.org/3.14/tutorial/classes.html#inheritance) · [Multiple inheritance](https://docs.python.org/3.14/tutorial/classes.html#multiple-inheritance) · [super()](https://docs.python.org/3.14/builtins/functions.html#super) · [The MRO (C3)](https://docs.python.org/3.14/howto/mro.html)
{ .page-meta }

## In one line

!!! success ""

    A subclass inherits and can override its parent's methods. With multiple inheritance, Python searches classes in one fixed order, the **MRO** (Method Resolution Order), which is computed with the **C3 linearization** algorithm. `super()` calls the **next class in the MRO**, not simply "the parent". That is how diamond hierarchies call each `__init__` exactly once.

## Simple explanation

- **Inheritance**: "is-a". A `ChatModel` is a `Model`, so it gets `Model`'s behavior for free.
- **Override**: a subclass defines a method with the same name to replace or extend the parent's version.
- **MRO**: the ordered list of classes Python searches for an attribute (`Class.__mro__`).
- **Mixin**: a small class that adds one feature, designed to be combined with others.

**Analogy:** the MRO is a queue of people to ask for help. You ask yourself first, then your parents in the order you listed them, then their parents, and finally `object`. C3 guarantees two rules: every child comes before its parents, and parents keep the order in which you listed them.

## How it works internally

- **C3 linearization**: the MRO of a class is the class itself, followed by a **merge** of its parents' MROs and the list of its parents. The merge respects both rules above. If no order can satisfy them, Python raises `TypeError` when the class is created.
- `super()` with no arguments uses the current class (from a hidden `__class__` cell) and `self`. It returns a proxy that starts looking **after** the current class in `type(self).__mro__`.
- Because every class in a diamond calls `super()`, each one hands off to the **next** class in the MRO, and the shared base runs only once.

```mermaid
flowchart TB
    A["A"] --> B["B(A)"]
    A --> C["C(A)"]
    B --> D["D(B, C)"]
    C --> D
```

```python
class A:
    def hello(self) -> str:
        return "A"

class B(A):
    def hello(self) -> str:
        return "B > " + super().hello()

class C(A):
    def hello(self) -> str:
        return "C > " + super().hello()

class D(B, C):
    def hello(self) -> str:
        return "D > " + super().hello()

print([cls.__name__ for cls in D.__mro__])
print(D().hello())                 # B's super() is C here, not A!
```

```text title="Output"
['D', 'B', 'C', 'A', 'object']
D > B > C > A
```

## Key concepts

### Overriding and extending with `super()`

Override a method to change the behavior. Call `super().method()` to **extend** the parent's version instead of replacing it. In `__init__`, always call `super().__init__()`, so the parent sets up its own attributes.

```python
class Model:
    def __init__(self, name: str) -> None:
        self.name = name

    def describe(self) -> str:
        return f"model {self.name}"

class ChatModel(Model):
    def __init__(self, name: str, context_window: int) -> None:
        super().__init__(name)                      # parent sets self.name
        self.context_window = context_window

    def describe(self) -> str:                      # extend, not replace
        return f"{super().describe()} ({self.context_window} tokens)"

print(ChatModel("small", 8192).describe())
```

```text title="Output"
model small (8192 tokens)
```

### `isinstance()` and `issubclass()`

`isinstance(obj, Cls)` is `True` for instances of `Cls` **and** of its subclasses. That is usually what you want. `type(obj) == Cls` ignores subclasses, so avoid it for type checks.

```python
class Model: ...
class ChatModel(Model): ...

m = ChatModel()
print(isinstance(m, Model), issubclass(ChatModel, Model))
print(type(m) == Model)                             # ignores inheritance
print(isinstance(True, int), type(True) == int)     # bool is a subclass of int
```

```text title="Output"
True True
False
True False
```

### An impossible MRO

If base classes demand contradictory orders, C3 cannot build an MRO and the class statement fails immediately. Here, `X` wants `P` before `Q`, but `Y` wants `Q` before `P`.

```python
class P: ...
class Q: ...
class X(P, Q): ...
class Y(Q, P): ...

try:
    class Z(X, Y): ...
except TypeError as error:
    print(f"TypeError: {error}")
```

```text title="Output"
TypeError: Cannot create a consistent method resolution order (MRO) for bases P, Q
```

### Cooperative `super()` with `**kwargs`

In multiple inheritance, each class takes the arguments it needs and passes the rest on with `**kwargs`. Every `__init__` calls `super().__init__(**kwargs)`, so the whole chain runs once, in MRO order.

```python
class Base:
    def __init__(self, **kwargs) -> None:
        print("Base")
        super().__init__(**kwargs)          # ends at object.__init__()

class Logged(Base):
    def __init__(self, *, log_level: str = "INFO", **kwargs) -> None:
        print(f"Logged(log_level={log_level})")
        self.log_level = log_level
        super().__init__(**kwargs)

class Retrying(Base):
    def __init__(self, *, retries: int = 3, **kwargs) -> None:
        print(f"Retrying(retries={retries})")
        self.retries = retries
        super().__init__(**kwargs)

class Client(Logged, Retrying):
    pass

c = Client(log_level="DEBUG", retries=5)
print([cls.__name__ for cls in Client.__mro__])
```

```text title="Output"
Logged(log_level=DEBUG)
Retrying(retries=5)
Base
['Client', 'Logged', 'Retrying', 'Base', 'object']
```

### Composition: "has-a" instead of "is-a"

**Composition** means holding another object as an attribute and delegating work to it. It is often simpler and safer than inheritance: you expose only the methods you choose, and you can swap the inner object.

```python
from collections import deque

class ChatHistory:                         # HAS a deque, IS NOT a deque
    def __init__(self, limit: int) -> None:
        self._messages: deque[str] = deque(maxlen=limit)

    def add(self, message: str) -> None:
        self._messages.append(message)

    def last(self, n: int) -> list[str]:
        return list(self._messages)[-n:]

history = ChatHistory(limit=3)
for msg in ["hi", "what is RAG?", "thanks", "bye"]:
    history.add(msg)
print(history.last(3))
```

```text title="Output"
['what is RAG?', 'thanks', 'bye']
```

## Real-world example

**LLM providers with a caching mixin.** A base class defines the common flow (the **template method** pattern), subclasses implement the provider-specific call, and a mixin adds caching on top. The mixin's `super().generate()` reaches the base class through the MRO. The provider is mocked.

```python
class BaseLLM:
    def __init__(self, model: str) -> None:
        self.model = model

    def generate(self, prompt: str) -> str:
        return self._call(prompt.strip())          # shared pre-processing

    def _call(self, prompt: str) -> str:
        raise NotImplementedError

class CacheMixin:
    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self._cache: dict[str, str] = {}

    def generate(self, prompt: str) -> str:
        key = prompt.strip()
        if key in self._cache:
            print("  (cache hit)")
            return self._cache[key]
        self._cache[key] = super().generate(prompt)   # next class in the MRO
        return self._cache[key]

class EchoLLM(BaseLLM):                            # mock provider
    def _call(self, prompt: str) -> str:
        return f"[{self.model}] {prompt.upper()}"

class CachedEchoLLM(CacheMixin, EchoLLM):
    pass

llm = CachedEchoLLM(model="tiny")
print(llm.generate(" hello "))
print(llm.generate("hello"))
print([cls.__name__ for cls in CachedEchoLLM.__mro__])
```

```text title="Output"
[tiny] HELLO
  (cache hit)
[tiny] HELLO
['CachedEchoLLM', 'CacheMixin', 'EchoLLM', 'BaseLLM', 'object']
```

- The mixin is listed **first**, so its `generate()` wraps the provider's version.
- The same mixin can wrap any provider, such as `class CachedCloudLLM(CacheMixin, CloudLLM)`.

## Common mistakes

### 1. Forgetting `super().__init__()`

**❌ Wrong**: the parent's `__init__` never runs, so its attributes are missing.

```python
class Model:
    def __init__(self, name: str) -> None:
        self.name = name

class ChatModel(Model):
    def __init__(self, name: str, temperature: float) -> None:
        self.temperature = temperature            # forgot super().__init__

try:
    print(ChatModel("small", 0.2).name)
except AttributeError as error:
    print(f"AttributeError: {error}")
```

```text title="Output"
AttributeError: 'ChatModel' object has no attribute 'name'
```

**✅ Correct**: call `super().__init__(...)` first.

```python
class Model:
    def __init__(self, name: str) -> None:
        self.name = name

class ChatModel(Model):
    def __init__(self, name: str, temperature: float) -> None:
        super().__init__(name)
        self.temperature = temperature

print(ChatModel("small", 0.2).name)
```

```text title="Output"
small
```

### 2. Calling parent classes by name in a diamond

**❌ Wrong**: calling each parent directly by name runs the shared base **twice**. This can open connections twice or reset state.

```python
class Base:
    def __init__(self) -> None:
        print("Base.__init__")

class Left(Base):
    def __init__(self) -> None:
        Base.__init__(self)

class Right(Base):
    def __init__(self) -> None:
        Base.__init__(self)

class Child(Left, Right):
    def __init__(self) -> None:
        Left.__init__(self)
        Right.__init__(self)

Child()
```

```text title="Output"
Base.__init__
Base.__init__
```

**✅ Correct**: use `super()` everywhere. Each class then runs exactly once, in MRO order.

```python
class Base:
    def __init__(self) -> None:
        print("Base.__init__")

class Left(Base):
    def __init__(self) -> None:
        super().__init__()

class Right(Base):
    def __init__(self) -> None:
        super().__init__()

class Child(Left, Right):
    def __init__(self) -> None:
        super().__init__()

Child()
```

```text title="Output"
Base.__init__
```

### 3. Inheriting from `list` to add a rule

**❌ Wrong**: overriding `append()` does not affect `extend()` or `+=`, which do not call `append()` internally. The limit is silently broken.

```python
class LimitedHistory(list):
    def __init__(self, limit: int) -> None:
        super().__init__()
        self.limit = limit

    def append(self, item: str) -> None:
        super().append(item)
        if len(self) > self.limit:
            del self[0]

history = LimitedHistory(limit=2)
history.append("a")
history.append("b")
history.append("c")
print(history)
history.extend(["d", "e", "f"])                   # bypasses append()
print(history, len(history))
```

```text title="Output"
['b', 'c']
['b', 'c', 'd', 'e', 'f'] 5
```

**✅ Correct**: use composition, and keep the rule inside a type that enforces it (here, `deque(maxlen=...)`).

```python
from collections import deque

class LimitedHistory:
    def __init__(self, limit: int) -> None:
        self._items: deque[str] = deque(maxlen=limit)

    def add(self, *items: str) -> None:
        self._items.extend(items)

    def __repr__(self) -> str:
        return f"LimitedHistory({list(self._items)})"

history = LimitedHistory(limit=2)
history.add("a", "b", "c", "d", "e", "f")
print(history)
```

```text title="Output"
LimitedHistory(['e', 'f'])
```

## When to use it (and when not to)

| Use inheritance when | Use composition when |
|---|---|
| There is a true "is-a" relationship and a shared interface | The object **has** or **uses** another object |
| Subclasses only extend or customize a stable base | You want to expose only a few chosen methods |
| You build mixins that add one small feature each | You may need to swap the part at run time (a provider, storage) |

Keep hierarchies shallow, at most two or three levels. Prefer abstract base classes or Protocols to define interfaces (topic 21).

## Common questions

??? question "What is the MRO, and how is it computed?"

    The Method Resolution Order is the list of classes Python searches for an attribute, in order (`Class.__mro__`). It is computed with C3 linearization: children before parents, and parents in the order they are listed. If the constraints conflict, class creation fails with `TypeError`.

??? question "What does super() do? Does it call the parent class?"

    It returns a proxy that looks up the method in the **next class of the instance's MRO** after the current class. In single inheritance, that is the parent. In multiple inheritance it may be a sibling class, which is what makes cooperative `__init__` chains work.

??? question "What is the diamond problem, and how does Python solve it?"

    When D inherits from B and C, and both inherit from A, a naive design could run A's code twice or in an unclear order. Python's C3 MRO puts A once, at the end (D, B, C, A). If every class uses `super()`, each method in the chain runs exactly once.

??? question "When does Python say it cannot create a consistent MRO?"

    When the requested base-class orders contradict each other. For example, one parent requires P before Q, and another requires Q before P. The same happens if you list a base class before its own subclass, as in `class X(A, B)` where B inherits from A.

??? question "What is a mixin?"

    A small class that provides one reusable feature, such as caching, logging or JSON serialization. It is meant to be combined with other classes through multiple inheritance. It usually has no state of its own, or it calls `super().__init__(**kwargs)` cooperatively.

??? question "Composition vs inheritance: which should you prefer?"

    Prefer composition ("has-a") unless there is a clear "is-a" relationship with a stable shared interface. Composition gives looser coupling, exposes only what you choose, and lets you swap parts. Inheritance couples you to all of the parent's behavior.

??? question "What is the difference between isinstance() and type() == ...?"

    `isinstance(obj, Cls)` is also `True` for subclasses of `Cls`, which respects polymorphism. `type(obj) == Cls` matches the exact class only. Prefer `isinstance`, and for interfaces, consider ABCs or Protocols.

??? question "Why should every `__init__` call super().__init__()?"

    So that every class in the MRO gets to initialize its own state, exactly once. Skipping it leaves parent attributes missing. Calling parents by name in multiple inheritance can run a shared base twice.

## 30-second revision

!!! abstract "Remember"

    - The MRO (`Class.__mro__`) comes from **C3**: children before parents, and parents in their listed order.
    - `super()` means "the next class in the MRO", not necessarily the parent.
    - In diamonds, use `super()` everywhere plus `**kwargs`, so each class runs once.
    - Contradictory base orders raise `TypeError: Cannot create a consistent method resolution order`.
    - Mixins add one feature. Composition ("has-a") is often better than inheritance.
    - Use `isinstance()`, not `type() ==`. Do not subclass `list` or `dict` to enforce rules.
