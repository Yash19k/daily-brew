---
name: brew-plan
description: Review Daily Brew scope and architecture before an implementation phase.
disable-model-invocation: true
---

Read CLAUDE.md and docs/ARCHITECTURE.md. Inspect the tree and diff without editing. Reconcile A1–A3, B1–B4 and S1 with current files. State what is supplied, what has been built and what is still a proposal. Identify the smallest first change and exact verification. Check shared facts, promotion ownership, baseline isolation and the 14-hour timebox. Challenge one unnecessary dependency if present. Return an ordered checklist with file names and exit criteria. Do not implement in this review. Read DECISIONS.md: flag any planned change that contradicts an Accepted entry without a superseding entry, and list the open decisions that block the phase.
