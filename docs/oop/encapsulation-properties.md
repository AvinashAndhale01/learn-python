---
icon: lucide/shield
description: "Encapsulation in Python: single and double underscore names, name mangling, @property getters and setters, validation and read-only attributes."
---

# Encapsulation & Properties

**Medium**{ .pri .pri-medium } · Python 3.14 · Docs: [Private variables](https://docs.python.org/3.14/tutorial/classes.html#private-variables) · [Name mangling](https://docs.python.org/3.14/reference/expressions.html#private-name-mangling) · [property](https://docs.python.org/3.14/builtins/functions.html#property)
{ .page-meta }

## In one line

!!! success ""

    Python has **no truly private attributes**. A single underscore (`_name`) is a convention that means "internal". A double underscore (`__name`) triggers **name mangling** to `_Class__name`, which avoids name clashes in subclasses but is not security. `@property` lets you start with a plain attribute and later add validation or computation without changing any caller.

## Simple explanation

- **Encapsulation**: hiding an object's internal details behind a clear interface, so outside code cannot break its rules.
- **`_name`**: "please do not touch from outside". Nothing enforces it.
- **`__name`**: renamed by the compiler to `_ClassName__name`, so a subclass cannot overwrite it by accident.
- **Property**: an attribute whose reads and writes run methods (getter, setter), while it still looks like normal attribute access.

**Analogy:** `_name` is a "Staff only" sign on a door: people can still walk in, but they know they should not. A property is a reception desk: you ask for "the balance" as if reading it off a board, but a clerk checks and prepares the answer behind the desk.

## How it works internally

- **Name mangling** happens at **compile time**. Inside a class body, any `__name` (two leading underscores, at most one trailing) is rewritten to `_ClassName__name`.
- `property` is a **data descriptor** (topic 23) stored on the class. Because it lives on the class and defines `__set__`, it takes priority over the instance `__dict__`, so `obj.x = v` always goes through the setter.
- `@x.setter` returns a **new** property object that copies the getter and adds the setter. That is why both methods must have the same name.

```python
class Account:
    def __init__(self, owner: str) -> None:
        self._owner = owner                 # convention: internal
        self.__balance = 100                # mangled to _Account__balance

    @property
    def balance(self) -> int:
        return self.__balance

acct = Account("sam")
print(vars(acct))                           # see the mangled name
print(type(Account.__dict__["balance"]).__name__, acct.balance)
print(acct._Account__balance)               # still reachable: not security
```

```text title="Output"
{'_owner': 'sam', '_Account__balance': 100}
property 100
100
```

## Key concepts

### Single underscore: "internal"

`_name` is a signal to other developers. Tools respect it too: `from module import *` skips module-level names that start with `_`, and IDEs hide them in autocomplete. Python itself does not block access.

```python
class Retriever:
    def __init__(self) -> None:
        self._index = {"rag": ["doc-1", "doc-2"]}     # internal detail

    def search(self, term: str) -> list[str]:         # public interface
        return self._index.get(term, [])

r = Retriever()
print(r.search("rag"))
print(r._index)                                       # works, but discouraged
```

```text title="Output"
['doc-1', 'doc-2']
{'rag': ['doc-1', 'doc-2']}
```

### Double underscore: name mangling

Mangling exists to prevent **accidental clashes** between a base class and a subclass that happen to use the same internal name. Each class gets its own copy.

```python
class Base:
    def __init__(self) -> None:
        self.__id = "base-id"

class Child(Base):
    def __init__(self) -> None:
        super().__init__()
        self.__id = "child-id"          # does NOT overwrite Base's __id

print(vars(Child()))
try:
    Child().__id
except AttributeError as error:
    print(f"AttributeError: {error}")
```

```text title="Output"
{'_Base__id': 'base-id', '_Child__id': 'child-id'}
AttributeError: 'Child' object has no attribute '__id'
```

### `@property` for computed attributes

A getter is accessed like an attribute, without parentheses. Use it for values derived from other data, so they can never get out of sync.

```python
class Usage:
    def __init__(self, prompt_tokens: int, completion_tokens: int) -> None:
        self.prompt_tokens = prompt_tokens
        self.completion_tokens = completion_tokens

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens

u = Usage(120, 30)
u.completion_tokens = 80                # total stays correct automatically
print(u.total_tokens)
```

```text title="Output"
200
```

### Setters with validation, and read-only properties

A setter runs on every assignment, so it can validate or convert the value. A property **without** a setter is read-only, and the error message names the property.

```python
class Generation:
    def __init__(self, temperature: float) -> None:
        self.temperature = temperature           # goes through the setter

    @property
    def temperature(self) -> float:
        return self._temperature

    @temperature.setter
    def temperature(self, value: float) -> None:
        if not 0.0 <= value <= 2.0:
            raise ValueError(f"temperature must be 0-2, got {value}")
        self._temperature = value

    @property
    def is_deterministic(self) -> bool:          # read-only
        return self._temperature == 0.0

g = Generation(0.7)
for bad in (lambda: setattr(g, "temperature", 5), lambda: setattr(g, "is_deterministic", True)):
    try:
        bad()
    except (ValueError, AttributeError) as error:
        print(f"{type(error).__name__}: {error}")
```

```text title="Output"
ValueError: temperature must be 0-2, got 5
AttributeError: property 'is_deterministic' of 'Generation' object has no setter
```

### Start simple: attribute first, property later

In Python you do **not** write `get_x()` and `set_x()` up front. Start with a public attribute. If you later need validation, turn it into a property, and every caller's `obj.x` keeps working unchanged.

```python
class V1:
    def __init__(self) -> None:
        self.max_tokens = 256                    # plain attribute

class V2:
    def __init__(self) -> None:
        self.max_tokens = 256

    @property
    def max_tokens(self) -> int:
        return self._max_tokens

    @max_tokens.setter
    def max_tokens(self, value: int) -> None:    # validation added later
        self._max_tokens = max(1, min(value, 4096))

for cls in (V1, V2):
    obj = cls()
    obj.max_tokens = 10_000                      # same caller code
    print(cls.__name__, obj.max_tokens)
```

```text title="Output"
V1 10000
V2 4096
```

## Real-world example

**Model settings with safe access to an API key.** Store the key in an internal attribute, never print it in full, and validate the settings on assignment. Logging `repr(settings)` is then safe.

```python
class LLMSettings:
    def __init__(self, api_key: str, model: str, temperature: float = 0.7) -> None:
        self._api_key = api_key
        self.model = model
        self.temperature = temperature

    @property
    def temperature(self) -> float:
        return self._temperature

    @temperature.setter
    def temperature(self, value: float) -> None:
        if not 0.0 <= value <= 2.0:
            raise ValueError("temperature must be between 0 and 2")
        self._temperature = value

    @property
    def masked_key(self) -> str:                         # safe to log
        return f"{self._api_key[:4]}...{self._api_key[-3:]}"

    def headers(self) -> dict[str, str]:                 # the only place the key is used
        return {"Authorization": f"Bearer {self._api_key}"}

    def __repr__(self) -> str:
        return f"LLMSettings(model={self.model!r}, temperature={self.temperature}, key={self.masked_key})"

settings = LLMSettings(api_key="fake-key-123456", model="small")
print(settings)
settings.temperature = 0.0
print(settings.temperature, list(settings.headers()))
```

```text title="Output"
LLMSettings(model='small', temperature=0.7, key=fake...456)
0.0 ['Authorization']
```

- `repr()` and logs show only the masked key. The full key leaves the object only through `headers()`.
- Pydantic's `SecretStr` packages this pattern for you (topic 42).

## Common mistakes

### 1. A setter that assigns to its own property

**❌ Wrong**: `self.temperature = value` inside the setter calls the setter again, forever.

```python
class Settings:
    @property
    def temperature(self) -> float:
        return self.temperature

    @temperature.setter
    def temperature(self, value: float) -> None:
        self.temperature = value             # calls this setter again!

try:
    Settings().temperature = 0.5
except RecursionError as error:
    print(type(error).__name__)
```

```text title="Output"
RecursionError
```

**✅ Correct**: store the value in a differently named internal attribute, such as `_temperature`.

```python
class Settings:
    @property
    def temperature(self) -> float:
        return self._temperature

    @temperature.setter
    def temperature(self, value: float) -> None:
        self._temperature = value

s = Settings()
s.temperature = 0.5
print(s.temperature)
```

```text title="Output"
0.5
```

### 2. Doing expensive work in a property

**❌ Wrong**: a property **looks** like a cheap attribute read. Hiding a slow API call inside it surprises callers, who may read it several times.

```python
class Document:
    api_calls = 0

    def __init__(self, text: str) -> None:
        self.text = text

    @property
    def embedding(self) -> list[float]:
        Document.api_calls += 1              # pretend: a paid API call
        return [len(self.text) / 10]

doc = Document("hello world")
vectors = [doc.embedding for _ in range(3)]
print("API calls:", Document.api_calls)
```

```text title="Output"
API calls: 3
```

**✅ Correct**: use `cached_property` to compute it once (topic 14), or make it an explicit method, such as `compute_embedding()`, so the cost is visible.

```python
from functools import cached_property

class Document:
    api_calls = 0

    def __init__(self, text: str) -> None:
        self.text = text

    @cached_property
    def embedding(self) -> list[float]:
        Document.api_calls += 1
        return [len(self.text) / 10]

doc = Document("hello world")
vectors = [doc.embedding for _ in range(3)]
print("API calls:", Document.api_calls)
```

```text title="Output"
API calls: 1
```

### 3. Treating `__name` as security

**❌ Wrong**: name mangling only renames the attribute. Anyone can still read it, and `vars()` or a debugger shows it.

```python
class Vault:
    def __init__(self, secret: str) -> None:
        self.__secret = secret

vault = Vault("fake-key-123")
print(vault._Vault__secret)                  # "private" data is readable
print(vars(vault))
```

```text title="Output"
fake-key-123
{'_Vault__secret': 'fake-key-123'}
```

**✅ Correct**: privacy in Python is a convention. To protect secrets, keep them out of `repr`, logs and error messages, load them from the environment, and wrap them in a type that masks itself.

```python
class Secret:
    def __init__(self, value: str) -> None:
        self._value = value

    def reveal(self) -> str:
        return self._value

    def __repr__(self) -> str:
        return "Secret('******')"

key = Secret("fake-key-123")
print(key, {"api_key": key})                 # safe in logs and dicts
```

```text title="Output"
Secret('******') {'api_key': Secret('******')}
```

## When to use it (and when not to)

| Use | When | Avoid when |
|---|---|---|
| Plain public attribute | Default choice for simple data | You need validation or computation |
| `@property` | Computed values, validation, read-only fields, keeping the API stable | The work is slow or has side effects (use a method or `cached_property`) |
| `_name` | Internal helpers and state | Never "avoid": it is the normal way to mark internals |
| `__name` | Avoiding clashes in classes designed for subclassing | As a "private" or security feature |

## Common questions

??? question "Does Python have private attributes?"

    No. Everything can be reached. `_name` is a convention for "internal", and `__name` is renamed to `_Class__name` to avoid accidental clashes. As the saying goes, "we are all consenting adults here".

??? question "What is the difference between `_name` and `__name`?"

    `_name` is only a naming convention. Nothing changes at run time, except that `import *` skips such module-level names. `__name` inside a class is rewritten at compile time to `_ClassName__name`, so subclasses with the same name do not overwrite it.

??? question "What is name mangling, and why does it exist?"

    The compiler renames `__attr` in a class body to `_ClassName__attr`. It exists so that base classes and subclasses can each keep internal attributes without clashing. It is not an access-control feature.

??? question "What is @property, and why use it instead of getters and setters?"

    It turns methods into attribute access: `obj.x` calls the getter, and `obj.x = v` calls the setter. You can start with a plain attribute and add a property later, without changing any caller. Java-style `get_x()`/`set_x()` methods are unnecessary in Python.

??? question "How do you make a read-only attribute?"

    Define a `@property` with no setter. Assigning to it raises `AttributeError: property 'x' of 'C' object has no setter`. For whole immutable objects, use a frozen dataclass or a NamedTuple.

??? question "How does property work internally?"

    `property` is a data descriptor stored on the class, with `__get__`, `__set__` and `__delete__`. Data descriptors take priority over the instance `__dict__`, so every read and write goes through your methods (topic 23).

??? question "When should you not use a property?"

    When the computation is slow, does I/O or has side effects, because callers expect attribute reads to be cheap and safe. Use an explicit method, or `cached_property` for one-time expensive values.

??? question "What is the difference between property and cached_property?"

    `property` runs the getter on every access, and can have a setter. `cached_property` runs once, stores the result in the instance `__dict__`, and is then just a normal attribute. Use it for expensive values that do not change.

## 30-second revision

!!! abstract "Remember"

    - No real privacy. `_name` means "internal" by convention.
    - `__name` is mangled to `_Class__name` at compile time. It prevents subclass clashes, but it is not security.
    - `@property` turns method calls into attribute access. Add a `.setter` for validation, or leave it out for read-only.
    - Start with plain attributes, and switch to a property later without breaking callers.
    - Store a property's data in `_x`, never in the property name itself (that recurses).
    - Keep properties cheap. Keep secrets out of `repr` and logs.
