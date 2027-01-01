---
icon: lucide/house
seo_title: "Learn Python: Python Notes from Core to Gen AI"
description: "Free Python notes from the core language to internals, asyncio, typing and Python for Gen AI and LLM apps. Every topic has tested examples with real output."
---

# Learn Python

Clear, practical Python notes for developers with **2–4 years of experience**. They go from the core language to internals, and they include the Python a Gen AI developer uses every day.

All examples run on **Python 3.14**. When a different version behaves differently, the page says so.

## How every topic page works

Each page follows the same order, so you always know where to look:

1. **In one line**: the whole idea in one or two sentences.
2. **Simple explanation**: plain words and a real-life analogy.
3. **How it works internally**: what Python does under the hood, and why.
4. **Key concepts**: each with a small example and its real output.
5. **Real-world example**: from Gen AI or backend work.
6. **Common mistakes**: the wrong way and the right way.
7. **When to use it**: and when not to.
8. **Common questions**: click a question to reveal the answer. Try answering first.
9. **30-second revision**: the whole page in a few bullets.

## Choose your learning path

=== "Fast track"

    Short on time? Read only the 25 **High** priority topics, card by card.

    <div class="grid cards" markdown>

    -   :lucide-code:{ .lg .middle } **1. Core language**

        ---

        - [How Python Runs Your Code](core/how-python-runs.md)
        - [Objects, Names & Identity](core/objects-names-identity.md)
        - [Mutability, Copying & Argument Passing](core/mutability-copying.md)
        - [Lists & Tuples](core/lists-tuples.md)
        - [Dictionaries & Sets](core/dicts-sets.md)
        - [Comprehensions & Generator Expressions](core/comprehensions.md)

    -   :lucide-parentheses:{ .lg .middle } **2. Functions**

        ---

        - [Functions & Arguments](functions/functions-arguments.md)
        - [Scope, LEGB & Closures](functions/scope-closures.md)
        - [Decorators](functions/decorators.md)
        - [Iterators & Generators](functions/iterators-generators.md)
        - [Context Managers](functions/context-managers.md)

    -   :lucide-boxes:{ .lg .middle } **3. Object-oriented Python**

        ---

        - [Classes & Objects](oop/classes-objects.md)
        - [Inheritance, MRO & super()](oop/inheritance-mro-super.md)
        - [Dunder Methods & the Data Model](oop/dunder-methods.md)
        - [Dataclasses, NamedTuple & `__slots__`](oop/dataclasses-slots.md)

    -   :lucide-triangle-alert:{ .lg .middle } **4. Errors**

        ---

        - [Exceptions & Error Handling](stdlib/exceptions.md)

    -   :lucide-shield-check:{ .lg .middle } **5. Types & validation**

        ---

        - [Type Hints & Static Typing](typing/type-hints.md)
        - [Pydantic for Data Validation](typing/pydantic.md)

    -   :lucide-memory-stick:{ .lg .middle } **6. Internals**

        ---

        - [Memory Management & Garbage Collection](internals/memory-gc.md)
        - [The GIL & Free-Threaded Python](internals/gil-free-threading.md)

    -   :lucide-layers:{ .lg .middle } **7. Concurrency**

        ---

        - [Concurrency Models](concurrency/concurrency-models.md)
        - [Asyncio Fundamentals](concurrency/asyncio-fundamentals.md)
        - [Async Patterns for LLM Apps](concurrency/async-llm-patterns.md)

    -   :lucide-bot:{ .lg .middle } **8. Gen AI engineering**

        ---

        - [HTTP Clients, Retries & Rate Limits](genai/http-clients-retries.md)

    -   :lucide-flask-conical:{ .lg .middle } **9. Testing**

        ---

        - [Testing with pytest & Mocking](tooling/pytest-mocking.md)

    </div>

=== "Full path"

    Read all 49 topics, Part by Part. Each Part builds on the ones before it. Click a Part to start at its first topic, then use the **Next** link at the bottom of each page.

    1. [Part 1: Core Language](core/how-python-runs.md) (9 topics)
    2. [Part 2: Functions](functions/functions-arguments.md) (7 topics)
    3. [Part 3: Object-Oriented Python](oop/classes-objects.md) (8 topics)
    4. [Part 4: Errors, Modules & Standard Library](stdlib/exceptions.md) (6 topics)
    5. [Part 5: Types & Validation](typing/type-hints.md) (2 topics)
    6. [Part 6: Internals & Performance](internals/memory-gc.md) (3 topics)
    7. [Part 7: Concurrency](concurrency/concurrency-models.md) (5 topics)
    8. [Part 8: Python for Gen AI Engineering](genai/http-clients-retries.md) (6 topics)
    9. [Part 9: Testing & Tooling](tooling/pytest-mocking.md) (2 topics)
    10. [Part 10: Revision](revision/whats-new.md) (1 topic)

=== "Gen AI focus"

    For Gen AI and LLM work: the core language first, then types, concurrency and the Gen AI topics, card by card.

    <div class="grid cards" markdown>

    -   :lucide-code:{ .lg .middle } **1. Core language**

        ---

        - [How Python Runs Your Code](core/how-python-runs.md)
        - [Objects, Names & Identity](core/objects-names-identity.md)
        - [Mutability, Copying & Argument Passing](core/mutability-copying.md)
        - [Lists & Tuples](core/lists-tuples.md)
        - [Dictionaries & Sets](core/dicts-sets.md)
        - [Comprehensions & Generator Expressions](core/comprehensions.md)

    -   :lucide-parentheses:{ .lg .middle } **2. Functions**

        ---

        - [Functions & Arguments](functions/functions-arguments.md)
        - [Scope, LEGB & Closures](functions/scope-closures.md)
        - [Decorators](functions/decorators.md)
        - [Iterators & Generators](functions/iterators-generators.md)
        - [Context Managers](functions/context-managers.md)

    -   :lucide-boxes:{ .lg .middle } **3. Object-oriented Python**

        ---

        - [Classes & Objects](oop/classes-objects.md)
        - [Inheritance, MRO & super()](oop/inheritance-mro-super.md)
        - [Dunder Methods & the Data Model](oop/dunder-methods.md)
        - [Dataclasses, NamedTuple & `__slots__`](oop/dataclasses-slots.md)

    -   :lucide-shield-check:{ .lg .middle } **4. Types & validation**

        ---

        - [Type Hints & Static Typing](typing/type-hints.md)
        - [Pydantic for Data Validation](typing/pydantic.md)

    -   :lucide-layers:{ .lg .middle } **5. Concurrency**

        ---

        - [Concurrency Models](concurrency/concurrency-models.md)
        - [Threading & Synchronization](concurrency/threading.md)
        - [Multiprocessing](concurrency/multiprocessing.md)
        - [Asyncio Fundamentals](concurrency/asyncio-fundamentals.md)
        - [Async Patterns for LLM Apps](concurrency/async-llm-patterns.md)

    -   :lucide-bot:{ .lg .middle } **6. Gen AI engineering**

        ---

        - [HTTP Clients, Retries & Rate Limits](genai/http-clients-retries.md)
        - [Configuration & Secrets](genai/config-secrets.md)
        - [Large Data & Chunking Pipelines](genai/chunking-pipelines.md)
        - [Introspection & Function-to-Tool Schemas](genai/introspection-tool-schemas.md)
        - [FastAPI for LLM Backends](genai/fastapi-llm-backends.md)
        - [NumPy Essentials for Embeddings](genai/numpy-embeddings.md)

    -   :lucide-flask-conical:{ .lg .middle } **7. Testing**

        ---

        - [Testing with pytest & Mocking](tooling/pytest-mocking.md)

    </div>

## All topics

**High**{ .pri .pri-high } most important &nbsp; **Medium**{ .pri .pri-medium } important &nbsp; **Low**{ .pri .pri-low } good to know

### Part 1: Core Language

| # | Topic | Priority |
|---|---|---|
| 1 | [How Python Runs Your Code](core/how-python-runs.md) | **High**{ .pri .pri-high } |
| 2 | [Objects, Names & Identity](core/objects-names-identity.md) | **High**{ .pri .pri-high } |
| 3 | [Mutability, Copying & Argument Passing](core/mutability-copying.md) | **High**{ .pri .pri-high } |
| 4 | [Numbers, Booleans & Truthiness](core/numbers-booleans-truthiness.md) | **Medium**{ .pri .pri-medium } |
| 5 | [Strings, Bytes & Unicode](core/strings-bytes-unicode.md) | **Medium**{ .pri .pri-medium } |
| 6 | [Lists & Tuples](core/lists-tuples.md) | **High**{ .pri .pri-high } |
| 7 | [Dictionaries & Sets](core/dicts-sets.md) | **High**{ .pri .pri-high } |
| 8 | [Comprehensions & Generator Expressions](core/comprehensions.md) | **High**{ .pri .pri-high } |
| 9 | [Control Flow & Pattern Matching](core/control-flow-pattern-matching.md) | **Medium**{ .pri .pri-medium } |

### Part 2: Functions

| # | Topic | Priority |
|---|---|---|
| 10 | [Functions & Arguments](functions/functions-arguments.md) | **High**{ .pri .pri-high } |
| 11 | [Scope, LEGB & Closures](functions/scope-closures.md) | **High**{ .pri .pri-high } |
| 12 | [Lambda, map, filter & reduce](functions/lambda-map-filter-reduce.md) | **Medium**{ .pri .pri-medium } |
| 13 | [Decorators](functions/decorators.md) | **High**{ .pri .pri-high } |
| 14 | [Caching & Memoization](functions/caching-memoization.md) | **Medium**{ .pri .pri-medium } |
| 15 | [Iterators & Generators](functions/iterators-generators.md) | **High**{ .pri .pri-high } |
| 16 | [Context Managers](functions/context-managers.md) | **High**{ .pri .pri-high } |

### Part 3: Object-Oriented Python

| # | Topic | Priority |
|---|---|---|
| 17 | [Classes & Objects](oop/classes-objects.md) | **High**{ .pri .pri-high } |
| 18 | [Inheritance, MRO & super()](oop/inheritance-mro-super.md) | **High**{ .pri .pri-high } |
| 19 | [Encapsulation & Properties](oop/encapsulation-properties.md) | **Medium**{ .pri .pri-medium } |
| 20 | [Dunder Methods & the Data Model](oop/dunder-methods.md) | **High**{ .pri .pri-high } |
| 21 | [Abstract Base Classes & Protocols](oop/abc-protocols.md) | **Medium**{ .pri .pri-medium } |
| 22 | [Dataclasses, NamedTuple & `__slots__`](oop/dataclasses-slots.md) | **High**{ .pri .pri-high } |
| 23 | [Descriptors & Attribute Lookup](oop/descriptors.md) | **Medium**{ .pri .pri-medium } |
| 24 | [Metaclasses & Class Creation](oop/metaclasses.md) | **Low**{ .pri .pri-low } |

### Part 4: Errors, Modules & Standard Library

| # | Topic | Priority |
|---|---|---|
| 25 | [Exceptions & Error Handling](stdlib/exceptions.md) | **High**{ .pri .pri-high } |
| 26 | [Modules, Packages & Imports](stdlib/modules-imports.md) | **Medium**{ .pri .pri-medium } |
| 27 | [collections, itertools, heapq & bisect](stdlib/collections-itertools.md) | **Medium**{ .pri .pri-medium } |
| 28 | [Files, pathlib & Serialization](stdlib/files-serialization.md) | **Medium**{ .pri .pri-medium } |
| 29 | [Regular Expressions](stdlib/regular-expressions.md) | **Low**{ .pri .pri-low } |
| 30 | [Logging](stdlib/logging.md) | **Medium**{ .pri .pri-medium } |

### Part 5: Types & Validation

| # | Topic | Priority |
|---|---|---|
| 31 | [Type Hints & Static Typing](typing/type-hints.md) | **High**{ .pri .pri-high } |
| 32 | [Pydantic for Data Validation](typing/pydantic.md) | **High**{ .pri .pri-high } |

### Part 6: Internals & Performance

| # | Topic | Priority |
|---|---|---|
| 33 | [Memory Management & Garbage Collection](internals/memory-gc.md) | **High**{ .pri .pri-high } |
| 34 | [The GIL & Free-Threaded Python](internals/gil-free-threading.md) | **High**{ .pri .pri-high } |
| 35 | [Performance & Profiling](internals/performance-profiling.md) | **Medium**{ .pri .pri-medium } |

### Part 7: Concurrency

| # | Topic | Priority |
|---|---|---|
| 36 | [Concurrency Models: Threads vs Processes vs Async](concurrency/concurrency-models.md) | **High**{ .pri .pri-high } |
| 37 | [Threading & Synchronization](concurrency/threading.md) | **Medium**{ .pri .pri-medium } |
| 38 | [Multiprocessing](concurrency/multiprocessing.md) | **Medium**{ .pri .pri-medium } |
| 39 | [Asyncio Fundamentals](concurrency/asyncio-fundamentals.md) | **High**{ .pri .pri-high } |
| 40 | [Async Patterns for LLM Apps](concurrency/async-llm-patterns.md) | **High**{ .pri .pri-high } |

### Part 8: Python for Gen AI Engineering

| # | Topic | Priority |
|---|---|---|
| 41 | [HTTP Clients, Retries & Rate Limits](genai/http-clients-retries.md) | **High**{ .pri .pri-high } |
| 42 | [Configuration & Secrets](genai/config-secrets.md) | **Medium**{ .pri .pri-medium } |
| 43 | [Large Data & Chunking Pipelines](genai/chunking-pipelines.md) | **Medium**{ .pri .pri-medium } |
| 44 | [Introspection & Function-to-Tool Schemas](genai/introspection-tool-schemas.md) | **Medium**{ .pri .pri-medium } |
| 45 | [FastAPI for LLM Backends](genai/fastapi-llm-backends.md) | **Medium**{ .pri .pri-medium } |
| 46 | [NumPy Essentials for Embeddings](genai/numpy-embeddings.md) | **Low**{ .pri .pri-low } |

### Part 9: Testing & Tooling

| # | Topic | Priority |
|---|---|---|
| 47 | [Testing with pytest & Mocking](tooling/pytest-mocking.md) | **High**{ .pri .pri-high } |
| 48 | [Environments, Packaging & Tooling](tooling/packaging-tooling.md) | **Medium**{ .pri .pri-medium } |

### Part 10: Revision

| # | Topic | Priority |
|---|---|---|
| 49 | [What's New: Python 3.10 → 3.15](revision/whats-new.md) | **Medium**{ .pri .pri-medium } |
