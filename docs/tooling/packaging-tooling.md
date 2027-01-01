---
icon: lucide/package-check
description: "Python environments, packaging and tooling: virtual environments, pyproject.toml, version pins and lock files, wheels, uv, and code-quality tools like Ruff."
---

# Environments, Packaging & Tooling

**Medium**{ .pri .pri-medium } · Python 3.14 · Docs: [venv](https://docs.python.org/3.14/library/venv.html) · [Writing pyproject.toml](https://packaging.python.org/en/latest/guides/writing-pyproject-toml/) · [Dependency specifiers](https://packaging.python.org/en/latest/specifications/dependency-specifiers/) · [uv](https://docs.astral.sh/uv/) · [Ruff](https://docs.astral.sh/ruff/)
{ .page-meta }

## In one line

!!! success ""

    Give every project its own **virtual environment**, declare metadata and dependencies in **`pyproject.toml`**, pin exact versions in a **lock file** for reproducible installs, and install from **wheels** (pre-built packages). Modern tooling such as **uv** (environments, Python versions, locking, fast installs), **Ruff** (linting and formatting), **mypy/pyright** (types), **pytest** and **pre-commit** keeps a codebase consistent.

## Simple explanation

- **Virtual environment (venv)**: a private folder with its own `site-packages`, so each project has its own package versions.
- **`pyproject.toml`**: the standard project file: name, version, required Python, dependencies and tool settings.
- **Lock file**: the **exact** version (and hash) of every package, including indirect ones, so everyone installs the same set (`uv.lock`, or the standard `pylock.toml` from PEP 751).
- **Wheel**: a pre-built package file (`.whl`) that installs by copying files. An **sdist** is a source archive that may need building, and sometimes a compiler.

**Analogy:** each project is a separate kitchen. A virtual environment gives it its own pantry, so one recipe's "sugar v2" never replaces another recipe's "sugar v1". `pyproject.toml` is the shopping list ("sugar, version 2 or newer"), and the lock file is the receipt listing the exact brands and batch numbers bought, so the dish tastes the same in every kitchen.

## How it works internally

- A venv is a folder with a `pyvenv.cfg` file and a `python` executable that points at a **base** interpreter. At startup, Python sees `pyvenv.cfg` and uses the venv's `site-packages`. Inside a venv, `sys.prefix` differs from `sys.base_prefix`.
- Installers read **dependency specifiers** such as `httpx>=0.27,<1`, **resolve** a set of compatible versions, prefer a matching **wheel** (by its tags: Python version, ABI, platform), and unpack it into `site-packages`.
- Installed packages leave **metadata** (`*.dist-info`), which `importlib.metadata` reads: versions, dependencies, entry points.
- Wheel filenames encode compatibility: `name-version-pythontag-abitag-platform.whl`.

```python
import os
import subprocess
import sys
import tempfile
from pathlib import Path

print("running inside a venv:", sys.prefix != sys.base_prefix)

with tempfile.TemporaryDirectory() as tmp:
    venv = Path(tmp) / ".venv"
    subprocess.run([sys.executable, "-m", "venv", "--without-pip", str(venv)], check=True)
    cfg_keys = sorted(line.split("=")[0].strip() for line in (venv / "pyvenv.cfg").read_text().splitlines() if "=" in line)
    print("pyvenv.cfg keys:", cfg_keys)
    print("has its own python:", (venv / ("Scripts" if os.name == "nt" else "bin")).exists())
```

```text title="Output"
running inside a venv: True
pyvenv.cfg keys: ['command', 'executable', 'home', 'include-system-site-packages', 'version']
has its own python: True
```

## Key concepts

### Inspecting installed packages: `importlib.metadata`

You can read installed versions and dependencies at run time without importing the package, which is useful for diagnostics, plugins and support tickets.

```python
from importlib.metadata import PackageNotFoundError, requires, version

print("pydantic", version("pydantic"), "| fastapi", version("fastapi"))
print("fastapi needs:", [r for r in requires("fastapi") if "extra" not in r][:3])
try:
    version("not-installed-package")
except PackageNotFoundError as error:
    print(f"PackageNotFoundError: {error}")
```

```text title="Output"
pydantic 2.14.4 | fastapi 0.170.2
fastapi needs: ['starlette>=1.6.0', 'anyio>=4.1.0', 'pydantic>=2.9.0']
PackageNotFoundError: No package metadata was found for not-installed-package
```

### `pyproject.toml`: one file for the project

The `[project]` table holds standard metadata: name, version, `requires-python` and `dependencies`. `[dependency-groups]` (PEP 735) holds development-only groups such as `test` and `lint`. Tools keep their settings under `[tool.*]`. Python 3.11+ can read TOML with `tomllib`.

```python
import tomllib

pyproject = tomllib.loads('''
[project]
name = "rag-service"
version = "0.3.0"
requires-python = ">=3.12"
dependencies = ["httpx>=0.27,<1", "pydantic>=2.9,<3"]

[dependency-groups]
test = ["pytest>=8"]

[tool.ruff]
line-length = 100
''')
project = pyproject["project"]
print(project["name"], project["requires-python"])
print("runtime deps:", project["dependencies"])
print("test deps:", pyproject["dependency-groups"]["test"], "| ruff:", pyproject["tool"]["ruff"])
```

```text title="Output"
rag-service >=3.12
runtime deps: ['httpx>=0.27,<1', 'pydantic>=2.9,<3']
test deps: ['pytest>=8'] | ruff: {'line-length': 100}
```

### Version specifiers, pins and lock files

| Specifier | Meaning |
|---|---|
| `pydantic>=2.9,<3` | Any 2.x from 2.9 on: a common range for libraries |
| `httpx~=0.28.1` | "Compatible release": `>=0.28.1, <0.29` |
| `numpy==2.6.0` | Exactly one version (a **pin**) |
| no specifier | Any version, which is risky |

Libraries declare **ranges**, so they work alongside other packages. Applications also commit a **lock file** with exact versions and hashes of the whole dependency tree, so development, CI and production install identical code.

### Wheels and platform tags

The filename tells the installer where a wheel works. `py3-none-any` means pure Python, usable anywhere. `cp311-abi3-win_amd64` means compiled for 64-bit Windows, working on CPython 3.11 **and later** through the stable ABI ("abi3").

```python
for wheel in ["zensical-0.1.8-cp311-abi3-win_amd64.whl",
              "httpx-0.29.0-py3-none-any.whl",
              "numpy-2.6.0-cp314-cp314-manylinux_2_28_x86_64.whl"]:
    name, ver, python_tag, abi_tag, platform = wheel.removesuffix(".whl").split("-")
    print(f"{name:<9} {ver:<7} python={python_tag:<6} abi={abi_tag:<6} platform={platform}")
```

```text title="Output"
zensical  0.1.8   python=cp311  abi=abi3   platform=win_amd64
httpx     0.29.0  python=py3    abi=none   platform=any
numpy     2.6.0   python=cp314  abi=cp314  platform=manylinux_2_28_x86_64
```

### Code-quality tooling

| Tool | Job |
|---|---|
| **Ruff** | Very fast linter **and** formatter (replaces flake8, isort, black for many teams) |
| **mypy** / **pyright** | Static type checking (topic 31) |
| **pytest** | Tests (topic 47) |
| **pre-commit** | Runs the tools above on every commit |
| **uv** | Creates venvs, installs and locks dependencies, manages Python versions, runs tools (`uv run`) |

Typical uv commands: `uv init`, `uv add httpx`, `uv add --dev pytest`, `uv sync`, `uv run pytest`, `uv lock --upgrade-package httpx`, `uv python install 3.14`.

## Real-world example

**A startup self-check for an LLM service.** It verifies the interpreter version and the minimum versions of critical dependencies before serving traffic, and prints a clear report instead of failing later with an obscure `AttributeError`.

```python
import sys
from importlib.metadata import PackageNotFoundError, version

REQUIRED_PYTHON = (3, 12)
MINIMUMS = {"pydantic": (2, 9), "httpx": (0, 27), "fastapi": (0, 110)}

def parse(v: str) -> tuple[int, ...]:
    return tuple(int(part) for part in v.split(".")[:2] if part.isdigit())

def self_check() -> list[str]:
    problems = []
    if sys.version_info[:2] < REQUIRED_PYTHON:
        problems.append(f"Python {REQUIRED_PYTHON} or newer required")
    for package, minimum in MINIMUMS.items():
        try:
            installed = version(package)
        except PackageNotFoundError:
            problems.append(f"{package} is not installed")
            continue
        status = "ok" if parse(installed) >= minimum else "TOO OLD"
        print(f"  {package:<9} {installed:<9} (need >= {'.'.join(map(str, minimum))}) {status}")
        if status != "ok":
            problems.append(f"{package} {installed} is too old")
    return problems

print("Python", ".".join(map(str, sys.version_info[:3])))
issues = self_check()
print("ready to serve" if not issues else f"refusing to start: {issues}")
```

```text title="Output"
Python 3.14.6
  pydantic  2.14.4    (need >= 2.9) ok
  httpx     0.29.0    (need >= 0.27) ok
  fastapi   0.170.2   (need >= 0.110) ok
ready to serve
```

- A lock file prevents most of these surprises, and a check like this catches the rest: wrong images, manual installs, or a forgotten `sync`.
- Pin the Python version too (`.python-version` or `requires-python`), and use the same lock file in CI, Docker images and production.

## Common mistakes

### 1. Unbounded dependencies

**❌ Wrong**: with no version limits, a new major release (for example pydantic 3) installs automatically one day and breaks the app.

```python
import tomllib

project = tomllib.loads('[project]\ndependencies = ["pydantic", "httpx", "fastapi>=0.100"]')["project"]
unbounded = [d for d in project["dependencies"] if "<" not in d and "==" not in d and "~=" not in d]
print("no upper bound:", unbounded)
```

```text title="Output"
no upper bound: ['pydantic', 'httpx', 'fastapi>=0.100']
```

**✅ Correct**: declare compatible ranges in `pyproject.toml`, and commit a lock file for exact, reproducible installs.

```python
import tomllib

project = tomllib.loads('[project]\ndependencies = ["pydantic>=2.9,<3", "httpx~=0.28", "fastapi>=0.110,<1"]')["project"]
unbounded = [d for d in project["dependencies"] if "<" not in d and "==" not in d and "~=" not in d]
print("no upper bound:", unbounded)
```

```text title="Output"
no upper bound: []
```

### 2. Installing with a `pip` that belongs to another Python

**❌ Wrong**: running `pip install ...` uses whichever `pip` comes first on `PATH`, which may install into a **different** interpreter than the one that runs your code.

```python
import shutil
import sys
from pathlib import Path

pip_on_path = shutil.which("pip")
same_env = pip_on_path is not None and Path(pip_on_path).parent == Path(sys.executable).parent
print("pip on PATH belongs to this interpreter:", same_env)
```

```text title="Output (varies)"
pip on PATH belongs to this interpreter: False
```

**✅ Correct**: tie the installer to the interpreter, with `python -m pip install ...` or `uv add` / `uv pip install` inside the project, and check which interpreter is in use.

```python
import sys
from pathlib import Path

command = [sys.executable, "-m", "pip", "install", "httpx"]   # or: uv add httpx
print("installer runs inside this interpreter:", Path(command[0]) == Path(sys.executable))
print("and this interpreter is a venv:", sys.prefix != sys.base_prefix)
```

```text title="Output"
installer runs inside this interpreter: True
and this interpreter is a venv: True
```

### 3. Using syntax newer than `requires-python`

**❌ Wrong**: the project claims to support Python 3.10, but uses 3.12-only syntax, so users on 3.10 get a `SyntaxError` on import. `ast.parse(..., feature_version=...)` checks code against an older grammar.

```python
import ast

source = "def first[T](items: list[T]) -> T:\n    return items[0]\n"
try:
    ast.parse(source, feature_version=(3, 10))     # "requires-python >= 3.10"
except SyntaxError as error:
    print(f"SyntaxError on 3.10: {error.msg}")
```

```text title="Output"
SyntaxError on 3.10: Type parameter lists are only supported in Python 3.12 and greater
```

**✅ Correct**: set `requires-python` to the lowest version you actually test on (here, 3.12), or avoid newer syntax. Run CI on every supported version.

```python
import ast

source = "def first[T](items: list[T]) -> T:\n    return items[0]\n"
ast.parse(source, feature_version=(3, 12))         # "requires-python >= 3.12"
print("parses fine with requires-python >= 3.12")
```

```text title="Output"
parses fine with requires-python >= 3.12
```

## When to use it (and when not to)

| Need | Use |
|---|---|
| Isolated dependencies per project | A venv (`uv venv` / `python -m venv`), never the system Python |
| Project metadata and dependencies | `pyproject.toml` (`[project]`, `[dependency-groups]`) |
| Reproducible installs (apps, CI, Docker) | A lock file (`uv.lock`, or `pylock.toml`) |
| Fast all-in-one workflow | uv (`uv add`, `uv sync`, `uv run`) |
| Linting and formatting | Ruff, run through pre-commit and CI |
| Libraries you publish | Version ranges (not pins), and build wheels |

Commit `pyproject.toml` and the lock file. Never commit `.venv/`.

## Common questions

??? question "What is a virtual environment, and why use one?"

    A self-contained directory with its own `site-packages` (and an interpreter link), so each project has independent package versions. It avoids conflicts between projects, keeps the system Python clean, and makes dependencies explicit.

??? question "pip or uv: what is the difference?"

    `pip` installs packages into an environment. `uv` (written in Rust) is much faster, and also creates venvs, installs Python versions, resolves and **locks** dependencies (`uv.lock`), and runs commands in the project environment. It can also act as a drop-in `uv pip`.

??? question "What is pyproject.toml?"

    The standard configuration file for Python projects (PEP 518 and PEP 621). It holds build-system requirements, `[project]` metadata (name, version, `requires-python`, dependencies), optional dependency groups, and `[tool.*]` settings for Ruff, mypy, pytest and others.

??? question "Version ranges vs pins vs lock files: when do you use each?"

    Libraries declare compatible ranges, so users can resolve them together. Applications keep ranges in `pyproject.toml`, but install from a lock file that pins every package (including indirect ones) to exact versions and hashes. The result is reproducible builds everywhere.

??? question "What is the difference between a wheel and an sdist?"

    A wheel (`.whl`) is a pre-built package: installing it just unpacks files, so it is fast and needs no compiler. An sdist (`.tar.gz`) contains source code that may need building first. Installers prefer a wheel that matches the platform tags.

??? question "What do wheel tags like cp311-abi3-win_amd64 mean?"

    Python tag `cp311`: built for CPython 3.11. ABI tag `abi3`: uses the stable ABI, so it also works on later 3.x versions. Platform `win_amd64`: 64-bit Windows. `py3-none-any` means pure Python, usable on any platform.

??? question "What is an editable install, and why the src layout?"

    `pip install -e .` (or `uv`'s default for a project) installs your package as links to your source folder, so code changes apply without reinstalling. A `src/` layout prevents tests from accidentally importing the local folder instead of the installed package.

??? question "Which tools would you set up for a new Python project?"

    uv (environment, dependencies, lock file), Ruff (lint and format), mypy or pyright (types), pytest (tests), and pre-commit to run them on every commit, plus CI running the same commands on each supported Python version.

## 30-second revision

!!! abstract "Remember"

    - One venv per project. Inside a venv, `sys.prefix != sys.base_prefix`. Never commit `.venv/`.
    - `pyproject.toml` holds `[project]` metadata, dependencies, `requires-python`, `[dependency-groups]` (PEP 735) and `[tool.*]`.
    - Ranges for libraries, plus a lock file (`uv.lock`, or `pylock.toml` from PEP 751) for reproducible apps.
    - Wheels are pre-built (tags: python, ABI, platform). sdists may need building.
    - Use `python -m pip` or uv, so packages go into the right interpreter.
    - Tooling: uv, Ruff, mypy/pyright, pytest, pre-commit, with the same commands in CI.
