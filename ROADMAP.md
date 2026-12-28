# Roadmap

| Requirement | Status |
|-------------|--------|
| A. Create a generation | Planned, not started |
| B. Retrieve a generation | Planned, not started; depends on A |
| C. Mock AI provider | Met by the current code; A changes its interface |

## A. Create a generation

`POST /generations` accepts a prompt and returns a generated result from the mock provider.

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

- Endpoints have no `/api/v1` prefix, including `/health`.
- Generations are stored, including those where the provider fails. Invalid requests are rejected and not stored.
- `status` is `completed` or `failed`, so the frontend can check it.
- The prompt is trimmed before it is validated, sent to the provider, stored and returned.
- The provider and the endpoint are sync, to match the sync database. Revisit this when a real provider is added.

The full contract is in the [design](docs/superpowers/specs/2026-12-28-create-generation-design.md).

### Expected results

| Scenario | Result |
|---|---|
| Valid request | 201 with the generated content and an ID |
| Empty prompt | 422 |
| `max_tokens` outside 1 to 1000 | 422 |

### Steps

Details are in the [implementation plan](docs/superpowers/plans/2026-12-28-create-generation.md).

1. Drop the `/api/v1` prefix from every endpoint.
2. Return 422 instead of 500 for invalid input that can't be echoed back.
3. Add the `generations` table and its migration.
4. Switch the endpoint to the new contract, store results, and update the docs.
5. Store provider failures as `failed` generations.

## B. Retrieve a generation

`GET /generations/{generation_id}` returns a stored generation. It depends on the storage added in A.

### Required

- Return the stored generation when the ID exists.
- Return 404 when the ID does not exist.
- Include the generation status and result in the response.

### Expected results

| Scenario | Result |
|---|---|
| Existing generation ID | 200 with the generation details |
| Unknown generation ID | 404 |

### Design

This is Task 6 in the [implementation plan](docs/superpowers/plans/2026-12-28-create-generation.md).

- Return the same fields as `POST /generations`: `id`, `status`, `prompt`, `result` and `max_tokens`.
- A failed generation also returns 200, with `status: "failed"` and `result: null`. The lookup succeeded; the generation didn't.
- The 404 uses the existing `NotFoundError`: `{"error": {"code": "not_found", "message": "Generation not found"}}`.
- An ID in the wrong format is just an unknown ID, so it also returns 404.
- The service gets a `get(generation_id)` method. No new table or migration is needed.
- The API has no authentication, so anyone who has an ID can read that generation.

## C. Mock AI provider

### Required

- Do not call an external AI service or use a real API key.
- Return a deterministic response based on the prompt.
- Keep the provider separate from the HTTP endpoint handling.

### How it is met

- `MockAIProvider` runs offline, and there is no API key setting.
- It picks its text from a hash of the prompt, so the same prompt and `max_tokens` always give the same result, even after a restart.
- The router calls the service, and the service depends only on the `AIProvider` protocol. Neither one names the mock.

It needs no task of its own. Tasks 4 and 5 in the [implementation plan](docs/superpowers/plans/2026-12-28-create-generation.md) change the provider's interface, and Task 4's tests check that results are deterministic.
