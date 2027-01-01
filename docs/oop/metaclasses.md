---
icon: lucide/factory
description: "Python metaclasses and class creation: type as the default metaclass, writing a custom metaclass, and __init_subclass__ as the simpler hook."
---

# Metaclasses & Class Creation

**Low**{ .pri .pri-low } · Python 3.14 · Docs: [Customizing class creation](https://docs.python.org/3.14/reference/datamodel.html#customizing-class-creation) · [Metaclasses](https://docs.python.org/3.14/reference/datamodel.html#metaclasses) · [`__init_subclass__`](https://docs.python.org/3.14/reference/datamodel.html#object.__init_subclass__)
{ .page-meta }

## In one line

!!! success ""

    Classes are objects too, and the class of a class is its **metaclass**, which is `type` by default. When Python runs a `class` statement, it calls the metaclass to build the class object. A custom metaclass can change how classes are created, but `__init_subclass__` (3.6+) or a class decorator handles most real needs more simply.

## Simple explanation

- **Metaclass**: "the class of a class". Instances make objects, classes make instances, and metaclasses make classes.
- **`type`**: the built-in default metaclass. Called with one argument it tells you an object's type. Called with three, it **creates** a new class.
- **`__init_subclass__`**: a hook on a base class that runs whenever a subclass is created.
- **Class decorator**: a function that receives a finished class and can modify or register it.

**Analogy:** objects are cars, classes are car blueprints, and a metaclass is the **blueprint office's rulebook** for how every blueprint must be drawn. Most teams never change the rulebook. They just add a checklist step (`__init_subclass__`) when a new blueprint is filed.

## How it works internally

When Python runs `class Child(Base): ...`, it:

1. Finds the metaclass (from `metaclass=...` or the bases, defaulting to `type`) and calls its `__prepare__` to get the namespace dict.
2. Runs the class **body** inside that namespace.
3. Calls `metaclass(name, bases, namespace)`, so `__new__` and then `__init__` build the class object.
4. Calls `__set_name__` on descriptors in the namespace, then `__init_subclass__` on the parent class.

```python
class Meta(type):
    @classmethod
    def __prepare__(mcls, name, bases, **kwargs):
        print(f"1. __prepare__ for {name}")
        return {}

    def __new__(mcls, name, bases, namespace, **kwargs):
        print(f"3. Meta.__new__ for {name}")
        return super().__new__(mcls, name, bases, namespace)

class Field:
    def __set_name__(self, owner, name):
        print(f"4. __set_name__ for {name}")

class Base(metaclass=Meta):
    def __init_subclass__(cls, **kwargs):
        print(f"5. __init_subclass__ for {cls.__name__}")
        super().__init_subclass__(**kwargs)

class Child(Base):
    print("2. class body runs")
    field = Field()
```

```text title="Output"
1. __prepare__ for Base
3. Meta.__new__ for Base
1. __prepare__ for Child
2. class body runs
3. Meta.__new__ for Child
4. __set_name__ for field
5. __init_subclass__ for Child
```

## Key concepts

### Classes are objects, and `type` makes them

A class is an ordinary object, an instance of its metaclass. `type(name, bases, namespace)` creates a class at run time, exactly as a `class` statement would.

```python
class Greeter:
    pass

print(type(Greeter).__name__, type(int).__name__, type(type).__name__)

Dynamic = type("Dynamic", (), {"greet": lambda self: "hi", "version": 1})
print(Dynamic.__name__, Dynamic().greet(), Dynamic.version)
```

```text title="Output"
type type type
Dynamic hi 1
```

### A custom metaclass

Subclass `type` and override `__new__` or `__init__` to inspect or change the class as it is created. In this example, every subclass must define a docstring.

```python
class RequireDocs(type):
    def __new__(mcls, name, bases, namespace):
        if bases and not namespace.get("__doc__"):
            raise TypeError(f"class {name} needs a docstring")
        return super().__new__(mcls, name, bases, namespace)

class Plugin(metaclass=RequireDocs):
    pass

class GoodPlugin(Plugin):
    """Summarizes text."""

try:
    class BadPlugin(Plugin):
        pass
except TypeError as error:
    print(f"TypeError: {error}")
print(type(GoodPlugin).__name__)
```

```text title="Output"
TypeError: class BadPlugin needs a docstring
RequireDocs
```

### `__init_subclass__`: the simpler hook

Defined on a base class, `__init_subclass__` runs for every new subclass. It can also receive **keyword arguments** from the class line. That covers most registry and validation use cases without any metaclass.

```python
class Tool:
    registry: dict[str, type["Tool"]] = {}

    def __init_subclass__(cls, /, name: str, **kwargs) -> None:
        super().__init_subclass__(**kwargs)
        cls.name = name
        Tool.registry[name] = cls

class Search(Tool, name="search"):
    pass

class Calculator(Tool, name="calculator"):
    pass

print(sorted(Tool.registry), Search.name)
```

```text title="Output"
['calculator', 'search'] search
```

### Metaclasses you already use

You meet metaclasses in everyday code without writing them: `abc.ABCMeta` behind `ABC`, `enum.EnumType` behind `Enum` (renamed from `EnumMeta` in 3.11), and the model classes of ORMs and validation libraries.

```python
import enum
from abc import ABC

class Color(enum.Enum):
    RED = 1

print(type(ABC).__name__, type(Color).__name__, list(Color))
```

```text title="Output"
ABCMeta EnumType [<Color.RED: 1>]
```

## Real-world example

**Auto-registering agent tools.** Each tool subclass registers itself with a name and description the moment it is defined. A missing description fails at import time, not when the LLM tries to call the tool.

```python
class AgentTool:
    tools: dict[str, "AgentTool"] = {}

    def __init_subclass__(cls, /, name: str, **kwargs) -> None:
        super().__init_subclass__(**kwargs)
        if not (cls.__doc__ or "").strip():
            raise TypeError(f"tool {name!r} needs a description (docstring)")
        cls.tool_name = name
        AgentTool.tools[name] = cls()

    def run(self, argument: str) -> str:
        raise NotImplementedError

class WebSearch(AgentTool, name="web_search"):
    """Search the web for recent information."""
    def run(self, argument: str) -> str:
        return f"results for {argument!r}"

class Calculator(AgentTool, name="calculator"):
    """Evaluate a simple arithmetic expression."""
    def run(self, argument: str) -> str:
        a, b = argument.split("+")
        return str(int(a) + int(b))

schemas = [{"name": n, "description": t.__doc__} for n, t in AgentTool.tools.items()]
print(schemas)
print(AgentTool.tools["calculator"].run("2+3"))
```

```text title="Output"
[{'name': 'web_search', 'description': 'Search the web for recent information.'}, {'name': 'calculator', 'description': 'Evaluate a simple arithmetic expression.'}]
5
```

- New tools are picked up just by defining them, with no central list to update.
- The tool descriptions double as the text an LLM sees when deciding which tool to call.

## Common mistakes

### 1. Mixing incompatible metaclasses

**❌ Wrong**: `ABC` uses `ABCMeta`, and a custom metaclass that does not inherit from it cannot be combined with it.

```python
from abc import ABC

class MyMeta(type):
    pass

try:
    class Store(ABC, metaclass=MyMeta):
        pass
except TypeError as error:
    print(f"TypeError: {error}")
```

```text title="Output"
TypeError: metaclass conflict: the metaclass of a derived class must be a (non-strict) subclass of the metaclasses of all its bases
```

**✅ Correct**: derive your metaclass from the existing one (here `ABCMeta`). Better still, avoid the custom metaclass entirely.

```python
from abc import ABC, ABCMeta

class MyMeta(ABCMeta):
    pass

class Store(ABC, metaclass=MyMeta):
    pass

print(type(Store).__name__)
```

```text title="Output"
MyMeta
```

### 2. Not calling `super().__init_subclass__()`

**❌ Wrong**: `B`'s hook ends the chain, so `A`'s hook never runs for `C`. Any registry `A` maintains silently misses `C`.

```python
class A:
    def __init_subclass__(cls, **kwargs) -> None:
        print(f"A registers {cls.__name__}")
        super().__init_subclass__(**kwargs)

class B:
    def __init_subclass__(cls, **kwargs) -> None:
        print(f"B registers {cls.__name__}")       # no super() call

class C(B, A):
    pass
```

```text title="Output"
B registers C
```

**✅ Correct**: every `__init_subclass__` should call `super().__init_subclass__(**kwargs)`.

```python
class A:
    def __init_subclass__(cls, **kwargs) -> None:
        print(f"A registers {cls.__name__}")
        super().__init_subclass__(**kwargs)

class B:
    def __init_subclass__(cls, **kwargs) -> None:
        print(f"B registers {cls.__name__}")
        super().__init_subclass__(**kwargs)

class C(B, A):
    pass
```

```text title="Output"
B registers C
A registers C
```

### 3. Using a metaclass where a decorator is enough

**❌ Wrong**: a metaclass to add a single attribute is heavy, and it affects every subclass and every combination of bases.

```python
class AddVersion(type):
    def __new__(mcls, name, bases, namespace):
        namespace["version"] = "1.0"
        return super().__new__(mcls, name, bases, namespace)

class Service(metaclass=AddVersion):
    pass

print(Service.version)
```

```text title="Output"
1.0
```

**✅ Correct**: a class decorator does the same thing explicitly, for just the classes you mark.

```python
def add_version(cls: type) -> type:
    cls.version = "1.0"
    return cls

@add_version
class Service:
    pass

print(Service.version)
```

```text title="Output"
1.0
```

## When to use it (and when not to)

| Need | Prefer |
|---|---|
| Register or validate subclasses | `__init_subclass__` |
| Modify or register a few specific classes | A class decorator |
| Reusable per-attribute logic | Descriptors with `__set_name__` (topic 23) |
| Change how the class **namespace** or the class object itself is built (ORMs, Enum) | A metaclass, which is the rare case |

As Tim Peters put it, "Metaclasses are deeper magic than 99% of users should ever worry about." You will mostly **use** them through libraries rather than write them.

## Common questions

??? question "What is a metaclass?"

    The class of a class. Just as an object is an instance of a class, a class is an instance of its metaclass. The default metaclass is `type`. A metaclass controls how class objects are created and how they behave.

??? question "What is `type`?"

    It has two roles. `type(obj)` returns an object's type. `type(name, bases, namespace)` creates a new class. `type` is also the default metaclass, and its own type is `type`.

??? question "What happens when Python runs a class statement?"

    It determines the metaclass, calls `__prepare__` to get a namespace, executes the class body in it, then calls `metaclass(name, bases, namespace)` to create the class. Finally it calls `__set_name__` on descriptors and `__init_subclass__` on the parent class.

??? question "When would you actually use a metaclass?"

    When you must control class creation itself: customizing the namespace (`__prepare__`), transforming the class body, or affecting class-level behavior such as `Enum` iteration. ORMs, `Enum` and `ABC` use them. Application code almost never needs one.

??? question "What is __init_subclass__, and why prefer it?"

    A classmethod hook (3.6+, PEP 487) on a base class that runs whenever a subclass is created, and it can accept keyword arguments from the class line. It handles registration and validation without a metaclass, so it avoids metaclass conflicts and is easier to read.

??? question "What is a metaclass conflict?"

    A class's metaclass must be a subclass of the metaclasses of all its bases. If two bases have unrelated metaclasses (for example `ABCMeta` and a custom `type` subclass), Python raises `TypeError: metaclass conflict`. The fix is a metaclass that inherits from both.

??? question "Metaclass vs class decorator: what's the difference?"

    A class decorator runs once, after the class is built, and only on the classes you decorate. Subclasses are not affected automatically. A metaclass runs during creation for the class **and all its subclasses**, and can influence the namespace and class behavior.

??? question "Name some metaclasses from the standard library or common frameworks."

    `abc.ABCMeta` (behind `ABC`) and `enum.EnumType` (behind `Enum`) in the standard library. Django's model base and Pydantic's model metaclass are well-known framework examples.

## 30-second revision

!!! abstract "Remember"

    - Classes are objects, and their class is the metaclass (`type` by default). `type(name, bases, ns)` builds a class.
    - The `class` statement runs: `__prepare__`, then the body, then `metaclass(name, bases, ns)`, then `__set_name__`, then `__init_subclass__`.
    - Prefer `__init_subclass__` or class decorators. Metaclasses are rarely needed.
    - Mixing unrelated metaclasses raises `TypeError: metaclass conflict`.
    - Always call `super().__init_subclass__(**kwargs)`.
    - Common metaclasses: `ABCMeta`, `EnumType`, and ORM or validation model metaclasses.
