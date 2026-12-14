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

## Installed in this working copy (2026-12-14)

Copied project-local into `.claude/skills/` instead of `/plugin install`, which installs user-wide. Sources were read before copying. The installation left CLAUDE.md and the four brew-* skills unchanged. The brew-* skills later gained a DECISIONS.md check (ADR-037). Nothing was installed globally and no package manager was used.

| Folder | Source and commit | Licence | Notes |
| --- | --- | --- | --- |
| karpathy-guidelines | multica-ai/andrej-karpathy-skills `skills/karpathy-guidelines/SKILL.md` @ 2c60614 | MIT (declared in SKILL.md) | Markdown only. Not appended to CLAUDE.md. |
| frontend-design | anthropics/skills `skills/frontend-design/` @ c82f95b | Apache-2.0 (LICENSE.txt) | Markdown only. |
| ui-ux-pro-max | nextlevelbuilder/ui-ux-pro-max-skill `.claude/skills/ui-ux-pro-max/` @ dc79809 | MIT (LICENSE copied from repo root) | 4 MB of CSV data plus standard-library Python search scripts. No network or subprocess calls. Files are written only with `--persist` or `--preview`. |

Run the UI/UX search from the project root by passing the script's path, e.g. `python -I -X utf8 .claude/skills/ui-ux-pro-max/scripts/search.py "touch target size mobile" --domain ux`. Third-party skills are development aids, not part of Brew Buddy.

**Owner decision (2026-12-14).** Keep the three external skills installed locally and do not commit their source. `.gitignore` lists their three exact folders, so the four original brew-* skills stay tracked. To reproduce them, copy the folders above from the listed commits.

### How they contributed

| Skill | Used in | Contribution |
| --- | --- | --- |
| karpathy-guidelines | Phases 1 and 2 | Invoked in Claude Code at the start of Phase 1. Its rules shaped the work: state assumptions, make the smallest change that meets the requirement, touch only what the task needs, and turn each requirement into a check. Examples: `tools/smoke.py`'s argument parsing was cut back to one `--live` flag. Every review finding was fixed with a test that fails without the fix, and checked by mutation testing. |
| frontend-design | Not yet | Reserved for the Phase 3 storefront (Part A). It has not influenced any code so far. |
| ui-ux-pro-max | Not yet | Reserved for Phase 3: mobile layout, touch-target and accessibility lookups. It has not influenced any code so far. |

The four brew-* skills have `disable-model-invocation: true`, so only you can run them. In Phases 1 and 2 their text was used as briefs for the review agents. Running them yourself is part of each owner checkpoint.
