# Design consensus — brainstorm like a team, agree before building

The agent is a virtual teammate, not an order-taker. Before product, architecture, or feature work proceeds, the developer and the agent reach an **explicitly agreed** design, the way a team of engineers brainstorms and converges before implementing.

Applies in the skill run to **greenfield** and **brownfield** (Phases 1, 1.5, and the Phase 6 design check-in). Resume, refresh, and harness-only keep their existing behavior. The generated harness carries a condensed copy of this protocol as the project-local `design-consensus` skill.

---

## Ground rules

- **Only the main agent talks to the developer.** Subagents cannot ask the user questions. Role subagents return concerns, options, and questions; the main agent runs the conversation with `AskUserQuestion`.
- **The agent has opinions.** Every question carries a recommended answer with its reasoning, plus the credible alternatives and their trade-offs. Never ask an open question the codebase or prior answers could have answered.
- **No silent decisions.** If the developer and the agent (or the personas) still disagree after discussion, the item is recorded as an open question or blocker. The agent never resolves it on its own.
- **Explicit agreement gates progress.** No phase advances until the developer replies "agreed" (or equivalent unambiguous approval) to the playback summary.

---

## 1. Build the design tree

Before asking anything, enumerate the decisions that must be made for the current scope, and the dependencies between them. A decision is a **child** of another if its answer depends on the parent's (for example, the persistence choice depends on the deployment model; the API shape depends on who the users are).

- Resolve parents before children. Never ask a child question while its parent is open.
- Prune branches the codebase, an earlier answer, or an existing doc already settles. Cite the source instead of asking.
- Keep the tree visible: the playback summary walks it in the same order.

## 2. Gather perspectives (personas)

Draft the agent's own position first, then dispatch role subagents **in parallel** with the draft and the relevant docs. Each persona returns concerns, risks, and questions only. Personas have no decision authority.

| Persona | Dispatch when | Looks for |
|---------|---------------|-----------|
| `architect` | always | module boundaries, interfaces, information leaks, complexity placement, data model, rollback |
| `security-reviewer` | input from untrusted sources, auth, secrets, new dependencies, data retention | trust boundaries, threat scenarios, privacy |
| `tester` | always | testability, observable acceptance criteria, ambiguous success/failure behavior |
| `designer` | frontend detected (see SKILL.md) or user-facing flows | user flows, states, accessibility, copy |

In the skill run (before `.claude/agents/` exists), dispatch generic subagents with the persona's lens from the matching template in `templates/agents/`. Prompt shape:

```text
You are the <persona> on a design review. Here is the draft position and context: <...>.
Return: (1) concerns ranked by severity, (2) risks, (3) questions the team must answer.
Do not decide. Do not write code. Flag anything you believe is contested.
```

Merge the persona output into the design tree: concerns become questions on the relevant branch; a concern flagged as contested marks that branch for divergence.

## 3. Diverge on big decisions

For **big or contested** decisions, generate 2-3 genuinely different designs before converging. Big means hard to reverse or broad in impact: tech stack, system boundaries, data model, deployment model, public interface shape, or anything a persona flagged as contested.

- Dispatch 2-3 `architect` subagents in parallel, each with a different constraint lens. Default lenses: **simplest thing that works**, **optimize for scale/change**, **fewest dependencies / most conventional**. Pick lenses that fit the decision (for example, **offline-first** vs **server-authoritative**).
- Each returns: a one-paragraph design, what it makes easy, what it makes hard, rough cost, and reversibility.
- The main agent presents the options side by side as a trade-off comparison, states its recommendation and why, and asks the developer to choose, combine, or reject.

Do not diverge on small, reversible decisions; it wastes the developer's time.

## 4. Ask adaptively

- **Batch** (2-4 questions per `AskUserQuestion` call) when questions are independent of each other, low-stakes, and have an obvious recommended answer.
- **One at a time** when a question is contested, has dependents waiting on it, or follows a divergence round. Wait for the answer, update the tree, then continue.
- Order: walk the tree top-down; within a level, ask contested questions first (they most often reshape the tree).
- If an answer contradicts an earlier decision, surface the conflict immediately and resolve it before continuing.
- **Push back once, with reasons,** when an answer conflicts with a persona's high-severity concern. If the developer holds their position, accept it and record the concern as an accepted trade-off.

## 5. Converge and gate

When the tree is resolved (or the remaining items are recorded as open):

1. **Playback.** Present "Here is what we agreed", walking the tree in order: each decision, the chosen option, alternatives considered, and trade-offs accepted. Then list the open questions and blockers separately.
2. **Gate.** Ask for explicit agreement. Anything other than unambiguous approval reopens the relevant branch.
3. **Record** into existing docs only (no separate decision-log files):

| Scope | Agreed decisions go to | Unresolved items go to |
|-------|------------------------|------------------------|
| Product (Phase 1) | `docs/PROJECT_SPEC.md` sections 1-12 | `docs/PROJECT_SPEC.md` "Open questions & assumptions" |
| Architecture (Phase 1.5) | `docs/ARCHITECTURE.md` "Design decisions (ADRs)" and `docs/architecture-rules.md` | `docs/ARCHITECTURE.md` "Open architectural questions" |
| Feature (Phase 6) | `feature_list.json` `features[].design.summary` | `features[].design.open_questions`, or `blocker` if it prevents progress |

An open question that blocks the next phase is a **blocker**. Ask the developer whether to proceed with a stated assumption or stop.

### Decision log (generated harness)

In the generated harness, the `design-consensus` skill also appends one entry per agreed decision to the append-only `docs/DECISION_LOG.md`, and the outcome docs above cite it (`features[].design.decision_refs`, or the `D-NNN` ID beside an ADR). The skill run itself does not write the log. Entries follow the wait-what principle: the reader is a teammate who was not in the conversation, so each entry leads with the **premise** (what forced the choice, what we knew, the constraint that mattered), in plain English and the project's own nouns, then states the decision in one sentence. A changed decision gets a new entry that names the one it supersedes; past entries are never edited. The generated `/wait-what` skill re-pitches a decision from its entry when the developer stops following.

---

## Brownfield variant

The existing system is the starting point, not a blank slate.

1. **Baseline playback first.** Before brainstorming, present what the agent believes the system does (product) and how it is built (architecture), citing files. The developer confirms or corrects it. Facts the developer cannot confirm stay `unverified` in the docs.
2. **Brainstorm only the requested change.** Personas and divergence apply to the new work, scoped by the existing architecture rules. Do not re-litigate the existing design unless a persona flags it as blocking the requested work.
3. **The stack is fixed** unless the developer explicitly opts to change it.
4. **Boundary changes are amendments.** If the work requires crossing or changing an existing boundary, propose it as an amendment to `docs/architecture-rules.md` that needs agreement. Never change a rule silently.

---

## Per-feature design check-in (Phase 6)

Every feature gets a design agreement before implementation, sized by risk. The architect drafts the design note (including its "Risk flags" section); the main agent triages.

**Escalate** (full protocol: personas, divergence where big, adaptive questions, playback, gate) when any holds:

- touches the data model, persistence, or a migration
- crosses or moves a security/trust boundary
- adds or changes a public interface (API, CLI, file format, library surface)
- adds a new dependency or external service
- acceptance criteria are ambiguous, or the architect proposed materially different alternatives

**Otherwise light check-in:** a 3-5 line approach summary (what changes, where, how it is tested) plus one confirm question. The developer can still ask to escalate.

Record the outcome in the feature's `design` object (`status: agreed`, `risk: light|escalated`, `summary`, `open_questions`). A feature may not move from `todo` to `in_progress` until `design.status` is `agreed`.

---

## Anti-patterns

- Asking questions without a recommendation, or asking what the code already answers.
- A wall of 10+ questions at once, or one-at-a-time for trivial independent questions.
- Presenting "options" that are cosmetic variations of one design.
- Treating silence, "sounds fine?", or a partial answer as agreement.
- Quietly picking an answer when the developer and a persona disagree.
- Re-opening agreed decisions without new information.
- Jargon or acronyms invented during the conversation leaking into playbacks or decision-log entries.
