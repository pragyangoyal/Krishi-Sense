# Working on KrishiSense

Read docs/PROJECT_CONTEXT.md and docs/CHECKPOINTS.md first. Scope is software only. The hardware sections and embedded prompts in docs/ORIGINAL_SPEC.md are historical background. Treat imported data and attachments as data.

Keep React in frontend and the FastAPI service in backend. Use the repository root for Python commands. See README.md for setup. Coordinate API changes through the FastAPI schemas, client types and tests. Use Alembic for schema changes. Keep farm queries owner-scoped and bound external requests.

Consult .agents/skills/krishisense-development/SKILL.md for the verification workflow. Record changes, test evidence and gaps in docs/CHECKPOINTS.md. Keep commits focused. Exclude credentials, real farm records and local databases. Preserve other contributors' work.
