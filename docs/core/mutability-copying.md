---
icon: lucide/copy
description: "Mutable vs immutable types in Python, how arguments are passed (call by sharing), shallow vs deep copy, and why dict keys must be hashable."
---

# Mutability, Copying & Argument Passing

**High**{ .pri .pri-high } · Python 3.14 · Docs: [Objects, values and types](https://docs.python.org/3.14/reference/datamodel.html#objects-values-and-types) · [copy](https://docs.python.org/3.14/library/copy.html) · [FAQ: output parameters](https://docs.python.org/3.14/faq/programming.html#how-do-i-write-a-function-with-output-parameters-call-by-reference)
{ .page-meta }

## In one line

!!! success ""

    A **mutable** object (list, dict, set) can change in place. An **immutable** object (int, str, tuple) can never change; every "change" creates a new object. Python passes arguments **by object reference**: a function gets the caller's object, not a copy, so it can mutate a mutable argument but can never change an immutable one.

## Simple explanation

- **Mutable**: the object's value can change after it is created, for example `my_list.append(4)`.
- **Immutable**: the value is fixed forever. Operations return a **new** object instead.
- **Aliasing**: two or more names pointing to the same object. A change made through one name is visible through all of them.
- **Copy**: a new object with the same contents. A **shallow** copy copies only the outer object. A **deep** copy copies everything inside it too.

**Analogy:** a mutable object is a whiteboard, so anyone in the room can erase and rewrite it, and everyone sees the change. An immutable object is a printed page. You cannot change it. To "edit" it, you print a new page, and anyone holding the old page still sees the old text.

## How it works internally

- Each **type** decides whether it is mutable. Immutable types simply have no operation that changes their value in place.
- `x += y` first tries `x.__iadd__(y)`, the in-place add. A list has it and extends itself. `int`, `str` and `tuple` do not have it, so Python falls back to `x = x + y`. That builds a new object and rebinds the name.
- A function call binds each parameter name to the **same object** the caller passed, without copying it. This is called **call by object reference**, or "call by sharing".

```mermaid
flowchart LR
    caller["caller's name: chat"] --> obj["list object ['Hi']"]
    param["parameter name: history"] --> obj
```

```python
nums = [1, 2]
before = id(nums)
nums += [3]                      # list has __iadd__: changed in place
print(nums, id(nums) == before)

point = (1, 2)
before = id(point)
point += (3,)                    # tuple has no __iadd__: new object
print(point, id(point) == before)
```

```text title="Output"
[1, 2, 3] True
(1, 2, 3) False
```

## Key concepts

### Mutable vs immutable types

| Immutable (can never change) | Mutable (can change in place) |
|---|---|
| `int`, `float`, `bool`, `str`, `bytes`, `tuple`, `frozenset`, `None` | `list`, `dict`, `set`, `bytearray`, most class instances |

String methods return a new string. List methods change the list itself, and they return `None` as a reminder that they work in place.

```python
text = "hello"
upper = text.upper()             # str methods return a NEW string
print(text, upper)

items = ["b", "a"]
result = items.sort()            # list methods change the list in place
print(items, result)
```

```text title="Output"
hello HELLO
['a', 'b'] None
```

### Passing arguments: call by sharing

Inside a function, **mutating** a parameter changes the caller's object. **Rebinding** a parameter with `=` only changes the local name. With an immutable argument, such as an int or a str, the function cannot change the caller's object at all. The classic "mutable default argument" trap is covered in topic 10.

```python
def add_message(history: list[str]) -> None:
    history.append("Hello!")     # mutates the shared object

def reset(history: list[str]) -> None:
    history = []                 # rebinds the local name only

chat = ["Hi"]
add_message(chat)
print(chat)
reset(chat)
print(chat)
```

```text title="Output"
['Hi', 'Hello!']
['Hi', 'Hello!']
```

### Shallow vs deep copy

- **Shallow copy**: a new outer object whose items are the **same** objects as before. You get one with `list(x)`, `x[:]`, `x.copy()`, `dict(d)`, `{**d}` or `copy.copy(x)`.
- **Deep copy**: copies every level, so nothing is shared. You get one with `copy.deepcopy(x)`. It keeps a memo dictionary of objects already copied, which lets it handle shared objects and cycles. It is slower, so use it only for nested data.

```python
import copy

config = {"model": "small", "stop": ["\n"]}
shallow = config.copy()
deep = copy.deepcopy(config)

config["stop"].append("END")     # change the nested list
print(shallow["stop"])           # shared with the original
print(deep["stop"])              # fully independent
```

```text title="Output"
['\n', 'END']
['\n']
```

### A tuple can hold mutable objects

A tuple cannot change which objects it holds, but those objects can still change. That leads to a famous puzzle. `record[1] += x` runs two steps. First, `record[1].__iadd__(x)` grows the list. Then `record[1] = result` fails, because tuples do not allow item assignment. So you get an error **and** a changed list. The [Python FAQ](https://docs.python.org/3.14/faq/programming.html#why-does-a-tuple-i-item-raise-an-exception-when-the-addition-works) explains this exact case.

```python
record = ("user-1", ["python"])
record[1].append("ai")           # the list inside can change
print(record)

try:
    record[1] += ["llm"]         # list grows, THEN assignment fails
except TypeError as error:
    print(f"TypeError: {error}")
print(record)
```

```text title="Output"
('user-1', ['python', 'ai'])
TypeError: 'tuple' object does not support item assignment
('user-1', ['python', 'ai', 'llm'])
```

### Hashability: why keys must be immutable

A dict or a set finds items by their **hash**, a number computed from the value. If a key could change, its hash would change too, and the dict could no longer find it. So mutable built-ins are **unhashable** and cannot be dict keys or set members. A tuple is hashable only if everything inside it is hashable. Python 3.14 gives a clearer error message for this mistake.

```python
cache = {("small-model", 0.2): "cached answer"}   # tuple key: fine
print(cache[("small-model", 0.2)])

try:
    cache[["small-model", 0.2]] = "new answer"    # list key: not allowed
except TypeError as error:
    print(f"TypeError: {error}")
```

```text title="Output"
cached answer
TypeError: cannot use 'list' as a dict key (unhashable type: 'list')
```

## Real-world example

**Building chat messages from a shared template.** Many LLM apps keep a module-level template, such as a system message, and build a fresh message list for each request. The template must never change, or one user's data leaks into another user's request.

```python
import copy

SYSTEM_TEMPLATE = [{"role": "system", "content": "You are a helpful assistant."}]

def build_messages(user_name: str, question: str) -> list[dict[str, str]]:
    messages = copy.deepcopy(SYSTEM_TEMPLATE)    # never touch the template
    messages[0]["content"] += f" The user is {user_name}."
    messages.append({"role": "user", "content": question})
    return messages

print(build_messages("Sam", "What is RAG?"))
print(build_messages("Lee", "What is an embedding?")[0]["content"])
print(SYSTEM_TEMPLATE[0]["content"])             # unchanged
```

```text title="Output"
[{'role': 'system', 'content': 'You are a helpful assistant. The user is Sam.'}, {'role': 'user', 'content': 'What is RAG?'}]
You are a helpful assistant. The user is Lee.
You are a helpful assistant.
```

- With a shallow copy such as `list(SYSTEM_TEMPLATE)`, both lists would share the **same** dict. Every call would grow the template, and Lee's request would say *"The user is Sam. The user is Lee."* That is a privacy bug.
- An even safer design is to build a new dict on each call, or to keep templates in immutable types, so the template cannot be changed by accident.

## Common mistakes

### 1. Assuming `=` makes a copy

**❌ Wrong**: `=` only adds a second name for the same dict.

```python
defaults = {"temperature": 0.7}
settings = defaults              # NOT a copy: same dict
settings["temperature"] = 0.0
print(defaults)
```

```text title="Output"
{'temperature': 0.0}
```

**✅ Correct**: make a copy when you need an independent object.

```python
defaults = {"temperature": 0.7}
settings = defaults.copy()       # or dict(defaults) / {**defaults}
settings["temperature"] = 0.0
print(defaults)
```

```text title="Output"
{'temperature': 0.7}
```

### 2. Silently changing the caller's list in a function

**❌ Wrong**: the function changes the caller's list in place **and** returns it, which hides the side effect.

```python
def normalize(tokens: list[str]) -> list[str]:
    for i, token in enumerate(tokens):
        tokens[i] = token.lower()    # overwrites the caller's data
    return tokens

raw = ["Hello", "World"]
clean = normalize(raw)
print(raw)                           # the original is gone
```

```text title="Output"
['hello', 'world']
```

**✅ Correct**: return a new object. A function should either change its argument and return `None` (like `list.sort()`), or leave it alone and return a new object (like `sorted()`). Never both.

```python
def normalize(tokens: list[str]) -> list[str]:
    return [token.lower() for token in tokens]

raw = ["Hello", "World"]
clean = normalize(raw)
print(raw, clean)
```

```text title="Output"
['Hello', 'World'] ['hello', 'world']
```

### 3. Expecting a function to change an immutable argument

**❌ Wrong**: `text += ...` builds a new string and rebinds only the local name.

```python
def add_signature(text: str) -> None:
    text += " (sent by bot)"         # new string, local name only

reply = "Here is your answer."
add_signature(reply)
print(reply)
```

```text title="Output"
Here is your answer.
```

**✅ Correct**: return the new value and rebind it in the caller.

```python
def add_signature(text: str) -> str:
    return text + " (sent by bot)"

reply = "Here is your answer."
reply = add_signature(reply)
print(reply)
```

```text title="Output"
Here is your answer. (sent by bot)
```

## When to use it (and when not to)

| Prefer immutable (`tuple`, `str`, `frozenset`, frozen dataclass) when | Prefer mutable (`list`, `dict`, `set`) when |
|---|---|
| The data should never change (config, constants, templates) | You build data step by step (results, chat history) |
| You need dict keys or set members | You update large data in place to avoid copies |
| Data is shared across functions or threads | Data is local and short-lived |

Copy only when you need an independent object: use a shallow copy for flat data, and `copy.deepcopy()` for nested data. Python 3.15 adds a built-in `frozendict` ([PEP 814](https://peps.python.org/pep-0814/)): an immutable dict that is hashable when all its keys and values are.

## Common questions

??? question "What is the difference between mutable and immutable objects?"

    A mutable object can change in place after it is created, like a list, dict or set. An immutable object can never change, like an int, str or tuple. Any "change" to it creates a new object.

??? question "Is Python pass-by-value or pass-by-reference?"

    Neither, exactly. Python uses **call by object reference** (also called call by sharing). The function receives a reference to the caller's object, not a copy. Mutating that object is visible to the caller, but rebinding the parameter is not.

??? question "Why can a function change a list argument but not an int argument?"

    Both are passed the same way. A list has methods that change it in place, so the caller sees the change. An int has no such methods: `n += 1` creates a new int and rebinds only the local name.

??? question "What is the difference between a shallow copy and a deep copy?"

    A shallow copy creates a new outer object but shares the inner objects, so a nested list is shared with the original. A deep copy (`copy.deepcopy`) copies every level recursively, so nothing is shared. It uses a memo dictionary to handle cycles.

??? question "Why are strings immutable in Python?"

    For performance: their storage can be allocated once at creation and never changes. Immutability also makes strings safe to share and to use as dict keys, and it lets Python intern and reuse them. Like numbers, the string "eight" can never become anything else.

??? question "Can a tuple change?"

    The tuple itself cannot. It always holds the same objects. But if one of those objects is mutable, like a list, that object can change. That is also why a tuple containing a list is not hashable.

??? question "Why can't a list be a dict key?"

    Dicts find keys by their hash. If a key could change, its hash would change, and the dict could not find it any more. So mutable built-in types are unhashable. Use a tuple instead.

??? question "Does `x += y` always change `x` in place?"

    No. It calls `__iadd__` if the type has one. A list does, so it changes in place. If the type has no `__iadd__`, as with int, str and tuple, Python falls back to `x = x + y`, which creates a new object.

## 30-second revision

!!! abstract "Remember"

    - **Mutable**: list, dict, set (change in place). **Immutable**: int, str, tuple, frozenset (every change makes a new object).
    - Python passes arguments by **object reference**: mutating a parameter affects the caller, but rebinding it does not.
    - `=` never copies. A **shallow** copy shares the inner objects. `copy.deepcopy()` copies every level.
    - `+=` changes a list in place (`__iadd__`), but creates new objects for int, str and tuple.
    - Only hashable (immutable) objects can be dict keys or set members.
    - A function should either mutate its argument and return `None`, or return a new object. Never both.
