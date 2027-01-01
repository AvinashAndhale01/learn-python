---
icon: lucide/sliders-horizontal
description: "Python descriptors and attribute lookup: __get__ and __set__, how methods and property work, data vs non-data descriptors, __getattr__ and __getattribute__."
---

# Descriptors & Attribute Lookup

**Medium**{ .pri .pri-medium } · Python 3.14 · Docs: [Descriptor HowTo](https://docs.python.org/3.14/howto/descriptor.html#primer) · [Implementing descriptors](https://docs.python.org/3.14/reference/datamodel.html#implementing-descriptors) · [`__getattr__`](https://docs.python.org/3.14/reference/datamodel.html#object.__getattr__)
{ .page-meta }

## In one line

!!! success ""

    A **descriptor** is an object stored on a class that controls attribute access through `__get__`, `__set__` or `__delete__`. Methods, `property`, `classmethod`, `staticmethod` and `__slots__` all work through descriptors. Lookup order: **data descriptors** (which have `__set__`) beat the instance `__dict__`, which beats **non-data descriptors**. `__getattr__` is only the last-resort fallback.

## Simple explanation

- **Descriptor**: a "smart attribute". It is an object in the class body that runs code when the attribute is read or written on an instance.
- **Data descriptor**: has `__set__` and/or `__delete__`, like `property`. It always wins over the instance's own data.
- **Non-data descriptor**: has only `__get__`, like a plain function. The instance's `__dict__` can override it.
- **`__getattr__`**: a method called **only** when normal lookup fails. **`__getattribute__`**: called for **every** attribute access.

**Analogy:** a descriptor is a receptionist assigned to one desk in an office (one attribute name). When someone asks for that desk, the receptionist handles the request, checking ID, fetching files, or refusing changes, instead of people grabbing things from the desk directly.

## How it works internally

`obj.attr` runs `type(obj).__getattribute__(obj, "attr")`, which for normal objects does this:

```mermaid
flowchart TD
    A["obj.attr"] --> B{"data descriptor on type(obj)?"}
    B -- yes --> C["descriptor.__get__(obj, type)"]
    B -- no --> D{"'attr' in obj.__dict__?"}
    D -- yes --> E["return the instance value"]
    D -- no --> F{"found on the class or its bases?"}
    F -- "non-data descriptor" --> G["descriptor.__get__(obj, type)"]
    F -- "plain value" --> H["return the class value"]
    F -- no --> I["type(obj).__getattr__ if defined, else AttributeError"]
```

- Functions are **non-data descriptors**. `function.__get__(obj, cls)` returns a **bound method**, which is exactly how `self` gets passed (topic 17).
- `property` is a **data descriptor**, which is why a setter cannot be bypassed by writing to the instance `__dict__`.
- `__set_name__(owner, name)` (3.6+) is called when the class is created, so a descriptor can learn its own attribute name.

```python
class NonData:
    def __get__(self, obj, objtype=None) -> str:
        return "from descriptor"

class Data(NonData):
    def __set__(self, obj, value) -> None:
        raise AttributeError("read-only")

class Demo:
    non_data = NonData()
    data = Data()

d = Demo()
d.__dict__["non_data"] = "from instance"
d.__dict__["data"] = "from instance"
print(d.non_data, "|", d.data)        # instance beats non-data; data beats instance
```

```text title="Output"
from instance | from descriptor
```

## Key concepts

### Functions are descriptors: how methods bind

A function stored on a class has a `__get__` method. Accessing it through an instance calls `__get__`, which returns a bound method with the instance attached.

```python
class Dog:
    def bark(self) -> str:
        return "woof"

rex = Dog()
func = Dog.__dict__["bark"]                        # the raw function
bound = func.__get__(rex, Dog)                     # what rex.bark does
print(type(func).__name__, type(bound).__name__, bound(), bound.__self__ is rex)
```

```text title="Output"
function method woof True
```

### Built-in descriptors

`property`, `classmethod` and `staticmethod` are descriptor classes. Only `property` defines `__set__`, which makes it a **data** descriptor.

```python
for obj in (property(lambda self: 1), classmethod(lambda cls: 1), staticmethod(lambda: 1)):
    kind = "data" if hasattr(obj, "__set__") else "non-data"
    print(f"{type(obj).__name__:<13} {kind} descriptor")
```

```text title="Output"
property      data descriptor
classmethod   non-data descriptor
staticmethod  non-data descriptor
```

### Writing a reusable validated field

A descriptor class lets you reuse validation logic across many attributes and classes, the way ORM and settings libraries define fields. `__set_name__` tells it its own name, and each value is stored **on the instance**.

```python
class Positive:
    def __set_name__(self, owner: type, name: str) -> None:
        self.name = name
        self.storage = "_" + name

    def __get__(self, obj, objtype=None):
        if obj is None:                            # accessed on the class
            return self
        return getattr(obj, self.storage)

    def __set__(self, obj, value: int) -> None:
        if value <= 0:
            raise ValueError(f"{self.name} must be positive, got {value}")
        setattr(obj, self.storage, value)

class BatchConfig:
    size = Positive()
    workers = Positive()

    def __init__(self, size: int, workers: int) -> None:
        self.size = size                           # runs Positive.__set__
        self.workers = workers

cfg = BatchConfig(32, 4)
print(cfg.size, cfg.workers, vars(cfg))
try:
    cfg.workers = 0
except ValueError as error:
    print(f"ValueError: {error}")
```

```text title="Output"
32 4 {'_size': 32, '_workers': 4}
ValueError: workers must be positive, got 0
```

### `__getattr__`: a fallback for missing attributes

`__getattr__` runs only when normal lookup fails. That makes it safe and useful for **delegation**: forwarding unknown attributes to a wrapped object, as proxies and lazy loaders do.

```python
class LoggingProxy:
    def __init__(self, inner: object) -> None:
        self._inner = inner                        # found normally: no __getattr__

    def __getattr__(self, name: str):
        print(f"  forwarding .{name}")
        return getattr(self._inner, name)

items = LoggingProxy([3, 1, 2])
items.append(0)
print(items._inner, items.count(1))
```

```text title="Output"
  forwarding .append
  forwarding .count
[3, 1, 2, 0] 1
```

### `__getattribute__`: intercept everything (carefully)

`__getattribute__` runs on **every** attribute access, even for `__dict__`. Inside it, call `object.__getattribute__(self, name)` to reach the default behavior. Using `self.anything` there would call it again, forever.

```python
class Audited:
    def __init__(self) -> None:
        self.model = "small"

    def __getattribute__(self, name: str):
        if not name.startswith("__"):
            print(f"  read {name}")
        return object.__getattribute__(self, name)  # default lookup, no recursion

a = Audited()
print(a.model)
```

```text title="Output"
  read model
small
```

## Real-world example

**Validated LLM generation parameters.** One `Range` descriptor enforces numeric bounds for every parameter of every config class. It reports clear errors at assignment time, not later, when the API rejects the request.

```python
class Range:
    def __init__(self, low: float, high: float) -> None:
        self.low, self.high = low, high

    def __set_name__(self, owner: type, name: str) -> None:
        self.name, self.storage = name, "_" + name

    def __get__(self, obj, objtype=None):
        return self if obj is None else getattr(obj, self.storage)

    def __set__(self, obj, value: float) -> None:
        if not self.low <= value <= self.high:
            raise ValueError(f"{self.name} must be in [{self.low}, {self.high}], got {value}")
        setattr(obj, self.storage, value)

class GenerationParams:
    temperature = Range(0.0, 2.0)
    top_p = Range(0.0, 1.0)

    def __init__(self, temperature: float = 0.7, top_p: float = 1.0) -> None:
        self.temperature = temperature
        self.top_p = top_p

params = GenerationParams(temperature=0.2)
print(params.temperature, params.top_p)
for bad in ({"temperature": 3.0}, {"top_p": -0.1}):
    try:
        GenerationParams(**bad)
    except ValueError as error:
        print(f"ValueError: {error}")
```

```text title="Output"
0.2 1.0
ValueError: temperature must be in [0.0, 2.0], got 3.0
ValueError: top_p must be in [0.0, 1.0], got -0.1
```

- This is the core mechanism behind the field types of ORMs (Django, SQLAlchemy) and many settings libraries.
- For full schema validation of external data, Pydantic (topic 32) is the practical choice.

## Common mistakes

### 1. Storing per-instance data on the descriptor

**❌ Wrong**: there is **one** descriptor object per class, so a value stored on `self` (the descriptor) is shared by every instance.

```python
class Shared:
    def __get__(self, obj, objtype=None):
        return self.value

    def __set__(self, obj, value) -> None:
        self.value = value                         # stored on the descriptor!

class Model:
    temperature = Shared()

a, b = Model(), Model()
a.temperature = 0.1
b.temperature = 1.5
print(a.temperature, b.temperature)                # a was overwritten
```

```text title="Output"
1.5 1.5
```

**✅ Correct**: store the value on the **instance** (`obj`), under a private name.

```python
class PerInstance:
    def __set_name__(self, owner: type, name: str) -> None:
        self.storage = "_" + name

    def __get__(self, obj, objtype=None):
        return getattr(obj, self.storage)

    def __set__(self, obj, value) -> None:
        setattr(obj, self.storage, value)

class Model:
    temperature = PerInstance()

a, b = Model(), Model()
a.temperature = 0.1
b.temperature = 1.5
print(a.temperature, b.temperature)
```

```text title="Output"
0.1 1.5
```

### 2. Recursing inside `__getattribute__`

**❌ Wrong**: `self.__dict__` is itself an attribute access, so it calls `__getattribute__` again, forever.

```python
class Broken:
    def __getattribute__(self, name: str):
        return self.__dict__[name]

try:
    Broken().anything
except RecursionError as error:
    print(type(error).__name__)
```

```text title="Output"
RecursionError
```

**✅ Correct**: delegate to `object.__getattribute__`. Better still, use `__getattr__` if you only need to handle **missing** names.

```python
class Fixed:
    def __init__(self) -> None:
        self.x = 1

    def __getattribute__(self, name: str):
        return object.__getattribute__(self, name)

print(Fixed().x)
```

```text title="Output"
1
```

### 3. A `__getattr__` that never raises `AttributeError`

**❌ Wrong**: returning `None` for every unknown name hides typos, and it makes `hasattr()` always say `True`.

```python
class Settings:
    def __init__(self) -> None:
        self.model = "small"

    def __getattr__(self, name: str):
        return None                                # swallows every typo

s = Settings()
print(s.modle, hasattr(s, "does_not_exist"))      # typo goes unnoticed
```

```text title="Output"
None True
```

**✅ Correct**: handle only the names you mean to support, and raise `AttributeError` for everything else.

```python
class Settings:
    _defaults = {"temperature": 0.7}

    def __init__(self) -> None:
        self.model = "small"

    def __getattr__(self, name: str):
        if name in self._defaults:
            return self._defaults[name]
        raise AttributeError(f"{type(self).__name__!r} has no attribute {name!r}")

s = Settings()
print(s.temperature, hasattr(s, "modle"))
```

```text title="Output"
0.7 False
```

## When to use it (and when not to)

| Use | When |
|---|---|
| `property` | One attribute on one class needs custom get/set logic |
| A custom descriptor | The **same** logic must be reused across many attributes or classes (fields, validation, lazy loading) |
| `__getattr__` | Delegation, proxies, dynamic or optional attributes |
| `__getattribute__` | Rarely: auditing or tracing **every** access (it is slow and easy to break) |

Prefer `property`, dataclasses or Pydantic in application code. Custom descriptors are mostly for library and framework code.

## Common questions

??? question "What is a descriptor?"

    An object, stored as a class attribute, whose class defines `__get__`, `__set__` or `__delete__`. When you access that attribute on an instance, Python calls those methods instead of returning the object. Properties, methods, classmethods, staticmethods and `__slots__` are all descriptors.

??? question "What is the difference between data and non-data descriptors?"

    A data descriptor defines `__set__` and/or `__delete__`, and it takes priority over the instance `__dict__`. A non-data descriptor defines only `__get__`, so an instance attribute with the same name overrides it. Functions are non-data descriptors, and `property` is a data descriptor.

??? question "How do functions become bound methods?"

    Functions implement `__get__`. Reading `obj.method` finds the function on the class and calls `function.__get__(obj, type(obj))`, which returns a bound method holding both the function and `obj`. Calling it passes `obj` as `self`.

??? question "What is the full attribute lookup order?"

    For `obj.x`: first a data descriptor named `x` on the type (through the MRO), then `obj.__dict__["x"]`, then a non-data descriptor or plain class attribute, and finally `__getattr__` if the class defines it. Otherwise Python raises `AttributeError`.

??? question "What is the difference between __getattr__ and __getattribute__?"

    `__getattribute__` runs on every attribute access and implements the normal lookup. Overriding it is powerful but risky. `__getattr__` runs only after normal lookup fails, which makes it the safe hook for fallbacks and delegation.

??? question "What is __set_name__ for?"

    Added in 3.6 (PEP 487), it is called once when the owner class is created, with the owner class and the attribute name. It lets a descriptor know its own name, for error messages and for choosing a storage key, without repeating the name.

??? question "How is property implemented?"

    `property` is a data descriptor class. Its `__get__` calls `fget(obj)`, and its `__set__` calls `fset(obj, value)`, or raises `AttributeError` if there is none. `@x.setter` returns a new property object with `fset` filled in.

??? question "Where are descriptors used in practice?"

    In methods, `property`, `classmethod`, `staticmethod`, `functools.cached_property` and `__slots__` in the language itself. In libraries, they power ORM model fields (Django, SQLAlchemy), validated settings and lazy-loaded attributes.

## 30-second revision

!!! abstract "Remember"

    - A descriptor is a class attribute with `__get__`/`__set__`/`__delete__` that controls access on instances.
    - Lookup order: data descriptor, then instance `__dict__`, then non-data descriptor or class attribute, then `__getattr__`.
    - Functions are non-data descriptors (that is how bound methods work). `property` is a data descriptor.
    - `__set_name__` tells a descriptor its name. Store values on the **instance**, not on the descriptor.
    - `__getattr__` is for missing names only (it must raise `AttributeError`). `__getattribute__` sees everything (use `object.__getattribute__`).
    - Reach for `property`, dataclasses or Pydantic first. Custom descriptors are for reusable field logic.
