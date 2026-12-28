# 7. Development

```bash
uv sync
uv run pre-commit install             # once: runs the checks at each commit
uv run pytest                         # tests
uv run pre-commit run --all-files     # lint, format, types, tests, secrets
```

## Add a route

1. Describe the data in `models/requests/` and `models/responses/`.
2. Write the logic in `service/`.
3. Create the route in `api/v1/` and include it in `api/v1/router.py`.
4. Add a test in `tests/`.
5. Add its page in `docs/Human/05-routes/`, and update the [route list](05-routes/00-overview.md) and
   [docs/AI/routes.md](../AI/routes.md).

The automated tests use a fake Google. After a change to sign-in, also do the [manual tests](08-manual-tests.md).

A change that breaks existing users goes in a new version (`api/v2/`).

The full coding rules are in [AGENT.md](../../AGENT.md). Commits follow
[Conventional Commits](https://www.conventionalcommits.org/), and code and docs are in English.

## The docs

| Folder | For | Style |
|---|---|---|
| `docs/Human/` | people | numbered pages, read in order |
| `docs/AI/` | AI agents | dense reference, starts at [README.md](../AI/README.md) |

With Claude Code, ask to update the docs: the `project-docs` skill in `.claude/skills/` holds the method.

What comes next is in [PLAN.md](../../PLAN.md).

Previous: [Security](06-security.md) | Next: [Manual tests](08-manual-tests.md)
