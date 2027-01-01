"""Run every Python example in the docs and check its pasted output.

Usage (from the project root):
    uv run python scripts/check_examples.py                      # check all pages
    uv run python scripts/check_examples.py docs/core/lists.md   # check some pages
    uv run python scripts/check_examples.py --update docs/...    # paste real output into the page

How a page marks its examples (see CLAUDE.md):
    ```python                      <- example code
    ```text title="Output"         <- must follow it (only blank lines between)
    ```text title="Output (varies)"  <- run, but not compared (timings, addresses)
A ```python block with no Output block after it is only compiled (syntax check).
A ```{ .python .no-check } block is skipped (code that needs a different Python version).

Each example runs alone in a fresh interpreter, inside an empty temporary folder.
"""

import argparse
import difflib
import os
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
FENCE = re.compile(r"^(?P<indent>[ \t]*)(?P<fence>`{3,}|~{3,})(?P<info>.*)$")
TITLE = re.compile(r'title="([^"]*)"')
TIMEOUT_SECONDS = 60


@dataclass
class Block:
    lang: str
    info: str
    title: str
    indent: str
    start: int  # index of the opening fence line
    end: int  # index of the closing fence line
    body: list[str]

    @property
    def is_output(self) -> bool:
        return self.lang == "text" and self.title.startswith("Output")

    @property
    def varies(self) -> bool:
        return self.title == "Output (varies)"


def parse_blocks(lines: list[str]) -> list[Block]:
    blocks: list[Block] = []
    i = 0
    while i < len(lines):
        match = FENCE.match(lines[i])
        if not match:
            i += 1
            continue
        indent, fence, info = match["indent"], match["fence"], match["info"].strip()
        words = info.lstrip("{ ").split()
        lang = words[0].lstrip(".") if words else ""
        title_match = TITLE.search(info)
        j = i + 1
        while j < len(lines) and lines[j].strip() != fence:
            j += 1
        body = [line[len(indent) :] if line.startswith(indent) else line.lstrip() for line in lines[i + 1 : j]]
        blocks.append(Block(lang, info, title_match[1] if title_match else "", indent, i, j, body))
        i = j + 1
    return blocks


def run_example(code: str) -> tuple[str, int]:
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, "example.py").write_text(code, encoding="utf-8")
        env = os.environ | {"PYTHONIOENCODING": "utf-8", "PYTHON_COLORS": "0"}
        result = subprocess.run(
            [sys.executable, "-u", "example.py"],
            cwd=tmp,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            timeout=TIMEOUT_SECONDS,
        )
        # Show tracebacks as File "example.py" instead of the temp folder path.
        output = result.stdout.replace(str(Path(tmp).resolve()) + os.sep, "").replace(tmp + os.sep, "")
    return normalize(output.splitlines()), result.returncode


def normalize(lines: list[str]) -> str:
    return "\n".join(line.rstrip() for line in lines).strip("\n")


def check_file(path: Path, update: bool) -> dict[str, int]:
    lines = path.read_text(encoding="utf-8").splitlines()
    blocks = parse_blocks(lines)
    counts = {"passed": 0, "failed": 0, "varies": 0, "compiled": 0}
    replacements: list[tuple[Block, str]] = []
    rel = path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else str(path)
    print(rel)

    for index, block in enumerate(blocks):
        if block.lang not in {"python", "py"} or "no-check" in block.info:
            continue                     # .no-check: code for another Python version (see CLAUDE.md)
        code = "\n".join(block.body) + "\n"
        line_no = block.start + 1
        nxt = blocks[index + 1] if index + 1 < len(blocks) else None
        paired = (
            nxt is not None
            and nxt.is_output
            and all(not line.strip() for line in lines[block.end + 1 : nxt.start])
        )

        if not paired:
            try:
                compile(code, f"{rel}:{line_no}", "exec")
                counts["compiled"] += 1
            except SyntaxError as error:
                counts["failed"] += 1
                print(f"  FAIL  line {line_no}: syntax error: {error}")
            continue

        assert nxt is not None
        actual, returncode = run_example(code)
        expected = normalize(nxt.body)
        if update and actual != expected:
            replacements.append((nxt, actual))
        if nxt.varies:
            counts["varies"] += 1
            if returncode != 0:
                print(f"  WARN  line {line_no}: varies-block exited with code {returncode}")
        elif actual == expected or update:
            counts["passed"] += 1
        else:
            counts["failed"] += 1
            print(f"  FAIL  line {line_no}: output differs")
            diff = difflib.unified_diff(
                expected.splitlines(), actual.splitlines(), "pasted", "actual", lineterm=""
            )
            for diff_line in diff:
                print(f"        {diff_line}")
        if not actual:
            print(f"  WARN  line {line_no}: example printed nothing")

    if replacements:
        for out_block, actual in sorted(replacements, key=lambda item: item[0].start, reverse=True):
            new_body = [f"{out_block.indent}{line}" if line else "" for line in actual.splitlines()]
            lines[out_block.start + 1 : out_block.end] = new_body
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"  updated {len(replacements)} output block(s)")
    return counts


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("pages", nargs="*", type=Path, help="Markdown files to check (default: all of docs/)")
    parser.add_argument("--update", action="store_true", help="write the real output into Output blocks")
    args = parser.parse_args()

    pages = [page.resolve() for page in args.pages] or sorted(DOCS.rglob("*.md"))
    totals = {"passed": 0, "failed": 0, "varies": 0, "compiled": 0}
    for page in pages:
        for key, value in check_file(page, args.update).items():
            totals[key] += value

    print(
        f"\nPython {sys.version.split()[0]}: {totals['passed']} passed, {totals['failed']} failed, "
        f"{totals['varies']} run only (varies), {totals['compiled']} syntax-checked only"
    )
    return 1 if totals["failed"] else 0


if __name__ == "__main__":
    sys.exit(main())
