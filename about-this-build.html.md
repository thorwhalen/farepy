# About this build

This documentation was built on **2026-12-24 09:25 UTC** from commit 491c53a on branch main, for **farepy 0.1.16** (from pyproject.toml).

#### NOTE
Nothing suggests a mismatch: the tree was clean at the commit above, and the documented version is the one on PyPI.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | 491c53ab52405c86e287be9ceba2f11245d38fa3 |
| Branch              | main                                     |
| Tags at this commit | 0.1.16                                   |
| Working tree        | clean                                    |
| Remote              | https://github.com/thorwhalen/farepy     |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | thorwhalen/farepy                                                             |
| Run          | 51554832051                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | 37a73fb3ab01696f2cce83e0d868a189a557b887 (in the history of the built commit) |

## Tools

|          |         |
|----------|---------|
| epythet  | 0.2.32  |
| Sphinx   | 9.1.1   |
| docutils | 0.22.4  |
| Python   | 3.12.16 |

## Configuration as resolved

|               |                             |
|---------------|-----------------------------|
| theme         | auto (Sphinx theme shibuya) |
| accent        | #006d64                     |
| api_generator | autosummary                 |
| ignore        | tests/, scrap/, examples/   |
| agent_outputs | true                        |
| aggregates    | md                          |
| ai_artifacts  | true                        |

## Package on PyPI

Latest release: 0.1.16, the same as the documented version.

## Reproduce

```bash
git clone https://github.com/thorwhalen/farepy && cd farepy
git checkout 491c53ab52405c86e287be9ceba2f11245d38fa3
pip install "epythet==0.2.32"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
