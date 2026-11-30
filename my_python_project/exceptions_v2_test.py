# Table A tests: checks each PredictionRequest field rule (spec section 3, Table A).
#
# Every test does the same three things:
#   1. raw = a JSON body, written exactly as a client would send it.
#   2. json.loads(raw) turns it into a dict, then model_validate() checks it.
#      This matches FastAPI, which decodes the JSON first and then validates
#      (spec decision #4). That's why we don't use model_validate_json.
#   3. Assert the result.
#
# There are two patterns:
#   ACCEPTED: validate, then check the field ended up with the right value.
#   REJECTED: pytest.raises catches the ValidationError, then we check its
#             "type", a short error code like "int_type". The code stays the
#             same across Pydantic versions, while the message wording can change.
#
# Every body except A9 includes "input_data": "hi", so the only thing wrong
# is the one field the test is about.

import json  # turns JSON text into a dict, like FastAPI does before validating
import pytest
from pydantic import ValidationError  # what Pydantic raises when it rejects input
from my_python_project.exceptions_v2 import PredictionRequest
from fastapi.testclient import (
    TestClient,
)  # sends fake HTTP requests to the app, no server needed
from my_python_project import (
    exceptions_v2,
)  # the module itself, so a test can switch model_loaded on


# A1 (accepted): a body with only input_data gets the default
# max_tokens and temperature.
def test_a1_minimal_body_gets_defaults():
    raw = '{"input_data": "hi"}'
    req = PredictionRequest.model_validate(json.loads(raw))
    assert req.max_tokens == 50  # default from the spec
    assert req.temperature == 0.7


# A2 (rejected): max_tokens is strict, so the text "5" is NOT turned
# into the number 5.
def test_a2_string_max_tokens_rejected():
    raw = '{"input_data": "hi", "max_tokens": "5"}'
    with pytest.raises(
        ValidationError
    ) as exc_info:  # the test passes only if this raises
        PredictionRequest.model_validate(json.loads(raw))
    # errors()[0] = the first problem Pydantic found; "type" = its short code
    assert exc_info.value.errors()[0]["type"] == "int_type"


# A3 (rejected): strict means a real int only. 5.0 is a float,
# even though it looks whole.
def test_a3_float_max_tokens_rejected():
    raw = '{"input_data": "hi", "max_tokens": 5.0}'
    with pytest.raises(ValidationError) as exc_info:
        PredictionRequest.model_validate(json.loads(raw))
    assert exc_info.value.errors()[0]["type"] == "int_type"


# A4 (rejected): in Python, True counts as 1, but strict mode refuses
# booleans for an int field.
def test_a4_boolean_max_tokens_rejected():
    raw = '{"input_data": "hi", "max_tokens": true}'
    with pytest.raises(ValidationError) as exc_info:
        PredictionRequest.model_validate(json.loads(raw))
    assert exc_info.value.errors()[0]["type"] == "int_type"


# A5 (accepted): temperature is lax (not strict), so the text "0.5"
# IS converted to the number 0.5.
def test_a5_string_temperature_accepted():
    raw = '{"input_data": "hi", "temperature": "0.5"}'
    req = PredictionRequest.model_validate(json.loads(raw))
    assert req.temperature == 0.5


# A6 (accepted): maxTokens (camelCase) is an allowed second name
# for max_tokens (AliasChoices).
def test_a6_camel_case_max_tokens_accepted():
    raw = '{"input_data": "hi", "maxTokens": 5}'
    req = PredictionRequest.model_validate(json.loads(raw))
    assert req.max_tokens == 5  # stored under the Python name, not the alias


# A7 (rejected): sending BOTH names. max_tokens wins, and the leftover
# maxTokens counts as an extra field, which extra="forbid" rejects.
# (This is the spec #4 example: JSON mode would accept it,
# but Python mode/FastAPI rejects it.)
def test_a7_both_max_tokens_rejected():
    raw = '{"input_data": "hi", "max_tokens": 5, "maxTokens": 6}'
    with pytest.raises(ValidationError) as exc_info:
        PredictionRequest.model_validate(json.loads(raw))
    assert exc_info.value.errors()[0]["type"] == "extra_forbidden"


# A8 (rejected): an unknown field ("foo") is refused by extra="forbid",
# not silently ignored.
def test_a8_extra_field_rejected():
    raw = '{"input_data": "hi", "foo": 1}'
    with pytest.raises(ValidationError) as exc_info:
        PredictionRequest.model_validate(json.loads(raw))
    assert exc_info.value.errors()[0]["type"] == "extra_forbidden"


# A9 (rejected): input_data is required. It has no default, so an
# empty body fails.
def test_a9_empty_body_rejected():
    raw = "{}"
    with pytest.raises(ValidationError) as exc_info:
        PredictionRequest.model_validate(json.loads(raw))
    assert exc_info.value.errors()[0]["type"] == "missing"


# A10 (rejected): lower bound. 0 tokens is below ge=1.
def test_a10_zero_max_tokens_rejected():
    raw = '{"input_data": "hi", "max_tokens": 0}'
    with pytest.raises(ValidationError) as exc_info:
        PredictionRequest.model_validate(json.loads(raw))
    assert (
        exc_info.value.errors()[0]["type"] == "greater_than_equal"
    )  # ge=1, so 0 is below the minimum


# A11 (rejected): upper bound. 2049 is one over le=2048.
def test_a11_max_tokens_too_large_rejected():
    raw = '{"input_data": "hi", "max_tokens": 2049}'
    with pytest.raises(ValidationError) as exc_info:
        PredictionRequest.model_validate(json.loads(raw))
    assert (
        exc_info.value.errors()[0]["type"] == "less_than_equal"
    )  # le=2048, so 2049 is over the maximum


# A12 (rejected): NaN ("not a number") is technically a float, but
# allow_inf_nan=False refuses it.
# NaN has no quotes in raw: json.loads reads it as a float, not text.
def test_a12_nan_temperature_rejected():
    raw = '{"input_data": "hi", "temperature": NaN}'
    with pytest.raises(ValidationError) as exc_info:
        PredictionRequest.model_validate(json.loads(raw))
    assert (
        exc_info.value.errors()[0]["type"] == "finite_number"
    )  # allow_inf_nan=False rejects NaN


# A13 (rejected): input_data has max_length=4000, so 4001 characters is one too many.
# raw is built with json.dumps because nobody can type 4001 characters by hand.
def test_a13_input_too_long_rejected():
    raw = json.dumps(
        {"input_data": "x" * 4001}
    )  # "x" * 4001 = the letter x repeated 4001 times
    with pytest.raises(ValidationError) as exc_info:
        PredictionRequest.model_validate(json.loads(raw))
    assert exc_info.value.errors()[0]["type"] == "string_too_long"


# A14 (rejected): lax float mode would turn true into 1.0, but a boolean
# temperature is almost certainly a client bug, so a validator refuses it.
def test_a14_boolean_temperature_rejected():
    raw = '{"input_data": "hi", "temperature": true}'
    with pytest.raises(ValidationError) as exc_info:
        PredictionRequest.model_validate(json.loads(raw))
    assert exc_info.value.errors()[0]["type"] == "value_error"
    assert exc_info.value.errors()[0]["loc"] == ("temperature",)


# B1 (accepted): spaces around the text are stripped before it's stored,
# so the model receives "hi", not " hi ".
def test_b1_surrounding_whitespace_stripped():
    raw = '{"input_data": " hi "}'
    req = PredictionRequest.model_validate(json.loads(raw))
    assert req.input_data == "hi"


# B2 (rejected): "   " passes min_length=1 (spaces are characters),
# but after stripping it's empty, so the validator refuses it.
def test_b2_blank_input_rejected():
    raw = '{"input_data": "   "}'
    with pytest.raises(ValidationError) as exc_info:
        PredictionRequest.model_validate(json.loads(raw))
    assert exc_info.value.errors()[0]["type"] == "value_error"
    assert exc_info.value.errors()[0]["loc"] == ("input_data",)


# C1 (accepted): exactly at the limit. 2048 chars + 2048 tokens = 4096,
# and the rule is "not MORE than 4096", so this must still pass.
def test_c1_exactly_at_context_limit_accepted():
    raw = json.dumps({"input_data": "x" * 2048, "max_tokens": 2048})
    req = PredictionRequest.model_validate(json.loads(raw))
    assert len(req.input_data) + req.max_tokens == 4096


# C2 (rejected): one over the limit. 2049 + 2048 = 4097.
# loc is () (empty) because the error belongs to the whole request,
# not to any single field.
def test_c2_one_over_context_limit_rejected():
    raw = json.dumps({"input_data": "x" * 2049, "max_tokens": 2048})
    with pytest.raises(ValidationError) as exc_info:
        PredictionRequest.model_validate(json.loads(raw))
    assert exc_info.value.errors()[0]["type"] == "value_error"
    assert exc_info.value.errors()[0]["loc"] == ()


# D1 (200): a valid request with the model loaded gets a prediction back.
# monkeypatch sets model_loaded=True for this test only, and resets it afterwards,
# so the 503 tests (Table F) still start from "not loaded".
def test_d1_valid_request_returns_prediction(monkeypatch):
    monkeypatch.setattr(exceptions_v2, "model_loaded", True)
    client = TestClient(exceptions_v2.app)
    response = client.post("/predict", json={"input_data": "hi"})
    assert response.status_code == 200
    assert response.json() == {"prediction": "some_prediction_based_on_input_data"}
