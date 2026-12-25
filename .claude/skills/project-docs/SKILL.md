---
name: project-docs
description: How to create and maintain a project's documentation as two sets, docs/Human (numbered Markdown pages read in order, with one page per API route) and docs/AI (dense reference for agents). Use whenever the user asks to create, write, update, restructure or check project docs, document a route or endpoint, or write an onboarding guide for a repository, and after adding, changing or removing a route, setting or command that the docs describe, even if the user only says "docs" or "document this".
---

# Project docs

Two readers, two sets. A person reads in order and needs the idea before the detail. An agent jumps to what it needs and
wants exact names, constraints and pitfalls. One text for both serves neither.

```
docs/
  Human/
    01-overview.md           the number is the reading order
    02-getting-started.md
    ...
    05-routes/
      00-overview.md         table of every route
      01-<route>.md          one page per route
  AI/
    README.md                entry point: state, where to look, facts, pitfalls
    routes.md                every route contract
    <topic>.md               only for a topic too big for the README
```

If the project already has a docs layout, extend it rather than adding a second one, unless the user asks for this one.

## 1. Establish the facts

Docs are wrong when they are written from a plan, a README or memory. Read the code first, then run it.

- Read the project's rules (`AGENT.md`, `AGENTS.md`, `CLAUDE.md`), the entry point, the settings and every route.
- List the routes from the running application, not by searching the source. For FastAPI, adapt the import:

  ```bash
  uv run python -c "
  from my_app.main import create_app
  for path, ops in create_app().openapi()['paths'].items(): print(*(m.upper() for m in ops), path)"
  ```

  OpenAPI omits WebSockets and routes with `include_in_schema=False`: search the source for those.
- Run each command you will document, and copy real output into the examples. Never paste a real secret or token.
- Compare plans and existing docs with the code. When they disagree, document the code and tell the user.

**Mark what does not exist.** A planned feature may be documented, but its page starts with `**Status: Planned.**`, and
lists show the status. A reader who tries a documented route and gets a 404 stops trusting every other page.

## 2. Write docs/Human

- One subject per page, short enough to read in one go. Usual path: overview, getting started, configuration,
  architecture, routes, security, development. Skip a page that would have nothing to say.
- `01-overview.md` says what the project is for, its current state, and lists the path to follow.
- Two-digit prefixes. End each page with `Previous: ... | Next: ...` links.
- Plain words and short sentences. Explain a technical term the first time.
- When inserting a page, renumber the following ones and fix every link to them.

One page per route:

```markdown
# <Name>: `<METHOD> <path>`

**Status: Available**

What it does, who calls it, and the authentication it needs.

## Try it
A command that works when copied.

## Request
Parameters and body. Leave out if there are none.

## Response: `<code>`
A real example, then a table of the fields.

## Errors
Code | When. Only errors the code can really return.

## In the code
Route -> service -> model, and the test.

Previous: ... | Next: ...
```

For a planned route, leave out "Try it" and "In the code". Order routes by how they are used, not alphabetically.

## 3. Write docs/AI

- `README.md` is enough to start working: what is implemented and what is not, a "need -> file" table, runtime facts,
  pitfalls.
- Exact paths, symbols, types, defaults, status codes. Tables and lists over prose.
- Prefer what the code does not show at a glance: invariants, reasons, traps, decisions still open.
- Link to the project's rules file instead of copying it. Two copies drift, and the agent cannot tell which is right.
- Separate implemented from planned, so an agent does not call or import something that does not exist.

## 4. Keep both in sync

| Change | Update |
|---|---|
| Route | its Human page, the route table, `AI/routes.md` |
| Setting | Human configuration, the AI README, `.env.example` |
| Planned feature shipped | every "Planned" mention of it, and the plan |
| Command or structure | getting started or architecture, the AI README |

Search the docs for the old name after a rename or removal.

## 5. Check before finishing

- Every route of the application has a page, and every page marked Available matches a real route.
- Every relative link opens a file, and the Previous/Next chain visits every page.
- Commands were run. If one was not, say so to the user.
- The README and the agent rules file link to the docs.

Report what was written, any mismatch found between code and docs, and anything not verified.
