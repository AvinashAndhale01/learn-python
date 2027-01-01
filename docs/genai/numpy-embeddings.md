---
icon: lucide/grid-3x3
description: "NumPy essentials for embeddings: vectorized math, broadcasting, cosine similarity for many vectors at once, top-k search with argpartition, and views vs copies."
---

# NumPy Essentials for Embeddings

**Low**{ .pri .pri-low } · NumPy 2.6 on Python 3.14 · Docs: [NumPy absolute basics](https://numpy.org/doc/stable/user/absolute_beginners.html) · [Broadcasting](https://numpy.org/doc/stable/user/basics.broadcasting.html) · [Copies and views](https://numpy.org/doc/stable/user/basics.copies.html) · [argpartition](https://numpy.org/doc/stable/reference/generated/numpy.argpartition.html)
{ .page-meta }

## In one line

!!! success ""

    A NumPy array stores numbers of **one type** in **contiguous memory**, and runs whole-array operations in compiled C. That makes it 10–100× faster and far more compact than Python lists. For embeddings: store vectors as a `float32` matrix, **normalize** them, compute cosine similarity for all of them with one matrix product (`@`), and pick the top-k with `argpartition`.

## Simple explanation

- **ndarray**: NumPy's N-dimensional array. It has a `shape` (for example `(10_000, 384)`) and a `dtype` (for example `float32`).
- **Vectorization**: writing `a * b` for whole arrays instead of a Python loop over the elements.
- **Broadcasting**: NumPy's rules for combining arrays of different shapes, such as subtracting one row from every row.
- **Cosine similarity**: how closely two vectors point in the same direction (1 means identical direction). It is the usual measure for comparing embeddings.

**Analogy:** a Python list is a box of envelopes, each holding a note with a number written in any format. NumPy is a spreadsheet column, where every cell holds the same kind of number, packed side by side. Summing a spreadsheet column is one fast, built-in operation. Summing envelopes means opening each one.

## How it works internally

- A Python list of floats is an array of **pointers** to separate float **objects** (about 24 bytes each, plus the pointer). A NumPy `float32` array is one block of raw 4-byte numbers.
- Operations such as `+`, `*`, `@`, `sum` and `norm` loop in **C** (often with SIMD CPU instructions or BLAS), without creating Python objects per element. Many of them also release the GIL.
- **Slicing returns a view**: a new array object that shares the same memory. **Fancy indexing** (with a list or a boolean mask) returns a **copy**.
- **Broadcasting** compares shapes from the right: two dimensions are compatible when they are equal or one of them is 1. Otherwise you get a `ValueError`.

```python
import sys

import numpy as np

values = [float(i) for i in range(1_000_000)]
array = np.arange(1_000_000, dtype=np.float32)

list_bytes = sys.getsizeof(values) + sum(sys.getsizeof(v) for v in values)
print(f"list:  ~{list_bytes / 1e6:.0f} MB")
print(f"array: {array.nbytes / 1e6:.0f} MB  (dtype={array.dtype}, itemsize={array.itemsize})")
```

```text title="Output"
list:  ~32 MB
array: 4 MB  (dtype=float32, itemsize=4)
```

## Key concepts

### Vectorized math

Express the computation on whole arrays. The loop happens inside NumPy's compiled code.

```python
import time

import numpy as np

a = np.random.default_rng(0).random(1_000_000)
start = time.perf_counter()
loop_result = [x * 2 + 1 for x in a]
loop_time = time.perf_counter() - start

start = time.perf_counter()
vector_result = a * 2 + 1
vector_time = time.perf_counter() - start
print("same values:", np.allclose(loop_result, vector_result), "| vectorized 10x+ faster:", loop_time / vector_time > 10)
```

```text title="Output"
same values: True | vectorized 10x+ faster: True
```

### Broadcasting

Shapes are aligned from the right. A dimension of size 1 stretches to match the other array. Here, a `(3, 1)` column plus a `(4,)` row gives a `(3, 4)` grid. Incompatible shapes raise an error.

```python
import numpy as np

column = np.array([[0], [10], [20]])                   # shape (3, 1)
row = np.arange(4)                                     # shape (4,)
print((column + row).shape)
print(column + row)
try:
    np.ones((3, 2)) + np.ones(3)
except ValueError as error:
    print(f"ValueError: {error}")
```

```text title="Output"
(3, 4)
[[ 0  1  2  3]
 [10 11 12 13]
 [20 21 22 23]]
ValueError: operands could not be broadcast together with shapes (3,2) (3,)
```

### Cosine similarity for many vectors at once

Normalize each vector to length 1. Then cosine similarity is a dot product, and comparing a query against **all** stored vectors is a single matrix-vector product.

```python
import numpy as np

docs = np.array([[1, 0, 1], [0, 1, 0], [1, 1, 1]], dtype=np.float32)
query = np.array([1, 0, 1], dtype=np.float32)

docs_unit = docs / np.linalg.norm(docs, axis=1, keepdims=True)   # each row to length 1
query_unit = query / np.linalg.norm(query)
scores = docs_unit @ query_unit                                  # one call for all rows
print(np.round(scores, 3))
```

```text title="Output"
[1.    0.    0.816]
```

### Top-k with `argpartition`

`argsort` sorts everything: O(n log n). `argpartition(-scores, k)` only moves the k best to the front, which is O(n). Then sort just those k.

```python
import numpy as np

scores = np.array([0.12, 0.91, 0.45, 0.88, 0.05, 0.67])
k = 3
top = np.argpartition(-scores, k)[:k]          # the k best, in no particular order
top = top[np.argsort(-scores[top])]            # order those k by score
print(top, scores[top])
```

```text title="Output"
[1 3 5] [0.91 0.88 0.67]
```

### Views vs copies

A slice is a **view** of the same memory, so writing to it changes the original. Fancy indexing makes a **copy**. Call `.copy()` when you need independent data.

```python
import numpy as np

base = np.arange(6)
view = base[1:4]                     # a view
view[0] = 99
print(base, "| shares memory:", np.shares_memory(base, view))

picked = base[[1, 2]]                # fancy indexing: a copy
picked[0] = -1
print(base, "| shares memory:", np.shares_memory(base, picked))
```

```text title="Output"
[ 0 99  2  3  4  5] | shares memory: True
[ 0 99  2  3  4  5] | shares memory: False
```

## Real-world example

**A small in-memory vector search.** Ten thousand 384-dimensional embeddings are stored as one normalized `float32` matrix. A query finds its top 5 neighbours with one matrix product and `argpartition`. For up to a few hundred thousand vectors, this is often all you need. Random vectors stand in for real embeddings.

```python
import numpy as np

rng = np.random.default_rng(42)
doc_ids = [f"doc-{i}" for i in range(10_000)]
embeddings = rng.standard_normal((10_000, 384)).astype(np.float32)
embeddings /= np.linalg.norm(embeddings, axis=1, keepdims=True)       # normalize once, in place

def search(query: np.ndarray, k: int = 5) -> list[tuple[str, float]]:
    query = query.astype(np.float32)
    query /= np.linalg.norm(query)
    scores = embeddings @ query                                          # 10,000 cosines in one call
    top = np.argpartition(-scores, k)[:k]
    top = top[np.argsort(-scores[top])]
    return [(doc_ids[i], round(float(scores[i]), 3)) for i in top]

query = embeddings[1234] + 0.1 * rng.standard_normal(384).astype(np.float32)   # near doc-1234
print(search(query)[:3])
print(f"index size: {embeddings.nbytes / 1e6:.1f} MB as float32")
```

```text title="Output"
[('doc-1234', 0.456), ('doc-9775', 0.196), ('doc-5833', 0.178)]
index size: 15.4 MB as float32
```

- `float32` halves memory compared with `float64`, with no practical loss in quality for similarity search.
- For millions of vectors, metadata filters, persistence or approximate nearest-neighbour (ANN) indexes, use a vector database or a library such as FAISS. They do the same math, at scale.

## Common mistakes

### 1. Python loops over array elements

**❌ Wrong**: indexing elements one by one in Python creates a Python object per element, and throws away NumPy's speed.

```python
import time

import numpy as np

vectors = np.random.default_rng(1).random((2000, 128))
query = vectors[0]
start = time.perf_counter()
scores = [sum(vectors[i, j] * query[j] for j in range(128)) for i in range(2000)]
print(f"python loops: {time.perf_counter() - start:.2f}s")
```

```text title="Output (varies)"
python loops: 0.06s
```

**✅ Correct**: one vectorized operation.

```python
import time

import numpy as np

vectors = np.random.default_rng(1).random((2000, 128))
query = vectors[0]
start = time.perf_counter()
scores = vectors @ query
print(f"vectorized: {time.perf_counter() - start:.4f}s")
```

```text title="Output (varies)"
vectorized: 0.0020s
```

### 2. Changing a slice and corrupting the original

**❌ Wrong**: the "temporary" normalized batch is a view, so normalizing it in place also changes the stored embeddings.

```python
import numpy as np

store = np.array([[3.0, 4.0], [6.0, 8.0], [1.0, 0.0]])
batch = store[:2]                                       # a view, not a copy
batch /= np.linalg.norm(batch, axis=1, keepdims=True)
print(store)                                            # the original changed!
```

```text title="Output"
[[0.6 0.8]
 [0.6 0.8]
 [1.  0. ]]
```

**✅ Correct**: `.copy()` when you need independent data (or compute into a new array without `/=`).

```python
import numpy as np

store = np.array([[3.0, 4.0], [6.0, 8.0], [1.0, 0.0]])
batch = store[:2].copy()
batch /= np.linalg.norm(batch, axis=1, keepdims=True)
print(store)
print(batch)
```

```text title="Output"
[[3. 4.]
 [6. 8.]
 [1. 0.]]
[[0.6 0.8]
 [0.6 0.8]]
```

### 3. Ranking with raw dot products instead of cosine

**❌ Wrong**: without normalizing, longer vectors get bigger dot products, so the "best match" is just the longest vector, not the most similar direction.

```python
import numpy as np

docs = np.array([[1.0, 0.0], [10.0, 10.0]])            # doc 1 is long but off-direction
query = np.array([1.0, 0.0])
print("best by dot product:", int(np.argmax(docs @ query)))
```

```text title="Output"
best by dot product: 1
```

**✅ Correct**: normalize first (or use embeddings that are already normalized), so the score measures direction only.

```python
import numpy as np

docs = np.array([[1.0, 0.0], [10.0, 10.0]])
query = np.array([1.0, 0.0])
unit = docs / np.linalg.norm(docs, axis=1, keepdims=True)
print("best by cosine:", int(np.argmax(unit @ (query / np.linalg.norm(query)))))
```

```text title="Output"
best by cosine: 0
```

## When to use it (and when not to)

| Use NumPy for | Use something else for |
|---|---|
| Similarity math on thousands to hundreds of thousands of vectors | Millions of vectors, ANN search, filters, persistence (a vector database or FAISS) |
| Batch numeric transforms (normalize, scale, aggregate) | Mixed-type tables (pandas or Polars) |
| Anything that would otherwise be a numeric Python loop | Tiny lists, where NumPy's overhead is not worth it |

Keep dtypes in mind: integer arrays silently truncate floats (`int_array[0] = 2.9` stores 2), and small integer types wrap around on overflow.

## Common questions

??? question "Why is NumPy faster than Python lists?"

    Its arrays store raw numbers of a single dtype contiguously, instead of pointers to separate Python objects. Operations run as compiled C loops (often using SIMD instructions or BLAS), with no per-element interpreter work or object creation.

??? question "What is vectorization?"

    Expressing computations as operations on whole arrays (`a * b + c`, `matrix @ vector`) instead of explicit Python loops. The loop still happens, but inside optimized native code.

??? question "What is broadcasting?"

    NumPy's rules for operating on arrays of different shapes. Shapes are compared from the trailing dimension, and dimensions are compatible if they are equal or one of them is 1, which is virtually stretched. It lets you subtract a row from every row without copying data.

??? question "What is the difference between a view and a copy?"

    A view (from basic slicing or reshaping) shares memory with the original, so changes show up in both. A copy (from fancy or boolean indexing, or `.copy()`) owns its own data. `np.shares_memory(a, b)` tells you which one you have.

??? question "How do you compute cosine similarity for many embeddings efficiently?"

    Normalize every vector to unit length once (`x / np.linalg.norm(x, axis=1, keepdims=True)`). Then all similarities against a query are a single matrix-vector product: `unit_matrix @ unit_query`.

??? question "How do you get the top-k results efficiently?"

    `np.argpartition(-scores, k)[:k]` finds the k best indexes in O(n) without a full sort. Then order just those k with `argsort`. Use it instead of sorting all n scores when k is small.

??? question "Should embeddings be float32 or float64?"

    Usually `float32`: it halves memory and bandwidth, and its precision is more than enough for similarity search. Many vector stores use it, or even quantized 8-bit and binary formats, for larger scale.

??? question "When do you need a vector database instead of NumPy?"

    When you have millions of vectors (you need approximate nearest-neighbour indexes), need persistence and updates, metadata filtering, multi-user access, or horizontal scaling. NumPy brute-force search is exact and simple, but its cost is O(n) per query.

## 30-second revision

!!! abstract "Remember"

    - An ndarray is one dtype in contiguous memory, with operations in C: far faster and smaller than lists.
    - Vectorize: whole-array operations and `@`, no Python loops over elements.
    - Broadcasting aligns shapes from the right. Dimensions must be equal or 1.
    - For cosine similarity, normalize once, then `matrix @ query`. Top-k with `argpartition`, then sort the k.
    - Slices are **views** (shared memory). Use `.copy()` for independence. Watch dtype truncation and overflow.
    - Use `float32` for embeddings. Use a vector database or FAISS when you reach millions of vectors.
