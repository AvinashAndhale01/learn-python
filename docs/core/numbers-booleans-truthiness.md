---
icon: lucide/binary
description: "Python numbers and booleans: unlimited ints, why 0.1 + 0.2 != 0.3, Decimal and Fraction, division and rounding, bool as an int, and truthiness rules."
---

# Numbers, Booleans & Truthiness

**Medium**{ .pri .pri-medium } · Python 3.14 · Docs: [Numeric types](https://docs.python.org/3.14/builtins/stdtypes.html#typesnumeric) · [Truth value testing](https://docs.python.org/3.14/builtins/stdtypes.html#truth-value-testing) · [Floating-point issues](https://docs.python.org/3.14/tutorial/floatingpoint.html) · [decimal](https://docs.python.org/3.14/library/decimal.html)
{ .page-meta }

## In one line

!!! success ""

    Python ints have **no size limit**. Floats are **64-bit binary approximations**, so `0.1 + 0.2 != 0.3`. Use `Decimal` when you need exact decimal math, like money. `bool` is a subclass of `int`. Every object is **truthy** except `None`, `False`, zero and empty collections, and `and`/`or` return one of their operands, not always a bool.

## Simple explanation

- **int**: a whole number of any size.
- **float**: a number with a fractional part, stored in **binary** (base 2). Most decimal fractions cannot be stored exactly.
- **Decimal**: a number stored in **base 10**, so `0.1` is exact. It is slower, but right for money.
- **Truthiness**: whether a value counts as true or false in an `if` or `while`, even when it is not a bool.

**Analogy:** try to write 1/3 as a decimal. You get 0.3333… and must stop somewhere, so a tiny error stays. A float has the same problem with 1/10, because it writes numbers in base 2 instead of base 10. `Decimal` is like writing with base-10 digits, so 1/10 fits exactly.

## How it works internally

- **int**: CPython stores an int as a sign plus an array of 30-bit "digits". Bigger numbers just use more digits, so ints never overflow. Huge ones cost more memory and time.
- **float**: a C `double` (64-bit IEEE 754), which gives about 15–17 significant decimal digits. It is stored in base 2, so for `0.1` the **nearest** binary fraction is stored.
- **bool**: a subclass of `int` with exactly two objects: `True` (1) and `False` (0).
- **Truth testing**: `if x:` calls `x.__bool__()`. If the class has no `__bool__`, Python checks `len(x) != 0`. If it has neither, the object is always true.

```mermaid
flowchart TD
    A["if x:"] --> B{"x has __bool__?"}
    B -- yes --> C["use x.__bool__()"]
    B -- no --> D{"x has __len__?"}
    D -- yes --> E["true if len(x) != 0"]
    D -- no --> F["always true"]
```

You can see the exact value stored for `0.1`:

```python
x = 0.1
print(f"{x:.20f}")               # 20 decimal places reveal the error
print(x.as_integer_ratio())      # the exact fraction stored (bottom = 2**55)
```

```text title="Output"
0.10000000000000000555
(3602879701896397, 36028797018963968)
```

## Key concepts

### Integers have no size limit

Ints grow as needed and never overflow. Since 3.11, converting an int with more than 4,300 digits to or from a decimal string raises `ValueError`. This protects servers from denial-of-service attacks that send huge numbers. You can change the limit with `sys.set_int_max_str_digits()`.

```python
import sys

big = 2 ** 100
print(big)
print(sys.getsizeof(1), sys.getsizeof(big), sys.getsizeof(2 ** 1000))  # bytes

try:
    str(10 ** 5000)              # more than 4,300 digits
except ValueError as error:
    print(f"ValueError: {error}")
```

```text title="Output"
1267650600228229401496703205376
28 40 160
ValueError: Exceeds the limit (4300 digits) for integer string conversion; use sys.set_int_max_str_digits() to increase the limit
```

### Floats are approximate

Never compare floats with `==`. Use `math.isclose()`. Small errors also grow when you add many floats in a loop. Since 3.12, `sum()` uses **Neumaier summation**, a smarter algorithm that cancels most of this error, but a plain `+=` loop does not.

```python
import math

print(0.1 + 0.2)
print(0.1 + 0.2 == 0.3, math.isclose(0.1 + 0.2, 0.3))

total = 0.0
for _ in range(10):
    total += 0.1                 # the error grows with each step
print(total, sum([0.1] * 10))    # sum() compensates since 3.12
```

```text title="Output"
0.30000000000000004
False True
0.9999999999999999 1.0
```

### `Decimal` and `Fraction` for exact math

`Decimal` stores base-10 digits, so `0.1` is exact. By default it keeps 28 significant digits. `Fraction` stores an exact numerator and denominator. Both are much slower than `float`.

```python
from decimal import Decimal
from fractions import Fraction

print(Decimal("0.1") + Decimal("0.2"))
print(Decimal("0.1") + Decimal("0.2") == Decimal("0.3"))
print(Fraction(1, 3) + Fraction(1, 6))
```

```text title="Output"
0.3
True
1/2
```

### Division and rounding

- `/` is **true division** and always returns a float.
- `//` is **floor division**. It rounds **down**, toward negative infinity, so `-7 // 2` is `-4`.
- `%` gives a result with the same sign as the divisor.
- `round()` uses **round half to even**, also called "banker's rounding". Ties go to the even number, which avoids bias when you round many values.

```python
print(7 / 2, 6 / 3)              # true division: always a float
print(7 // 2, -7 // 2)           # floor division: rounds down
print(-7 % 2)                    # sign follows the divisor
print(round(0.5), round(1.5), round(2.5))   # ties go to even
print(round(2.675, 2))           # 2.675 is stored as 2.67499999...
```

```text title="Output"
3.5 2.0
3 -4
1
0 2 2
2.67
```

### `bool` is an `int`

`True` equals `1` and `False` equals `0`. This is handy for counting, because `sum()` of bools counts the `True` values. It can also surprise you: `True` and `1` are the **same** dict key.

```python
print(isinstance(True, int), True + True)
votes = [True, False, True, True]
print(sum(votes))                     # counts the True values
print({1: "one", True: "true"})       # True == 1: one key
```

```text title="Output"
True 2
3
{1: 'true'}
```

### Truthiness

These values are **falsy**: `None`, `False`, zero of any number type, and empty strings and collections. Everything else is **truthy**, including `" "`, `[0]` and `"False"`. A class can choose its own truthiness with `__bool__` or `__len__`.

```python
values = [0, 0.0, "", " ", [], [0], {}, None]
print([bool(v) for v in values])

class Batch:
    def __init__(self, items: list[str]) -> None:
        self.items = items

    def __len__(self) -> int:    # no __bool__, so len() decides
        return len(self.items)

print(bool(Batch([])), bool(Batch(["doc"])))
```

```text title="Output"
[False, False, False, True, False, True, False, False]
False True
```

### `and` / `or` return an operand

`or` returns the first **truthy** operand, or the last operand if none is truthy. `and` returns the first **falsy** operand, or the last one. Both **short-circuit**: they stop as soon as the answer is known, so the remaining operands are never evaluated. Only `not` always returns a real `bool`.

```python
print(0 or "default")
print("" or None)
print(3 and 5)
print([] and "never evaluated")
```

```text title="Output"
default
None
5
[]
```

## Real-world example

**Tracking LLM token costs.** LLM APIs charge per token, and a usage tracker adds up a cost for every request. With floats, small errors build up. With `Decimal`, the total stays exact. The prices below are made up.

```python
from decimal import Decimal, ROUND_HALF_UP

INPUT_PRICE = Decimal("0.15")    # dollars per 1M input tokens
OUTPUT_PRICE = Decimal("0.60")   # dollars per 1M output tokens

def request_cost(input_tokens: int, output_tokens: int) -> Decimal:
    return (input_tokens * INPUT_PRICE + output_tokens * OUTPUT_PRICE) / 1_000_000

total = Decimal("0")
float_total = 0.0
for _ in range(1_000):           # 1,000 identical requests
    total += request_cost(1_200, 350)
    float_total += (1_200 * 0.15 + 350 * 0.60) / 1_000_000

print(total)
print(total.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
print(float_total)
```

```text title="Output"
0.39000
0.39
0.39000000000000135
```

- After only 1,000 requests, the float total has already drifted. In billing and budget checks such as `total > budget`, that drift can give wrong answers.
- Build every `Decimal` from strings or ints, never from floats (see mistake 1). Round only at the end, with `quantize()`.

## Common mistakes

### 1. Creating a `Decimal` from a float

**❌ Wrong**: the float's error is copied into the `Decimal`.

```python
from decimal import Decimal

price = Decimal(0.1)
print(price)
print(price * 3 == Decimal("0.3"))
```

```text title="Output"
0.1000000000000000055511151231257827021181583404541015625
False
```

**✅ Correct**: pass a string, so the value is exact.

```python
from decimal import Decimal

price = Decimal("0.1")
print(price)
print(price * 3 == Decimal("0.3"))
```

```text title="Output"
0.1
True
```

### 2. Using `or` for defaults when 0 is a valid value

**❌ Wrong**: `0.0` is falsy, so `or` silently replaces a real user choice.

```python
def get_temperature(user_value: float | None) -> float:
    return user_value or 0.7

print(get_temperature(None), get_temperature(0.0))
```

```text title="Output"
0.7 0.7
```

**✅ Correct**: check for `None` explicitly.

```python
def get_temperature(user_value: float | None) -> float:
    return 0.7 if user_value is None else user_value

print(get_temperature(None), get_temperature(0.0))
```

```text title="Output"
0.7 0.0
```

### 3. Turning `"False"` into a bool with `bool()`

**❌ Wrong**: environment variables are always strings, and any non-empty string is truthy.

```python
import os

os.environ["DEBUG"] = "False"            # as set in a .env file
debug = bool(os.environ["DEBUG"])
print(debug)
```

```text title="Output"
True
```

**✅ Correct**: compare the text against known true values. Libraries such as `pydantic-settings` do this parsing for you (topic 42).

```python
import os

os.environ["DEBUG"] = "False"
debug = os.environ.get("DEBUG", "").strip().lower() in {"1", "true", "yes", "on"}
print(debug)
```

```text title="Output"
False
```

## When to use it (and when not to)

| Type | Use it for | Avoid it for |
|---|---|---|
| `int` | Counts, IDs, indexes, token counts | Fractional values |
| `float` | Scores, probabilities, embeddings, measurements | Money and exact equality checks |
| `Decimal` | Money, billing, prices, exact decimal rounding | Heavy number crunching (much slower) |
| `Fraction` | Exact ratios in math code | Performance-sensitive code |

For truthiness, use `if items:` to check for an empty collection. Use `is None` when values like `0`, `""` or `[]` are valid.

## Common questions

??? question "Why is 0.1 + 0.2 not equal to 0.3?"

    Floats are stored as base-2 fractions (IEEE 754 doubles). 0.1, 0.2 and 0.3 have no exact base-2 form, so the nearest values are stored, and their tiny errors show up in the sum. Use `math.isclose()` or `Decimal`.

??? question "How large can a Python int be?"

    There is no fixed limit. An int grows by using more internal 30-bit digits, until memory runs out. Since 3.11, converting an int with more than 4,300 digits to or from a decimal string raises `ValueError` by default, as protection against denial-of-service attacks.

??? question "When should you use Decimal instead of float?"

    For money, and anywhere results must match decimal math exactly. Create it from strings, not floats. It is much slower than float, so do not use it for heavy number crunching.

??? question "Is bool a subclass of int?"

    Yes. `True == 1` and `False == 0`, so `True + True` is `2`, and `sum()` of a list of bools counts the `True` values. It also means `True` and `1` are the same dict key.

??? question "Which values are falsy in Python?"

    `None`, `False`, zero of any number type (`0`, `0.0`, `0j`, `Decimal(0)`), and empty strings and collections (`''`, `[]`, `()`, `{}`, `set()`, `range(0)`). Everything else is truthy, unless its class defines `__bool__` or `__len__`.

??? question "What do `and` and `or` return?"

    One of their operands, which is not always a bool. `or` returns the first truthy operand (or the last one). `and` returns the first falsy operand (or the last one). Both short-circuit, so the remaining operands are not evaluated.

??? question "Why does `round(2.5)` return 2?"

    `round()` uses round half to even (banker's rounding): an exact tie goes to the nearest even number, which avoids an upward bias. Separately, `round(2.675, 2)` gives `2.67`, because 2.675 is stored as slightly less than 2.675.

??? question "What is the difference between `/` and `//`?"

    `/` is true division and always returns a float. `//` is floor division: it rounds down toward negative infinity. So `-7 // 2` is `-4`, while `int(-7 / 2)` is `-3`, because `int()` cuts toward zero.

## 30-second revision

!!! abstract "Remember"

    - `int` has unlimited size. `float` is a 64-bit binary approximation, so `0.1 + 0.2 != 0.3`.
    - Compare floats with `math.isclose()`. Use `Decimal`, built from strings, for money.
    - `/` gives a float. `//` floors toward negative infinity. `round()` sends ties to the even number.
    - `bool` is a subclass of `int`: `True == 1`, and `sum()` counts the `True` values.
    - Falsy: `None`, `False`, zeros, empty strings and collections. `and`/`or` return an operand.
    - Use `is None`, not `or`, when values like `0` or `""` are valid.
