---
icon: lucide/key-round
description: "Configuration and secrets in Python: environment variables, .env files, typed settings with pydantic-settings, SecretStr, and failing fast on bad config."
---

# Configuration & Secrets

**Medium**{ .pri .pri-medium } · pydantic-settings 2.16 on Python 3.14 · Docs: [os.environ](https://docs.python.org/3.14/library/os.html#os.environ) · [pydantic-settings](https://docs.pydantic.dev/latest/concepts/pydantic_settings/) · [python-dotenv](https://pypi.org/project/python-dotenv/) · [The Twelve-Factor App: config](https://12factor.net/config)
{ .page-meta }

## In one line

!!! success ""

    Keep configuration (model names, URLs, limits) and **secrets** (API keys) **out of code**. Read them from **environment variables**, use a `.env` file only for local development (never committed), and load everything **once at startup** into a typed, validated `BaseSettings` object (pydantic-settings), with secrets wrapped in `SecretStr` so they never appear in logs.

## Simple explanation

- **Environment variable**: a named string that the operating system passes to your process, such as `LLM_API_KEY=...`.
- **`.env` file**: a local text file of `KEY=value` lines that tools load into the environment during development.
- **Settings object**: one typed object holding all configuration, validated when the app starts.
- **Secret**: a value that grants access (API keys, passwords, tokens). It must never be printed, logged or committed.

**Analogy:** the code is a recipe, and the configuration is the ingredients of a particular kitchen. You don't write "use the kitchen's master key: 1234" on a recipe card that gets photocopied for everyone. Each kitchen keeps its own keys in a locked drawer (the environment), and the recipe just says "use the drawer's key".

## How it works internally

- `os.environ` is a dict-like **copy of the environment** taken at process start. **Values are always strings.** Changes affect this process and the child processes it starts, never the parent shell.
- `python-dotenv` reads `.env` and puts the values into `os.environ`. By default it does **not** override variables that already exist.
- `pydantic-settings` builds a model from several **sources**, in priority order: arguments passed to the constructor, then environment variables, then the `.env` file, then field defaults. It then **validates and converts** the values, like any Pydantic model (topic 32).
- `SecretStr` stores the real value but shows `**********` in `repr`, `str` and JSON. You must call `.get_secret_value()` on purpose.

```python
import os

os.environ["APP_MODEL"] = "small"                      # normally set by the shell or the platform
os.environ["APP_MAX_TOKENS"] = "512"

model = os.environ["APP_MODEL"]                        # KeyError if missing
max_tokens = os.environ.get("APP_MAX_TOKENS")
print(model, repr(max_tokens), type(max_tokens).__name__)   # always a string
print(os.environ.get("APP_MISSING", "default-value"))
```

```text title="Output"
small '512' str
default-value
```

## Key concepts

### `.env` files for local development

`load_dotenv()` reads `KEY=value` lines into `os.environ`. Real environment variables win, so production settings are never overridden by a stray file. Commit a `.env.example` with **placeholder** values, and list `.env` in `.gitignore`.

```python
import os
from pathlib import Path

from dotenv import load_dotenv

Path(".env").write_text("LLM_MODEL=small\nLLM_API_KEY=fake-key-123\n")
os.environ["LLM_MODEL"] = "large"                      # already set by the platform

load_dotenv(".env")
print(os.environ["LLM_MODEL"], os.environ["LLM_API_KEY"])
```

```text title="Output"
large fake-key-123
```

### Typed settings with `BaseSettings`

Declare each setting with a type and a default. `env_prefix` maps `LLM_MODEL` to the field `model`. Values are converted (the string `"0.2"` becomes a float) and validated **at startup**.

```python
import os
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

Path(".env").write_text("LLM_MODEL=small\nLLM_TEMPERATURE=0.2\n")
os.environ["LLM_MODEL"] = "large"                      # env beats .env

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="LLM_", env_file=".env")

    model: str = "tiny"
    temperature: float = Field(0.7, ge=0, le=2)
    max_concurrency: int = 4

print(Settings())
print(Settings(model="override").model)                # constructor arguments win
```

```text title="Output"
model='large' temperature=0.2 max_concurrency=4
override
```

### Secrets with `SecretStr`

`SecretStr` masks the value everywhere it might leak by accident: printing, logging, `repr`, and JSON dumps. Reveal it only at the exact point of use, such as building an auth header.

```python
import os

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

os.environ["LLM_API_KEY"] = "fake-key-123"

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="LLM_")
    api_key: SecretStr

settings = Settings()
print(settings)
print(settings.model_dump_json())
headers = {"Authorization": f"Bearer {settings.api_key.get_secret_value()}"}
print(list(headers))                                   # use it, but don't print it
```

```text title="Output"
api_key=SecretStr('**********')
{"api_key":"**********"}
['Authorization']
```

### Fail fast on bad or missing config

Validation runs when the settings object is created, so a typo or a missing key stops the app **at startup** with a clear message, not at 3 a.m. in the middle of a request.

```python
import os

from pydantic import Field, SecretStr, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict

os.environ["LLM_TEMPERATURE"] = "5"                    # out of range

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="LLM_")
    api_key: SecretStr                                 # required, but not set
    temperature: float = Field(0.7, ge=0, le=2)

try:
    Settings()
except ValidationError as error:
    print(f"{error.error_count()} config errors:")
    for problem in error.errors():
        print(f"  LLM_{problem['loc'][0].upper()}: {problem['msg']}")
```

```text title="Output"
2 config errors:
  LLM_API_KEY: Field required
  LLM_TEMPERATURE: Input should be less than or equal to 2
```

### Load once, reuse everywhere

Create the settings **once**, and share them. A cached factory function is the common pattern, and in FastAPI it becomes a dependency (topic 45). Tests can clear the cache to load different values.

```python
import os
from functools import cache

from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="LLM_")
    model: str = "small"

@cache
def get_settings() -> Settings:
    print("  loading settings...")
    return Settings()

os.environ["LLM_MODEL"] = "large"
print(get_settings().model, get_settings() is get_settings())
get_settings.cache_clear()                             # e.g. in a test
```

```text title="Output"
  loading settings...
large True
```

## Real-world example

**Settings for an LLM service.** All configuration lives in one validated object. Nested values come from environment variables using a delimiter (`LLM_RETRY__MAX_ATTEMPTS`), the API key is masked, and the whole config can be logged safely at startup.

```python
import os

from pydantic import BaseModel, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

class RetryPolicy(BaseModel):
    max_attempts: int = 3
    base_delay_s: float = 0.5

class LLMSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="LLM_", env_nested_delimiter="__")

    provider: str = "openai-compatible"
    base_url: str = "https://api.example.com/v1"
    model: str = "small"
    api_key: SecretStr
    temperature: float = Field(0.2, ge=0, le=2)
    timeout_s: float = 30.0
    retry: RetryPolicy = RetryPolicy()

os.environ |= {
    "LLM_API_KEY": "fake-key-123",
    "LLM_MODEL": "large",
    "LLM_RETRY__MAX_ATTEMPTS": "5",
}
settings = LLMSettings()
print("startup config:", settings.model_dump_json())   # safe to log
print("retries:", settings.retry.max_attempts, "| key length:", len(settings.api_key.get_secret_value()))
```

```text title="Output"
startup config: {"provider":"openai-compatible","base_url":"https://api.example.com/v1","model":"large","api_key":"**********","temperature":0.2,"timeout_s":30.0,"retry":{"max_attempts":5,"base_delay_s":0.5}}
retries: 5 | key length: 12
```

- The same code runs locally (`.env`), in CI (CI secrets) and in production (a secret manager such as Vault, AWS Secrets Manager or Azure Key Vault, which injects environment variables).
- Startup logs show the exact configuration in use, without leaking the key.

## Common mistakes

### 1. Printing or logging plain-string secrets

**❌ Wrong**: when the key is a plain `str`, debug prints, error messages and log lines expose it.

```python
config = {"model": "small", "api_key": "fake-key-123"}
print(f"starting with config {config}")               # leaks the key into logs
```

```text title="Output"
starting with config {'model': 'small', 'api_key': 'fake-key-123'}
```

**✅ Correct**: store secrets as `SecretStr` (or a similar masking type), so accidental prints are harmless.

```python
from pydantic import BaseModel, SecretStr

class Config(BaseModel):
    model: str
    api_key: SecretStr

config = Config(model="small", api_key="fake-key-123")
print(f"starting with config {config}")
```

```text title="Output"
starting with config model='small' api_key=SecretStr('**********')
```

### 2. A missing variable silently becoming `None`

**❌ Wrong**: `os.getenv()` returns `None` for a missing key. The app starts happily and fails later, far from the real cause.

```python
import os

api_key = os.getenv("LLM_API_KEY_NOT_SET")
headers = {"Authorization": f"Bearer {api_key}"}      # "Bearer None"
print(headers)
```

```text title="Output"
{'Authorization': 'Bearer None'}
```

**✅ Correct**: declare required settings without defaults, so a missing one stops the app at startup.

```python
from pydantic import SecretStr, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="DEMO_")
    api_key: SecretStr                                 # DEMO_API_KEY is not set

try:
    Settings()
except ValidationError as error:
    print("startup aborted:", error.errors()[0]["msg"])
```

```text title="Output"
startup aborted: Field required
```

### 3. Forgetting that environment values are strings

**❌ Wrong**: the default is an int, but a value that is set arrives as a `str`, so the same code behaves differently in each environment.

```python
import os

os.environ["TIMEOUT"] = "30"
timeout = os.getenv("TIMEOUT", 30)
print(repr(timeout), "->", timeout * 2)                # "3030", not 60
```

```text title="Output"
'30' -> 3030
```

**✅ Correct**: convert explicitly, or better, let a typed settings model do it.

```python
import os

from pydantic_settings import BaseSettings

os.environ["TIMEOUT"] = "30"

class Settings(BaseSettings):
    timeout: int = 30

print(Settings().timeout * 2)
```

```text title="Output"
60
```

## When to use it (and when not to)

| Put it in | Examples |
|---|---|
| Environment variables / secret manager | API keys, database passwords, tokens |
| Environment variables | Values that differ per environment: URLs, model names, limits, log level |
| `.env` (local only, gitignored) | Developer machines |
| Code (constants) | Values that never change between environments, such as protocol constants |
| Config files (TOML/YAML) in the repo | Large, non-secret, structured config: prompts, routing tables |

Never commit secrets, even "temporarily". Git history keeps them forever. If a key leaks, **rotate** it immediately.

## Common questions

??? question "Where should configuration and secrets live?"

    Outside the code. Follow the twelve-factor rule: config that varies between environments comes from environment variables, which a secret manager or the platform supplies in production. Code stays identical across development, staging and production.

??? question "What is a .env file, and should it be committed?"

    A local file of `KEY=value` lines that tools like python-dotenv or pydantic-settings load for development. Never commit it: add `.env` to `.gitignore`, and commit a `.env.example` with placeholder values instead.

??? question "Why use pydantic-settings instead of os.getenv everywhere?"

    It gives one typed, validated object, created once: automatic type conversion, defaults, required fields, constraints, nested settings, `.env` support and secret masking. Errors appear at startup with clear messages, instead of `None` or string bugs scattered through the code.

??? question "What is the priority order of settings sources?"

    In pydantic-settings, by default: values passed to the constructor, then environment variables, then the `.env` file, then field defaults. Real environment variables beat `.env`, so a stray local file never overrides production.

??? question "What does SecretStr do?"

    It wraps a secret string so that `repr`, `str` and JSON serialization show `**********`. The real value is available only through `get_secret_value()`, which makes leaks through logs and error messages much less likely.

??? question "Why are environment variable values always strings?"

    The operating system stores the environment as text. Python exposes it as `str` values in `os.environ`, so you must convert numbers and booleans yourself, carefully (`bool("false")` is `True`, topic 4), or use a typed settings model.

??? question "How do you handle different settings in tests?"

    Set environment variables in the test (pytest's `monkeypatch.setenv`), or pass values directly to the settings constructor. If you cache settings with `lru_cache`, clear the cache, or override the dependency (FastAPI) in tests.

??? question "What should you do if an API key is accidentally committed?"

    Revoke and rotate it immediately at the provider, because deleting the commit is not enough: forks, clones and caches keep it. Then remove it from history if needed, and add secret scanning (for example pre-commit hooks or GitHub secret scanning).

## 30-second revision

!!! abstract "Remember"

    - Config and secrets live outside code: environment variables or a secret manager. `.env` is for local development and is never committed.
    - `os.environ` values are **strings**. `os.getenv()` returns `None` when a variable is missing.
    - `BaseSettings` gives typed, validated settings. Precedence: constructor arguments, then environment, then `.env`, then defaults.
    - `SecretStr` masks secrets in repr, logs and JSON. Use `get_secret_value()` only where needed.
    - Validate at startup (fail fast). Load once and share (`@cache` or a dependency).
    - Leaked key: rotate it first, then clean up.
