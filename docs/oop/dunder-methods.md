---
icon: lucide/sparkles
description: "Python dunder (magic) methods and the data model: __repr__ vs __str__, container protocols, __call__, operator overloading and __eq__ with NotImplemented."
---

# Dunder Methods & the Data Model

**High**{ .pri .pri-high } · Python 3.14 · Docs: [Special method names](https://docs.python.org/3.14/reference/datamodel.html#special-method-names) · [Special method lookup](https://docs.python.org/3.14/reference/datamodel.html#special-lookup) · [NotImplemented](https://docs.python.org/3.14/builtins/constants.html#NotImplemented)
{ .page-meta }

## In one line

!!! success ""

    **Dunder** ("double underscore") methods, such as `__len__`, `__eq__`, `__add__` and `__call__`, are hooks that Python's syntax and built-ins call for you: `len(x)` calls `type(x).__len__(x)`, and `a + b` calls `a.__add__(b)`. Implementing them makes your objects work like built-in types. This set of rules is called the **data model**.

## Simple explanation

- **Special (dunder) method**: a method with a reserved name that Python calls automatically.
- **Protocol**: a set of dunder methods that gives a feature. For example, `__len__` plus `__getitem__` makes an object behave like a sequence.
- **`__repr__`**: an unambiguous text form for developers. **`__str__`**: a friendly text form for users.
- **`NotImplemented`**: a special value that a binary method returns to say "I can't handle this type, try the other object".

**Analogy:** dunder methods are standard sockets in a wall. Python's built-ins (`len`, `+`, `for`, `print`) are plugs that fit those sockets. If your class has the right socket, every standard plug works with it.

## How it works internally

- Python looks up special methods **on the type**, not on the instance. `len(obj)` effectively runs `type(obj).__len__(obj)`, and it ignores any `__len__` stored on the instance.
- In CPython, defining `__len__`, `__add__` and similar methods fills fast C-level **slots** in the type object, so built-ins call them directly.
- For `a + b`: Python tries `a.__add__(b)`. If that returns `NotImplemented`, it tries the **reflected** method `b.__radd__(a)`. If both fail, you get `TypeError`.
- `print()` and `str()` use `__str__`, which falls back to `__repr__`. Containers always show their items with `repr()`.

```python
class Box:
    def __len__(self) -> int:
        return 3

box = Box()
box.__len__ = lambda: 99          # instance attribute: ignored by len()
print(len(box), box.__len__())    # len() looks on the type
```

```text title="Output"
3 99
```

## Key concepts

### `__repr__` vs `__str__`

Always write `__repr__`. It is what you see in the REPL, in logs, in debuggers and inside lists. Ideally it looks like the code that would recreate the object. Add `__str__` only when users need a different, friendlier form.

```python
class Message:
    def __init__(self, role: str, content: str) -> None:
        self.role, self.content = role, content

    def __repr__(self) -> str:
        return f"Message(role={self.role!r}, content={self.content!r})"

    def __str__(self) -> str:
        return f"{self.role}: {self.content}"

m = Message("user", "Hi!")
print(m)                          # __str__
print([m])                        # containers use __repr__
print(f"{m!r}")                   # force repr in an f-string
```

```text title="Output"
user: Hi!
[Message(role='user', content='Hi!')]
Message(role='user', content='Hi!')
```

### Container protocol: `__len__`, `__getitem__`, `__contains__`, `__iter__`

Implement these, and `len()`, indexing, `in` and `for` all work. If a class has only `__getitem__`, Python can still iterate it, by trying indexes 0, 1, 2... until it gets an `IndexError`.

```python
class Corpus:
    def __init__(self, docs: list[str]) -> None:
        self._docs = docs

    def __len__(self) -> int:
        return len(self._docs)

    def __getitem__(self, index: int) -> str:
        return self._docs[index]

    def __contains__(self, word: str) -> bool:
        return any(word in doc for doc in self._docs)

corpus = Corpus(["python is fun", "rag uses retrieval"])
print(len(corpus), corpus[-1], "retrieval" in corpus)
print([doc.upper() for doc in corpus])        # iteration via __getitem__
```

```text title="Output"
2 rag uses retrieval True
['PYTHON IS FUN', 'RAG USES RETRIEVAL']
```

### Callable objects: `__call__`

An instance with `__call__` can be called like a function, and it can still keep configuration and state. Many ML libraries use this for models and layers.

```python
class KeywordScorer:
    def __init__(self, keywords: set[str]) -> None:
        self.keywords = keywords

    def __call__(self, text: str) -> int:
        return sum(word in self.keywords for word in text.lower().split())

score = KeywordScorer({"python", "rag"})
print(score("Python makes RAG easy"), callable(score))
print(sorted(["intro to rag", "python rag tips", "cooking"], key=score, reverse=True))
```

```text title="Output"
2 True
['python rag tips', 'intro to rag', 'cooking']
```

### Operator overloading and `NotImplemented`

Return `NotImplemented` (not `False`, and not an error) for types you do not support. Python then tries the other object's reflected method, and finally raises a clear `TypeError`.

```python
class Vector:
    def __init__(self, x: float, y: float) -> None:
        self.x, self.y = x, y

    def __add__(self, other: object) -> "Vector":
        if not isinstance(other, Vector):
            return NotImplemented
        return Vector(self.x + other.x, self.y + other.y)

    def __mul__(self, k: float) -> "Vector":
        return Vector(self.x * k, self.y * k)

    __rmul__ = __mul__                         # so 2 * v works too

    def __repr__(self) -> str:
        return f"Vector({self.x}, {self.y})"

v = Vector(1, 2)
print(v + Vector(3, 4), v * 2, 2 * v)
try:
    v + "oops"
except TypeError as error:
    print(f"TypeError: {error}")
```

```text title="Output"
Vector(4, 6) Vector(2, 4) Vector(2, 4)
TypeError: unsupported operand type(s) for +: 'Vector' and 'str'
```

### Equality with `__eq__`

`==` calls `__eq__`. Check the type first and return `NotImplemented` for anything else. Remember that a class with `__eq__` needs a matching `__hash__` to be used in sets or as a dict key (topic 7).

```python
class DocRef:
    def __init__(self, doc_id: str) -> None:
        self.doc_id = doc_id

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, DocRef):
            return NotImplemented
        return self.doc_id == other.doc_id

    def __hash__(self) -> int:
        return hash(self.doc_id)               # same fields as __eq__

print(DocRef("a") == DocRef("a"), DocRef("a") == "a")
print(len({DocRef("a"), DocRef("a"), DocRef("b")}))
```

```text title="Output"
True False
2
```

## Real-world example

**Adding up token usage across LLM calls.** Implement `__add__` so two usages combine with `+`, and `__radd__` so the built-in `sum()` works. `sum()` starts from `0`, so its first step is `0 + usage`. A clear `__repr__` makes the logs readable.

```python
class TokenUsage:
    def __init__(self, prompt: int = 0, completion: int = 0) -> None:
        self.prompt, self.completion = prompt, completion

    @property
    def total(self) -> int:
        return self.prompt + self.completion

    def __add__(self, other: object) -> "TokenUsage":
        if not isinstance(other, TokenUsage):
            return NotImplemented
        return TokenUsage(self.prompt + other.prompt, self.completion + other.completion)

    def __radd__(self, other: object) -> "TokenUsage":
        if other == 0:                         # sum() starts with 0
            return self
        return NotImplemented

    def __repr__(self) -> str:
        return f"TokenUsage(prompt={self.prompt}, completion={self.completion}, total={self.total})"

calls = [TokenUsage(120, 40), TokenUsage(300, 85), TokenUsage(50, 10)]
print(calls[0] + calls[1])
print(sum(calls))
```

```text title="Output"
TokenUsage(prompt=420, completion=125, total=545)
TokenUsage(prompt=470, completion=135, total=605)
```

- Without `__radd__`, `sum(calls)` fails, because `0 + TokenUsage` is not defined.
- A `@dataclass` (topic 22) can generate `__init__`, `__repr__` and `__eq__` for you, but operators like `__add__` you still write yourself.

## Common mistakes

### 1. Writing only `__str__`

**❌ Wrong**: lists, logs and debuggers use `__repr__`, so they still show an unhelpful default text with a memory address.

```python
class Hit:
    def __init__(self, doc_id: str) -> None:
        self.doc_id = doc_id

    def __str__(self) -> str:
        return f"Hit {self.doc_id}"

print([Hit("a1")])
```

```text title="Output (varies)"
[<__main__.Hit object at 0x00000126990C4440>]
```

**✅ Correct**: always write `__repr__`. It is also used when there is no `__str__`.

```python
class Hit:
    def __init__(self, doc_id: str) -> None:
        self.doc_id = doc_id

    def __repr__(self) -> str:
        return f"Hit(doc_id={self.doc_id!r})"

print([Hit("a1")], str(Hit("b2")))
```

```text title="Output"
[Hit(doc_id='a1')] Hit(doc_id='b2')
```

### 2. `__eq__` that assumes the other object's type

**❌ Wrong**: comparing with any other type crashes, instead of simply returning `False`.

```python
class DocRef:
    def __init__(self, doc_id: str) -> None:
        self.doc_id = doc_id

    def __eq__(self, other) -> bool:
        return self.doc_id == other.doc_id

try:
    print(DocRef("a") == "a")
except AttributeError as error:
    print(f"AttributeError: {error}")
```

```text title="Output"
AttributeError: 'str' object has no attribute 'doc_id'
```

**✅ Correct**: return `NotImplemented` for unknown types. Python then falls back to its default and returns `False`.

```python
class DocRef:
    def __init__(self, doc_id: str) -> None:
        self.doc_id = doc_id

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, DocRef):
            return NotImplemented
        return self.doc_id == other.doc_id

print(DocRef("a") == "a", DocRef("a") == DocRef("a"))
```

```text title="Output"
False True
```

### 3. `__eq__` and `__hash__` that disagree

**❌ Wrong**: the objects are equal, but they keep the default identity hash. A set then treats them as different, and duplicates survive.

```python
class DocRef:
    def __init__(self, doc_id: str) -> None:
        self.doc_id = doc_id

    def __eq__(self, other: object) -> bool:
        return isinstance(other, DocRef) and self.doc_id == other.doc_id

    __hash__ = object.__hash__                 # identity-based: wrong here

print(DocRef("a") == DocRef("a"), len({DocRef("a"), DocRef("a")}))
```

```text title="Output"
True 2
```

**✅ Correct**: hash exactly the fields that `__eq__` compares.

```python
class DocRef:
    def __init__(self, doc_id: str) -> None:
        self.doc_id = doc_id

    def __eq__(self, other: object) -> bool:
        return isinstance(other, DocRef) and self.doc_id == other.doc_id

    def __hash__(self) -> int:
        return hash(self.doc_id)

print(DocRef("a") == DocRef("a"), len({DocRef("a"), DocRef("a")}))
```

```text title="Output"
True 1
```

## When to use it (and when not to)

| Implement | When |
|---|---|
| `__repr__` | Always, on every class you write |
| `__eq__` + `__hash__` | Objects are compared by value or used as keys (or use a dataclass) |
| `__len__`, `__getitem__`, `__iter__`, `__contains__` | Your object is naturally a collection |
| `__call__` | The object is mainly "a configured function" (scorers, models, handlers) |
| Arithmetic operators | The type has real math meaning (vectors, money, usage totals) |

Avoid operator overloading when the meaning would surprise readers. `report + email` should not "send" anything.

## Common questions

??? question "What are dunder methods?"

    Special methods with double-underscore names, like `__init__`, `__len__` and `__add__`. Python calls them implicitly for syntax and built-ins: `len(x)`, `x + y`, `x[i]`, `for v in x`, `x()`. Implementing them lets your classes behave like built-in types.

??? question "What is the difference between `__repr__` and `__str__`?"

    `__repr__` is the unambiguous developer view, used by the REPL, debuggers, logs and containers. Ideally it looks like valid code. `__str__` is the readable user view, used by `print()` and `str()`, and it falls back to `__repr__`. Always define `__repr__`.

??? question "How does `len(obj)` work internally?"

    It looks up `__len__` on the type (not the instance) and calls it. In CPython that is a C slot. `len()` then checks that the result is a non-negative int. Special methods are always looked up on the type.

??? question "What is NotImplemented, and how is it different from NotImplementedError?"

    `NotImplemented` is a value returned by binary methods like `__eq__` and `__add__` to say "I do not support this operand type". Python then tries the reflected method or a fallback. `NotImplementedError` is an exception, raised by abstract methods that a subclass must override.

??? question "How do reflected operators like `__radd__` work?"

    For `a + b`, Python calls `a.__add__(b)` first. If that is missing or returns `NotImplemented`, it calls `b.__radd__(a)`. `sum()` starts from `0`, so custom types need `__radd__` to handle `0 + obj`.

??? question "How do you make a class iterable, indexable or callable?"

    Iterable: `__iter__` (or `__getitem__` with indexes from 0). Indexable: `__getitem__`. `in`: `__contains__`. `len()`: `__len__`. Callable: `__call__`.

??? question "Why are special methods looked up on the type and not the instance?"

    For speed and correctness. The interpreter calls C slots on the type directly, skipping instance-dict lookups. It also avoids metaclass confusion: for example, `hash(int)` must use `type.__hash__`, not `int.__hash__`.

??? question "How are `__eq__` and `__hash__` related?"

    Objects that compare equal must have equal hashes. Defining `__eq__` without `__hash__` sets `__hash__` to `None`, which makes the class unhashable. If you define both, hash exactly the fields that `__eq__` compares.

## 30-second revision

!!! abstract "Remember"

    - Dunder methods are hooks: `len(x)` calls `type(x).__len__(x)`, and `a + b` calls `__add__`, then `__radd__`.
    - Special methods are looked up on the **type**, never on the instance.
    - Always write `__repr__`. `__str__` is optional and falls back to `__repr__`.
    - Return `NotImplemented` (a value) for unsupported types. It is not `NotImplementedError` (an exception).
    - `__len__`/`__getitem__`/`__iter__`/`__contains__` make a collection. `__call__` makes a callable object.
    - `__eq__` and `__hash__` must agree. `sum()` needs `__radd__` to handle the starting `0`.
