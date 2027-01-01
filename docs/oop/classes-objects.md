---
icon: lucide/boxes
description: "Python classes and objects: class vs instance attributes, what self is, __new__ vs __init__, and instance, class and static methods."
---

# Classes & Objects

**High**{ .pri .pri-high } · Python 3.14 · Docs: [Classes tutorial](https://docs.python.org/3.14/tutorial/classes.html#a-first-look-at-classes) · [Class and instance variables](https://docs.python.org/3.14/tutorial/classes.html#class-and-instance-variables) · [`__new__`](https://docs.python.org/3.14/reference/datamodel.html#object.__new__)
{ .page-meta }

## In one line

!!! success ""

    A **class** is a blueprint, and also an object itself. An **instance** is one object built from it. Instance attributes live in each object's `__dict__`, while class attributes are shared by all instances. `self` is simply the instance, passed automatically when you call a method. `__new__` **creates** the object, and `__init__` **fills it in**.

## Simple explanation

- **Class**: a template that defines data (attributes) and behavior (methods).
- **Instance**: one concrete object made from the class, such as `Dog("Rex")`.
- **Instance attribute**: data that belongs to one object (`self.name`). **Class attribute**: data shared by all objects of the class.
- **Method**: a function defined in a class. **`self`**: the instance the method is working on.

**Analogy:** a class is a cookie cutter, and instances are the cookies. Every cookie has the same shape (the methods), but each can have its own toppings (instance attributes). A note pinned to the cutter itself, like "made in 2026", applies to all cookies (a class attribute).

## How it works internally

- A `class` statement **runs its body** like a normal block, collects the names it defines into a namespace dict, then calls `type(name, bases, namespace)` to build the class object (more in topic 24).
- Each instance has its own `__dict__` for its attributes. Methods are **not** copied into instances. They live once, in the class's `__dict__`.
- Reading `obj.attr` looks in the instance first, then in the class, then in the base classes (in MRO order, topic 18).
- `obj.method` returns a **bound method**: the function plus the instance. Calling `obj.method(x)` is the same as `Class.method(obj, x)`. That is where `self` comes from.

```python
class Dog:
    species = "canis familiaris"                  # class attribute

    def __init__(self, name: str) -> None:
        self.name = name                          # instance attribute

    def bark(self) -> str:
        return f"{self.name} says woof"

rex = Dog("Rex")
print(rex.__dict__)                               # only instance data
print([k for k in Dog.__dict__ if not k.startswith("__")])
print(type(rex.bark).__name__, rex.bark.__self__ is rex)
print(Dog.bark(rex))                              # what rex.bark() really does
```

```text title="Output"
{'name': 'Rex'}
['species', 'bark']
method True
Rex says woof
```

## Key concepts

### Class attributes vs instance attributes

A class attribute is shared by all instances. Reading it through an instance works, because the lookup falls back to the class. **Assigning** through an instance creates a new instance attribute that hides the class one.

```python
class Model:
    provider = "local"                            # shared

    def __init__(self, name: str) -> None:
        self.name = name

a, b = Model("small"), Model("large")
Model.provider = "cloud"                          # change for everyone
print(a.provider, b.provider)
a.provider = "custom"                             # instance attribute hides class one
print(a.provider, b.provider, Model.provider)
```

```text title="Output"
cloud cloud
custom cloud cloud
```

### `__new__` vs `__init__`

Creating an object takes two steps. `__new__(cls)` **creates** and returns the new object, and then `__init__(self)` **initializes** it. You rarely override `__new__`. You do need it to customize subclasses of immutable types (such as `str`, `int` or `tuple`), because those cannot be changed in `__init__`.

```python
class Upper(str):
    def __new__(cls, value: str) -> "Upper":
        print("__new__ creates the object")
        return super().__new__(cls, value.upper())

    def __init__(self, value: str) -> None:
        print("__init__ runs after it")

word = Upper("hello")
print(word, isinstance(word, str))
```

```text title="Output"
__new__ creates the object
__init__ runs after it
HELLO True
```

### Instance, class and static methods

- An **instance method** receives `self` and works with one object.
- A **class method** (`@classmethod`) receives `cls`. It is often used as an **alternative constructor**, and subclasses get the right type automatically.
- A **static method** (`@staticmethod`) receives nothing extra. It is a plain function kept in the class for organization.

```python
class Prompt:
    def __init__(self, text: str) -> None:
        self.text = text

    def word_count(self) -> int:                  # instance method
        return len(self.text.split())

    @classmethod
    def from_template(cls, template: str, **values: str) -> "Prompt":
        return cls(template.format(**values))     # alternative constructor

    @staticmethod
    def clean(text: str) -> str:                  # utility, no self or cls
        return " ".join(text.split())

p = Prompt.from_template("Summarize {topic} in {n} words", topic="RAG", n="20")
print(p.text, p.word_count(), Prompt.clean("  too   many  spaces "))
```

```text title="Output"
Summarize RAG in 20 words 5 too many spaces
```

### Instances are dynamic

You can add attributes to an instance at run time, and `vars(obj)` shows its `__dict__`. This is flexible, but typos silently create new attributes. `__slots__` and dataclasses can restrict this (topic 22).

```python
class Config:
    def __init__(self) -> None:
        self.model = "small"

cfg = Config()
cfg.temperature = 0.2                             # added later
cfg.temprature = 0.9                              # typo: a new attribute, no error
print(vars(cfg))
```

```text title="Output"
{'model': 'small', 'temperature': 0.2, 'temprature': 0.9}
```

## Real-world example

**A small LLM client class.** A class attribute holds the shared default, instance attributes hold per-client state, a class method builds clients from config, and a static method holds a stateless helper. The API call is mocked.

```python
class LLMClient:
    default_model = "small"                       # shared default

    def __init__(self, api_key: str, model: str | None = None) -> None:
        self.api_key = api_key
        self.model = model if model is not None else self.default_model
        self.total_tokens = 0                     # per-client usage

    @classmethod
    def from_config(cls, config: dict[str, str]) -> "LLMClient":
        return cls(api_key=config["api_key"], model=config.get("model"))

    @staticmethod
    def estimate_tokens(text: str) -> int:
        return len(text.split())                  # rough estimate

    def complete(self, prompt: str) -> str:
        self.total_tokens += self.estimate_tokens(prompt)
        return f"[{self.model}] answer to: {prompt}"

client = LLMClient.from_config({"api_key": "fake-key-123"})
print(client.complete("What is a vector database?"))
print(client.complete("Explain embeddings"))
print(client.model, client.total_tokens)
```

```text title="Output"
[small] answer to: What is a vector database?
[small] answer to: Explain embeddings
small 7
```

- `from_config` uses `cls`, so a subclass such as `AzureLLMClient.from_config(...)` would build the subclass.
- Usage is tracked per instance, so two clients never mix their token counts.

## Common mistakes

### 1. A mutable class attribute

**❌ Wrong**: the list is created once, on the class, so every instance shares it.

```python
class Chat:
    history: list[str] = []                       # shared by ALL chats

    def add(self, message: str) -> None:
        self.history.append(message)

alice_chat, bob_chat = Chat(), Chat()
alice_chat.add("my password hint is...")
print(bob_chat.history)                           # leaked to another user
```

```text title="Output"
['my password hint is...']
```

**✅ Correct**: create mutable state in `__init__`, so each instance gets its own.

```python
class Chat:
    def __init__(self) -> None:
        self.history: list[str] = []

    def add(self, message: str) -> None:
        self.history.append(message)

alice_chat, bob_chat = Chat(), Chat()
alice_chat.add("my password hint is...")
print(bob_chat.history)
```

```text title="Output"
[]
```

### 2. Updating a class counter through `self`

**❌ Wrong**: `self.count += 1` reads the class value, but writes a **new instance attribute**. The class counter never changes.

```python
class RequestCounter:
    count = 0

    def hit(self) -> None:
        self.count += 1

counter = RequestCounter()
counter.hit()
counter.hit()
print(RequestCounter.count, counter.count)
```

```text title="Output"
0 2
```

**✅ Correct**: assign on the class (`type(self).count`), or use a class method.

```python
class RequestCounter:
    count = 0

    def hit(self) -> None:
        type(self).count += 1

counter = RequestCounter()
counter.hit()
counter.hit()
print(RequestCounter.count)
```

```text title="Output"
2
```

### 3. Forgetting `self`

**❌ Wrong**: Python always passes the instance as the first argument, so a method without a parameter for it fails.

```python
class Greeter:
    def greet():
        return "hi"

try:
    Greeter().greet()
except TypeError as error:
    print(f"TypeError: {error}")
```

```text title="Output"
TypeError: Greeter.greet() takes 0 positional arguments but 1 was given
```

**✅ Correct**: add `self`, or use `@staticmethod` if the method does not need the instance.

```python
class Greeter:
    def greet(self) -> str:
        return "hi"

print(Greeter().greet())
```

```text title="Output"
hi
```

## When to use it (and when not to)

| Use a class when | Use something simpler when |
|---|---|
| Data and the behavior that uses it belong together | You only group data: use a dataclass, NamedTuple or dict |
| You need many objects with the same shape and their own state | You need one function: just write the function |
| You need polymorphism (topics 18 and 21) | A module-level function plus a few constants is enough |

Python is not Java: not everything needs a class. Prefer plain functions until state and behavior clearly belong together.

## Common questions

??? question "What is the difference between a class attribute and an instance attribute?"

    A class attribute is defined in the class body and shared by all instances. An instance attribute is set on `self` (usually in `__init__`) and belongs to one object. Reading through the instance checks the instance first, then the class.

??? question "What is `self`? Why is it explicit?"

    `self` is the instance the method was called on. `obj.method(x)` becomes `Class.method(obj, x)`. Python makes it explicit so that it is always clear when you use an instance attribute rather than a local variable. The name `self` is only a convention.

??? question "What is the difference between `__new__` and `__init__`?"

    `__new__` is a static method that creates and returns the new instance. `__init__` then initializes that instance and returns `None`. Override `__new__` only for special cases, such as subclassing immutable types, singletons or caching instances.

??? question "What is the difference between instance, class and static methods?"

    An instance method receives the instance (`self`). A class method receives the class (`cls`) and is often used for alternative constructors. A static method receives neither, and is just a function grouped in the class.

??? question "What is a bound method?"

    The object you get from `obj.method`: the function plus the instance (`__self__`). Calling it passes the instance automatically as the first argument. `Class.method` is the plain function, so you must pass the instance yourself.

??? question "Where are instance attributes stored?"

    In the instance's `__dict__`, a per-object dict, unless the class defines `__slots__`, which uses fixed slots instead (topic 22). Methods live in the class's `__dict__`, not in each instance.

??? question "What happens when Python runs a class statement?"

    It executes the class body in a new namespace, collecting its methods and attributes. Then it calls the metaclass (normally `type`) with the class name, the bases and that namespace, and binds the resulting class object to the class name.

??? question "How does `obj.attr` lookup work?"

    In simple terms: the instance `__dict__`, then the class, then the base classes in MRO order, and finally `__getattr__` if one is defined. Data descriptors such as `property` on the class take priority over the instance dict (topic 23).

## 30-second revision

!!! abstract "Remember"

    - A class is a blueprint and an object. Instances store their data in `__dict__`, and methods live on the class.
    - `obj.method(x)` is `Class.method(obj, x)`. That is where `self` comes from (a bound method).
    - Class attributes are shared. Assigning through `self` creates an instance attribute that hides the class one.
    - `__new__` creates the object and `__init__` initializes it. Use `__new__` for immutable subclasses.
    - `@classmethod` for alternative constructors, `@staticmethod` for plain helpers.
    - Never put mutable defaults on the class. Create them in `__init__`.
