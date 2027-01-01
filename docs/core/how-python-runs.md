---
icon: lucide/cpu
description: "How Python runs your code: source to AST to bytecode, the Python Virtual Machine, .pyc files, compile-time vs run-time errors and the specializing interpreter."
---

# How Python Runs Your Code

**High**{ .pri .pri-high } · Python 3.14 · Docs: [Bytecode](https://docs.python.org/3.14/glossary.html#term-bytecode) · [dis](https://docs.python.org/3.14/library/dis.html) · [Compiled Python files](https://docs.python.org/3.14/tutorial/modules.html#compiled-python-files)
{ .page-meta }

## In one line

!!! success ""

    Python first **compiles** your source code into **bytecode**, a list of simple instructions. Then the **Python Virtual Machine (PVM)**, a loop inside CPython, **runs** that bytecode one instruction at a time. So Python is both compiled and interpreted.

## Simple explanation

- **Source code**: the `.py` text you write.
- **Bytecode**: a compact list of simple instructions made from your code. It is not machine code. Only the Python Virtual Machine can run it.
- **PVM (Python Virtual Machine)**: the part of CPython that reads bytecode and runs it, one instruction at a time.
- **CPython**: the standard Python from python.org, written in C.

**Analogy:** you hand a recipe written in English (source code) to a kitchen. First, a helper rewrites it as a checklist of tiny steps (bytecode). Then a cook (the PVM) follows the checklist step by step. The helper keeps the checklist in a drawer (`__pycache__`), so next time the rewriting can be skipped.

## How it works internally

```mermaid
flowchart LR
    A["Source code<br/>app.py"] --> B["Tokenizer<br/>tokens"]
    B --> C["Parser<br/>AST"]
    C --> D["Compiler<br/>bytecode"]
    D --> E["PVM<br/>runs bytecode"]
    D -.-> F["__pycache__/*.pyc<br/>(imported modules)"]
```

1. **Tokenize**: the text is split into **tokens**: names, numbers, operators.
2. **Parse**: the tokens become an **AST** (Abstract Syntax Tree), a tree that shows the structure of your code. Syntax errors are found here, before any line runs.
3. **Compile**: the AST becomes bytecode, stored in **code objects**.
4. **Execute**: the PVM runs the bytecode. It is a **stack machine**: each instruction pushes values onto a stack or pops them off.

This is how the PVM runs `return a + b`:

| Instruction | What it does | Stack after |
|---|---|---|
| load `a`, load `b` | push both values | `[a, b]` |
| `BINARY_OP (+)` | pop two values, push their sum | `[a + b]` |
| `RETURN_VALUE` | pop the result and return it | `[]` |

## Key concepts

### Compiled and interpreted

The built-in `compile()` turns source text into a code object. `exec()` runs it. Python does these same two steps for every file you run.

```python
source = "price = 50\nprint(price * 2)"

code = compile(source, "<demo>", "exec")   # step 1: source -> bytecode
print(type(code).__name__)
exec(code)                                  # step 2: the PVM runs it
```

```text title="Output"
code
100
```

### The AST: your code as a tree

`ast.parse()` shows the tree that the parser builds. Linters, formatters and code checkers all work on this tree.

```python
import ast

tree = ast.parse("total = price * 2")
print(ast.dump(tree.body[0], indent=2))
```

```text title="Output"
Assign(
  targets=[
    Name(id='total', ctx=Store())],
  value=BinOp(
    left=Name(id='price', ctx=Load()),
    op=Mult(),
    right=Constant(value=2)))
```

### Bytecode and `dis`

Every function keeps its compiled code in `__code__`. That holds the bytecode, the constants and the variable names. The `dis` module ("disassembler") prints the bytecode in readable form. Instruction names change between versions, and this output is from 3.14.

```python
import dis

def add(a: int, b: int) -> int:
    return a + b

print(add.__code__.co_varnames)
dis.dis(add)
```

```text title="Output"
('a', 'b')
  3           RESUME                   0

  4           LOAD_FAST_BORROW_LOAD_FAST_BORROW 1 (a, b)
              BINARY_OP                0 (+)
              RETURN_VALUE
```

In 3.14, the two loads are fused into one instruction (`LOAD_FAST_BORROW_LOAD_FAST_BORROW`). The idea is the same as in the stack table above.

### Compile-time vs run-time errors

The whole file is compiled before its first line runs. So a `SyntaxError` stops everything, even the lines above it:

```python
print("start")
total = (1 + 2
print("end")
```

```text title="Output"
  File "example.py", line 2
    total = (1 + 2
            ^
SyntaxError: '(' was never closed
```

`"start"` was never printed. A `NameError` is different. It is only raised when the bad line actually **runs**:

```python
def report(debug: bool) -> str:
    if debug:
        return undefined_name    # typo, but it compiles fine
    return "ok"

print(report(False))
try:
    report(True)
except NameError as error:
    print(f"NameError: {error}")
```

```text title="Output"
ok
NameError: name 'undefined_name' is not defined
```

### `.pyc` files and `__pycache__`

When you **import** a module, Python saves its bytecode in `__pycache__/<name>.cpython-314.pyc`. On the next import, Python skips compiling if the source has not changed. It checks the source's last-modified time and size, which are stored in the `.pyc`. The version tag `cpython-314` lets different Python versions keep separate caches. The script you run directly (`python app.py`) is compiled every time and never cached.

```python
import os
import sys
from pathlib import Path

Path("helper.py").write_text("GREETING = 'hi'\n")
import helper                    # first import: compile and cache

print(helper.GREETING)
print(sys.implementation.cache_tag)
print(os.listdir("__pycache__"))
```

```text title="Output"
hi
cpython-314
['helper.cpython-314.pyc']
```

### The specializing interpreter (3.11+)

CPython 3.11 is about 25% faster than 3.10 on average. The main reason is the **specializing adaptive interpreter** ([PEP 659](https://peps.python.org/pep-0659/)). After code runs a few times, the PVM swaps general instructions for fast versions that match the types it actually sees. `dis.dis(..., adaptive=True)` shows the swapped instructions.

```python
import dis

def add(a: int, b: int) -> int:
    return a + b

for i in range(1_000):           # warm up: call it many times with ints
    add(i, 1)

dis.dis(add, adaptive=True)
```

```text title="Output"
  3           RESUME_CHECK             0

  4           LOAD_FAST_BORROW_LOAD_FAST_BORROW 1 (a, b)
              BINARY_OP_ADD_INT        0 (+)
              RETURN_VALUE
```

`BINARY_OP` became `BINARY_OP_ADD_INT`, a fast path for adding two ints. If other types show up later, Python falls back to the general instruction.

### Implementations and the JIT

"Python" is the language. **CPython** is its main implementation. Others include **PyPy**, which has a JIT and is often much faster for pure-Python loops, and **MicroPython**, for small devices. A **JIT** (Just-In-Time compiler) turns hot bytecode into machine code while the program runs.

CPython 3.13 added an experimental JIT as a build option. In 3.14, the official Windows and macOS installers include it, but it is **off by default**. Set the environment variable `PYTHON_JIT=1` to turn it on. It is not recommended for production yet, and its impact ranges from 10% slower to 20% faster.

```python
import platform
import sys

print(platform.python_implementation(), f"{sys.version_info.major}.{sys.version_info.minor}")
print("JIT available:", sys._jit.is_available())   # sys._jit is new in 3.14
print("JIT enabled:  ", sys._jit.is_enabled())
```

```text title="Output"
CPython 3.14
JIT available: False
JIT enabled:   False
```

This output is from uv's standalone CPython build, which is built without the JIT. The official python.org installer for Windows (the same 3.14.6) prints `JIT available: True`. Same version, different build options.

## Real-world example

**Checking LLM-generated code before running it.** Agents that let an LLM write Python, such as data-analysis or "code interpreter" tools, must check that code first. `ast.parse()` only builds the tree. It runs nothing, so it is safe to call on untrusted text. You can reject syntax errors and blocked imports or calls before anything executes.

```python
import ast

BLOCKED = {"os", "subprocess", "eval", "exec", "open"}

def check_generated_code(code: str) -> list[str]:
    try:
        tree = ast.parse(code)               # parses only; runs nothing
    except SyntaxError as error:
        return [f"line {error.lineno}: {error.msg}"]
    problems = []
    for node in ast.walk(tree):              # visit every node in the tree
        if isinstance(node, ast.Import):
            problems += [f"import {a.name}" for a in node.names if a.name in BLOCKED]
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in BLOCKED:
            problems.append(f"call {node.func.id}()")
    return problems

llm_outputs = [
    "total = sum([1, 2, 3])",
    "import os\nos.remove('data.csv')",
    "print(eval('2 + 2'))",
    "for x in range(3)\n    print(x)",
]
for code in llm_outputs:
    print(check_generated_code(code) or "OK")
```

```text title="Output"
OK
['import os']
['call eval()']
["line 1: expected ':'"]
```

- Bad code is rejected before a single line runs.
- A real checker also handles `from x import y` and attribute calls like `os.system()`.
- An AST check is only a first filter, **not a sandbox**. Always run untrusted code in an isolated environment, such as a container or a locked-down process.

## Common mistakes

### 1. Trying to catch a `SyntaxError` in the same file

**❌ Wrong**: the file is compiled before any line runs, so the `try` never even starts.

```python
try:
    result = (1 + 2
except SyntaxError:
    print("caught it")
```

```text title="Output"
  File "example.py", line 2
    result = (1 + 2
             ^
SyntaxError: '(' was never closed
```

**✅ Correct**: you can only catch a `SyntaxError` from code that is compiled **while the program runs**. That means `compile()`, `eval()`, `exec()`, `ast.parse()`, or importing another module.

```python
try:
    compile("result = (1 + 2", "<user input>", "exec")
except SyntaxError as error:
    print(f"caught: {error.msg}")
```

```text title="Output"
caught: '(' was never closed
```

### 2. Running heavy loops at module level

**❌ Wrong**: variables at the top level of a file are globals, stored in a dict. Every read and write is a dict lookup.

```python
import time

start = time.perf_counter()
total = 0
for i in range(2_000_000):           # module level: global variables
    total += i
print(f"module level:  {time.perf_counter() - start:.2f}s")
```

```text title="Output (varies)"
module level:  0.16s
```

**✅ Correct**: put the code in a function. Local variables live in a fixed array and are read by index (`LOAD_FAST`), which is faster. In this run, that is about 2× faster.

```python
import time

def main() -> None:
    start = time.perf_counter()
    total = 0
    for i in range(2_000_000):       # inside a function: fast locals
        total += i
    print(f"in a function: {time.perf_counter() - start:.2f}s")

main()
```

```text title="Output (varies)"
in a function: 0.08s
```

### 3. Using `assert` for checks that must always run

**❌ Wrong**: `python -O` (optimize) removes every `assert` at compile time. An assert-based check silently disappears. Here, `optimize=1` does the same as `python -O`.

```python
source = '''
def call_llm(api_key: str) -> str:
    assert api_key, "API key is missing"
    return "calling the API..."

print(call_llm(""))
'''
exec(compile(source, "app.py", "exec", optimize=1))
```

```text title="Output"
calling the API...
```

**✅ Correct**: use a normal `if` and raise an error. Keep `assert` for internal sanity checks while developing.

```python
def call_llm(api_key: str) -> str:
    if not api_key:
        raise ValueError("API key is missing")
    return "calling the API..."

try:
    call_llm("")
except ValueError as error:
    print(f"ValueError: {error}")
```

```text title="Output"
ValueError: API key is missing
```

## When to use it (and when not to)

| Use these tools when | Avoid them when |
|---|---|
| `ast.parse()`: you check or analyze code (linters, LLM-generated code) | You need a security sandbox. AST checks are not one |
| `dis`: you want to see how a feature works or why code is slow | You need stable output. Bytecode changes every version |
| `compile()` / `exec()`: you build tools that run code from text | Normal app logic. `exec()` on user input is a security risk |
| `python -O`: you want to strip asserts in production | Your code relies on `assert` for real checks |

In daily work, the main payoff is knowing **why**: why syntax errors stop everything, why functions run faster than top-level code, and where `.pyc` files come from.

## Common questions

??? question "Is Python compiled or interpreted?"

    Both. CPython compiles source code into bytecode, then the PVM interprets that bytecode. The compile step happens automatically, so you never run it yourself.

??? question "What is bytecode? Is it machine code?"

    No. Bytecode is a list of simple instructions for the PVM, not for the CPU. It is platform-independent, so the same `.pyc` works on Windows and Linux. But it changes between Python versions.

??? question "What is the PVM?"

    The interpreter loop inside CPython that runs bytecode one instruction at a time. It is a stack machine: instructions push values onto a stack and pop them off.

??? question "What are `.pyc` files and `__pycache__`?"

    Cached bytecode for imported modules, so Python can skip compiling next time. The file name includes the version tag, for example `helper.cpython-314.pyc`. The script you run directly is not cached.

??? question "How does Python know a `.pyc` file is out of date?"

    By default, the `.pyc` stores the source file's last-modified time and size. If they no longer match the `.py` file, Python recompiles. Since 3.7 there are also hash-based `.pyc` files, which store a hash of the source instead.

??? question "What is the difference between Python and CPython?"

    Python is the language. CPython is its standard implementation, written in C. Other implementations include PyPy, which has a JIT, and MicroPython, for small devices.

??? question "Why is Python 3.11+ faster than 3.10?"

    Mainly because of the specializing adaptive interpreter (PEP 659), which swaps general instructions for type-specific fast ones as code runs. 3.11 also added cheaper function frames and "zero-cost" exceptions, so a `try` block costs almost nothing when no error happens. The average speedup is about 25%.

??? question "Does Python have a JIT compiler?"

    PyPy has had one for years. CPython 3.13 added an experimental JIT as a build option. The 3.14 Windows and macOS installers include it, but it is off by default (turn it on with `PYTHON_JIT=1`). It is not recommended for production yet.

## 30-second revision

!!! abstract "Remember"

    - Python **compiles** source to **bytecode**, then the **PVM** runs it, so it is both compiled and interpreted.
    - The steps: tokenize → parse (AST) → compile (bytecode) → execute.
    - The whole file is compiled first. A `SyntaxError` stops everything. A `NameError` appears only when its line runs.
    - Imported modules are cached as `.pyc` files in `__pycache__`. The main script is not.
    - Since 3.11, bytecode is specialized for the types it sees. 3.14 ships an experimental JIT, off by default.
    - `python -O` removes `assert` statements, so never use `assert` for real checks.
