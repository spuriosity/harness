# Harness Engineering: Best Practices for AI Agent-Driven Development

> Synthesised from four foundational articles:
> - [Harness Design for Long-Running Apps](https://www.anthropic.com/engineering/harness-design-long-running-apps) — Anthropic
> - [Effective Harnesses for Long-Running Agents](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents) — Anthropic
> - [Harness Engineering: Leveraging Codex in an Agent-First World](https://openai.com/index/harness-engineering/) — OpenAI
> - [Ralph Wiggum as a Software Engineer](https://ghuntley.com/ralph/) — Geoffrey Huntley

---

## What Is a Harness?

A **harness** is everything surrounding an AI agent except the model itself: the scaffolding, feedback loops, architectural constraints, documentation, and verification systems that guide an agent toward producing reliable, maintainable software. The engineer's primary job shifts from writing code to designing the environment in which agents operate.

Martin Fowler's framing (synthesising the OpenAI article) distills it into two control types:

- **Feedforward controls (guides)** steer the agent *before* action — specifications, coding conventions, bootstrap scripts, architectural constraints.
- **Feedback controls (sensors)** observe *after* action and enable self-correction — tests, linters, type checkers, AI-powered code review.

---

## 1. Separate Generation from Evaluation

All four sources converge on this principle. An agent that generates code cannot reliably judge its own output — **self-evaluation bias** causes agents to consistently praise their own work, even mediocre results.

### The Generator-Evaluator Pattern
Inspired by **Generative Adversarial Networks (GANs)**, Anthropic's approach divorces creation from judgment:

- A **generator** agent implements features.
- An **evaluator** agent tests the output against explicit criteria, providing actionable feedback.
- The loop iterates until quality thresholds are met.

The evaluator can be tuned toward skepticism far more easily than a generator can be trained to self-criticise. For subjective domains (e.g. UI design), encoding principles into **concrete, scoreable criteria** transforms vague aesthetic judgments into tractable evaluation problems.

OpenAI generalises this into **agent-to-agent review loops**: Codex reviews its own changes, requests additional agent reviews, and iterates until the review passes. Humans are escalated only for genuine judgment calls — novel architecture, security, product direction.

### Practical Criteria Example (Anthropic)
For frontend evaluation, Anthropic used four axes:
1. **Design quality** — coherent aesthetic identity across all visual elements
2. **Originality** — intentional choices vs. generic templates
3. **Craft** — typography, spacing, colour harmony
4. **Functionality** — usability independent of visual appeal

---

## 2. Multi-Agent Architecture

Complex tasks benefit from **role specialisation** rather than monolithic agents.

### Anthropic's Three-Agent System
| Role | Responsibility |
|------|---------------|
| **Planner** | Expands brief prompts into detailed product specs. Deliberately high-level to avoid cascading technical errors. |
| **Generator** | Implements features iteratively. Self-evaluates before QA handoff. Negotiates sprint contracts with the evaluator before coding. |
| **Evaluator** | Executes user workflows via Playwright — testing UI, APIs, and database state against agreed criteria. |

### Huntley's Scheduler Model
The main agent functions as a **scheduler**, spawning parallel subagents for expensive operations (testing, code search) while the primary loop handles sequenced implementation. File system searches scale horizontally across hundreds of subagents; compilation and testing remain serialised to prevent destructive interference.

### OpenAI's Delegation Framework
- **Delegate**: mechanical, repetitive, well-scoped work
- **Review**: engineers assess design, performance, security, alignment
- **Own**: strategic decisions, novel problems, deep domain reasoning, final accountability

---

## 3. Context Window Management

**Context degradation** is the most consistent failure mode across all sources. As context windows fill, agents lose coherence, hallucinate completions, and exhibit "context anxiety" — prematurely wrapping up work near perceived limits.

### Strategies

| Strategy | Source | Detail |
|----------|--------|--------|
| **One task per loop** | Huntley | Each iteration receives exactly one objective. This preserves context window efficiency and prevents sprawl. |
| **Deterministic stack allocation** | Huntley | Every loop receives identical foundational materials (specs, fix plans, standards) as a stable scaffold. |
| **Context as scarce resource** | OpenAI | "Give Codex a map, not a 1,000-page instruction manual." A giant instruction file crowds out the task, the code, and the relevant docs. |
| **Progress files + git history** | Anthropic | `claude-progress.txt` maintains execution history across sessions. Git commits with descriptive messages allow reverting bad changes. |
| **Context resets between sessions** | Anthropic | Each new session begins with a startup checklist: verify directory, review git logs, read feature requirements, run init scripts, test before implementing. |
| **Offload expensive operations** | Huntley | Spawn subagents for code search, testing, and analysis rather than consuming the primary context window. |

---

## 4. Specification-Driven Development

Every source emphasises that **underspecified intent** is the primary bottleneck, not model capability.

### Feature Lists as Ground Truth
Expand initial requirements into **granular, testable behaviours** (Anthropic recommends 200+ items for complex projects). Store as JSON — models preserve structured formats better than prose Markdown. Mark all items as initially "failing" to guide agents toward complete implementation.

### Documentation as Infrastructure (OpenAI)
Cross-linked design documents, architecture specs, and execution plans serve as the **authoritative source**. These are not reference material — they are mechanically enforced via linters and CI validation, ensuring agents operate within documented boundaries.

### Specification Files (Huntley)
Before coding begins, formalise requirements into **one specification per file**. These become permanent context allocations that prevent drift. Engage the model in extended dialogue about requirements *before* formalising — the spec conversation itself surfaces edge cases.

---

## 5. Architectural Constraints as Machine-Readable Artifacts

Agents lack the internalised conventions that human developers absorb through experience. Harnesses must **externalise** these conventions into enforceable rules.

### Layered Architecture Enforcement (OpenAI)
OpenAI enforces structured dependency layers:

```
Types → Config → Repo → Service → Runtime → UI
```

Mechanical rules and structural tests prevent layer violations. Agents cannot import from layers above their own.

### Harnessability (Fowler/OpenAI)
Not all codebases are equally amenable to harnesses. **Ambient affordances** — structural properties that make environments legible to agents — include:
- **Strong typing** enabling type-checking as a feedback sensor
- **Clear module boundaries** supporting architectural rules
- **Frameworks** abstracting implementation details agents don't need
- **Ashby's Law applied**: committing to defined topologies reduces the variety space, making comprehensive harnesses achievable

Greenfield projects should embed harnessability from inception through technology and architecture choices.

---

## 6. Testing and Verification

### End-to-End Over Unit Tests
Anthropic found that explicit prompting for **browser automation testing** (Playwright, Puppeteer) dramatically improves bug detection compared to unit tests or curl commands alone. The evaluator agent should interact with live applications — navigating, clicking, screenshotting — before scoring.

### Tests as Knowledge Capture (Huntley)
Embed explanatory documentation *within* test definitions explaining **why** each test matters and what it validates. Future loop iterations lack the reasoning context of the iteration that wrote the test. Capturing rationale in-code maintains consistency across sessions.

### Quality Distribution Across the Lifecycle (Fowler)
- **Pre-integration**: fast linters, basic test suites, foundational code review
- **Post-integration pipeline**: expensive analyses — mutation testing, comprehensive reviews
- **Continuous monitoring**: drift detection and runtime feedback outside the change cycle

### The Backpressure Principle (Huntley)
Generation is cheap; **validation is the bottleneck**. The wheel's rotation speed matters more than absolute correctness on any single iteration. Design the harness so that testing, static analysis, and compilation apply continuous backpressure against generated code.

---

## 7. Session and State Management

Long-running tasks span multiple context windows. Each new session begins with no memory of prior work — like shift workers with amnesia.

### The Initialiser Pattern (Anthropic)
1. **First session** uses specialised prompting to establish infrastructure:
   - `init.sh` script — automates environment setup and server startup
   - `claude-progress.txt` — maintains execution history
   - Initial git commit documenting baseline
2. **Subsequent sessions** follow incremental patterns:
   - Process one feature at a time
   - Verify progress before declaring completion
   - Commit changes with descriptive messages
   - Update progress documentation

### The Fix Plan (Huntley)
Maintain a `@fix_plan.md` as a **priority-ordered, searchable task document**. Periodically regenerate it entirely using dedicated planning prompts. When the agent diverges significantly, **delete and rebuild** the plan rather than attempting incremental fixes.

### Session Startup Checklist
Every agent session should begin with:
1. Verify working directory
2. Review git logs and progress files
3. Read feature requirements / fix plan
4. Run init scripts to start services
5. Execute basic functionality tests *before* implementing new features

---

## 8. Continuous Harness Evolution

A harness is not a one-time configuration. It is an **ongoing engineering practice** that must evolve with model capabilities.

### Remove Load-Bearing Scaffolding as Models Improve (Anthropic)
Anthropic's initial experiments with Opus 4.5 required aggressive scaffolding — sprint decomposition, context resets, per-sprint evaluation. When Opus 4.6 arrived with improved planning and long-context abilities, they methodically removed overhead:
- Eliminated sprint boundaries; the generator handled 2+ hour runs coherently
- Shifted evaluator from per-sprint to end-of-run passes for simpler tasks

**Design principle**: treat every harness component as encoding an assumption about model limitations. Stress-test those assumptions as capabilities improve. Prefer the simplest working solution.

### The Steering Loop (Fowler)
When issues recur:
1. Identify patterns in agent failures
2. Improve feedforward controls to prevent the failure class
3. Enhance feedback sensors for detection
4. Use agents themselves to build custom controls and analysis tools

### Tuning as Guitar Tuning (Huntley)
When the agent produces incorrect output, the response is not to blame the tool but to **iteratively refine the prompt**. Each failure mode receives explicit corrective signposting in the specification or fix plan. "Tuning a guitar" — small adjustments converging on correct behaviour.

---

## 9. The Human Role

All four sources agree: harness engineering **amplifies** engineering capacity rather than replacing engineering judgment.

### What Humans Own
- **Architectural decisions** and novel design problems
- **Security-sensitive changes** and production deployment authority
- **Quality strategy** — deciding what to test and what "good" means
- **Harness design itself** — the meta-problem of designing the agent's environment
- **Failure triage** — knowing when to recover vs. reset

### What Agents Handle
- Mechanical, repetitive implementation within specified boundaries
- Code review loops (agent-to-agent, with human escalation)
- Test generation and execution
- Documentation generation and maintenance
- Bug reproduction and initial diagnosis
- Observability infrastructure

### The Expertise Requirement (Huntley)
Claims that tools eliminate engineering expertise misrepresent the technique. Senior engineers provide essential direction. The agent is "deterministically flawed in an indeterminate world" — human judgment determines when to intervene, what to specify, and when to delete and restart.

---

## 10. Economics and Cost-Benefit

Anthropic's data provides a concrete comparison:

| Approach | Cost | Time | Outcome |
|----------|------|------|---------|
| Single agent, no harness | $9 | 20 min | Non-functional game |
| Full multi-agent harness | $200 | 6 hours | Playable application with physics, UI workflows, editors |

The harness investment is substantial but the output quality is categorically different. OpenAI estimates their harness-driven approach built a million-line system in roughly **1/10th** the time of manual coding.

---

## Quick-Reference Checklist

```
Harness Design Checklist
========================

[ ] Specifications formalised into structured, granular, testable items
[ ] Generator and evaluator roles separated (no self-evaluation)
[ ] Architectural constraints encoded as machine-readable rules
[ ] CI/linter enforcement of documentation and layer boundaries
[ ] End-to-end browser automation testing (not just unit tests)
[ ] Progress tracking via git commits + progress files
[ ] Session startup checklist defined and tested
[ ] Context budget managed — one task per loop, subagents for search/test
[ ] Fix plan or feature list maintained as priority-ordered task document
[ ] Harness components tagged with the model assumptions they encode
[ ] Human escalation paths defined for architecture, security, product
[ ] Failure patterns fed back into improved feedforward controls
```

---

## Sources

- Rajasekaran, P. (2025). *Harness Design for Long-Running Application Development*. Anthropic Engineering.
- Anthropic. (2025). *Effective Harnesses for Long-Running Agents*. Anthropic Engineering.
- OpenAI. (2026). *Harness Engineering: Leveraging Codex in an Agent-First World*. OpenAI Blog.
- OpenAI. (2026). *Building an AI-Native Engineering Team*. OpenAI Developers.
- Huntley, G. (2025). *Ralph Wiggum as a Software Engineer*. ghuntley.com.
- Fowler, M. (2026). *Harness Engineering*. martinfowler.com.
