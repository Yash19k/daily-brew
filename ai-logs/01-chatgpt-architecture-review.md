# Daily Brew | ChatGPT architecture review

14 December 2026 · Yash Kshatriya and ChatGPT · Planning and review

This is a manually copied transcript of the preceding review exchange, including visible progress updates. It is not a native session export or a Claude Code implementation log. Message labels were added. Private download links were removed and file names retained. Tool calls, tool output and internal instructions are excluded. The rating and recommendations are ChatGPT's. The deliberately changed fixtures were experiments, not five mistakes in the original data.

Files supplied with the request

- Daily-Brew-Architecture(1).md
- Daily-Brew-Claude-Code-Kit(1).zip
- Daily-Brew-Architecture(1).pdf
- Tech Intern Take-home Assignment(2).pdf

---

## Yash

I had given an assignment which is it in the PDF tech intern task home assignment then I use a chatbd to finalize the plan for me give an architecture give a loop for cloud code to start with and also give a PDF explaining everything and the features and the requirements I will have so what I would like you to do is to be an expert senior level fang engineer designer and a product manager to verify and look into the requirements given in the PDF and what actually has GPT 6.3has produced in the architecture and the requirements and the zipI want you to analyze it. Look at what it has done and also look into mistakes and how can I improve it. What better can I do? Or is it perfect? Is it good? Rate it out of 10 and also do whatever you think is optimum good

## ChatGPT | Progress updates in order

I’ll read the assignment first, then compare it with the architecture, PDF, and Claude Code kit. I’ll score the plan against the actual brief, flag the mistakes that could cost you marks, and prepare corrected materials where they’ll help.

---

The brief confirms that B is mandatory and A is a valid choice. The plan covers both well. I’ll now check whether the starter kit supports what the plan promises, especially the cost comparison, the 15 questions, and the evidence you’ll need for the live interview.

---

I found a matching ZIP in your Downloads folder and confirmed its embedded architecture matches the Markdown there. Its starter check passes. I’ll test what that pass actually guarantees by changing facts and prices in temporary copies, then checking whether the existing validator catches the errors.

---

The original checker passed all five deliberately broken copies, including a 70-day storage claim, a missing medical safeguard, and a ₹450 grading rule for the ₹540 pack. Those errors were test edits I made, not errors in the original content. I’m adding checks for them and tightening two questions whose grading rules ask for more than the wording makes clear.

---

I also ran a small retrieval experiment using the 17-entry knowledge base. On the Hinglish delivery question, the first version ranked address changes above delivery times. Mapping “dispatch” to “ship” moved the delivery policy to first place. I’ll include that reproducible example and keep it separate from any claim about answer quality or cost savings.

---

The revised kit now rejects all five broken copies. Six offline tests pass, including checks for stale product facts, offer expiry, cached-token arithmetic, and incomplete results. I’m updating the Claude Code instructions so it builds on those checks and leaves the live scores and personal AI notes for you to verify.

---

I’m putting the review into a short PDF with the score, findings, and recommended build order. The revised ZIP will include the architecture, prompts, and runnable checks. I’ll also test it from a fresh extraction so the instructions match what you download.

## ChatGPT | Final response

# My verdict — 8.4/10

Yash, I would **keep the existing architecture, improve the evaluation strategy, and then start implementation.**

GPT-6.3 has produced a genuinely good foundation for this assignment. However, there are several weaknesses that an experienced engineering interviewer could identify.

I reviewed all seven pages of the employer's assignment, the 13-page architecture PDF, the Markdown document and all 33 files in the original starter kit. I also ran practical tests against the kit.

## 1. Senior-level assessment

| Area | Rating | Assessment |
|---|---:|---|
| Requirements coverage | 9.5/10 | Nearly complete |
| Software architecture | 9/10 | Simple and maintainable |
| AI engineering | 8.5/10 | Sensible approach with retrieval weaknesses |
| Evaluation methodology | 8/10 | Good foundation, needs stronger evidence |
| UI/UX and product thinking | 8/10 | Clear direction, visual execution unproven |
| Claude Code workflow | 8.5/10 | Well structured |
| Testing and verification | 7/10 | Important gaps discovered |
| **Overall plan** | **8.4/10** | **Strong, with worthwhile improvements** |

This is my assessment of the proposed solution. The completed application still needs to be evaluated.

## 2. Actual mistakes I discovered

### 🔴 The original validation script is too weak

I deliberately introduced five errors into temporary copies of the original kit and ran its validation script.

| Deliberate error | Original checker | Improved checker |
|---|---|---|
| Changed storage duration from 7 to 70 days | Passed ❌ | Rejected ✅ |
| Removed the medical safety instruction | Passed ❌ | Rejected ✅ |
| Changed expected price from ₹540 to ₹450 | Passed ❌ | Rejected ✅ |
| Changed pack volume from 1.2 to 12 litres | Passed ❌ | Rejected ✅ |
| Added a nonexistent product to the offer | Passed ❌ | Rejected ✅ |

The original content was correct. These experiments exposed weaknesses in its verification system.

**I fixed all five in the revised kit.**

### 🔴 Retrieval can select misleading information

I implemented a small offline retrieval experiment using the proposed architecture and 17 knowledge entries.

For the question:

> Order dispatch hone mein aur ghar pahunchne mein kitne din lagte hain?

The initial retrieval ranking was:

1. Address change policy
2. Delivery policy
3. Order reference information

After improving vocabulary normalization, the correct delivery policy ranked first.

I also discovered that a question about pregnancy could retrieve caffeine information. This reinforces why health-related routing must happen before ordinary retrieval.

### 🟠 Some evaluation questions are ambiguous

For example, the original question asks how long cold brew lasts, while the grading criteria require both duration and temperature.

A correct answer could therefore receive an unfair failing grade.

I revised these evaluation criteria before any live measurements.

### 🟠 The project has unnecessary scope

The assignment expects approximately 12–15 hours of work.

I would deprioritize:

- Inline chatbot integration
- Additional AI agents
- Vector databases
- LLM-based grading
- Complex animations
- Admin dashboards
- Production deployment

The employer explicitly values quality, honest measurement and your ability to understand the implementation.

## 3. What will make your submission stand out

### A. One source of product truth

This is the strongest idea in the original architecture.

```mermaid
flowchart TD
    A["Product JSON"] --> B["Flask and Jinja storefront"]
    A --> C["Generated product knowledge"]
    C --> D["Brew Buddy"]
    B --> E["Consistency test"]
    D --> E
    E --> F["Verified product facts"]
```

During the interview, change the Hazelnut price from ₹594 to ₹600 in a temporary fixture.

Demonstrate that:

- The product page updates.
- The assistant's knowledge updates.
- Classic remains unchanged.
- Stale knowledge fails validation.

That is a compelling demonstration of maintainable engineering.

### B. Explain exactly where the money was saved

Most candidates will probably present a basic before-and-after cost table.

I recommend additionally showing:

| Measurement | What it demonstrates |
|---|---|
| Calls avoided | Savings from local responses |
| Input tokens reduced | Retrieval effectiveness |
| Output tokens consumed | Actual generation costs |
| Improved answers | Quality improvements |
| Regressed answers | Honest trade-offs |
| Safety failures | Reliability |

The ability to explain **why the cost decreased** is particularly valuable.

### C. Design around the customer's decision

For the mobile product page, prioritize:

- Distinctive original coffee packaging
- Clear flavour selection
- ₹540 price and ₹600 MRP
- ₹90 per bottle
- ₹60 savings
- Working offer countdown boundaries
- Accessible FAQs
- Serving instructions

Avoid decorative features that make the buying decision harder.

## 4. What I have improved for you

I created an upgraded **Version 2 implementation kit**.

| Component | Original | Revised |
|---|---|---|
| Knowledge entries | 5 | 17 |
| Product knowledge generation | Planned | Implemented |
| Offer eligibility logic | Planned | Implemented |
| Retrieval experiment | Planned | Runnable |
| Cost calculation and reporting | Planned | Implemented |
| Regression tests | Basic checker | Six passing offline tests |
| Evaluation questions | 15 | 15 refined |
| Claude Code instructions | Included | Revised |
| Employer's baseline | Preserved | Preserved |

I verified the revised ZIP from a fresh extraction using two Python versions. All six offline tests passed.

## 5. Download the improved materials

### Detailed engineering and product review

Contains my assessment, mistakes, experimental findings, architecture recommendations and five-minute interview demonstration plan.

Daily-Brew-Review.pdf

### Revised architecture and requirements

Daily-Brew-Architecture-v2.md

### Complete upgraded Claude Code starter kit

**Use this ZIP to begin development.**

Daily-Brew-Claude-Code-Kit-v2.zip

Extract it, open `START-HERE.md`, and follow the revised implementation prompts.

One verification limitation is that the original ZIP attachment failed to transfer directly. I inspected the matching copy in your Downloads folder and confirmed its SHA-256 matched the previous project's output.

## 6. My final recommendation

**Freeze the architecture now.**

You have enough planning. Additional architectural complexity is unlikely to improve this submission.

The revised kit still requires the actual storefront, provider integration, optimized assistant, live benchmark, manual grading and genuine AI session logs. I have deliberately left measured results and personal reflections unfinished because the employer specifically evaluates their authenticity.

Your biggest competitive advantage will be demonstrating that you can direct AI, catch its mistakes, justify engineering decisions and independently verify the results.

That is exactly what this assignment is designed to assess.

---

End of architecture review exchange.
