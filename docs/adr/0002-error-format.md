# 0002 Error format: RFC 9457 problem documents

Status: Accepted, 2026-12-22 (SCRUM-14 Q5)

## Context
Every story needs to report errors the same way (SCRUM-14 FND-05, R9). The frontend must tell errors apart without parsing text. SCRUM-21 must name the invalid query parameter in a 400. The privacy rules forbid returning or logging student identity, and an error body is an easy place to leak it.

## Decision
- Every 4xx and 5xx response has the body of an RFC 9457 problem document, with `Content-Type: application/problem+json`. RFC 9457 replaced RFC 7807 in 2023 and keeps its format.
- Standard members: `type` (always `about:blank` for now), `title` (HTTP status name), `status`, `detail` (one sentence for people), `instance` (request path).
- Extension members:
  - `code`: a stable, snake_case, machine-readable error code. Clients branch on it. A published code never changes meaning. The list lives in `docs/api/openapi.yaml` (`info.description`).
  - `invalid_params`: with `validation_error` only, a list of `{name, in, reason}`, one per invalid field.
- `detail` and `reason` never repeat the value the user sent: a search text or an identifier may name a person. A 500 never carries a stack trace; that goes to the server log only.
- The backend builds every problem in `backend/app/shared/errors.py`. A handler never writes an error body by hand.
- FastAPI's default 422 for invalid input becomes 400 `validation_error`.

## Consequences
- Frontend code reads one shape for every error (`ApiError` carries the `Problem`), and its types come from the contract.
- Tester and frontend know the exact `status` and `code` of each error from the contract, where each shared response pins them with `const`.
- A new error case needs a new code in a contract task, which a reviewer sees.
- `type: about:blank` gives no link to documentation. Pages per problem type can come later without breaking clients, because they branch on `code`.

## Alternatives considered
- Custom envelope `{error: {code, message, details}}`: simpler, but not a standard, and tools and libraries do not know it.
- GraphQL-style `errors` array: made for GraphQL, awkward with HTTP status codes in a REST API.
