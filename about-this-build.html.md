# About this build

This documentation was built on **2026-12-24 09:33 UTC** from commit f893def on branch main, for **farepy 0.1.17** (from pyproject.toml).

#### NOTE
Nothing suggests a mismatch: the tree was clean at the commit above, and the documented version is the one on PyPI.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | f893def2c109d1aea6f9a0b6d979a9983a837cb6 |
| Branch              | main                                     |
| Tags at this commit | 0.1.17                                   |
| Working tree        | clean                                    |
| Remote              | https://github.com/thorwhalen/farepy     |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | thorwhalen/farepy                                                             |
| Run          | 51556169661                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | eacc56eb036b748ed35bcec6b89dd186e20c152b (in the history of the built commit) |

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

Latest release: 0.1.17, the same as the documented version.

## Reproduce

```bash
git clone https://github.com/thorwhalen/farepy && cd farepy
git checkout f893def2c109d1aea6f9a0b6d979a9983a837cb6
pip install "epythet==0.2.32"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
