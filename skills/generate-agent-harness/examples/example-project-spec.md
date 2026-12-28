# Project Specification — project-06

**Last updated:** 2026-07-24T14:00:00Z

## 1. Problem & desired outcome

A user with a folder of notes wants to ask natural-language questions and get answers grounded in their own documents, with citations they can trust — fully local, no cloud upload.

## 2. Primary users & journeys

A knowledge worker managing personal `.txt`/`.md` notes.

- **Journey A:** import notes → index them → ask a question → receive an answer with citations and a confidence score.

## 3. Scope

### In scope
- Local import of `.txt`/`.md`, chunking, keyword retrieval, grounded Q&A, feedback, clean-state reset.

### Explicit non-goals
- No cloud sync or multi-user support.
- No embedding/semantic search in this delivery (see F-007, deferred).
- No document formats beyond plain text/markdown.

## 4. Functional requirements

| ID | Requirement | Feature |
|----|-------------|---------|
| FR-1 | Import and list text documents with metadata | F-002 |
| FR-2 | Chunk documents at paragraph boundaries | F-003 |
| FR-3 | Answer questions with citations + confidence | F-004 |
| FR-4 | Reset all local data | F-006 |

## 5. Acceptance criteria

| ID | Given / When / Then | Success signal | Failure signal |
|----|---------------------|----------------|----------------|
| AC-002 | valid .md imported | appears in list with correct size | not listed / wrong size |
| AC-003 | file > 10MB imported | rejected with error, no partial state | partial import |
| AC-006 | question with no supporting chunk | confidence < 0.4, no citation | fabricated citation |

## 6. Interfaces

Electron desktop UI (renderer) ↔ main process via typed IPC channels declared in `src/shared/types.ts`.

## 7. Data model, persistence, migrations, retention

- Entities: Document, Chunk, QaEntry, FeedbackEntry.
- Stored as JSON files under the app data directory.
- No migrations yet (v1 on-disk shape). Reset deletes and recreates the data directory.

## 8. Performance, scale, availability, resources

- **Performance:** query latency < 1s on a corpus of a few hundred chunks.
- **Scale:** single user, hundreds of documents.

## 9. Security, privacy, compliance, trust boundaries

All data stays local. Trust boundary at the IPC layer (renderer is untrusted, main validates). See SECURITY.md.

## 10. Accessibility & supported environments

- Keyboard-navigable chat and controls; visible focus states.
- macOS/Windows/Linux via Electron.

## 11. Technology constraints & permitted dependencies

- **Stack:** TypeScript, Electron, React.
- No network/telemetry dependencies permitted (local-only guarantee).

## 12. Packaging, deployment, rollout, rollback

- **Deployment:** packaged desktop app; user installs locally. No server. Rollback = reinstall prior version.

---

## Open questions & assumptions

| Kind | Statement | Owner | Status |
|------|-----------|-------|--------|
| open-question | Should feedback stay local-only or sync to a backend? Blocks F-005. | user | awaiting answer |
| assumption | Keyword retrieval is acceptable for v1; semantic search deferred to F-007. | team | unconfirmed |
| assumption | 10MB per-file import cap is sufficient for target notes. | team | unconfirmed |
