# Learn Python

Clear, practical Python notes for developers: the core language, internals, and the Python used in Gen AI work. Written in Markdown, built with [Zensical](https://zensical.org/), hosted on GitHub Pages.

- 49 topics in 10 parts, each marked High / Medium / Low priority
- Every topic page has the same 9 short sections, from a one-line summary to a 30-second revision
- Every code example has been run, and the real output is shown under it
- Examples use **Python 3.14**

## Run it locally

You need [uv](https://docs.astral.sh/uv/). It installs the right Python and dependencies for you.

```bash
uv sync --all-groups          # install Zensical and the libraries used by examples
uv run zensical serve         # preview at http://localhost:8000 (reloads on save)
uv run zensical build --clean --strict   # build the static site into site/
```

## Check the examples

```bash
uv run python scripts/check_examples.py               # check every page
uv run python scripts/check_examples.py docs/functions/iterators-generators.md
```

The script runs each Python example in a fresh interpreter and compares the result with the `Output` block under it. Add `--update` to write the real output into the page.

```bash
uv run python scripts/check_links.py                  # verify docs.python.org / peps links and #anchors
```

## Project layout

```text
docs/                  site content (one Markdown file per topic)
  index.md             home page: learning paths and topic priorities
  stylesheets/extra.css  the only custom CSS
includes/glossary.md   acronyms shown as hover tooltips on every page
scripts/check_examples.py  runs and verifies all code examples
zensical.toml          site configuration
.github/workflows/docs.yml  builds and deploys to GitHub Pages on push to main
CLAUDE.md              page structure and writing rules
PROGRESS.md            status of every topic
```

## Deploy

Every push to `main` runs the GitHub Actions workflow, which builds the site and publishes it to GitHub Pages. In the repo settings, under **Pages**, set **Source** to **GitHub Actions**.
