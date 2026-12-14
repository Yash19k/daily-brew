# Phase 4 provider research: a free tier under the ₹0 budget

Researched 2026-12-14, before Phase 4. **This is research, not a decision.** The owner chooses the provider (DECISIONS.md ADR-048). Nothing here was signed up for, keyed or called. No request was sent to any provider.

## Why this exists

The owner set the API budget to ₹0 (ADR-045): no paid calls, no billing, no credits, no automatic paid fallback. The existing OpenAI adapter ([provider.py](../provider.py)) stays in the repository unchanged, but it is a paid API. Phase 4 therefore needs a provider whose free tier can run the paired evaluation:

- 15 frozen questions × 2 arms = 30 requests, plus one smoke request and a few for the demo. That is under 80 requests over a few days.
- Up to about 2,000 input tokens and 220 output tokens per request.
- Both arms use the same provider, model and settings.
- Each response returns its token usage and the model ID.

## Method and confidence

A research agent read the providers' own documentation pages on 2026-12-14. A second, independent fetch re-checked the four facts the recommendation rests on, quoting the pages verbatim. Those facts are marked **(checked twice)**. Everything else was read once through a summarising fetch tool. Re-check those facts on the day, because pricing and free tiers change.

## Findings

| | Google Gemini API, `gemini-3.5-flash-lite` | Groq, `openai/gpt-oss-20b` | Cloudflare Workers AI, `@cf/openai/gpt-oss-20b` | Mistral | GitHub Models |
|---|---|---|---|---|---|
| Free API use | Yes, "Free of charge" on the free tier **(checked twice)** | Free tier exists; card requirement unverified | 10,000 Neurons a day, then requests fail | No: "no API usage" in free mode | Retired 30 July 2026 |
| Can it turn paid by itself? | Paid only through a project with an active billing account; upgrading means linking billing and prepaying at least $5 **(checked twice)** | Spend limits exist only on paid plans | Over the allowance it fails rather than bills | — | — |
| Free quota documented | No. Shown per project in AI Studio | Ambiguous: the table found is for the Developer plan | Yes, in Neurons | — | — |
| Usage and model ID in each response | Native API: `promptTokenCount`, `candidatesTokenCount`, `cachedContentTokenCount`, `thoughtsTokenCount`, `modelVersion` | Responses API: `input_tokens`, `output_tokens`, `cached_tokens`, `reasoning_tokens`, `model` | Unverified | — | — |
| Free-tier data use | "Used to improve our products: Yes", and human reviewers may read input and output; "Do not submit sensitive, confidential, or personal information" **(checked twice)** | No retention by default; logs up to 30 days for abuse | "does not use Customer Content… to train AI models" | — | — |
| OpenAI SDK | Chat Completions only, in beta; no Responses API **(checked twice)** | Responses API supported (beta) | Responses API for gpt-oss, non-streaming | — | — |
| Published price per 1M tokens (input / output) | $0.30 / $2.50, thinking billed as output **(checked twice)** | $0.17 / $0.36 | $0.20 / $0.30 | — | — |
| Reasoning off? | No: "minimal" by default, cannot be turned off | Not documented | Unverified | — | — |
| India | Listed as available; users must be 18+ | Unverified | Unverified | — | — |

Sources (all loaded on 2026-12-14): aistudio.google.com/docs/pricing, /docs/terms, /docs/billing, /docs/openai, /docs/rate-limits, /docs/available-regions, /docs/models, /docs/deprecations, /docs/thinking, /api-reference/generate-content; console.groq.com/docs/rate-limits, /docs/models, /docs/your-data, /docs/responses-api, /docs/billing-faqs, /docs/deprecations, /docs/reasoning, /docs/spend-limits; developers.cloudflare.com/workers-ai/platform/pricing/, /configuration/open-ai-compatibility/, /platform/data-usage/; docs.mistral.ai/deployment/laplateforme/tier/; docs.github.com (GitHub Models retirement). groq.com/services-agreement returned 404.

## Provisional recommendation

The research agent recommends **Gemini `gemini-3.5-flash-lite` through the native `generateContent` API**. Groq or Cloudflare `gpt-oss-20b` through the Responses API is the fallback if privacy matters more. The reasons for Gemini:

- It is explicitly free, and it cannot become paid without a linked billing account and a prepayment.
- It has the best-documented per-request usage, including thinking tokens and `modelVersion`.
- It is a stable model with no announced shutdown, and it is available in India.

Risks and costs the owner should weigh:

1. **Privacy.** Free-tier input may be read by human reviewers and used to improve Google's products. The frozen questions and the KB are fictional and contain no personal data, so the paired run is acceptable. A live demo with real customer messages is not. Redaction (ADR-028, ADR-042) reduces this risk but does not remove it, and the baseline arm sends questions unredacted.
2. **Code change.** The adapter must change. Gemini's OpenAI layer has no Responses API, so either `provider.py` gains a second adapter or a new module is written. The OpenAI adapter stays (owner instruction). Both arms already share `baseline.call_llm`, so they switch together.
3. **Reasoning tokens.** Thinking cannot be switched off, and it is billed as output. Whether it counts against the 220-token output cap is unverified. Truncated answers must be kept and flagged, as the evaluator already does.
4. **Quota.** The free quota is not published. Check it in AI Studio before the run, and keep the run serial.
5. **Settings.** Gemini ignores `temperature` on its newest models. Record the settings actually sent.

## Cost reporting under ₹0

Report two separate numbers, never combined:

- **Actual expenditure.** Expected ₹0. Confirm it on the AI Studio usage page and in Cloud Billing after the run.
- **Theoretical published-price cost.** Measured tokens × the paid-tier list price × a dated FX rate, with the formula in docs/MEASUREMENT.md, extended for thinking tokens as output. As a planning figure only: 30 requests × 2,050 input tokens × $0.30/M plus 30 × 220 output tokens × $2.50/M ≈ $0.035. That is not a measurement.

## What the owner must check personally on the day

1. The API key's Google Cloud project has **no linked billing account**. Never click "Set up billing" or "Upgrade".
2. The AI Studio rate-limit page shows a non-zero free-tier quota for the chosen model.
3. The Google account is not a Workspace enterprise account and has no active Cloud Billing account attached to the project. Under the terms, either can make the service paid.
4. One smoke request returns the model version and usage fields, and the answer is not truncated.
5. After the run, both usage and billing show ₹0.
