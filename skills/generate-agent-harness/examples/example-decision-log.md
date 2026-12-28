# Decision log — project-06

> How each design decision was arrived at, written for a teammate who was not in the conversation.
> **Append-only.** Never edit or delete a past entry. To change a decision, append a new entry that names the one it supersedes.

## Entries

## D-001 — Desktop app built on Electron

- **Date:** 2026-07-24
- **Scope:** architecture (feature F-001)
- **Premise:** The app must read documents from the user's own disk and work without a network connection. A plain web app cannot read local folders freely, so we needed a desktop shell. The team already writes Node and TypeScript every day, and nobody knows Rust.
- **Decision:** Build on Electron with the main process, preload script, and renderer kept separate, and context isolation turned on.
- **Supersedes:** none
- **Recorded in:** `docs/ARCHITECTURE.md` → Design decisions; `feature_list.json` → F-001

## D-002 — Documents are read in the main process, not the renderer

- **Date:** 2026-07-24
- **Scope:** feature F-002
- **Premise:** Importing means opening files the user picks. The renderer shows untrusted text, so giving it file access would let a bad document reach the disk. The security reviewer raised this; the developer agreed it outweighed the extra plumbing.
- **Decision:** The renderer asks the main process to import a file; the main process checks the size limit before reading, so oversized files never load.
- **Supersedes:** none
- **Recorded in:** `feature_list.json` → F-002

## D-003 — Chunks follow paragraph boundaries

- **Date:** 2026-07-24
- **Scope:** feature F-003
- **Premise:** Answers cite chunks, and a chunk cut mid-paragraph reads as nonsense when shown as a citation. This was a light check-in: one approach, no risk flags.
- **Decision:** Split documents into chunks of about 500 characters at paragraph boundaries, and split a very long paragraph at sentence boundaries.
- **Supersedes:** none
- **Recorded in:** `feature_list.json` → F-003

## D-004 — Keyword search first, semantic search later

- **Date:** 2026-07-24
- **Scope:** feature F-004
- **Premise:** Questions are answered only from the user's indexed chunks. We compared keyword search with embedding-based search. Embeddings need a large model download and give slightly different results run to run, which makes tests flaky. Keyword search is enough for the first release.
- **Decision:** Use keyword (BM25) search for retrieval, and defer embedding search to F-007.
- **Supersedes:** none
- **Recorded in:** `feature_list.json` → F-004, F-007

## D-005 — Feedback goes through a storage interface; where it is stored is still open

- **Date:** 2026-07-24
- **Scope:** feature F-005
- **Premise:** Users rate answers with thumbs up or down. Two designs were proposed: store ratings on the user's machine, or send them to a server so the team can review them in aggregate. There is no server and no privacy policy yet, and the developer did not want to decide without one.
- **Decision:** Build the rating buttons now behind a storage interface, and leave the storage location as an open question that blocks persistence.
- **Supersedes:** none
- **Recorded in:** `feature_list.json` → F-005 (open question and blocker)
