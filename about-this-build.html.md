# About this build

This documentation was built on **2026-12-23 11:02 UTC** from commit 07f0efd on branch main, for **farepy 0.1.12** (from pyproject.toml).

#### WARNING
The documentation and the package may be misaligned:

- The documented version (0.1.12) is ahead of the latest release on PyPI (0.1.11): these docs describe unreleased code.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | 07f0efd471330b86513df03764483143fcedf41b |
| Branch              | main                                     |
| Tags at this commit | 0.1.12                                   |
| Working tree        | clean                                    |
| Remote              | https://github.com/thorwhalen/farepy     |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | thorwhalen/farepy                                                             |
| Run          | 51315640756                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | f06f888f0978d2ac13cfd3661083eb888022b78e (in the history of the built commit) |

## Tools

|          |         |
|----------|---------|
| epythet  | 0.2.26  |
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

Latest release: 0.1.11, older than the documented version (0.1.12).

## Reproduce

```bash
git clone https://github.com/thorwhalen/farepy && cd farepy
git checkout 07f0efd471330b86513df03764483143fcedf41b
pip install "epythet==0.2.26"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
