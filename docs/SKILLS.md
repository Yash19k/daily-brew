# Claude Code skills

## Included in this folder

These four small project skills are original to the kit. No third-party plugin is required. Use them from the extracted root in an interactive Claude Code session. Type /skills to check discovery. /memory shows project instructions. If a command is unavailable, verify .claude/skills/<name>/SKILL.md survived extraction and restart from Daily-Brew. As a fallback, ask Claude to read that exact file and follow it directly.

| Command | When | Output to request |
| --- | --- | --- |
| /brew-plan | Before coding or changing architecture | Scope check, minimum change, affected files and tests |
| /brew-eval | During B | Baseline diff, routing errors, metering and grade audit |
| /brew-ui | During A | Actual browser review, two breakpoints minimum, screenshots when possible |
| /brew-audit | Before recording | Requirement-by-requirement evidence and gaps |

These are guided reviews, not code generators that guarantee quality. The kickoff and phase prompts authorise implementation in small increments. The manual review commands themselves should leave files unchanged. No approval bypasses, hooks or extra services are installed.

## Optional references

1. [Community Karpathy-inspired guidance](https://github.com/multica-ai/andrej-karpathy-skills). This is a community interpretation of Andrej Karpathy’s observations. The root instructions already require small changes, stated assumptions, limited scope and verifiable outcomes. Do not replace CLAUDE.md with the upstream file.
2. [Anthropic frontend-design](https://github.com/anthropics/skills/blob/main/skills/frontend-design/SKILL.md). Use for visual direction before the first layout pass. Ask for one distinctive art direction, then enforce the data and accessibility checks with /brew-ui. It cannot verify the rendered page by itself.

If you want the upstream plugins in addition to the bundled project files, inspect the publisher, current source and scope before installing. These commands run in the Claude Code prompt, *not* PowerShell. Install only what you intend to use. A marketplace plugin can make more than one skill available.

```text
/plugin marketplace add multica-ai/andrej-karpathy-skills
/plugin install andrej-karpathy-skills@karpathy-skills
```

```text
/plugin marketplace add anthropics/skills
/plugin install example-skills@anthropic-agent-skills
```

Use /skills after installation to confirm actual names. The community repository previously used the forrestchang owner name. If a marketplace name changes, check its linked README and continue with the local commands. No remote plugins have been installed or executed as part of this kit.
