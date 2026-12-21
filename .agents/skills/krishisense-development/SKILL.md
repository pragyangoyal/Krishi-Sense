---
name: krishisense-development
description: Implement and verify KrishiSense farm, mapping, weather, digital twin and dashboard changes in this repository. Use for project milestones, model tests and checkpoint reviews.
---

# Develop KrishiSense

Read AGENTS.md, docs/PROJECT_CONTEXT.md and docs/CHECKPOINTS.md. Check git status, then select the requested behaviour and its observable acceptance test. Keep hardware out of scope.

- For field edits, round-trip a saved farm, check coordinate ordering and test a second account cannot read or modify it.
- For model changes, check docs/MODEL.md, reproduce one example by hand and test conservation, saturation, no irrigation, timing and missing weather. Keep every scenario on the same initial state and mark assumptions.
- For dashboard changes, exercise phone and desktop layouts, keyboard navigation, empty data and failed requests. Match request types to FastAPI schemas.
- For new external data, capture source, timestamp, units and gaps. Keep simulated data visibly labelled.

Follow the root README for setup. Run Python tests from the repository root and npm test and build in frontend. Record commands, observed outcomes and remaining gaps in docs/CHECKPOINTS.md. Only mark a gate complete when all its criteria have evidence.
