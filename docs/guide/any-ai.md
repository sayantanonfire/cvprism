# Your evidence ledger, with any AI

The CV is one view of something more valuable: your **evidence ledger**. It's a dated, deduplicated record of what you built, learned and achieved on every computer you use. cvprism keeps it in plain files you own, so any AI can use it: Claude, Gemini, Codex, ChatGPT, or a model running on your own machine.

## What's stored, and how small it is

| File | What it holds | Format |
| --- | --- | --- |
| `cards.jsonl` | Every piece of evidence, one compact line each: what, skills, depth, result, project, proof, **when the work happened** and when it was recorded | JSON Lines |
| `registry.json` | Every skill: depth milestones over time (`hist`), months of evidence, recorded uses | JSON |
| `usage.json` | How often each skill was used, per month, across all your computers (even when no new card was needed) | JSON |
| `profile.yaml` | Positions, education, publications, projects (yours to edit) | YAML |

A card is about **350 bytes**. Five a week for six years is about **half a megabyte**.

## Give your context to any AI

```bash
cvprism context --max-tokens 4000 --out my-context.md          # everything that fits, oldest first
cvprism context --jd posting.txt --max-tokens 3000 --out ctx.md  # focused on one job posting
cvprism context --role academic --since 2022 --format json      # structured, for tools
```

The output starts with a short "how to use" note for the AI (use only these facts, cite card ids), then:

- **Skill growth:** one line per skill, e.g. `HEC-RAS: L3 2024-06 → L4 2025-11 · 2 card(s) · evidence in 2 month(s)`.
- **Timeline:** one line per piece of evidence, oldest first, e.g.
  `2025-09 | L3 | mcp-server-development | [LLM copilot…] Built a Model Context Protocol server… | public github.com/you/repo/commit/9fceb02 | c_52eab9…`

It always fits the token budget you set. When there's more evidence than fits, the most relevant lines (for the role or job posting) are kept, and the rest are summarised in Skill growth. Paste the file into any chat, or attach it.

## Let AI assistants read the ledger directly (MCP)

`cvprism mcp` is a [Model Context Protocol](https://modelcontextprotocol.io) server. Any MCP-capable assistant can then search your evidence, read your timeline and build CVs.

| Assistant | How to add it |
| --- | --- |
| Claude Code | `claude mcp add cvprism -- cvprism mcp` |
| Codex CLI | in `~/.codex/config.toml`: `[mcp_servers.cvprism]` with `command = "cvprism"` and `args = ["mcp"]` |
| Gemini CLI | in `~/.gemini/settings.json`: `"mcpServers": {"cvprism": {"command": "cvprism", "args": ["mcp"]}}` |

Tools offered: `get_context`, `search_evidence`, `skill_history`, `timeline`, `build_cv`. (Configuration formats are each tool's own; check its docs if they change.)

## Choose the AI cvprism itself uses

cvprism uses an AI to turn work sessions into evidence and to polish CV wording. Choose one:

```bash
cvprism ai use claude                                  # default: Claude Code CLI
cvprism ai use gemini --model <gemini-model>           # key from $GEMINI_API_KEY
cvprism ai use openai --model <model>                  # key from $OPENAI_API_KEY
cvprism ai use ollama --model llama3.1                 # fully local, no key, nothing leaves your computer
cvprism ai use command --command "gemini"              # any CLI that reads a prompt and prints JSON
cvprism ai status
```

API keys are read from environment variables and **never written to disk** by cvprism. Whichever AI you choose, the honesty rules are enforced by code, not by the AI: no number without evidence, every line cites its cards.

!!! note "Tested here"
    The Claude, OpenAI-compatible (which covers OpenAI, Gemini, Ollama, LM Studio and OpenRouter) and generic command backends are covered by automated tests. Exact flags for third-party CLIs such as Gemini CLI or Codex CLI as a `command` backend may change; any command that reads the prompt on stdin and prints a JSON object works.

## See your growth

```bash
cvprism timeline                 # year by year
cvprism timeline --skill hec-ras # one skill's depth milestones and every supporting card
```

When you log something you did earlier, record when it happened: `cvprism log "…" --when 2021-06`. LinkedIn imports record each position's start date automatically.

## Take your data anywhere

```bash
cvprism export --format json --out cvprism-backup.json        # everything: profile, cards, registry, usage, links
cvprism export --format jsonresume --out resume.json          # the JSON Resume open standard, readable by other tools
```
