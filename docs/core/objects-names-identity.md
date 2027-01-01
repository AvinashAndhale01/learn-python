---
icon: lucide/fingerprint
description: "Python objects, names and identity: everything is an object, names are labels, is vs ==, None and other singletons, small int caching and string interning."
---

# Objects, Names & Identity

**High**{ .pri .pri-high } · Python 3.14 · Docs: [Objects, values and types](https://docs.python.org/3.14/reference/datamodel.html#objects-values-and-types) · [Naming and binding](https://docs.python.org/3.14/reference/executionmodel.html#naming-and-binding) · [Identity comparisons](https://docs.python.org/3.14/reference/expressions.html#identity-comparisons)
{ .page-meta }

## In one line

!!! success ""

    In Python, **everything is an object**, and every object has an identity, a type and a value. Variables are just **names** that point to objects, so assignment never copies anything. `==` checks whether two objects have the same value. `is` checks whether two names point to the very same object.

## Simple explanation

- **Object**: a piece of data in memory, such as a number, a list or a function. Every object has an **identity** (where it lives), a **type** (what kind of thing it is) and a **value** (the data it holds).
- **Name** (or variable): a label that points to an object. It holds no data itself.
- **Binding**: attaching a name to an object with `=`.
- **Reference**: the link from a name to an object.

**Analogy:** objects are houses, and names are sticky notes with an address on them. Two sticky notes can carry the same address (two names, one object). If you paint the house (change the object), both notes now lead to a painted house. If you rewrite one note with a new address (rebinding), the house does not move.

## How it works internally

```mermaid
flowchart LR
    a["name: a"] --> L1["list object [1, 2, 3]<br/>id = 0x...A"]
    b["name: b"] --> L1
    c["name: c"] --> L2["list object [1, 2, 3]<br/>id = 0x...B"]
```

After `a = [1, 2, 3]`, `b = a` and `c = [1, 2, 3]`: `a is b` is `True`, `a == c` is `True`, but `a is c` is `False`.

- Every CPython object starts with the same header: a **reference count** (how many references point to it) and a pointer to its **type**. The value data comes after.
- Names live in a **namespace**. At module level, that is a dict you can see with `globals()`. Inside a function, local names live in a fast fixed-size array.
- `x = obj` stores a reference to `obj` under the name `x`. It never copies the object.
- `id(obj)` gives the object's identity. In CPython this is its memory address. When nothing refers to an object any more, it is freed, and its address (and so its id) can be reused by a new object.

## Key concepts

### Everything is an object

Numbers, strings, functions, classes and even modules are all objects. That is why you can store a function in a list or pass a class to another function.

```python
import math

def greet() -> str:
    return "hi"

for thing in [42, "text", greet, int, math]:
    print(f"{type(thing).__name__:<9} is an object: {isinstance(thing, object)}")
```

```text title="Output"
int       is an object: True
str       is an object: True
function  is an object: True
type      is an object: True
module    is an object: True
```

### Names are labels, not boxes

`b = a` makes `b` point to the **same** object as `a`. Changing that object through one name is visible through the other. Rebinding a name with `=` moves only that one label.

```python
a = [1, 2, 3]
b = a                  # two names, one list
b.append(4)            # change the object
print(a)

b = [9]                # rebind b; a is untouched
print(a, b)
```

```text title="Output"
[1, 2, 3, 4]
[1, 2, 3, 4] [9]
```

### `is` vs `==`

`==` compares **values**. It calls the `__eq__` method, which a class can customize. `is` compares **identity**: it is `True` only when both names point to the same object, meaning the same `id()`. `is` cannot be customized, and it is very fast.

```python
a = [1, 2, 3]
b = a
c = [1, 2, 3]

print(a == c, a is c)            # same value, different objects
print(a is b, id(a) == id(b))    # same object
```

```text title="Output"
True False
True True
```

### Singletons: `None`, `True` and `False`

A **singleton** is a type with exactly one object. There is only one `None`, one `True` and one `False` in a program, so `is` is the exact way to check for them. Since 3.12 ([PEP 683](https://peps.python.org/pep-0683/)), CPython also makes them **immortal**: their reference count never changes, and they are never freed. `sys._is_immortal()`, new in 3.14, shows this.

```python
import sys

result = None
print(result is None)
print(sys._is_immortal(None), sys._is_immortal(True))
print(sys._is_immortal([]))      # a normal list is not immortal
```

```text title="Output"
True
True True
False
```

### Small int cache and string interning

To save memory and time, CPython reuses some objects:

- **Small int cache**: the ints from -5 to 256 are created once at startup and shared.
- **String interning**: Python keeps one shared copy of some strings, such as names in your code and identifier-like literals. `sys.intern()` interns any string. With interned keys, a dict lookup can compare memory addresses instead of characters.

```python
a = int("256")         # built at run time, like parsed user input
b = int("256")
print(a is b)          # inside the cache: same object

x = int("257")
y = int("257")
print(x is y, x == y)  # outside the cache: two objects
```

```text title="Output"
True
False True
```

```python
import sys

built = "".join(["hel", "lo"])   # built at run time
literal = "hello"                # literal in the code: interned
print(built == literal, built is literal)
print(sys.intern(built) is literal)
```

```text title="Output"
True False
True
```

These are CPython optimizations, not language rules, so never rely on them. The compiler can even merge two equal constants in one file, which makes `a = 257; b = 257; a is b` print `True`.

### Dynamic but strong typing

- **Dynamic typing**: names have no type; only objects do. The same name can point to an int now and a string later. Types are checked while the program runs.
- **Strong typing**: Python never silently converts between unrelated types. `"1" + 1` is an error, not `"11"` or `2`.

```python
value = 10
print(type(value).__name__)
value = "ten"                    # same name, new object of another type
print(type(value).__name__)

try:
    print("1" + 1)
except TypeError as error:
    print(f"TypeError: {error}")
```

```text title="Output"
int
str
TypeError: can only concatenate str (not "int") to str
```

Type hints such as `value: int = 10` do not change this. Python does not enforce them at run time. They are for tools like mypy (topic 31).

## Real-world example

**A sentinel for "argument not given".** In an LLM client wrapper, `None` can be a real choice, such as "no token limit". So you need a different way to detect "the caller did not pass this at all". A **sentinel** is a unique object created only for this check. Many SDKs use this pattern.

```python
from typing import Any

NOT_GIVEN: Any = object()        # unique object; only `is` can match it

def build_request(prompt: str, max_tokens: int | None = NOT_GIVEN) -> dict[str, Any]:
    request: dict[str, Any] = {"prompt": prompt}
    if max_tokens is not NOT_GIVEN:
        request["max_tokens"] = max_tokens   # may be None on purpose
    return request

print(build_request("Hi"))                   # not given: server default
print(build_request("Hi", max_tokens=200))
print(build_request("Hi", max_tokens=None))  # explicit None: "no limit"
```

```text title="Output"
{'prompt': 'Hi'}
{'prompt': 'Hi', 'max_tokens': 200}
{'prompt': 'Hi', 'max_tokens': None}
```

- `object()` creates a brand-new object that is identical only to itself, so `is` is the right check.
- Checking with `== None` or `if max_tokens:` would mix up "not given", `None` and `0`.
- Python 3.15 adds a built-in `sentinel` type for exactly this ([PEP 661](https://peps.python.org/pep-0661/)). On 3.14 and earlier, `object()` is the classic way.

## Common mistakes

### 1. Using `is` to compare numbers or strings

**❌ Wrong**: it works by luck for small ints, and fails above 256 or for strings built at run time. Python even warns you at compile time.

```python
count = int("1000")              # e.g. parsed from a request
print(count is 1000)
```

```text title="Output"
example.py:2: SyntaxWarning: "is" with 'int' literal. Did you mean "=="?
  print(count is 1000)
False
```

**✅ Correct**: compare values with `==`.

```python
count = int("1000")
print(count == 1000)
```

```text title="Output"
True
```

### 2. Writing `== None` instead of `is None`

**❌ Wrong**: `==` calls `__eq__`, which a class can override. Some real objects, such as NumPy arrays and ORM columns, do not return a plain `True`/`False` from `==`.

```python
class AlwaysEqual:
    def __eq__(self, other: object) -> bool:
        return True

value = AlwaysEqual()
print(value == None)             # wrong answer
```

```text title="Output"
True
```

**✅ Correct**: identity cannot be faked, and PEP 8 recommends `is None`.

```python
class AlwaysEqual:
    def __eq__(self, other: object) -> bool:
        return True

value = AlwaysEqual()
print(value is None)
```

```text title="Output"
False
```

### 3. Chained assignment with a mutable object

**❌ Wrong**: `a = b = []` binds both names to **one** list.

```python
user_msgs = assistant_msgs = []      # one list, two names
user_msgs.append("Hi")
print(assistant_msgs)
```

```text title="Output"
['Hi']
```

**✅ Correct**: create a separate object for each name.

```python
user_msgs, assistant_msgs = [], []   # two separate lists
user_msgs.append("Hi")
print(assistant_msgs)
```

```text title="Output"
[]
```

## When to use it (and when not to)

| Use `is` when | Use `==` when |
|---|---|
| Checking for `None`: `x is None` | Comparing numbers and strings |
| Checking a sentinel object | Comparing lists, dicts and other containers |
| Checking that two names share one object | Comparing objects with their own `__eq__` (dataclasses, Pydantic models) |
| Comparing enum members: `status is Status.DONE` | Comparing data from users, files or APIs |

Rule of thumb: use `is` for identity (`None` and sentinels), and `==` for everything else.

## Common questions

??? question "What does 'everything is an object' mean in Python?"

    Numbers, strings, functions, classes and modules are all objects, each with an identity, a type and a value. That is why you can store any of them in a variable, pass them to functions and return them.

??? question "Do Python variables store values?"

    No. A variable is a name bound to an object; it holds a reference, not the data. Assignment binds a name and never copies the object.

??? question "What is the difference between `is` and `==`?"

    `==` compares values by calling `__eq__`. `is` compares identity: it is `True` only if both sides are the same object. `is` cannot be overridden.

??? question "What does `id()` return? Can two objects have the same id?"

    It returns an integer that is unique to the object during its lifetime. In CPython, that is the memory address. Two objects whose lifetimes do not overlap can get the same id, because freed memory is reused.

??? question "Why use `x is None` instead of `x == None`?"

    `None` is a singleton, so an identity check is exact. `==` can be overridden by a class and give a wrong answer. `is` is also faster, and PEP 8 recommends it.

??? question "Why is `int('256') is int('256')` True but `int('257') is int('257')` False?"

    CPython caches the ints from -5 to 256 and reuses them. 257 is outside the cache, so each call creates a new object. This is an implementation detail, so never rely on it.

??? question "What is string interning?"

    Keeping a single shared copy of equal strings. Python automatically interns the names used in code and some literals. `sys.intern()` does it on demand. It saves memory and speeds up dict lookups, because interned keys can be compared by address.

??? question "Is Python dynamically typed or strongly typed?"

    Both. It is dynamic because names have no fixed type and types are checked at run time. It is strong because Python never silently converts unrelated types, so `"1" + 1` raises a `TypeError`.

## 30-second revision

!!! abstract "Remember"

    - Everything is an object, with an **identity**, a **type** and a **value**.
    - Variables are **names** bound to objects. `=` never copies.
    - `==` compares values (through `__eq__`). `is` compares identity (the same object).
    - Use `is` only for `None`, sentinels and other singletons. Use `==` for everything else.
    - CPython reuses small ints (-5 to 256) and interned strings. That is an optimization, never a rule.
    - Python is **dynamically** typed (names have no types) and **strongly** typed (no silent conversions).
