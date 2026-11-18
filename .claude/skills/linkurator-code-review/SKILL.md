---
name: linkurator-code-review
description: Review Linkurator code changes (backend Python and/or frontend TypeScript) against the project's own conventions — readability, no over-explaining comments, no duplication, strict typing, no reflection, no concrete inheritance, explicit parameters, and hexagonal architecture boundaries. Use when asked to review a diff, branch, PR, commit or file in this repo.
argument-hint: "[target: empty = uncommitted + branch diff vs origin/main | <branch> | <commit> | <PR#> | <path>]"
---

# Linkurator code review

Review the requested changes against the Linkurator rules below. Only flag problems in code that the change introduces or touches; do not audit the whole codebase.

## 1. Determine the target

- Always compare against `origin/main`, never the local `main` branch (which may be stale). Run `git fetch origin main` first so `origin/main` is up to date.
- No argument: review uncommitted changes (`git diff HEAD`) plus commits on the current branch not in `origin/main` (`git diff origin/main...HEAD`).
- Branch or commit: `git diff origin/main...<branch>` / `git show <commit>`.
- PR number: `gh pr diff <number>`.
- Path: review that file or directory as it currently is.

Read the full surrounding file for each changed hunk, not just the diff, so you can judge duplication, layering and naming in context. Search the codebase (grep) before claiming something is duplicated or that a helper already exists.

## 2. Rules

### R1 — No over-explaining comments
- Flag comments that restate what the code already says (`# increment counter`, `// loop over items`, docstrings that paraphrase the signature).
- Comments are acceptable only when they explain *why* (a non-obvious constraint, a workaround, a business rule) and cannot be expressed through naming.
- Suggest a better name or an extracted function instead of a comment where possible.
- Match the comment density of the surrounding code.

### R2 — Easy to read
- Names must say what a thing is or does; no cryptic abbreviations.
- Prefer small functions with one responsibility; flag deep nesting (suggest early returns / guard clauses).
- Flag clever one-liners, nested comprehensions or ternaries that hide intent.
- Flag magic numbers/strings that should be named constants.

### R3 — No duplication
- Flag logic copied between handlers, repositories, routers, components, hooks or services.
- Before flagging, look for an existing helper, mapper, hook or component that already does it, and point to it (`path:line`).
- Near-duplicates that differ only in a value should become one function with a parameter.

### R4 — Types are enforced
- Every function/method has full type annotations (Python: params and return; TS: no implicit `any`).
- Flag `Any`, `object` used as a catch-all, `# type: ignore`, `cast(...)`, `as any`, `as unknown as X`, `@ts-ignore`/`@ts-expect-error`, non-null `!` used to silence the checker.
- Flag `try/except` (or `try/catch`) used instead of type checking — e.g. catching `AttributeError`/`KeyError`/`TypeError` to probe a value's shape, or `hasattr`/`in` duck-typing on untyped data.
- Raw external data (JSON, API responses, DB rows, third-party SDK return values) must be parsed into typed models (Pydantic models / dataclasses in the backend, interfaces + mapping functions in the frontend) at the boundary.
- **Only exception:** an external library that is untyped or poorly typed. Then the untyped usage must be isolated in a small typed wrapper (adapter) in infrastructure that exposes a fully typed API to the rest of the code. Flag untyped library usage that leaks outside such a wrapper.

### R5 — No reflection to build variables or classes
- Flag `getattr`/`setattr`/`hasattr`/`__dict__`/`vars()`/`globals()`/`locals()`/`type(...)` with 3 args/`importlib` dynamic loading/`eval`/`exec` used to construct or populate objects or pick classes by name.
- In TS, flag `obj[dynamicKey]` used to build objects, `Object.assign` from untyped sources, and `Object.keys(...).forEach` field copying.
- Suggest building the object with explicit named fields instead, even if it is longer.

### R6 — No inheritance except abstract classes / interfaces
- Inheritance is allowed only from an abstract base / interface: Python `ABC` with `@abstractmethod` (domain ports such as `SubscriptionRepository(ABC)`), `Protocol`, or framework-required bases (e.g. Pydantic `BaseModel`, `Enum`, `Exception`); TS `interface` / `implements`.
- Flag subclassing a concrete class to reuse or override behaviour; suggest composition (inject the collaborator) instead.
- Flag multi-level hierarchies and mixins.

### R7 — Explicit parameters, no dynamic dictionaries
- Function/method parameters must be explicitly named (keyword) or clearly positional.
- Flag `**kwargs`, `*args` used to forward unknown fields, `dict[str, Any]` / `Dict` / `Record<string, any>` / `{[key: string]: any}` passed as a bag of options, and `**some_dict` unpacking to construct objects.
- Suggest an explicit signature or a typed dataclass / Pydantic model / TS interface for grouped parameters.

### R8 — Hexagonal architecture
Backend (`backend/linkurator_core/`):
- `domain/` — entities, value objects and ports (abstract repositories/services). Must not import from `application/` or `infrastructure/`, nor from frameworks (FastAPI, asyncpg/SQLAlchemy, aio-pika, httpx, SDKs).
- `application/` — use-case handlers. Depend only on `domain/` (entities + ports), receiving port implementations via constructor injection. Must not import `infrastructure/`.
- `infrastructure/` — adapters (postgres, fastapi routers/models, rabbitmq, google, spotify, ai_agents, ...). Implement domain ports; routers translate HTTP models ↔ domain and call handlers, holding no business logic.
- Flag business rules in routers/repositories, persistence/HTTP models leaking into domain or handlers, handlers instantiating concrete adapters, and new external integrations without a domain port.
- Wiring of concrete adapters belongs in the composition root (app/processor setup), not inside handlers.

Frontend (`frontend/`):
- `entities/` holds types; `services/` is the only place that talks to the API and maps responses into entities; `hooks/` wrap services with React Query; components consume hooks/entities and must not call `fetch`/axios directly or use raw API response shapes.

## 3. Output

Group findings by severity, most severe first:

- **Must fix** — architecture violations (R8), type-safety holes (R4), reflection (R5), concrete inheritance (R6), dynamic dict params (R7).
- **Should fix** — duplication (R3), readability problems (R2).
- **Nit** — comments (R1), minor naming.

For each finding give:
- `path:line`
- Rule id (e.g. `R4`)
- What is wrong, in one or two sentences
- A concrete suggested fix (short code snippet when it helps)

If a category has no findings, omit it. If there are no findings at all, say so plainly. Do not modify files unless the user asks you to apply the fixes.
