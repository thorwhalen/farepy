# About this build

This documentation was built on **2026-12-23 15:36 UTC** from commit ce51bea on branch main, for **farepy 0.1.14** (from pyproject.toml).

#### NOTE
Nothing suggests a mismatch: the tree was clean at the commit above, and the documented version is the one on PyPI.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | ce51beaa8f82f15f8377ccf60d95d100a3a3e225 |
| Branch              | main                                     |
| Tags at this commit | 0.1.14                                   |
| Working tree        | clean                                    |
| Remote              | https://github.com/thorwhalen/farepy     |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | thorwhalen/farepy                                                             |
| Run          | 51370362829                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | cd0e26d96b010ffe14cad57a8eb5588ac2534609 (in the history of the built commit) |

## Tools

|          |         |
|----------|---------|
| epythet  | 0.2.28  |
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

Latest release: 0.1.14, the same as the documented version.

## Reproduce

```bash
git clone https://github.com/thorwhalen/farepy && cd farepy
git checkout ce51beaa8f82f15f8377ccf60d95d100a3a3e225
pip install "epythet==0.2.28"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
