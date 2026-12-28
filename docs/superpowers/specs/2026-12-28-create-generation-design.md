# Create a generation: design

Status: approved

## Intent

Clients send a prompt and a token limit, and get back a stored generation with an ID. Later requirements retrieve it by that ID, and the frontend checks its `status`.

## Contract

`POST /generations`

| Request field | Rule |
|---|---|
| `prompt` | Required. Trimmed, then 1 to 10,000 characters |
| `max_tokens` | Required. 1 to 1000, inclusive |

| Scenario | HTTP | Stored | Body |
|---|---|---|---|
| Success | 201 | Yes | `status: "completed"`, `result` is the generated text |
| Provider failure | 201 | Yes | `status: "failed"`, `result: null` |
| Invalid prompt or `max_tokens` | 422 | No | FastAPI's default validation error |

Both 201 bodies contain `id`, `status`, `prompt`, `result` and `max_tokens`. The prompt returned is the trimmed one.

## Approaches

1. Async endpoint with the database write in a worker thread. Small, but every async endpoint that writes must remember the thread step.
2. Async database. Consistent, but needs an async driver and changes to the session, engine and test setup.
3. **Chosen: sync provider and sync endpoint.** The simplest code while the provider is a mock. FastAPI runs the endpoint in a thread pool, so other requests aren't blocked. A slow real provider would hold one thread per request, so revisit this when one is added.

## Design

- **Provider:** `AIProvider.generate(prompt, max_tokens)` becomes a sync method. Providers raise `ProviderError` when generation fails for any reason, such as an outage or running out of credits. The mock stays deterministic and counts one whitespace-separated word as one token.
- **Model:** a `generations` table with `id` (primary key), `status`, `prompt`, `result` (nullable), `max_tokens` and `created_at`.
- **Service:** creates the ID (`gen_` plus a random UUID in hex), calls the provider, and saves one row as `completed` or `failed`. It logs provider failures and owns the commit.
- **Router:** a `def` endpoint that returns 201.
- **Unexpected errors:** only `ProviderError` is stored as a failed generation. Any other exception is a bug, returns the existing 500 response, and stores nothing.

`max_words`, `text` and `provider` are removed from the API with no aliases.

## Tests

- Success: exact mock result, all response fields, and a stored row that matches the response.
- `max_tokens`: 1 and 1000 are accepted; 0, 1001 and a missing value return 422.
- Prompt: empty, whitespace-only and over-long prompts return 422; surrounding whitespace is trimmed.
- Invalid requests store nothing.
- The same input gives the same result with a different ID.
- A provider that raises `ProviderError` gives a stored `failed` generation.
- The existing migration test passes with the new table.

## Not included

`GET /generations/{generation_id}`, custom error codes, storing failure reasons, real providers, streaming, background processing, authentication and rate limiting.
