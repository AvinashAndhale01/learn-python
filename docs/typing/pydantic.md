---
icon: lucide/shield-check
description: "Pydantic for data validation in Python: BaseModel, Field constraints, custom validators, JSON parsing and serialization, and JSON Schema for LLMs."
---

# Pydantic for Data Validation

**High**{ .pri .pri-high } · Pydantic 2.14 on Python 3.14 · Docs: [Models](https://docs.pydantic.dev/latest/concepts/models/) · [Validators](https://docs.pydantic.dev/latest/concepts/validators/) · [JSON Schema](https://docs.pydantic.dev/latest/concepts/json_schema/) · [Strict mode](https://docs.pydantic.dev/latest/concepts/strict_mode/)
{ .page-meta }

## In one line

!!! success ""

    **Pydantic** turns type hints into **runtime validation**. A `BaseModel` checks and converts incoming data (dicts, JSON), raises a detailed `ValidationError` when it is wrong, serializes back to dicts or JSON, and generates a **JSON Schema**. That makes it the standard tool for API payloads, settings and structured LLM output. Version 2's core is written in Rust, so it is fast.

## Simple explanation

- **Validation**: checking that data has the right shape and values, and rejecting it with clear errors if not.
- **Coercion**: converting compatible input, for example the string `"31"` to the int `31`. Pydantic does this by default (**lax mode**). **Strict mode** rejects such input instead.
- **Serialization**: turning a model back into a dict or JSON (`model_dump()`, `model_dump_json()`).
- **JSON Schema**: a standard JSON description of a data shape. LLM APIs use it for structured outputs and tool definitions.

**Analogy:** Pydantic is airport security for your data. Everything coming from outside (requests, files, LLM replies) passes through the scanner. Items in the wrong format are converted where that is safe ("31" to 31), dangerous ones are rejected with a report of exactly what is wrong, and only checked data gets on the plane (your business logic).

## How it works internally

- When a `BaseModel` class is created, Pydantic reads its type hints and builds a **validator** (a core schema) that runs in **pydantic-core**, which is written in Rust.
- `Model(**data)` and `Model.model_validate_json(text)` run that validator. It checks types, converts where allowed, applies constraints such as `Field(ge=0)`, and runs your custom validators. **All** problems are collected into one `ValidationError`.
- By default, assigning to an attribute **after** creation is **not** validated. Turn that on with `validate_assignment=True`.
- `model_json_schema()` produces a JSON Schema from the same type information.

```python
from pydantic import BaseModel, ValidationError

class User(BaseModel):
    name: str
    age: int

print(repr(User(name="Sam", age="31")))     # "31" coerced to int
try:
    User(name="Sam", age="thirty")
except ValidationError as error:
    print(error)
```

```text title="Output"
User(name='Sam', age=31)
1 validation error for User
age
  Input should be a valid integer, unable to parse string as an integer [type=int_parsing, input_value='thirty', input_type=str]
    For further information visit https://errors.pydantic.dev/2.14/v/int_parsing
```

## Key concepts

### Constraints with `Field` and model config

`Field()` adds constraints (`ge`, `le`, `min_length`, `max_length`, `pattern`) and defaults. `model_config` sets model-wide rules, such as forbidding unknown keys or stripping whitespace. Every failing field is reported together.

```python
from pydantic import BaseModel, ConfigDict, Field, ValidationError

class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    prompt: str = Field(min_length=1)
    temperature: float = Field(default=0.7, ge=0, le=2)
    tags: list[str] = []                   # safe: Pydantic copies defaults

try:
    ChatRequest(prompt="   ", temperature=3, stream=True)
except ValidationError as error:
    print(error.error_count(), "errors:", [e["type"] for e in error.errors()])
```

```text title="Output"
3 errors: ['string_too_short', 'less_than_equal', 'extra_forbidden']
```

### Custom validators

- `@field_validator("name")` checks or cleans **one** field.
- `@model_validator(mode="after")` checks rules that involve **several** fields, after the individual fields are validated.

Raise `ValueError` to reject the data.

```python
from pydantic import BaseModel, Field, ValidationError, field_validator, model_validator

class Answer(BaseModel):
    text: str
    confidence: float = Field(ge=0, le=1)
    sources: list[str] = []

    @field_validator("text")
    @classmethod
    def clean_text(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("text must not be empty")
        return value.strip()

    @model_validator(mode="after")
    def confident_answers_need_sources(self) -> "Answer":
        if self.confidence > 0.8 and not self.sources:
            raise ValueError("confidence > 0.8 requires sources")
        return self

print(Answer(text="  Paris ", confidence=0.5))
try:
    Answer(text="Paris", confidence=0.95)
except ValidationError as error:
    print(error.errors()[0]["msg"])
```

```text title="Output"
text='Paris' confidence=0.5 sources=[]
Value error, confidence > 0.8 requires sources
```

### Parsing and serializing JSON

`model_validate_json()` parses **and** validates in one fast step. `model_dump()` gives a dict, and `model_dump_json()` gives JSON text. Both support options like `exclude` and `by_alias`.

```python
from pydantic import BaseModel

class Usage(BaseModel):
    prompt_tokens: int
    completion_tokens: int

usage = Usage.model_validate_json('{"prompt_tokens": 120, "completion_tokens": 30}')
print(usage.model_dump())
print(usage.model_dump_json())
print(usage.model_dump(exclude={"completion_tokens"}))
```

```text title="Output"
{'prompt_tokens': 120, 'completion_tokens': 30}
{"prompt_tokens":120,"completion_tokens":30}
{'prompt_tokens': 120}
```

### JSON Schema: describing data for LLMs

`model_json_schema()` produces the JSON Schema that LLM APIs accept for **structured outputs** and **tool parameters**. You define the shape once, use the schema in the request, and validate the reply with the same model.

```python
import json
from typing import Literal

from pydantic import BaseModel, Field

class Sentiment(BaseModel):
    label: Literal["positive", "negative", "neutral"]
    score: float = Field(ge=0, le=1, description="model confidence")

print(json.dumps(Sentiment.model_json_schema(), indent=2))
```

```text title="Output"
{
  "properties": {
    "label": {
      "enum": [
        "positive",
        "negative",
        "neutral"
      ],
      "title": "Label",
      "type": "string"
    },
    "score": {
      "description": "model confidence",
      "maximum": 1,
      "minimum": 0,
      "title": "Score",
      "type": "number"
    }
  },
  "required": [
    "label",
    "score"
  ],
  "title": "Sentiment",
  "type": "object"
}
```

### `TypeAdapter` and `@validate_call`

Not everything is a model. `TypeAdapter` validates any type, such as `list[Model]` or `dict[str, int]`. `@validate_call` validates a function's arguments against its type hints.

```python
from typing import Annotated

from pydantic import BaseModel, Field, TypeAdapter, ValidationError, validate_call

class Hit(BaseModel):
    doc_id: str
    score: float

hits = TypeAdapter(list[Hit]).validate_python([{"doc_id": "a1", "score": "0.9"}])
print(hits)

@validate_call
def search(query: str, k: Annotated[int, Field(gt=0, le=20)] = 5) -> list[str]:
    return [query] * k

print(search("rag", k="2"))                      # "2" coerced to 2
try:
    search("rag", k=50)
except ValidationError as error:
    print(error.errors()[0]["msg"])
```

```text title="Output"
[Hit(doc_id='a1', score=0.9)]
['rag', 'rag']
Input should be less than or equal to 20
```

## Real-world example

**Structured LLM output with a validate-and-retry loop.** Send the schema with the prompt, validate the reply, and on failure send the **validation errors** back to the model, so it can correct itself. Libraries such as Instructor automate this pattern. The LLM is mocked: its first reply is invalid, and its second is valid.

```python
import json
from typing import Literal

from pydantic import BaseModel, Field, ValidationError

class TicketTriage(BaseModel):
    category: Literal["billing", "bug", "feature"]
    priority: int = Field(ge=1, le=5)
    summary: str = Field(max_length=60)

replies = iter([
    '{"category": "payments", "priority": 9, "summary": "Refund not received"}',
    '{"category": "billing", "priority": 2, "summary": "Refund not received"}',
])

def fake_llm(prompt: str) -> str:
    return next(replies)

def triage(ticket: str, max_attempts: int = 3) -> TicketTriage:
    prompt = f"Reply with JSON matching: {json.dumps(TicketTriage.model_json_schema())}\nTicket: {ticket}"
    for attempt in range(1, max_attempts + 1):
        raw = fake_llm(prompt)
        try:
            return TicketTriage.model_validate_json(raw)
        except ValidationError as error:
            problems = [f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in error.errors()]
            print(f"attempt {attempt} invalid -> {problems}")
            prompt += f"\nYour previous reply was invalid: {problems}. Fix it."
    raise RuntimeError("model never produced valid output")

print(triage("I was charged twice and want a refund"))
```

```text title="Output"
attempt 1 invalid -> ["category: Input should be 'billing', 'bug' or 'feature'", 'priority: Input should be less than or equal to 5']
category='billing' priority=2 summary='Refund not received'
```

- One model provides the schema for the prompt, the parser for the reply, and a typed object for the rest of your code.
- Many providers offer native structured outputs that accept this JSON Schema directly. Still validate the reply: it is untrusted input.

## Common mistakes

### 1. Expecting assignments to be validated

**❌ Wrong**: by default, Pydantic validates only on creation. A later assignment can store any value.

```python
from pydantic import BaseModel

class Settings(BaseModel):
    max_tokens: int

settings = Settings(max_tokens=256)
settings.max_tokens = "a lot"                    # accepted silently
print(settings)
```

```text title="Output"
max_tokens='a lot'
```

**✅ Correct**: enable `validate_assignment=True`, or make the model `frozen=True`.

```python
from pydantic import BaseModel, ConfigDict, ValidationError

class Settings(BaseModel):
    model_config = ConfigDict(validate_assignment=True)
    max_tokens: int

settings = Settings(max_tokens=256)
try:
    settings.max_tokens = "a lot"
except ValidationError as error:
    print(error.errors()[0]["msg"])
```

```text title="Output"
Input should be a valid integer, unable to parse string as an integer
```

### 2. Forgetting how lax coercion treats strings

**❌ Wrong**: in lax mode, strings like `"yes"`, `"on"` and `"1"` become `True`. For a security flag, that is too forgiving.

```python
from pydantic import BaseModel

class Permission(BaseModel):
    is_admin: bool

print([Permission(is_admin=value).is_admin for value in ["yes", "on", "1", "false"]])
```

```text title="Output"
[True, True, True, False]
```

**✅ Correct**: use strict types (`StrictBool`, `StrictInt`, or `strict=True`) where exact types matter.

```python
from pydantic import BaseModel, StrictBool, ValidationError

class Permission(BaseModel):
    is_admin: StrictBool

try:
    Permission(is_admin="yes")
except ValidationError as error:
    print(error.errors()[0]["msg"])
print(Permission(is_admin=True))
```

```text title="Output"
Input should be a valid boolean
is_admin=True
```

### 3. Using `model_construct()` on untrusted data

**❌ Wrong**: `model_construct()` skips **all** validation. It is meant for data you have already validated, such as data loaded from your own database.

```python
from pydantic import BaseModel

class Payment(BaseModel):
    amount: float
    currency: str

payment = Payment.model_construct(amount="DROP TABLE", currency=None)
print(payment)                                   # garbage got in
```

```text title="Output"
amount='DROP TABLE' currency=None
```

**✅ Correct**: use `model_validate()` or `model_validate_json()` for anything from outside.

```python
from pydantic import BaseModel, ValidationError

class Payment(BaseModel):
    amount: float
    currency: str

try:
    Payment.model_validate({"amount": "DROP TABLE", "currency": None})
except ValidationError as error:
    print(error.error_count(), "errors:", [e["loc"][0] for e in error.errors()])
```

```text title="Output"
2 errors: ['amount', 'currency']
```

## When to use it (and when not to)

| Use Pydantic for | Use something else when |
|---|---|
| Data from outside: API requests, webhooks, files, LLM output | Internal objects built by your own code (dataclasses are lighter) |
| Settings from environment variables (`pydantic-settings`, topic 42) | Hot inner loops creating millions of tiny objects |
| JSON Schema for LLM structured output and tool definitions | You only need static checking (type hints and mypy) |
| FastAPI request and response models (topic 45) | Simple, fixed internal records (NamedTuple, dataclass) |

Validate at the **boundaries** of your system, then pass typed objects inside.

## Common questions

??? question "What is Pydantic, and why use it instead of dataclasses?"

    Pydantic validates and converts data at run time, based on type hints. It produces detailed errors, serializes to JSON, and generates JSON Schema. Dataclasses only generate boilerplate methods and never validate. Use Pydantic for untrusted input, and dataclasses for internal objects.

??? question "How is Pydantic validation different from type hints?"

    Type hints are checked statically by tools, and never at run time. Pydantic reads the same hints and **enforces** them when data arrives, so it catches bad data that static checking cannot see, such as a JSON reply from an API.

??? question "What is the difference between lax and strict mode?"

    In lax mode (the default), compatible values are coerced: `"31"` becomes `31`, and `"yes"` becomes `True`. In strict mode, the input must already have the exact type. You can enable strictness per model (`ConfigDict(strict=True)`) or per field (`StrictInt`, `Field(strict=True)`).

??? question "What is the difference between field_validator and model_validator?"

    `@field_validator` runs for specific fields, to clean or check one value. `@model_validator(mode="after")` runs after all fields are validated, so it can enforce rules across fields. `mode="before"` versions see the raw input instead.

??? question "How do you serialize a model?"

    `model_dump()` returns a dict (`mode="json"` makes it JSON-safe). `model_dump_json()` returns a JSON string, and it is the fastest option. Both accept `include`, `exclude`, `by_alias` and `exclude_none`. `model_validate_json()` does the reverse.

??? question "How is Pydantic used for structured LLM output?"

    Define the output shape as a model, send `model_json_schema()` to the LLM (in the prompt, or through native structured-output or tool APIs), then validate the reply with `model_validate_json()`. On `ValidationError`, retry with the errors included.

??? question "What are TypeAdapter and validate_call?"

    `TypeAdapter(T)` validates and serializes any type, such as `list[Model]` or `dict[str, int]`, without a wrapper model. `@validate_call` validates a function's arguments (and optionally its return value) against its type hints.

??? question "Why is Pydantic v2 fast?"

    Its validation core, `pydantic-core`, is written in Rust. The model's schema is compiled once, when the class is created, and every validation runs in compiled code. Parsing JSON with `model_validate_json()` also skips building an intermediate Python dict.

## 30-second revision

!!! abstract "Remember"

    - `BaseModel` gives you run-time validation and conversion from type hints. Errors arrive as one detailed `ValidationError`.
    - Lax mode (the default) coerces `"31"` to 31. Use strict types where exactness matters.
    - `Field(ge=, le=, min_length=...)` for constraints. `field_validator` for one field, `model_validator(mode="after")` for cross-field rules.
    - `model_validate_json()` to read, and `model_dump()` / `model_dump_json()` to write.
    - `model_json_schema()` describes the shape for LLM structured output and tools. Validate, then retry with the errors.
    - Assignment is not validated unless `validate_assignment=True`. Never use `model_construct()` on untrusted data.
