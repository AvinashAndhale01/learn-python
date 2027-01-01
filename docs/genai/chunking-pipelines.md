---
icon: lucide/scissors
description: "Large data and chunking pipelines in Python: generator stages, chunking with overlap for RAG, sentence-aware splitting, batching, and metadata per chunk."
---

# Large Data & Chunking Pipelines

**Medium**{ .pri .pri-medium } · Python 3.14 · Docs: [Generators](https://docs.python.org/3.14/howto/functional.html#generators) · [itertools.batched](https://docs.python.org/3.14/library/itertools.html#itertools.batched) · [tracemalloc](https://docs.python.org/3.14/library/tracemalloc.html)
{ .page-meta }

## In one line

!!! success ""

    Process big data as a **stream**: read line by line, and chain **generator** stages (read → clean → chunk → batch), so memory stays constant however large the input is. For RAG, split documents into **chunks** sized to your embedding model, with some **overlap** so sentences are not cut off between chunks, keep metadata for citations, and send embedding calls in **batches** with `itertools.batched`.

## Simple explanation

- **Streaming**: handling one record at a time, instead of loading everything into memory first.
- **Pipeline**: a series of stages, each taking items from the previous stage and passing results on.
- **Chunk**: a piece of a document small enough to embed and retrieve, for example 200–500 tokens.
- **Overlap**: repeating the last few words of one chunk at the start of the next, so ideas that cross a boundary are not lost.

**Analogy:** a factory conveyor belt. Each worker (stage) handles one item and passes it on. You never need a warehouse big enough to hold all the raw material at once. Overlap is like making slightly overlapping photographs of a long wall, so no detail falls exactly in the gap between two pictures.

## How it works internally

- File objects and generators are **lazy**. A chained pipeline pulls **one item** through every stage before reading the next (topic 15), so peak memory is about one record plus one batch, not the whole file.
- **Chunking with overlap**: move a window of `size` units forward by `step = size - overlap` each time. The last `overlap` units of one chunk start the next.
- **Batching** groups many small embedding calls into fewer, larger ones. That means fewer HTTP round trips and better use of rate limits. Providers cap the batch size, so `batched(items, n)` enforces your limit.
- Sizes should be measured in **tokens** for the actual model. Counting words or characters is only an approximation.

```mermaid
flowchart LR
    A["read lines (lazy)"] --> B["parse + clean"]
    B --> C["chunk with overlap"]
    C --> D["batched(n)"]
    D --> E["embed API"]
    E --> F["write to vector store"]
```

```python
import json
import tracemalloc
from pathlib import Path

Path("docs.jsonl").write_text(
    "".join(json.dumps({"id": i, "text": "Refunds are accepted within 30 days. " * 4}) + "\n"
            for i in range(40_000)), encoding="utf-8")

def peak_memory(fn) -> int:
    tracemalloc.start()
    fn()
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return peak

def load_everything() -> int:
    rows = [json.loads(line) for line in Path("docs.jsonl").read_text(encoding="utf-8").splitlines()]
    return sum(len(row["text"]) for row in rows)

def stream() -> int:
    with open("docs.jsonl", encoding="utf-8") as f:
        return sum(len(json.loads(line)["text"]) for line in f)

print("file size MB:", round(Path("docs.jsonl").stat().st_size / 1e6, 1))
print("streaming uses 50x+ less peak memory:", peak_memory(load_everything) / peak_memory(stream) > 50)
```

```text title="Output"
file size MB: 7.0
streaming uses 50x+ less peak memory: True
```

## Key concepts

### Generator stages

Each stage is a small generator that takes an iterable and yields results. Stages are easy to test alone, and they compose like Unix pipes.

```python
from collections.abc import Iterable, Iterator

def read_lines(lines: Iterable[str]) -> Iterator[str]:
    for line in lines:
        yield line.rstrip("\n")

def clean(lines: Iterable[str]) -> Iterator[str]:
    for line in lines:
        text = " ".join(line.split())            # collapse whitespace
        if text:
            yield text

def only_english(lines: Iterable[str]) -> Iterator[str]:
    return (line for line in lines if not line.startswith("[es]"))

raw = ["  Python   is great \n", "\n", "[es] Hola mundo\n", "RAG needs  chunks\n"]
print(list(only_english(clean(read_lines(raw)))))
```

```text title="Output"
['Python is great', 'RAG needs chunks']
```

### Chunking with overlap

A sliding window over words, with `step = size - overlap`. Validate that the overlap is smaller than the size, or the window never moves (mistake 3).

```python
def chunk_words(text: str, size: int, overlap: int) -> list[str]:
    if not 0 <= overlap < size:
        raise ValueError("overlap must be >= 0 and < size")
    words = text.split()
    step = size - overlap
    return [" ".join(words[i:i + size]) for i in range(0, max(len(words) - overlap, 1), step)]

text = "Our refund policy is simple. The refund window is 30 days from delivery. After that we offer store credit only."
for chunk in chunk_words(text, size=8, overlap=3):
    print("-", chunk)
```

```text title="Output"
- Our refund policy is simple. The refund window
- The refund window is 30 days from delivery.
- days from delivery. After that we offer store
- we offer store credit only.
```

### Sentence-aware chunking

Cutting in the middle of a sentence hurts retrieval quality. Split into sentences first, then **pack** whole sentences into chunks up to a size limit.

```python
import re

def chunk_sentences(text: str, max_words: int) -> list[str]:
    sentences = re.split(r"(?<=[.!?])\s+", text.strip())
    chunks, current = [], []
    for sentence in sentences:
        if current and len(" ".join(current + [sentence]).split()) > max_words:
            chunks.append(" ".join(current))
            current = []
        current.append(sentence)
    if current:
        chunks.append(" ".join(current))
    return chunks

text = "RAG retrieves documents. It then adds them to the prompt. The model answers using them. This reduces hallucinations."
for chunk in chunk_sentences(text, max_words=9):
    print("-", chunk)
```

```text title="Output"
- RAG retrieves documents.
- It then adds them to the prompt.
- The model answers using them. This reduces hallucinations.
```

### Batching with `itertools.batched`

`batched(iterable, n)` (3.12+) yields tuples of up to n items, lazily. Use it to send, for example, 64 chunks per embedding request. With `strict=True` (3.13+), a short final batch raises an error instead.

```python
from itertools import batched

chunks = (f"chunk-{i}" for i in range(7))             # could be millions, lazily
for batch in batched(chunks, 3):
    print(len(batch), batch)
```

```text title="Output"
3 ('chunk-0', 'chunk-1', 'chunk-2')
3 ('chunk-3', 'chunk-4', 'chunk-5')
1 ('chunk-6',)
```

### Keep metadata with every chunk

Store where each chunk came from (document ID, position, offsets). You need it for citations ("source: handbook.pdf, part 3"), filtering, deduplication and deleting a document's chunks later.

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class Chunk:
    doc_id: str
    index: int
    text: str

def make_chunks(doc_id: str, text: str, size: int = 6) -> list[Chunk]:
    words = text.split()
    return [Chunk(doc_id, n, " ".join(words[i:i + size])) for n, i in enumerate(range(0, len(words), size))]

for chunk in make_chunks("handbook", "Employees get 20 days of leave per year plus public holidays."):
    print(chunk)
```

```text title="Output"
Chunk(doc_id='handbook', index=0, text='Employees get 20 days of leave')
Chunk(doc_id='handbook', index=1, text='per year plus public holidays.')
```

## Real-world example

**A streaming RAG ingestion job.** Stream a JSONL file of documents, clean and chunk each one with overlap, embed in batches through a mocked API, and write the results as JSONL. Memory stays flat, and every output row keeps its source metadata.

```python
import json
from collections.abc import Iterable, Iterator
from itertools import batched
from pathlib import Path

Path("corpus.jsonl").write_text("\n".join(json.dumps(d) for d in [
    {"id": "faq", "text": "Refunds take 5 days.   Contact support for help with orders."},
    {"id": "guide", "text": "Install the app. Sign in with your email. Enable notifications to stay updated."},
]) + "\n", encoding="utf-8")

def read_docs(path: str) -> Iterator[dict]:
    with open(path, encoding="utf-8") as f:
        for line in f:
            yield json.loads(line)

def to_chunks(docs: Iterable[dict], size: int = 6, overlap: int = 2) -> Iterator[dict]:
    for doc in docs:
        words = " ".join(doc["text"].split()).split()
        for n, start in enumerate(range(0, max(len(words) - overlap, 1), size - overlap)):
            yield {"doc_id": doc["id"], "chunk": n, "text": " ".join(words[start:start + size])}

def fake_embed(texts: list[str]) -> list[list[float]]:      # one API call per batch
    return [[round(len(t) / 100, 2)] for t in texts]

calls = 0
with open("vectors.jsonl", "w", encoding="utf-8") as out:
    for batch in batched(to_chunks(read_docs("corpus.jsonl")), 4):
        calls += 1
        for row, vector in zip(batch, fake_embed([r["text"] for r in batch]), strict=True):
            out.write(json.dumps(row | {"vector": vector}) + "\n")

rows = Path("vectors.jsonl").read_text(encoding="utf-8").splitlines()
print(f"{len(rows)} chunks embedded in {calls} API calls")
print(rows[0])
```

```text title="Output"
5 chunks embedded in 2 API calls
{"doc_id": "faq", "chunk": 0, "text": "Refunds take 5 days. Contact support", "vector": [0.36]}
```

- `zip(..., strict=True)` guarantees that each vector matches its chunk (topic 12).
- For production: count tokens with the embedding model's tokenizer, retry failed batches (topic 40), and make the job resumable (skip document IDs that are already processed).

## Common mistakes

### 1. Loading a huge file into memory

**❌ Wrong**: `read()` or `readlines()` hold the whole file, and the parsed objects too. Memory grows with the file size, and large files crash the process.

```python
import tracemalloc
from pathlib import Path

Path("logs.txt").write_text("INFO request ok\n" * 200_000, encoding="utf-8")
tracemalloc.start()
lines = Path("logs.txt").read_text(encoding="utf-8").splitlines()
errors = sum(1 for line in lines if line.startswith("ERROR"))
_, peak = tracemalloc.get_traced_memory()
tracemalloc.stop()
print("peak memory over 10 MB:", peak > 10_000_000)
```

```text title="Output"
peak memory over 10 MB: True
```

**✅ Correct**: iterate over the file object. Only one line (plus a buffer) is in memory at a time.

```python
import tracemalloc
from pathlib import Path

Path("logs.txt").write_text("INFO request ok\n" * 200_000, encoding="utf-8")
tracemalloc.start()
with open("logs.txt", encoding="utf-8") as f:
    errors = sum(1 for line in f if line.startswith("ERROR"))
_, peak = tracemalloc.get_traced_memory()
tracemalloc.stop()
print("peak memory under 1 MB:", peak < 1_000_000)
```

```text title="Output"
peak memory under 1 MB: True
```

### 2. Chunking without overlap

**❌ Wrong**: the key fact "refund window is 30 days" is split across two chunks, so neither chunk matches a question about it well.

```python
text = "Our refund policy is simple. The refund window is 30 days from delivery. After that we offer store credit only."
words = text.split()
for i in range(0, len(words), 8):
    print("-", " ".join(words[i:i + 8]))
```

```text title="Output"
- Our refund policy is simple. The refund window
- is 30 days from delivery. After that we
- offer store credit only.
```

**✅ Correct**: overlap consecutive chunks (or split on sentences), so complete facts appear inside at least one chunk.

```python
text = "Our refund policy is simple. The refund window is 30 days from delivery. After that we offer store credit only."
words = text.split()
size, overlap = 8, 3
for i in range(0, len(words) - overlap, size - overlap):
    print("-", " ".join(words[i:i + size]))
```

```text title="Output"
- Our refund policy is simple. The refund window
- The refund window is 30 days from delivery.
- days from delivery. After that we offer store
- we offer store credit only.
```

### 3. An overlap as large as the chunk size

**❌ Wrong**: with `overlap == size`, the step is 0. `range` rejects it here, while a hand-written `while` loop would spin forever.

```python
size, overlap = 5, 5
try:
    starts = list(range(0, 20, size - overlap))
except ValueError as error:
    print(f"ValueError: {error}")
```

```text title="Output"
ValueError: range() arg 3 must not be zero
```

**✅ Correct**: validate the settings up front, with a clear message.

```python
def check_chunk_settings(size: int, overlap: int) -> None:
    if size <= 0 or not 0 <= overlap < size:
        raise ValueError(f"need size > 0 and 0 <= overlap < size, got size={size}, overlap={overlap}")

for size, overlap in [(500, 50), (5, 5)]:
    try:
        check_chunk_settings(size, overlap)
        print(f"size={size}, overlap={overlap}: ok")
    except ValueError as error:
        print(f"rejected: {error}")
```

```text title="Output"
size=500, overlap=50: ok
rejected: need size > 0 and 0 <= overlap < size, got size=5, overlap=5
```

## When to use it (and when not to)

| Technique | Use when | Watch out |
|---|---|---|
| Streaming and generators | Files or result sets bigger than you want in memory | Generators are single-pass (topic 15) |
| Fixed-size chunks with overlap | Simple, predictable chunking | Size in tokens, not characters, for the real model |
| Sentence- or heading-aware chunks | Documents with structure (docs, FAQs, Markdown) | Very long sentences or sections need a fallback split |
| `batched` embedding calls | Any bulk embedding | Respect the provider's batch and token limits |

Typical starting points are 200–800 tokens per chunk, with 10–20% overlap. Tune them by measuring retrieval quality on real questions.

## Common questions

??? question "How do you process a file that is bigger than RAM?"

    Stream it: iterate over the file object line by line (or read fixed-size blocks for binary data), and process each record through generator stages. Write results as you go. Memory then depends on one record or batch, not on the file size.

??? question "Why does a generator pipeline use constant memory?"

    Each stage pulls one item at a time from the previous stage and yields one result, so only the items currently in flight exist in memory. Nothing materializes the whole dataset unless you call `list()` on it.

??? question "Why split documents into chunks for RAG?"

    Embedding models have input limits, and a vector for a whole long document blurs its many topics together. Smaller chunks give precise vectors, retrieve only the relevant passages, and fit within the LLM's context window.

??? question "Why use overlap between chunks?"

    Facts and sentences often cross chunk boundaries. Overlap repeats the edge of one chunk at the start of the next, so information near a boundary is complete in at least one chunk, which improves recall. Too much overlap wastes storage and creates duplicate results.

??? question "How do you choose a chunk size?"

    It depends on the embedding model's limit, the document structure and the kind of questions asked. Start around 200–800 tokens with 10–20% overlap, measure retrieval quality on real queries, and adjust. Smaller chunks are precise but lose context, and bigger ones are the reverse.

??? question "Characters, tokens or sentences: how should you chunk?"

    Tokens match the model's real limits, so use the model's tokenizer for sizing. Characters and words are quick approximations. Sentence and heading boundaries keep meaning intact. Common practice is to split on structure, then pack up to a token limit.

??? question "Why batch embedding calls?"

    One request with many inputs has far less overhead than many tiny requests: fewer round trips, better throughput, and easier rate-limit handling. Providers limit the batch size and total tokens, so batch with `itertools.batched` up to those limits.

??? question "What metadata should each chunk keep?"

    At least the source document ID and the chunk's position, plus anything useful for filtering or citing: title, URL, page or section, timestamps, access permissions. It enables citations, filtered search, deletion and re-indexing.

## 30-second revision

!!! abstract "Remember"

    - Stream big data: `for line in file`, plus generator stages, gives constant memory. Never `read()` huge files.
    - Pipeline: read → clean → chunk → `batched(n)` → embed → write, all lazy.
    - Chunk with overlap (`step = size - overlap`), and validate `0 <= overlap < size`.
    - Prefer sentence- or structure-aware splits. Size chunks in tokens for the real model.
    - Batch embedding calls (`itertools.batched`, 3.12+) within provider limits.
    - Keep metadata (doc ID, position) on every chunk for citations, filtering and re-indexing.
