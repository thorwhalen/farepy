# For AI agents

`farepy` ships artifacts for coding agents alongside its code. This page lists
them, says where each lives in the repository, and points at the
machine-readable copies of this documentation.

## Skills

Skills are folders holding a `SKILL.md` (the [Agent Skills](https://agentskills.io) format): a description that tells an agent when to use it and a body with the procedure. Install one into your agent with `gh skill` (any host: `--agent claude-code`, `copilot`, `cursor`, `codex`, `gemini`), or use the copy bundled in the wheel.

### `farepy-search`

Flight search tooling for the farepy package. Search and compare flight prices across Google Flights, Ryanair, and Kayak from Python. Use this skill when searching for flights, comparing prices across airlines, building flight price tools, batch-searching multiple routes or dates, managing cached flight results, or when the user asks about European flight prices or cheap flights.

Source: [`.claude/skills/farepy-search`](https://github.com/thorwhalen/farepy/tree/HEAD/.claude/skills/farepy-search).

### `farepy-source`

Source adapter tooling for the farepy package. Build new flight source adapters that wrap airline APIs or aggregator endpoints. Use this skill when adding a new airline or aggregator source to farepy, wrapping a flight API, extending farepy’s coverage to a new data provider, or when the user asks about how farepy sources work internally.

Source: [`.claude/skills/farepy-source`](https://github.com/thorwhalen/farepy/tree/HEAD/.claude/skills/farepy-source).

## Machine-readable documentation

This site publishes the same documentation in forms that fit an agent’s context window:

- [`llms.txt`](https://thorwhalen.github.io/farepy/llms.txt): an index of every page with a one-line description ([llms.txt](https://llmstxt.org) format)
- [`farepy.md`](https://thorwhalen.github.io/farepy/farepy.md): the whole documentation as one Markdown file
- `<page>.html.md`: a rendered Markdown twin of every page, advertised from each page’s `<head>` with `<link rel="alternate" type="text/markdown">`
- [`objects.inv`](https://thorwhalen.github.io/farepy/objects.inv): the Sphinx inventory: a symbol-to-URL index (`sphobjinv convert plain objects.inv -`)
