---
icon: lucide/package
description: "Python modules, packages and imports: sys.path and sys.modules, the __main__ check, __init__.py, absolute vs relative imports, importlib and lazy imports."
---

# Modules, Packages & Imports

**Medium**{ .pri .pri-medium } · Python 3.14 · Docs: [Modules tutorial](https://docs.python.org/3.14/tutorial/modules.html#more-on-modules) · [The import system](https://docs.python.org/3.14/reference/import.html#the-module-cache) · [`__main__`](https://docs.python.org/3.14/library/__main__.html#name-main)
{ .page-meta }

## In one line

!!! success ""

    A **module** is a `.py` file, and a **package** is a folder of modules. `import` finds a module on `sys.path`, **runs it once**, and caches the module object in `sys.modules`, so later imports reuse it. `if __name__ == "__main__":` separates "run as a script" from "imported as a library". Most import bugs are circular imports, or files that shadow real modules.

## Simple explanation

- **Module**: one Python file. Importing it gives you a module object whose attributes are the file's top-level names.
- **Package**: a folder of modules, usually with an `__init__.py`. Without one, it is a **namespace package**.
- **`sys.path`**: the list of folders Python searches: the script's folder, `PYTHONPATH`, the standard library, then `site-packages`.
- **`sys.modules`**: the cache of already-imported modules.

**Analogy:** importing is like borrowing a book from a library. The first time, the librarian searches the shelves (`sys.path`), and you read it cover to cover (the module code runs). After that, the book stays on your desk (`sys.modules`), and anyone asking for it gets your copy instantly, without reading it again.

## How it works internally

```mermaid
flowchart LR
    A["import helper"] --> B{"'helper' in sys.modules?"}
    B -- yes --> Z["bind the cached module"]
    B -- no --> C["finders on sys.meta_path search sys.path"]
    C --> D["loader creates the module object"]
    D --> E["put it in sys.modules FIRST"]
    E --> F["execute the module code"]
    F --> Z
```

- The finders on `sys.meta_path` are: built-in modules, frozen modules, then `PathFinder`, which searches `sys.path`.
- The new module is added to `sys.modules` **before** its code runs. That is why a circular import sees a **half-initialized** module instead of looping forever.
- Each module keeps its "import spec" in `__spec__`, and its file in `__file__` (namespace packages have none).

```python
import importlib
import sys
from pathlib import Path

Path("helper.py").write_text('print("helper code runs")\nVALUE = 42\n')
importlib.invalidate_caches()             # we just created the file

import helper                             # runs the file
import helper                             # cached: does not run again
print(helper.VALUE, sys.modules["helper"] is helper)
print(helper.__spec__.name, Path(helper.__file__).name)
print([f.__name__ for f in sys.meta_path])
```

```text title="Output"
helper code runs
42 True
helper helper.py
['BuiltinImporter', 'FrozenImporter', 'PathFinder']
```

## Key concepts

### `if __name__ == "__main__":`

Every module has a `__name__`. When a file is run directly, its `__name__` is `"__main__"`. When it is imported, `__name__` is the module's name. The guard keeps script-only code, such as a CLI or a demo, from running on import.

```python
import importlib
import subprocess
import sys
from pathlib import Path

Path("tool.py").write_text(
    'print("__name__ is", __name__)\n'
    'if __name__ == "__main__":\n'
    '    print("running as a script")\n'
)
importlib.invalidate_caches()
import tool                                                  # imported
subprocess.run([sys.executable, "tool.py"])                  # run directly
```

```text title="Output"
__name__ is tool
__name__ is __main__
running as a script
```

### Packages and `__init__.py`

A folder with `__init__.py` is a **regular package**, and that file runs on the first import. A folder **without** it is a **namespace package** (PEP 420), which can be spread across several locations. Prefer regular packages for your own code.

```python
import importlib
from pathlib import Path

Path("app/llm").mkdir(parents=True, exist_ok=True)
Path("app/__init__.py").write_text('print("app/__init__.py runs")\n')
Path("app/llm/client.py").write_text("MODEL = 'small'\n")     # app/llm has no __init__
importlib.invalidate_caches()

import app.llm.client
print(app.llm.client.MODEL)
print("app is regular:", hasattr(app, "__file__"), "| app.llm is namespace:", app.llm.__file__ is None)
```

```text title="Output"
app/__init__.py runs
small
app is regular: True | app.llm is namespace: True
```

### Absolute vs relative imports

Inside a package, `from .util import hi` means "from the `util` module in **my** package". Relative imports only work when the module is loaded **as part of a package**: run it with `python -m package.module`, not `python package/module.py`.

```python
import subprocess
import sys
from pathlib import Path

Path("pkg").mkdir(exist_ok=True)
Path("pkg/__init__.py").write_text("")
Path("pkg/util.py").write_text("def hi() -> str:\n    return 'hi'\n")
Path("pkg/main.py").write_text("from .util import hi\nprint(__name__, hi())\n")

as_file = subprocess.run([sys.executable, "pkg/main.py"], capture_output=True, text=True)
print("as file:  ", as_file.stderr.strip().splitlines()[-1])
as_module = subprocess.run([sys.executable, "-m", "pkg.main"], capture_output=True, text=True)
print("with -m:  ", as_module.stdout.strip())
```

```text title="Output"
as file:   ImportError: attempted relative import with no known parent package
with -m:   __main__ hi
```

### Dynamic imports with `importlib`

`importlib.import_module("package.module")` imports by a **string** at run time. It is how plugin systems and config-driven apps load classes named in a settings file.

```python
import importlib

module = importlib.import_module("json")
print(module.dumps({"ok": True}))
encoder = getattr(importlib.import_module("json"), "JSONEncoder")
print(encoder.__name__)
```

```text title="Output"
{"ok": true}
JSONEncoder
```

### Lazy imports: faster startup

Top-level imports run at startup, even for features that are never used. Heavy optional dependencies, such as ML libraries, can be imported **inside** the function that needs them. Python 3.15 adds an explicit `lazy import` statement for this ([PEP 810](https://peps.python.org/pep-0810/)).

```python
import sys

def tokenize(text: str) -> list[str]:
    import re                           # imported on first call only
    return re.findall(r"\w+", text)

print("re loaded before the call:", "re" in sys.modules)
print(tokenize("Hello, lazy imports!"))
print("re loaded after the call: ", "re" in sys.modules)
```

```text title="Output"
re loaded before the call: False
['Hello', 'lazy', 'imports']
re loaded after the call:  True
```

## Real-world example

**Loading an LLM provider class named in a config file.** Agent and RAG frameworks let you write `"provider": "providers.echo:EchoLLM"` in a config file. A loader imports the module by name and fetches the class. The heavy SDK is imported only for the provider that is actually configured.

```python
import importlib
from pathlib import Path

Path("providers").mkdir(exist_ok=True)
Path("providers/__init__.py").write_text("")
Path("providers/echo.py").write_text(
    "class EchoLLM:\n"
    "    def complete(self, prompt: str) -> str:\n"
    "        return f'echo: {prompt}'\n"
)
importlib.invalidate_caches()

def load_class(path: str) -> type:
    """Load 'package.module:ClassName' from a config string."""
    module_name, _, class_name = path.partition(":")
    module = importlib.import_module(module_name)
    return getattr(module, class_name)

config = {"provider": "providers.echo:EchoLLM"}
llm = load_class(config["provider"])()
print(type(llm).__name__, "->", llm.complete("hi"))
```

```text title="Output"
EchoLLM -> echo: hi
```

- Changing providers becomes a config change, not a code change.
- Validate the configured paths against an allow-list. Importing arbitrary module names taken from user input is a security risk.

## Common mistakes

### 1. A circular import

**❌ Wrong**: `a` imports `b`, and `b` imports a name from `a`, which is still only half initialized.

```python
import importlib
from pathlib import Path

Path("a.py").write_text("from b import B_VALUE\nA_VALUE = 1\n")
Path("b.py").write_text("from a import A_VALUE\nB_VALUE = 2\n")
importlib.invalidate_caches()
try:
    import a
except ImportError as error:
    print("ImportError:", str(error).split(" (")[0])
```

```text title="Output"
ImportError: cannot import name 'A_VALUE' from 'a'
```

**✅ Correct**: move the shared names into a third module that both import (or import inside the function that needs it).

```python
import importlib
from pathlib import Path

Path("shared.py").write_text("A_VALUE = 1\nB_VALUE = 2\n")
Path("a.py").write_text("from shared import B_VALUE\n")
Path("b.py").write_text("from shared import A_VALUE\n")
importlib.invalidate_caches()
import a, b
print(a.B_VALUE, b.A_VALUE)
```

```text title="Output"
2 1
```

### 2. Naming your file like a real module

**❌ Wrong**: a local `json.py` (or `random.py`, `openai.py`...) comes first on `sys.path` and **shadows** the real module. Since 3.13, the error message suggests renaming the file.

```python
import importlib
from pathlib import Path

Path("json.py").write_text("# my notes about JSON\n")
importlib.invalidate_caches()
import json
try:
    json.loads("{}")
except AttributeError as error:
    print("AttributeError:", error)
```

```text title="Output"
AttributeError: module 'json' has no attribute 'loads' (consider renaming 'json.py' since it has the same name as the standard library module named 'json' and prevents importing that standard library module)
```

**✅ Correct**: give your files distinctive names (`json_utils.py`), and never name a file after a module you import.

```python
import importlib
from pathlib import Path

Path("json_utils.py").write_text("import json\n\ndef parse(text):\n    return json.loads(text)\n")
importlib.invalidate_caches()
import json_utils
print(json_utils.parse('{"ok": true}'))
```

```text title="Output"
{'ok': True}
```

### 3. Running a package module as a file

**❌ Wrong**: running `python pkg/main.py` gives the module no parent package, so its relative import fails.

```python
import subprocess
import sys
from pathlib import Path

Path("pkg").mkdir(exist_ok=True)
Path("pkg/__init__.py").write_text("")
Path("pkg/util.py").write_text("VERSION = '1.0'\n")
Path("pkg/main.py").write_text("from .util import VERSION\nprint('version', VERSION)\n")
result = subprocess.run([sys.executable, "pkg/main.py"], capture_output=True, text=True)
print(result.stderr.strip().splitlines()[-1])
```

```text title="Output"
ImportError: attempted relative import with no known parent package
```

**✅ Correct**: run it as a module with `-m`, from the folder that **contains** the package.

```python
import subprocess
import sys
from pathlib import Path

Path("pkg").mkdir(exist_ok=True)
Path("pkg/__init__.py").write_text("")
Path("pkg/util.py").write_text("VERSION = '1.0'\n")
Path("pkg/main.py").write_text("from .util import VERSION\nprint('version', VERSION)\n")
result = subprocess.run([sys.executable, "-m", "pkg.main"], capture_output=True, text=True)
print(result.stdout.strip())
```

```text title="Output"
version 1.0
```

## When to use it (and when not to)

| Use | When |
|---|---|
| Absolute imports (`from app.llm import client`) | The default, in application code |
| Relative imports (`from .util import x`) | Inside a package, between its own modules |
| `importlib.import_module` | Plugins and config-driven loading |
| Imports inside functions | Heavy optional dependencies, or breaking an import cycle |
| `python -m package.module` | Running a module that belongs to a package |

Avoid `from module import *`: it hides where names come from. If you must support it, define `__all__`.

## Common questions

??? question "What happens when you import a module?"

    Python checks `sys.modules`. On a miss, the finders on `sys.meta_path` locate the module (searching `sys.path`), a loader creates the module object, adds it to `sys.modules`, and executes its code. Finally the name is bound in the importing namespace.

??? question "Is a module's code executed every time it is imported?"

    No. Only the first import runs the file. After that, the module object is reused from `sys.modules`. `importlib.reload(module)` re-runs it on purpose.

??? question "What is sys.path?"

    The list of folders searched for modules: the folder of the script (or the current folder), `PYTHONPATH` entries, the standard library, and `site-packages`. It is a normal list, but changing it at run time is usually a sign of packaging problems.

??? question "What is `__init__.py` for? What is a namespace package?"

    `__init__.py` marks a regular package. It runs on the first import and can expose a package API. A folder without it is a namespace package (PEP 420): it has no `__file__`, and it can combine folders from several locations into one package.

??? question "Absolute or relative imports: which should you use?"

    Absolute imports are clearer and work everywhere, so they are the default. Relative imports (`from . import x`) are fine inside a package. They only work when the module is imported as part of that package, for example with `python -m`.

??? question "What does `if __name__ == \"__main__\":` do?"

    `__name__` is `"__main__"` when the file is run directly, and the module's name when it is imported. The guard runs script-only code, such as a CLI entry point or demo, only when the file is executed directly. It is also required for `multiprocessing` on Windows (topic 38).

??? question "What causes circular imports, and how do you fix them?"

    Two modules importing each other at the top level: one sees the other half-initialized, and `from x import name` fails. Fix it by moving shared code into a third module, importing the module (`import a`) instead of names, or importing inside the function that needs it.

??? question "How can you make imports faster?"

    Import heavy or optional dependencies lazily, inside the functions that use them. Avoid doing heavy work at module level. Measure with `python -X importtime`. Python 3.15 adds explicit `lazy import` statements (PEP 810).

## 30-second revision

!!! abstract "Remember"

    - `import` checks `sys.modules`, then searches `sys.path`, then runs the module **once** and caches it.
    - The module enters `sys.modules` **before** it executes, so cycles see half-initialized modules.
    - `__name__ == "__main__"` only when the file is run directly. Use the guard for script code.
    - Regular packages have `__init__.py`. Namespace packages (PEP 420) do not.
    - Relative imports need a package, so run with `python -m pkg.module`.
    - Fix cycles with a shared module or local imports. Never name files `json.py` or `random.py`. 3.15 adds `lazy import`.
