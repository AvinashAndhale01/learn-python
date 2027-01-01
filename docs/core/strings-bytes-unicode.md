---
icon: lucide/languages
description: "Python str vs bytes and Unicode: code points, encode and decode with UTF-8, decoding errors, fast string building, f-strings and the new t-strings in 3.14."
---

# Strings, Bytes & Unicode

**Medium**{ .pri .pri-medium } · Python 3.14 · Docs: [Text type str](https://docs.python.org/3.14/builtins/stdtypes.html#text-sequence-type-str) · [Unicode HOWTO](https://docs.python.org/3.14/howto/unicode.html) · [f-strings](https://docs.python.org/3.14/reference/lexical_analysis.html#f-strings) · [string.templatelib](https://docs.python.org/3.14/library/string.templatelib.html)
{ .page-meta }

## In one line

!!! success ""

    A `str` is an immutable sequence of Unicode **code points**, which is text. A `bytes` object is an immutable sequence of raw 8-bit values, which is data. You convert between them with `encode()` and `decode()`, almost always using UTF-8, and you never mix the two.

## Simple explanation

- **Unicode**: a huge table that gives every character in every language a number, called a **code point**. For example, `"é"` is 233.
- **Encoding**: a rule for turning code points into bytes. **UTF-8** is the standard one. It uses 1 byte for English letters and up to 4 bytes for emoji.
- **Decode** turns bytes into a str. **Encode** turns a str into bytes.
- **Mojibake**: garbled text like `cafÃ©`, which you get when bytes are decoded with the wrong encoding.

**Analogy:** a `str` is a spoken sentence. `bytes` is that sentence written down in a code, such as Morse code. To read it back, you must know which code was used (the encoding). Reading Morse code as if it were a different code gives nonsense, and that is mojibake.

## How it works internally

- Since 3.3 ([PEP 393](https://peps.python.org/pep-0393/)), CPython stores each string with the **smallest width that fits its widest character**: 1 byte per character (Latin-1), 2 bytes, or 4 bytes (for emoji, for example).
- Strings are immutable, so CPython can cache their hash, intern them, and share them safely.
- There is no separate "char" type. Indexing a string gives you another string of length 1.
- `len()` counts **code points** for a str, and **bytes** for a bytes object.

```python
import sys

for char in ["a", "é", "€", "😀"]:
    print(f"{char!r}: {sys.getsizeof(char * 100)} bytes for 100 characters")
print(sys.getsizeof("a" * 99 + "😀"))   # one emoji widens the whole string
```

```text title="Output"
'a': 141 bytes for 100 characters
'é': 157 bytes for 100 characters
'€': 258 bytes for 100 characters
'😀': 460 bytes for 100 characters
460
```

## Key concepts

### Code points, `len()` and indexing

```python
word = "café"
print(len(word), word[3], ord(word[3]), chr(233))
print(word[::-1], word.upper())
```

```text title="Output"
4 é 233 é
éfac CAFÉ
```

### Encoding and decoding

`encode()` turns text into bytes, and `decode()` turns bytes back into text. With UTF-8, the number of characters and the number of bytes are often different.

```python
text = "café 😀"
data = text.encode("utf-8")          # str -> bytes
print(data)
print(len(text), len(data))          # characters vs bytes
print(data.decode("utf-8"))          # bytes -> str
```

```text title="Output"
b'caf\xc3\xa9 \xf0\x9f\x98\x80'
6 10
café 😀
```

### Decoding errors

If the bytes are not valid in the chosen encoding, `decode()` raises `UnicodeDecodeError`. With `errors="replace"`, bad bytes become `�`. With `errors="ignore"`, they are dropped. Use these options only when losing data is acceptable.

```python
latin1_bytes = "café".encode("latin-1")   # é is the single byte 0xe9
try:
    latin1_bytes.decode("utf-8")
except UnicodeDecodeError as error:
    print(f"UnicodeDecodeError: {error}")
print(latin1_bytes.decode("utf-8", errors="replace"))
print(latin1_bytes.decode("latin-1"))     # the right encoding
```

```text title="Output"
UnicodeDecodeError: 'utf-8' codec can't decode byte 0xe9 in position 3: unexpected end of data
caf�
café
```

### Building strings: `join()` vs `+=`

Strings are immutable, so building one with `s += piece` in a loop can copy the whole string every time, which is **quadratic** time. CPython sometimes optimizes this, but PEP 8 warns that the optimization is "fragile even in CPython". `"".join(pieces)` works out the final size once and copies each piece once.

```python
words = ["Retrieval", "Augmented", "Generation"]
print(" ".join(words))
print("-".join(word.lower() for word in words))
```

```text title="Output"
Retrieval Augmented Generation
retrieval-augmented-generation
```

### f-strings (and what changed in 3.12)

An f-string runs the expressions inside `{}`. Add a format spec after `:` (for example `.2f` or `.1%`), or put `=` after the expression for quick debugging. Since 3.12 ([PEP 701](https://peps.python.org/pep-0701/)), you can reuse the same quotes and use backslashes inside the braces.

```python
user = {"name": "Sam", "score": 0.91234}
print(f"{user["name"]} scored {user["score"]:.1%}")   # same quotes: 3.12+
print(f"{user['score']=:.2f}")                         # self-documenting
print(f"{'\n'.join(['a', 'b'])!r}")                    # backslash: 3.12+
```

```text title="Output"
Sam scored 91.2%
user['score']=0.91
'a\nb'
```

### t-strings: template strings (new in 3.14)

A `t"..."` literal looks like an f-string, but it returns a **`Template`** object instead of a str ([PEP 750](https://peps.python.org/pep-0750/)). The template keeps the fixed text and the inserted values apart, so a library can process each value before joining everything. For example, it can escape values for HTML or SQL, or clearly mark user input inside an LLM prompt.

```python
import html
from string.templatelib import Interpolation, Template

def render_html(template: Template) -> str:
    parts = []
    for part in template:            # fixed text and values, in order
        if isinstance(part, Interpolation):
            parts.append(html.escape(str(part.value)))
        else:
            parts.append(part)
    return "".join(parts)

comment = "<script>alert('hi')</script>"
page = t"<p>{comment}</p>"
print(type(page).__name__)
print(render_html(page))
```

```text title="Output"
Template
<p>&lt;script&gt;alert(&#x27;hi&#x27;)&lt;/script&gt;</p>
```

## Real-world example

**Cutting text to a byte limit without breaking it.** Many APIs and databases limit size in **bytes**, not characters. Examples are metadata fields in some vector databases, and HTTP headers. If you cut the encoded bytes in the middle of a multi-byte character, decoding fails.

```python
def truncate_utf8(text: str, max_bytes: int) -> str:
    """Cut text to at most max_bytes of UTF-8 without splitting a character."""
    return text.encode("utf-8")[:max_bytes].decode("utf-8", errors="ignore")

chunk = "Résumé tips 😀 for AI engineers"
print(len(chunk), len(chunk.encode("utf-8")))     # characters vs bytes

try:
    chunk.encode("utf-8")[:16].decode("utf-8")     # naive cut splits the emoji
except UnicodeDecodeError as error:
    print(f"UnicodeDecodeError: {error}")

short = truncate_utf8(chunk, 16)
print(repr(short), len(short.encode("utf-8")))
```

```text title="Output"
30 35
UnicodeDecodeError: 'utf-8' codec can't decode bytes in position 14-15: unexpected end of data
'Résumé tips ' 14
```

- With non-English text or emoji, the character count and the byte count differ.
- LLM **tokens** are a third, different unit: tokens are not characters and not bytes. To count tokens, use the model's own tokenizer.

## Common mistakes

### 1. Mixing `str` and `bytes`

**❌ Wrong**: adding them fails, and comparing them is silently always `False`.

```python
header = b"Bearer "
token = "fake-key-123"
try:
    print(header + token)
except TypeError as error:
    print(f"TypeError: {error}")
print(b"abc" == "abc")
```

```text title="Output"
TypeError: can't concat str to bytes
False
```

**✅ Correct**: the Unicode HOWTO's main tip applies: decode input as early as possible, work with `str` inside your program, and encode only at the end.

```python
header = b"Bearer "
token = "fake-key-123"
print(header.decode("ascii") + token)       # work in str
print(header + token.encode("utf-8"))       # or encode at the edge
```

```text title="Output"
Bearer fake-key-123
b'Bearer fake-key-123'
```

### 2. Reading files without `encoding=`

**❌ Wrong**: without `encoding=`, Python 3.14 uses the system's locale encoding. On many Windows machines that is `cp1252`. This machine happens to use UTF-8, so the example passes `cp1252` explicitly, to show what such a default does to a UTF-8 file.

```python
from pathlib import Path

Path("note.txt").write_text("café 😀", encoding="utf-8")
print(Path("note.txt").read_text(encoding="cp1252"))   # a cp1252 default
```

```text title="Output"
cafÃ© ðŸ˜€
```

**✅ Correct**: always pass `encoding="utf-8"` for text files. Python 3.15 makes UTF-8 the default ([PEP 686](https://peps.python.org/pep-0686/)), but code that runs on older versions still needs it.

```python
from pathlib import Path

Path("note.txt").write_text("café 😀", encoding="utf-8")
print(Path("note.txt").read_text(encoding="utf-8"))
```

```text title="Output"
café 😀
```

### 3. Using `strip()` to remove a suffix

**❌ Wrong**: `strip(".txt")` removes any of the **characters** `.`, `t` and `x` from both ends. It does not remove the text ".txt".

```python
for name in ["report.txt", "data.txt", "test.txt"]:
    print(name.strip(".txt"))
```

```text title="Output"
repor
data
es
```

**✅ Correct**: use `removesuffix()` or `removeprefix()` (3.9+).

```python
for name in ["report.txt", "data.txt", "test.txt"]:
    print(name.removesuffix(".txt"))
```

```text title="Output"
report
data
test
```

## When to use it (and when not to)

| Tool | Use it for |
|---|---|
| `str` | All text inside your program |
| `bytes` | Raw data: network traffic, binary files, hashing, encryption, images |
| f-strings | Everyday formatting |
| t-strings (3.14+) | Libraries that must process values safely (HTML, SQL, prompts with user input) |
| `"".join()` | Building one string from many pieces |

Do not use `errors="ignore"` to hide decoding problems. Find the right encoding instead.

## Common questions

??? question "What is the difference between str and bytes?"

    `str` holds text as Unicode code points. `bytes` holds raw 8-bit values. You convert with `str.encode()` and `bytes.decode()`. Python never converts between them silently, so mixing them raises a `TypeError`.

??? question "What is the difference between Unicode and UTF-8?"

    Unicode is the table that gives every character a number (its code point). UTF-8 is one way to store those numbers as bytes: it uses 1 to 4 bytes per character, and it is backward-compatible with ASCII.

??? question "Why can len() give different numbers for the same text?"

    `len(str)` counts code points and `len(bytes)` counts bytes, and with UTF-8 these differ for non-ASCII text. Even the code-point count can vary: "é" can be one code point, or an "e" plus a combining accent. `unicodedata.normalize()` makes them consistent.

??? question "How does CPython store strings in memory?"

    Since 3.3 (PEP 393), each string uses 1, 2 or 4 bytes per character, depending on its widest character. ASCII text is compact, but a single emoji makes the whole string use 4 bytes per character.

??? question "Why is `''.join()` better than `+=` in a loop?"

    Strings are immutable, so `+=` can create a new string and copy everything each time, which is quadratic. `join()` computes the total size once and copies each piece once, which is linear. CPython's `+=` optimization is fragile, so do not rely on it.

??? question "What changed in f-strings in Python 3.12?"

    PEP 701 made f-strings part of the real grammar. You can now reuse the same quote type inside the braces, use backslashes, and write multi-line expressions with comments.

??? question "What are t-strings, and how are they different from f-strings?"

    t-strings (Python 3.14, PEP 750) use a `t` prefix and return a `Template` object, not a `str`. The fixed text and the values stay separate, so a library can escape or validate each value before building the final string.

??? question "What is the default encoding of open()?"

    Up to Python 3.14, it is the locale encoding: often `cp1252` on Windows, and UTF-8 on Linux and macOS. Python 3.15 makes UTF-8 the default (PEP 686). Always pass `encoding="utf-8"` to be safe.

## 30-second revision

!!! abstract "Remember"

    - `str` is text (code points), and `bytes` is data. Use `encode()` and `decode()`, normally with UTF-8.
    - UTF-8 uses 1 to 4 bytes per character, so characters, bytes and LLM tokens are three different counts.
    - CPython stores strings with 1, 2 or 4 bytes per character (PEP 393).
    - Build strings with `"".join()`. f-strings are the normal way to format.
    - 3.12 improved f-strings (PEP 701). 3.14 added t-strings, which return a `Template` (PEP 750).
    - Always pass `encoding="utf-8"` to files. Use `removesuffix()`, not `strip()`, to drop a suffix.
