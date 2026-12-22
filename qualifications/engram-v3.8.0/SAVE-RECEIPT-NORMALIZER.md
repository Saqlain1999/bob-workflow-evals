# Engram v3.8.0 save-receipt normalizer

## Decision

**Build a bounded offline normalizer; defer execution and adapter registration.**

The exact v3.8.0 handler at commit
`f575a0bbf96fb61a01fa94e8f59642d67cdc544c` returns a small source-defined
envelope for `POST /observations` and
`GET /observations/save-result`. The normalizer makes that interrupted-save
handoff inspectable without starting Engram or treating HTTP status alone as
proof of a write outcome.

## Contract

Input is an HTTP status and the complete response body from an independently
owned transport. Bodies must be one bounded UTF-8 JSON object with no duplicate
names or non-finite values.

- `201 {"id": positive integer, "status":"saved"}` is committed.
- `200 {"id": positive integer, "status":"committed"}` is committed.
- the exact source-defined save-result 404 code is pending, not absent;
- a one-field 410 error is expired;
- every other shape or status is unavailable;
- no result authorizes automatic retry.

Field order follows JSON semantics and is irrelevant. Field names, values and
types are closed; any addition or omission stops before a mutation result can
be misclassified.

## Activation and handoff

Activate only after a caller has already bound the exact v3.8.0 source and
artifact identities, generated and durably retained one fresh operation ID,
and completed an exchange through a separately reviewed private session-owned
transport. The caller retains the operation ID until a committed or expired
result is recorded.

On timeout, disconnect, malformed output, changed status/shape or any
unrecognized error, stop and report unavailable. Query save-result with the
same operation ID only under a later authorized runtime protocol. Do not issue
a second save automatically.

## Non-activation and limits

This code does not create operation IDs, frame HTTP, authenticate, start a
process, send a request, retry, parse observation content, normalize updates,
enforce project separation or register schema-12 adapter identity. The JSON
examples are constructed from reviewed public source; they are not runtime
captures. Offline tests establish parser behavior only, not Engram or Bob
compatibility, write durability, project isolation or production readiness.

## Safe installation, update and removal

The module uses only the Python standard library and is invoked directly from
this repository. Update it only with a new exact source review and paired
negative controls. Remove the module, this document and its focused test
together; it creates no settings, services, credentials or external state.
