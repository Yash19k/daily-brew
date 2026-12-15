# AI logs

The AI conversations behind this project. Times are UTC (India is UTC+5:30).

## Planning and prototype

| File | What it is |
| --- | --- |
| [00](00-planning-excerpt.md) | Verbatim excerpts from the ChatGPT planning conversation: the change of scope from B + C to A + B |
| [01](01-chatgpt-architecture-review.md) | The ChatGPT architecture review |
| [02](02-codex-3d-prototype-chat-log.md) | The Codex chat that produced the 3D storefront prototype |

## Claude Code sessions

Exported on 2026-12-15 from the local Claude Code transcripts, one file per session, in start order. These are all the local sessions that mention Daily Brew.

| File | Started → last message (UTC) | First request |
| --- | --- | --- |
| [03](03-claude-code-2026-12-14-e945f89d.md) | 2026-12-14 07:53 → 07:53 | Move the kit and architecture files from Downloads into the project folder |
| [04](04-claude-code-2026-12-14-b5571a70.md) | 2026-12-14 07:54 → 07:55 | Bring the ready-to-start ZIP here and extract it |
| [05](05-claude-code-2026-12-14-05372cbe.md) | 2026-12-14 08:02 → 11:00 | The kickoff: Phases 1 and 2 and the Phase 2 closeout |
| [06](06-claude-code-2026-12-14-f4d65bb9.md) | 2026-12-14 10:25 → 11:00 | The session handoff before Phase 3 |
| [07](07-claude-code-2026-12-14-044c2713.md) | 2026-12-14 10:25 → 10:27 | "Give a summary of what has been done till now" |
| [08](08-claude-code-2026-12-14-107070d4.md) | 2026-12-14 11:04 → 17:00 | Phase 3, the storefront, then Phase 4 and the live runs |
| [09](09-claude-code-2026-12-14-8558c98e.md) | 2026-12-14 17:10 → 19:58 | The optional chat widget |
| [10](10-claude-code-2026-12-14-133a7559.md) | 2026-12-14 17:12 → 17:30 | A read-only audit before submission |
| [11](11-claude-code-2026-12-14-a7b262d0.md) | 2026-12-14 18:05 → 18:08 | What an AWS deployment would need and cost (nothing was deployed) |
| [12](12-claude-code-2026-12-14-2b9d5541.md) | 2026-12-14 19:56 → 2026-12-15 | "whats left": AI_NOTES.md, the final documentation pass and this export |
| [13](13-claude-code-2026-12-14-110240e0.md) | 2026-12-14 20:24 → 2026-12-15 | The Daily Brew brand film |
| [14](14-claude-code-2026-12-15-71cc25ac.md) | 2026-12-15 04:08 → 2026-12-15 | Adding the brand film to the README and the website |

Sessions 12 to 14 were still running when they were exported, so they stop at the export. Sessions 11 and 13 ran from the home folder rather than the project folder.

### What the export keeps

- **Kept in full.** Every message from the owner, and every reply from Claude.
- **Kept, shortened.** Each tool call and its result, folded under "Tool call" and "Tool result". A value or result longer than 1,200 characters is cut, and the cut is marked `[… N more characters omitted]`. This happened 801 times, mostly to file contents and test output.
- **Left out.**
  - The system context that Claude Code adds to each request: project instructions, memory and environment details.
  - File attachments and request metadata.
  - Claude's internal reasoning (1,284 thinking blocks).
  - 93 images, mostly screenshots. Each is marked `[image omitted]`; the reviewed screenshots are in `evidence/`.
  - The transcripts of subagents. Each session shows the brief given to a subagent and the report it sent back.

### Redactions

Every redaction is marked in place.

| Marker | What it replaced | Count |
| --- | --- | ---: |
| `<HOME>` | The local home folder path | 725 |
| `<user>` | The local Windows user name | 275 |
| `[REDACTED: email address]` | Email addresses, except reserved test domains such as `example.com` | 35 |
| `[REDACTED: api key]`, `[REDACTED: secret value]` | Key-shaped strings and the values of `*_API_KEY=` | 24 + 24 |
| `[REDACTED: email fragment]` | Parts of the owner's email addresses inside earlier secret-scan commands | 22 |
| `[REDACTED: phone-like number]` | 10-digit mobile-number shapes | 4 |
| `[REDACTED: id number]` | A personal ID number | 10 |

Every key-shaped string was checked before redaction: all were the repository's labelled fake test keys (such as `sk-test-…` and `AIzaSY…000`) or false positives. No real API key appears in these sessions. In session 08, Claude wrote a blank `.env` template for the owner to fill in. Its key and no-billing fields were empty, and no session shows the filled file.

The exports were converted mechanically and then scanned for keys, tokens, email addresses, home paths and the employer's PDF. Nothing was rewritten or summarised, apart from the shortened tool output and the removals listed above.
