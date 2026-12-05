# Spec: `exceptions_v2`, a typed `/predict` input contract

`exceptions_v2.py` gives `POST /predict` a written input contract, built with Pydantic v2 and FastAPI custom exception handlers. Every error comes back in one JSON shape.

**Status:** APPROVED 2026-11-21. All section 0 decisions are approved.

All example outputs below are **real responses**, captured on FastAPI 0.143.0 and Pydantic 2.13.4 from a throwaway reference run of this spec. They aren't hand-written guesses. The real implementation has to reproduce them. They were also verified on **FastAPI 0.136.1 and Pydantic 2.13.3** (the editor's Python 3.13, the versions this module was merged with) on 2026-12-05.

---

## Quick reference: what each status code means

**Rule of thumb:** a code starting with **4** means the *client* got something wrong. A code starting with **5** means the *server* has the problem.

| Code | Name | Plain meaning | When this API sends it | What the client should do | Example in this spec |
|---|---|---|---|---|---|
| **200** | OK | "Worked." | Valid body, and the model is loaded | Use the `prediction` | Row D1 |
| **422** | Unprocessable Content | "I read your request, but the data breaks the rules." | Wrong type, out of range, missing field, unknown field, blank prompt, broken JSON | Fix the request; `details` says which field. Retrying the same request will fail again. | Rows E1–E6, F2 |
| **404** | Not Found | "That address doesn't exist." | Any URL other than `/predict`, e.g. a typo like `/predcit` | Fix the URL | Row G2 |
| **405** | Method Not Allowed | "Right address, wrong action." | `/predict` with `GET`, `PUT` or similar; it only accepts `POST`. The `Allow` header says which methods work. | Switch to `POST` | Row G1 |
| **503** | Service Unavailable | "The request is fine, but I'm not ready yet." | Valid body while the model isn't loaded | Wait, then **retry the same request**; it should work later | Row F1 |
| **500** | Internal Server Error | "The server crashed." | Only on a bug. This API has no handler for it, so it comes back as plain text, not the error shape (section 1.9). | Nothing the client can fix; the code needs fixing | The `ctx` example in 1.6 |

**The two that are easy to mix up:**
- **422 versus 503:** 422 means *your request* is bad, so fix it. 503 means *the server* isn't ready, so retry later. That's why 422 wins when both are true (section 1.7): retrying a bad request would never work.
- **404 versus 405:** 404 means the address is wrong. 405 means the address is right but the method is wrong.

**Who produces each one:**
- **Pydantic** decides 422.
- **Your `predict()`** raises 503.
- **Starlette's router** raises 404 and 405 before your code even runs.
- **A crash** produces 500.

---

## 0. Pending approval (All are now approved)

### #1: Error codes and messages for all handlers

**What it decides:** the `code` and `message` text in every error body. Clients use `code` to tell errors apart, so it has to be predictable.

**Proposal:**

| Status | `code` | `message` |
|---|---|---|
| 422 | `validation_error` | `"Request body failed validation."` |
| 503 | `model_not_loaded` | `"Model 'MyModel' is not loaded."` |
| 404 | `not_found` | Starlette's own detail: `"Not Found"` |
| 405 | `method_not_allowed` | `"Method Not Allowed"`, keeping the `Allow` header |
| Any other HTTP error | `http_error` | Whatever `detail` the exception carries |

**Why a fixed lookup for handler 3, rather than the other options:**
- **`http_error` for everything:** the client can't tell a 404 from a 405 without checking the status code, so `code` would be pointless.
- **Generating the code from the detail text** (`"Not Found"` becomes `not_found`): `detail` can be any text. A later `HTTPException(404, "Model v3 missing")` would create a new code, `model_v3_missing`. Codes should be a small fixed set clients can rely on.
- **Fixed lookup with a fallback:** codes stay predictable, and a status the lookup doesn't know still gets the right shape. This is the proposal.

**Real output: what handler 3 changes**

`GET /nope` *without* handler 3 (FastAPI's default):
```json
404  {"detail": "Not Found"}
```
`GET /nope` *with* handler 3:
```json
404  {"error": {"code": "not_found", "message": "Not Found", "details": []}}
```
`GET /predict` *with* handler 3. The response also carries the header `Allow: POST`.
```json
405  {"error": {"code": "method_not_allowed", "message": "Method Not Allowed", "details": []}}
```

**Approve:** the five codes and the 422 and 503 message texts, or change any of them. **APPROVED 2026-11-21**.

---

### #2: What `field` says when the model validator rejects a request

**What it decides:** the `model_validator` rejects requests where `len(input_data) + max_tokens > 4096`. Two fields *together* break that rule, so `details[].field` has to say something.

**Proposal:** `"field": "body"`.

**Why:** Pydantic reports this error's location as just `["body"]`, with no field name after it (confirmed in the reference run).

| Option | Downside |
|---|---|
| **`"body"`** ✅ | None. It's the same value used for broken JSON, and `field` is always a plain string. |
| `null` | Clients have to handle `field` sometimes being missing |
| `"input_data,max_tokens"` | Every model validator would need its own hand-written field list |

**Real output:** 2049 characters of `input_data` with `"max_tokens": 2048` (total 4097, one over the limit):
```json
422  {"error": {"code": "validation_error", "message": "Request body failed validation.",
       "details": [{"field": "body",
                    "issue": "Value error, input_data length plus max_tokens must not exceed 4096"}]}}
```

**#2b, a smaller decision:** Pydantic adds the prefix **`"Value error, "`** to any message raised with `ValueError` (see the output above).
- **Keep it (recommended):** no extra code; the message is still clear.
- **Remove it:** cleaner text, but the formatter needs one more rule, or the validators must raise `PydanticCustomError` instead, which is more advanced.

**Approve:** `"body"`, the message text, and whether to keep the prefix. **APPROVED 2026-11-21**.

---

### #3: Test tables B–G, plus a new row E6

**What it decides:** what "correct" means for tasks 2–7. Section 3 shows each row in a table, and **"Real outputs for Tables B–G, row by row"** at the end of section 3 shows the full output for every row.

**New row E6:** send the over-limit request from #2 through `/predict` and check `field == "body"`. This is what proves #2 in a test.

**Approve:** all tables now, or each table just before its task. **APPROVED 2026-11-21**.

---

### #4: FastAPI validates in Python mode, not JSON mode (new finding)

**What it decides:**
- **Which column of Pydantic's conversion table applies to `/predict`:** this corrects what we agreed in Stages 1 and 2.
- **How the Table A tests should call the model.**

**The finding:** FastAPI 0.143.0 first parses the JSON into a Python dict, then validates that dict in Pydantic's **Python mode**. We had assumed JSON mode. Two tests prove it:

| Input | `model_validate_json` (JSON mode) | `model_validate` (Python mode) | Real `POST /predict` |
|---|---|---|---|
| Both `max_tokens: 5` and `maxTokens: 6` (row A7) | Accepted, `max_tokens = 5` | Rejected: `extra_forbidden` on `maxTokens` | **422 `extra_forbidden`**, same as Python mode |
| A *strict* `datetime` field given `"2024-01-01T00:00:00"` | Accepted | Rejected: `datetime_type` | **422 `datetime_type`**, same as Python mode |

For every row in Tables A–C, Python mode matched the real `/predict` result.

**What changes:**
1. **Conversion table:** for this FastAPI version, read the **Python-input column**, not the JSON-input column. For this model's fields (`int`, `float`, `str`) both columns happen to give the same result, apart from the alias case above. The difference would show up with strict `datetime`, `bytes`, `Enum` or `tuple` fields.
2. **Table A tests:** call `PredictionRequest.model_validate(json.loads(raw))`, or `model_validate` on a dict directly, **not** `model_validate_json`. With the JSON method, row A7 would test behavior `/predict` never has.
3. **Running it yourself:** this was checked with the shell's Anaconda Python. Confirm your editor's Python 3.13 has the same FastAPI version with `pip show fastapi`, because this behavior could change between versions.

**Approve:** Python mode for Table A, and the corrected column. **APPROVED 2026-11-21**.

---

### #4 in plain language

#### The short version

Pydantic can check incoming data in two ways, called **modes**. We assumed `/predict` uses one of them, and it actually uses the other. For almost every input, both modes give the same answer, but not for all. Our tests have to check data the same way `/predict` really does, or they'll test something the program never does.

#### An analogy: the mail room

Imagine a company mail room that checks every package before it reaches you.

- **JSON mode** is like checking the package **still sealed**, reading the label printed on the outside.
- **Python mode** is like **opening the package first**, then checking each item inside.

Usually both checks agree. But some things look different sealed than opened. On a sealed label, a date can only be written as text, like `"2024-01-01"`. Once the box is opened, the mail room expects to find an actual calendar date, and a piece of paper with a date written on it isn't the same thing.

**What happens to a request at `/predict`, step by step:**
```
Client sends text  ──►  Step 1: FastAPI opens the package    ──►  Step 2: Pydantic checks the contents
'{"input_data":"hi"}'    (turns JSON text into a Python dict)      in PYTHON mode, because the box
                                                                    is already open
```
We had assumed FastAPI skipped step 1 and had Pydantic check the sealed text (JSON mode). It doesn't: FastAPI always opens the package first.

#### How we know: two real examples

**Example 1: sending the same setting under both names (row A7)**

The request gives `max_tokens` twice, once under each of its accepted names:
```json
{"input_data": "hi", "max_tokens": 5, "maxTokens": 6}
```

| Checked how | Real result |
|---|---|
| JSON mode (`model_validate_json`) | ✅ **Accepted**: `max_tokens = 5`, and the `6` is silently ignored |
| Python mode (`model_validate`) | ❌ **Rejected**: `extra_forbidden` on `maxTokens` |
| The real program (`POST /predict`) | ❌ **Rejected**, the same as Python mode |

The real program's response:
```json
422  {"error": {"code": "validation_error", "message": "Request body failed validation.",
                "details": [{"field": "maxTokens", "issue": "Extra inputs are not permitted"}]}}
```

**Example 2: a strict date field, given a date written as text**

This used a small test model with one strict `datetime` field, `when`. It isn't part of our spec; it's only here to show the difference clearly.
```json
{"when": "2024-01-01T00:00:00"}
```

| Checked how | Real result |
|---|---|
| JSON mode | ✅ **Accepted**: JSON has no real date type, so text is the only way a date can arrive, and strict JSON mode allows it |
| Python mode | ❌ **Rejected**: `datetime_type`. Strict Python mode wants a real date object, and this is just text. |
| A real FastAPI route | ❌ **Rejected** (422 `datetime_type`), the same as Python mode |

The FastAPI route's response (FastAPI's default shape, since this test app had no custom handlers):
```json
422  {"detail": [{"type": "datetime_type", "loc": ["body", "when"],
                  "msg": "Input should be a valid datetime", "input": "2024-01-01T00:00:00"}]}
```

In both examples, the real program sided with **Python mode** every time.

#### Why this matters for your tests

Table A tests the model directly, without going through `/predict`. Whichever method the test uses picks the mode:

| Your test calls | Mode | Matches `/predict`? |
|---|---|---|
| `PredictionRequest.model_validate(json.loads(raw))` | Python | ✅ Yes |
| `PredictionRequest.model_validate_json(raw)` | JSON | ❌ Not always (row A7 differs) |

**What would go wrong with the JSON method:**
1. Row A7 expects "rejected", but the JSON method accepts the request, so the test fails.
2. You'd think your code was broken, when it's actually correct.
3. Worse, you might change the expectation to "accepted". The test would then pass while describing behavior the real program **never has**.

#### What "the conversion table" has to do with it

Pydantic's docs include a big table of which input types get converted into which field types, such as whether the text `"5"` can become the number `5`. It has separate columns for JSON input and Python input. Because `/predict` checks in Python mode, the **Python column** is the one that predicts its behavior.

For this module's fields (text, whole numbers and decimals), the two columns agree, apart from the double-name case in Example 1. The difference only matters for fields like strict dates, raw bytes, enums or tuples, which this module doesn't have.

#### One thing to check yourself

This was measured on **FastAPI 0.143.0**, in the shell's Anaconda Python. Your editor runs a different Python (3.13). Run this there:
```
pip show fastapi
```
If the version differs, the behavior could too. In that case, re-run rows A7 and A1–A13 through `/predict` before trusting this.

#### What approving #4 means

- **Table A tests** call `model_validate(...)` (Python mode), not `model_validate_json(...)`.
- **The conversion-table column** we rely on is the Python one, which corrects what Stages 1 and 2 said.
- **Nothing in the program itself changes.** This only affects how the tests check it.

---

## 1. Program spec

### 1.1 Files

| File | Purpose |
|---|---|
| `exceptions_v2.py` | The module |
| `exceptions_v2_test.py` | The test table |
| `exceptions_v2_spec.md` | This spec |
| `exceptions.py` / `exceptions_test.py` | v1. **Not changed**, and its tests must still pass. |

### 1.2 Module-level names

| Name | Value | Why |
|---|---|---|
| `MAX_INPUT_CHARS` | `4000` | Without an upper bound, a 50 MB prompt would be accepted and processed |
| `CONTEXT_LIMIT` | `4096` | Used by the model validator. It must be below 4000 + 2048 = 6048, or the validator could never fire. |
| `model_loaded` | `False` | Module-level so tests can flip it with `monkeypatch.setattr`, same as v1 |

### 1.3 `PredictionRequest` (request model)

`model_config = ConfigDict(extra="forbid")`.
- **Why:** Pydantic's default *silently drops* unknown fields. A client who misspells `max_tokns` would get the default 50 and never find out. With `forbid`, they get a 422 that names the bad field.

| Field | Rules | Why |
|---|---|---|
| `input_data` | `str`, required, `min_length=1`, `max_length=4000`. A `field_validator` (after) strips surrounding whitespace and rejects the result if it's empty. | `"   "` passes `min_length=1`, since spaces are characters, so only the validator can catch a blank prompt. `max_length` counts the text **as sent, before stripping**: `"  " + 3999 × "x" + "  "` (4003 characters) is rejected even though 3999 would be stored. That's deliberate (decided 2026-12-05): the limit caps what the client sends. |
| `max_tokens` | `int`, **strict**, `ge=1`, `le=2048`, default `50`. JSON may also call it `maxTokens`. | Strict: a token count of `"5"`, `5.0` or `true` is almost certainly a client bug, so reject it instead of guessing. The alias accepts JavaScript-style naming. |
| `temperature` | `float`, **lax**, `ge=0.0`, `le=2.0`, `allow_inf_nan=False`, default `0.7`. A `field_validator` (before) rejects booleans. | Lax on purpose, as the contrast case: `"0.5"` is accepted as 0.5. `allow_inf_nan=False` rejects NaN and Infinity by name, rather than relying on `le=2` happening to reject them. Lax mode would turn `true` into `1.0`, and a boolean temperature is almost certainly a client bug, so it's rejected (decided 2026-11-29). |
| model level | `model_validator(mode="after")`: reject when `len(input_data) + max_tokens > 4096` | A rule involving two fields can only be checked once both fields are validated |

**Real output, accepted:** `{"input_data": " hi "}` becomes:
```
input_data='hi'  max_tokens=50  temperature=0.7
```
The whitespace was stripped and both defaults were applied.

Notes:
- Field validators run before the model validator, so the model validator sees the **stripped** `input_data`.
- `len()` counts characters, not tokens. That's a deliberate simplification, since there's no real tokenizer.

### 1.4 `PredictionResponse`, `ModelNotLoadedError` and the route

- **`PredictionResponse`** has one field, `prediction: str`, and is used as `response_model`.
  - **Why:** the module is typed on the way out as well as the way in, and FastAPI documents the response shape.
- **`ModelNotLoadedError`** carries the model's `name`, the same as v1.
- **`POST /predict`** takes a `PredictionRequest` and returns a `PredictionResponse`. The `model_loaded` check stays **inside `predict()`**, for the reason given in 1.7.

**Real output:** `POST /predict {"input_data": "hi"}` with the model loaded:
```json
200  {"prediction": "some_prediction_based_on_input_data"}
```

### 1.5 Error shape, the same for every error

```json
{"error": {"code": "...", "message": "...", "details": [{"field": "...", "issue": "..."}]}}
```

| Status | Raised by | Handler | `code` |
|---|---|---|---|
| 422 | FastAPI, when Pydantic rejects the body (`RequestValidationError`) | 1 | `validation_error` |
| 503 | `predict()` (`ModelNotLoadedError`) | 2 | `model_not_loaded` |
| 404, 405, other | Starlette's router, or any `HTTPException` (FastAPI's is a subclass of Starlette's) | 3 | see #1 |

All three handlers build the body through **one helper function**.
- **Why:** if each handler built its own dict, the shapes could drift apart. One helper means one place to change.

**Real output, 503:** valid body, model not loaded:
```json
503  {"error": {"code": "model_not_loaded", "message": "Model 'MyModel' is not loaded.", "details": []}}
```

### 1.6 Rules for building `details`

**1. Whitelist:** each entry is only `{"field": ..., "issue": err["msg"]}`. Never pass `input` or `ctx` through.

*Why: `input` echoes the client's data back.* Real output with FastAPI's **default** handler, sending `{"input_data": "SECRET-123", "max_tokens": "SECRET-456"}`:
```json
422  {"detail": [{"type": "int_type", "loc": ["body", "max_tokens"],
                  "msg": "Input should be a valid integer", "input": "SECRET-456"}]}
```
The same request **with the whitelist**: no `SECRET` text anywhere.
```json
422  {"error": {"code": "validation_error", "message": "Request body failed validation.",
                "details": [{"field": "max_tokens", "issue": "Input should be a valid integer"}]}}
```

*Why: `ctx` can crash the handler.* A handler that returns `exc.errors()` as is, sent `{"input_data": "   "}`:
```
500  Internal Server Error
```
The validator's `ValueError` object sits inside `ctx`, and JSON can't represent it, so the error handler itself fails. The same request **with the whitelist**:
```json
422  {"error": {"code": "validation_error", "message": "Request body failed validation.",
                "details": [{"field": "input_data", "issue": "Value error, input_data must not be blank"}]}}
```

**2. `field`:** join the `loc` items after `"body"` as strings.
- Use `"body"` when the error type is `json_invalid`. For broken JSON, `loc` is `["body", 14]`, and the 14 is a character position, not a field.
- Also use `"body"` when nothing follows `"body"`, as with model-validator errors (#2).

Real output for broken JSON `{"input_data":`:
```json
422  {"error": {"code": "validation_error", "message": "Request body failed validation.",
                "details": [{"field": "body", "issue": "JSON decode error"}]}}
```

**3. Validator messages describe the rule, never the value.** Write `"input_data must not be blank"`, not `f"'{v}' is blank"`. Otherwise the input leaks back through `msg`, and the whitelist can't stop it.

### 1.7 Order rule

All Pydantic validation, including the "after" validators, finishes **before** `predict()` runs. So an invalid body sent while the model is unloaded returns **422, not 503**.
- "After" means after Pydantic's type conversion, not after the endpoint.

**Real output:** `POST /predict {}` with the model **not** loaded:
```json
422  {"error": {"code": "validation_error", "message": "Request body failed validation.",
                "details": [{"field": "input_data", "issue": "Field required"}]}}
```

**Why the check stays inside `predict()`:** moving it into a `Depends()` makes FastAPI run it *before* body validation. The same request then returns 503 (verified in the design review). A client should hear "your request is wrong" before "come back later," since retrying a bad request will never work.

### 1.8 Constraints

- Pydantic v2 APIs only (`field_validator`, `model_validator`, `ConfigDict`). No v1 `@validator`.
- Comments explain *why*, matching the style in `exceptions.py`.
- Type hints yes; `mypy` as a gate, no.

### 1.9 Out of scope

- CI, Docker, a real model or inference
- A catch-all handler for uncaught exceptions. These still return a plain-text `500 Internal Server Error`, which is a **known limit**: "one shape for every error" covers 404, 405, 422, 503 and `HTTPException`s, but not crashes.
- Changing v1

---

## 2. Design review outcome

| # | Attack | Decision |
|---|---|---|
| 1 | A model check inside `Depends()` returns 503 before 422 (verified) | Keep the check inside `predict()`; row F2 |
| 2 | NaN was only rejected by accident, through `le=2` (verified) | Add `allow_inf_nan=False`; row A12, which now returns `finite_number` (verified) |
| 3 | `input_data` had no upper bound | `max_length=4000`; row A13 |
| 4 | Sending both `max_tokens` and `maxTokens` gives `extra_forbidden` (verified through `/predict`) | Keep this behavior, and pin it with row A7. It only happens in Python mode (#4). |
| 5 | The `details` builder had three traps: an integer `loc`, a `ValueError` in `ctx` causing a 500, and input echoed through `msg` | The rules in 1.6. All three traps are now verified in the reference run. |
| 6 | Uncaught exceptions still return plain-text 500s | Out of scope (1.9) |
| 7 *(new)* | FastAPI validates in Python mode, not JSON mode | See #4 |

---

## 3. Test tables

**Assert the error `type` (or `field` and `issue`), not just that the input was rejected.** Attack 2 showed the wrong rule can reject an input and still make a vague test pass.

If a real run disagrees with a row, **write down what happened**. Don't change the expectation to match.

### Table A: fields (task 1)

Call `PredictionRequest.model_validate(...)` (Python mode, see #4). Every result below is a real output.

| # | Input | Result | Error message |
|---|---|---|---|
| A1 | `{"input_data": "hi"}` | Accepted: `max_tokens=50`, `temperature=0.7` | |
| A2 | `max_tokens: "5"` | `int_type` | Input should be a valid integer |
| A3 | `max_tokens: 5.0` | `int_type` | Input should be a valid integer |
| A4 | `max_tokens: true` | `int_type` | Input should be a valid integer |
| A5 | `temperature: "0.5"` | Accepted: `temperature=0.5` | |
| A6 | `maxTokens: 5` | Accepted: `max_tokens=5` | |
| A7 | `max_tokens: 5`, `maxTokens: 6` | `extra_forbidden` on `maxTokens` | Extra inputs are not permitted |
| A8 | `"foo": 1` | `extra_forbidden` on `foo` | Extra inputs are not permitted |
| A9 | `{}` | `missing` on `input_data` | Field required |
| A10 | `max_tokens: 0` | `greater_than_equal` | Input should be greater than or equal to 1 |
| A11 | `max_tokens: 2049` | `less_than_equal` | Input should be less than or equal to 2048 |
| A12 | `temperature: NaN` | `finite_number` | Input should be a finite number |
| A13 | 4001 characters of `input_data` | `string_too_long` | String should have at most 4000 characters |
| A14 | `temperature: true` | `value_error` on `temperature` | Value error, temperature must be a number, not true or false |

Without the validator, A14 is **accepted** as `temperature=1.0`. That's the real output on Pydantic 2.13.3, found 2026-11-29, and the reason the validator exists.

### Table B: `field_validator` (task 2)

| # | Input | Result | Error message |
|---|---|---|---|
| B1 | `input_data: " hi "` | Accepted: `input_data="hi"` | |
| B2 | `input_data: "   "` | `value_error` on `input_data` | Value error, input_data must not be blank |

### Table C: `model_validator` (task 3)

These test both sides of the limit, because off-by-one mistakes happen exactly at limits. Both inputs stay under `max_length=4000`, so only the model validator can reject C2.

| # | Input | Result | Error message |
|---|---|---|---|
| C1 | 2048 characters + `max_tokens: 2048` (total 4096) | Accepted | |
| C2 | 2049 characters + `max_tokens: 2048` (total 4097) | `value_error`, location `()` | Value error, input_data length plus max_tokens must not exceed 4096 |

### Tables D–G: through `POST /predict` with `TestClient`

Full response bodies are shown in section 1. In the error rows below, `code` is `validation_error` unless stated otherwise.

| # | Request | Model loaded | Status | What the body shows |
|---|---|---|---|---|
| D1 | `{"input_data": "hi"}` | yes | 200 | `{"prediction": "some_prediction_based_on_input_data"}` |
| E1 | `max_tokens: "5"` | yes | 422 | `details == [{"field": "max_tokens", "issue": "Input should be a valid integer"}]` |
| E2 | Broken JSON `{"input_data":` | yes | 422 | `details == [{"field": "body", "issue": "JSON decode error"}]` |
| E3 | `input_data: "   "` | yes | **422, not 500** | `details == [{"field": "input_data", "issue": "Value error, input_data must not be blank"}]` |
| E4 | `input_data: "SECRET-123"`, `max_tokens: "SECRET-456"` | yes | 422 | The response text contains neither `SECRET` string |
| E5 | Every 422 above | yes | 422 | Each `details` entry has exactly the keys `field` and `issue` |
| E6 *(new)* | C2's request | yes | 422 | `details == [{"field": "body", "issue": "Value error, input_data length plus max_tokens must not exceed 4096"}]` |
| F1 | `{"input_data": "hi"}` | **no** | 503 | `code == "model_not_loaded"`, `details == []` |
| F2 | `{}` | **no** | **422** | `details == [{"field": "input_data", "issue": "Field required"}]`, the order rule |
| G1 | `GET /predict` | n/a | 405 | `code == "method_not_allowed"`; header `Allow: POST` |
| G2 | `GET /nope` | n/a | 404 | `code == "not_found"` |

### Real outputs for Tables B–G, row by row

Every output below comes from the reference run.

#### Table B: `field_validator` (calling the model directly)

**B1:** `{"input_data": " hi "}` is **accepted**. The surrounding spaces are gone.
```
input_data='hi'  max_tokens=50  temperature=0.7
```

**B2:** `{"input_data": "   "}` is **rejected**. This is `ValidationError.errors()`, trimmed to three keys; the real dict also has `input`, `ctx` and `url`.
```python
[{"type": "value_error", "loc": ("input_data",), "msg": "Value error, input_data must not be blank"}]
```

#### Table C: `model_validator` (calling the model directly)

**C1:** 2048 characters plus `max_tokens: 2048` (total **4096**) is **accepted**.
```
input_data='xxxx…' (2048 chars)  max_tokens=2048  temperature=0.7
```

**C2:** 2049 characters plus `max_tokens: 2048` (total **4097**) is **rejected**. `loc` is empty because the error isn't tied to one field.
```python
[{"type": "value_error", "loc": (), "msg": "Value error, input_data length plus max_tokens must not exceed 4096"}]
```

#### Table D: route (`TestClient`, model loaded)

**D1:** `POST /predict {"input_data": "hi"}`
```json
200  {"prediction": "some_prediction_based_on_input_data"}
```

#### Table E: 422 handler (model loaded)

**E1:** `{"input_data": "hi", "max_tokens": "5"}`
```json
422  {"error": {"code": "validation_error", "message": "Request body failed validation.",
                "details": [{"field": "max_tokens", "issue": "Input should be a valid integer"}]}}
```

**E2:** broken JSON `{"input_data":`
```json
422  {"error": {"code": "validation_error", "message": "Request body failed validation.",
                "details": [{"field": "body", "issue": "JSON decode error"}]}}
```

**E3:** `{"input_data": "   "}` returns **422, not 500**.
```json
422  {"error": {"code": "validation_error", "message": "Request body failed validation.",
                "details": [{"field": "input_data", "issue": "Value error, input_data must not be blank"}]}}
```
For comparison, a handler that returns `exc.errors()` as is gives `500 Internal Server Error`.

**E4:** `{"input_data": "SECRET-123", "max_tokens": "SECRET-456"}`
```json
422  {"error": {"code": "validation_error", "message": "Request body failed validation.",
                "details": [{"field": "max_tokens", "issue": "Input should be a valid integer"}]}}
```
Neither `SECRET` string appears. FastAPI's default handler would have included `"input": "SECRET-456"`.

**E5:** not a request of its own. It checks every 422 body above: each `details` entry has exactly the keys `field` and `issue`, and nothing else.

**E6 (new):** C2's request sent through `/predict`
```json
422  {"error": {"code": "validation_error", "message": "Request body failed validation.",
                "details": [{"field": "body",
                             "issue": "Value error, input_data length plus max_tokens must not exceed 4096"}]}}
```

#### Table F: 503 and the order rule (model **not** loaded)

**F1:** `{"input_data": "hi"}`
```json
503  {"error": {"code": "model_not_loaded", "message": "Model 'MyModel' is not loaded.", "details": []}}
```

**F2:** `{}` returns **422**, because a bad request wins over "not ready".
```json
422  {"error": {"code": "validation_error", "message": "Request body failed validation.",
                "details": [{"field": "input_data", "issue": "Field required"}]}}
```

#### Table G: handler 3

**G1:** `GET /predict`, with the response header `Allow: POST`
```json
405  {"error": {"code": "method_not_allowed", "message": "Method Not Allowed", "details": []}}
```

**G2:** `GET /nope`
```json
404  {"error": {"code": "not_found", "message": "Not Found", "details": []}}
```

**Gate for each task:** its table is written and **fails** before that task's code exists.

---

## 4. Definition of done

- [ ] `python -m pytest my_python_project -v` passes for v1 and v2, with the output shown, not just claimed
- [ ] The tests pass in the editor's Python too, after checking that its FastAPI version matches (see #4)
- [ ] An independent review is done, and its findings are applied
- [ ] The PR from `feat/exceptions-v2` contains only `exceptions_v2.py`, `exceptions_v2_test.py` and this spec
- [ ] Merged to `main`
