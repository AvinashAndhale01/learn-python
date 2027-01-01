---
icon: lucide/regex
description: "Python regular expressions with the re module: match vs search vs fullmatch, findall, sub and split, greedy vs lazy quantifiers, flags and escaping."
---

# Regular Expressions

**Low**{ .pri .pri-low } · Python 3.14 · Docs: [re](https://docs.python.org/3.14/library/re.html) · [Regex syntax](https://docs.python.org/3.14/library/re.html#regular-expression-syntax) · [search() vs match()](https://docs.python.org/3.14/library/re.html#search-vs-match) · [Regex HOWTO](https://docs.python.org/3.14/howto/regex.html#greedy-versus-non-greedy)
{ .page-meta }

## In one line

!!! success ""

    A **regular expression** (regex) is a mini-language for describing text patterns. In Python's `re` module, `match()` checks only the **start** of a string, `search()` finds the first match **anywhere**, `fullmatch()` needs the **whole** string, and `findall()` and `finditer()` get every match. Write patterns as raw strings (`r"..."`), and remember that `*` and `+` are **greedy** unless you add `?`.

## Simple explanation

- **Pattern**: a description of text. `\d+` means "one or more digits", and `\w+` means "one or more word characters".
- **Group**: brackets `( )` that capture part of a match. Named groups look like `(?P<name>...)`.
- **Greedy vs lazy**: `.*` grabs as much as possible. `.*?` grabs as little as possible.
- **Raw string**: `r"\d"` keeps the backslash for the regex engine, instead of letting Python interpret it first.

**Analogy:** a regex is a stencil you slide along a page. `match()` only checks if the stencil fits at the very top-left corner, `search()` slides it until it first fits, and `findall()` marks every place it fits.

## How it works internally

- `re.compile()` turns the pattern into an internal program that a **backtracking** matching engine runs.
- The module-level functions (`re.search(pattern, ...)`) also compile, but they **cache** recently used patterns. So a few patterns used repeatedly do not need `re.compile()` for speed. It mostly helps readability and reuse.
- **Backtracking**: when part of a pattern fails, the engine goes back and tries other choices. Badly designed patterns, such as nested quantifiers like `(a+)+`, can take exponential time on some inputs. That is called catastrophic backtracking.
- In `str` patterns, `\d` and `\w` match **Unicode** digits and letters by default. Pass `re.ASCII` to restrict them.

```python
import re

pattern = re.compile(r"(?P<key>\w+)=(?P<value>\w+)")
m = pattern.search("config: model=small")
print(type(pattern).__name__, m.group("key"), m["value"], m.span())
print(re.findall(r"\d", "١٢٣ 123"), re.findall(r"\d", "١٢٣ 123", flags=re.ASCII))
```

```text title="Output"
Pattern model small (8, 19)
['١', '٢', '٣', '1', '2', '3'] ['1', '2', '3']
```

## Key concepts

### `match` vs `search` vs `fullmatch`

The most common confusion: `match()` is anchored at the **start**, but not at the end. `fullmatch()` is anchored at both ends, which is what you want for validation.

```python
import re

text = "order 123"
print(re.match(r"\d+", text))                  # start is "o": no match
print(re.search(r"\d+", text).group())         # found anywhere
print(re.fullmatch(r"\d+", "123"), re.fullmatch(r"\d+", "123x"))
```

```text title="Output"
None
123
<re.Match object; span=(0, 3), match='123'> None
```

### `findall`, `finditer`, `sub` and `split`

- `findall()` returns a list of strings. If the pattern has groups, it returns the groups instead.
- `finditer()` yields match objects lazily.
- `sub()` replaces matches, and `split()` splits on them.

```python
import re

log = "user=sam id=7; user=lee id=9"
print(re.findall(r"user=(\w+)", log))
print([(m.group(1), m.start()) for m in re.finditer(r"id=(\d+)", log)])
print(re.sub(r"\s+", " ", "too   many \n spaces"))
print(re.split(r"[,;]\s*", "rag, llm;agents"))
```

```text title="Output"
['sam', 'lee']
[('7', 9), ('9', 24)]
too many spaces
['rag', 'llm', 'agents']
```

### Greedy vs lazy quantifiers

`*`, `+` and `?` are greedy: they match as much as they can, and the engine backtracks only if needed. Adding `?` (`*?`, `+?`) makes them lazy.

```python
import re

html = "<b>one</b> and <b>two</b>"
print(re.findall(r"<b>(.*)</b>", html))        # greedy: spans both tags
print(re.findall(r"<b>(.*?)</b>", html))       # lazy: one tag at a time
```

```text title="Output"
['one</b> and <b>two']
['one', 'two']
```

### Flags: `IGNORECASE`, `MULTILINE`, `DOTALL`

- `re.I` ignores case.
- `re.M` makes `^` and `$` match at each line.
- `re.S` (`DOTALL`) lets `.` also match newlines, which is needed for multi-line blocks.

```python
import re

text = "Title: RAG\nbody line\nTitle: LLM"
print(re.findall(r"^title: (\w+)$", text, flags=re.I | re.M))
print(re.search(r"RAG.*LLM", text), bool(re.search(r"RAG.*LLM", text, flags=re.S)))
```

```text title="Output"
['RAG', 'LLM']
None True
```

### Escaping user input

Characters like `.`, `+` and `?` have special meanings. To search for literal text coming from a user, wrap it with `re.escape()`.

```python
import re

user_text = "1+1=2?"
print(re.escape(user_text))
print(re.findall(user_text, "is 1+1=2?"), re.findall(re.escape(user_text), "is 1+1=2?"))
```

```text title="Output"
1\+1=2\?
[] ['1+1=2?']
```

## Real-world example

**Pulling JSON out of a chatty LLM reply.** Models often wrap JSON in prose and Markdown code fences. A lazy, DOTALL pattern extracts the first fenced or bare JSON object. Then you parse it properly with `json` instead of trusting the regex alone.

```python
import json
import re

FENCED = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL)
BARE = re.compile(r"\{.*\}", re.DOTALL)

def extract_json(reply: str) -> dict | None:
    match = FENCED.search(reply) or BARE.search(reply)
    if match is None:
        return None
    try:
        return json.loads(match.group(1) if match.re is FENCED else match.group(0))
    except json.JSONDecodeError:
        return None

replies = [
    'Sure! Here it is:\n```json\n{"answer": "Paris", "confidence": 0.9}\n```\nHope it helps.',
    'The result is {"answer": "Rome"} as requested.',
    "Sorry, I cannot answer that.",
]
for reply in replies:
    print(extract_json(reply))
```

```text title="Output"
{'answer': 'Paris', 'confidence': 0.9}
{'answer': 'Rome'}
None
```

- Use the regex only to **locate** the JSON, and `json.loads` to parse it. Regexes cannot reliably parse nested structures.
- Prefer the model's built-in **structured output** or JSON mode, validated with Pydantic (topic 32). Regex extraction is a fallback.

## Common mistakes

### 1. Using `match()` when you meant `search()`

**❌ Wrong**: `match()` only looks at the beginning, so a code in the middle of the text is "not found".

```python
import re

message = "Error code: E42"
print(re.match(r"E\d+", message))
```

```text title="Output"
None
```

**✅ Correct**: use `search()` to find a pattern anywhere, and `fullmatch()` to validate a whole string.

```python
import re

message = "Error code: E42"
print(re.search(r"E\d+", message).group(), bool(re.fullmatch(r"E\d+", "E42")))
```

```text title="Output"
E42 True
```

### 2. Forgetting the raw-string prefix

**❌ Wrong**: in a normal string, `"\b"` is a **backspace** character, not the regex "word boundary", so nothing matches.

```python
import re

print(re.findall("\bcat\b", "cat catalog cat"))
```

```text title="Output"
[]
```

**✅ Correct**: always write patterns as raw strings.

```python
import re

print(re.findall(r"\bcat\b", "cat catalog cat"))
```

```text title="Output"
['cat', 'cat']
```

### 3. A greedy pattern across a big block of text

**❌ Wrong**: `.*` runs to the **last** closing tag, merging separate items into one.

```python
import re

answer = "<cite>doc-1</cite> text <cite>doc-2</cite>"
print(re.findall(r"<cite>(.*)</cite>", answer))
```

```text title="Output"
['doc-1</cite> text <cite>doc-2']
```

**✅ Correct**: use a lazy quantifier, or a negated character class like `[^<]+`, which is clearer and cannot run past a tag.

```python
import re

answer = "<cite>doc-1</cite> text <cite>doc-2</cite>"
print(re.findall(r"<cite>([^<]+)</cite>", answer))
```

```text title="Output"
['doc-1', 'doc-2']
```

## When to use it (and when not to)

| Use regex for | Do not use regex for |
|---|---|
| Finding or validating simple patterns (IDs, codes, dates) | Parsing HTML, XML or JSON (use a real parser) |
| Cleaning text (whitespace, markers) before tokenizing | Simple checks: prefer `in`, `startswith()`, `split()` |
| Extracting fields from logs or semi-structured text | Complex grammars (write a parser) |

If a regex needs a comment to explain it, use `re.VERBOSE`, or replace it with plain string code.

## Common questions

??? question "What is the difference between `re.match`, `re.search` and `re.fullmatch`?"

    `match` tries only at the start of the string. `search` scans for the first match anywhere. `fullmatch` succeeds only if the entire string matches. For validation, use `fullmatch` (or anchors `^...$` with `search`).

??? question "What is the difference between greedy and lazy quantifiers?"

    Greedy quantifiers (`*`, `+`, `?`, `{m,n}`) match as much text as possible, and backtrack if needed. Lazy ones (`*?`, `+?`) match as little as possible. Lazy matching prevents runs past the first closing delimiter.

??? question "Why use raw strings for regex patterns?"

    Python string escapes are processed before the regex engine sees the pattern. In a normal string, `"\b"` becomes a backspace and `"\d"` triggers a warning. Raw strings (`r"\b"`) pass backslashes through unchanged.

??? question "Do you need re.compile() for performance?"

    Usually not. The module-level functions cache recently compiled patterns. `re.compile()` mainly helps readability and reuse, and lets you call methods on the pattern object, but it can help in very hot loops.

??? question "What is the difference between findall and finditer?"

    `findall` returns a list of strings (or group tuples) all at once. `finditer` returns an iterator of match objects, which give positions and named groups and use less memory for many matches.

??? question "What are capturing and named groups?"

    Brackets `( )` capture the text they match, so you can read it with `m.group(1)`. Named groups `(?P<name>...)` are read with `m.group("name")` or `m["name"]`. Use `(?:...)` to group without capturing.

??? question "What is catastrophic backtracking?"

    Exponential run time caused by patterns with ambiguous nested quantifiers, such as `(a+)+$` on a long string of `a`s followed by a mismatch. The engine tries a huge number of ways to split the input. Avoid nested quantifiers, and be careful with regexes applied to untrusted input.

??? question "What does re.escape do?"

    It adds backslashes before every special regex character, so the text matches literally. Use it whenever user input becomes part of a pattern. (In 3.13, `re.error` was renamed `re.PatternError`; the old name remains as an alias.)

## 30-second revision

!!! abstract "Remember"

    - `match`: the start only. `search`: anywhere. `fullmatch`: the whole string. `findall`/`finditer`: every match.
    - Always use raw strings: `r"\d+"`. Use `re.escape()` for literal user text.
    - `.*` is greedy, `.*?` is lazy, and `[^<]+` is often the clearest choice.
    - Flags: `re.I` (ignore case), `re.M` (per line), `re.S` (dot matches newlines).
    - `\d` and `\w` are Unicode-aware unless you pass `re.ASCII`. Patterns are cached, so `compile()` is mainly for readability.
    - Never parse HTML or JSON with regex. Locate with regex, then parse properly.
