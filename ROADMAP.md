# Roadmap

| Requirement | Status |
|-------------|--------|
| A. Create a generation | Design awaiting approval |
| B. Retrieve a generation | Not started |

## A. Create a generation

`POST /api/v1/generations` accepts a prompt and returns a generated result from the mock provider.

### Required

- Accept `prompt` and `max_tokens`.
- Reject a prompt that is empty or only whitespace.
- `max_tokens` must be between 1 and 1000, inclusive.
- Give each generation a unique ID.
- Pass the prompt to the mock AI provider and return its response.
- Return `id`, `status`, `prompt`, `result` and `max_tokens`.

```json
{
  "id": "gen_123456",
  "status": "completed",
  "prompt": "Explain what dependency injection is.",
  "result": "Dependency injection is ...",
  "max_tokens": 200
}
```

### Gap from today's code

The endpoint exists, with a different contract.

| | Today | Required |
|---|---|---|
| Limit | `max_words`, 1 to 1000, default 100 | `max_tokens`, 1 to 1000 |
| Output | `text`, `provider` | `id`, `status`, `prompt`, `result`, `max_tokens` |
| Prompt | Trimmed, not returned | Trimmed and returned |
| ID | None | Unique per generation |
| Storage | None | Saved in the database |

### Decisions

- Generations are stored, including those where the provider fails. Invalid requests are rejected and not stored.
- `status` is `completed` or `failed`, so the frontend can check it.
- The prompt is trimmed before it is validated, sent to the provider, stored and returned.
- The provider and the endpoint are sync, to match the sync database. Revisit this when a real provider is added.

The full contract and the calls still to approve are in the [design](docs/superpowers/specs/2026-12-28-create-generation-design.md).

### Expected results

| Scenario | Result |
|---|---|
| Valid request | 201 with the generated content and an ID |
| Empty prompt | 422 |
| `max_tokens` outside 1 to 1000 | 422 |

### Steps once the design is approved

1. Update the tests to the new contract.
2. Make the provider protocol and the mock sync, using `max_tokens`, and add `ProviderError`.
3. Add the generation model, import it in `app/db/migrations/env.py`, and create the migration.
4. Update the schemas, service and router.
5. Update the README and `CLAUDE.md`, which describe the old contract, async providers and a stateless module.

## B. Retrieve a generation

`GET /api/v1/generations/{generation_id}`. Full requirement to come.

| Scenario | Result |
|---|---|
| Existing generation ID | 200 with the generation details |
| Unknown generation ID | 404 |
