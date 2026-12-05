from fastapi import FastAPI, Request
from fastapi.exceptions import (
    RequestValidationError,
)  # what FastAPI raises when the body fails validation
from fastapi.responses import (
    JSONResponse,
)  # Starlette is the framework FastAPI is built on. Its router raises THIS class for 404/405, and FastAPI's own HTTPException is a subclass of it, so one handler catches both.
from starlette.exceptions import (
    HTTPException as StarletteHTTPException,
)  # lets a handler choose the status code and the body
from pydantic import (
    AliasChoices,
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

# Longest input_data we accept. A named constant so the limit lives in one place.
MAX_INPUT_CHARS = 4000

# The model's context window: prompt length plus generated tokens must fit inside it.
CONTEXT_LIMIT = 4096

app = FastAPI()

# Module-level so tests can flip it with monkeypatch.setattr(exceptions_v2, "model_loaded", ...).
# Starts False: in a real service the model loads at startup, and until then the API must say so.
model_loaded = False


# Raised by predict() when the model isn't ready. It carries the model's name so the
# 503 handler (task 6) can say WHICH model is missing.
class ModelNotLoadedError(Exception):
    def __init__(self, name: str):
        self.name = name
        self.message = f"Model '{self.name}' is not loaded."


# ONE place builds every error body. The 422, 503 and 404/405 handlers all call this,
# so their shapes can't drift apart (spec 1.5).
def error_response(
    status_code: int,
    code: str,
    message: str,
    details: list | None = None,
    headers: dict | None = None,
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"error": {"code": code, "message": message, "details": details or []}},
        headers=headers,
    )


# Turns Pydantic's loc, e.g. ("body", "max_tokens"), into a field name the client can read.
def field_name(err: dict) -> str:
    # Broken JSON: loc is ("body", 14), and 14 is a character position, not a field (row E2).
    if err["type"] == "json_invalid":
        return "body"
    # Drop the leading "body"; str() because loc can contain numbers (list positions).
    rest = [str(part) for part in err["loc"][1:]]
    # Nothing after "body" means a whole-request error from the model_validator (row E6).
    return ".".join(rest) or "body"


class PredictionRequest(BaseModel):
    # Reject unknown fields instead of silently ignoring them: a typo like
    # "max_token" should fail loudly, not quietly fall back to the default.
    model_config = ConfigDict(extra="forbid")

    # Required (no default): there's nothing to predict without input.
    # min_length=1 rejects "", max_length caps the request size.
    input_data: str = Field(min_length=1, max_length=MAX_INPUT_CHARS)

    # strict=True: only a real int; "5", 5.0 and true are refused instead of
    # being quietly converted, so a client bug surfaces as a 422.
    # ge/le: at least 1 token and at most 2048, matching the spec's bounds.
    # AliasChoices: accept snake_case (Python style) or camelCase (JavaScript
    # clients), but store it under max_tokens either way.
    max_tokens: int = Field(
        default=50,
        ge=1,
        le=2048,
        strict=True,
        validation_alias=AliasChoices("max_tokens", "maxTokens"),
    )

    # Lax (no strict=True): "0.5" becomes 0.5, since a numeric string is a
    # harmless client habit for a float setting.
    # ge/le: 0 to 2, the usual sampling-temperature range.
    # allow_inf_nan=False: NaN and infinity pass as floats, but they would
    # break the model's math, so they're rejected.
    temperature: float = Field(
        default=0.7,
        ge=0,
        le=2,
        allow_inf_nan=False,
    )

    # mode="before": runs on the raw input, BEFORE lax mode turns true into 1.0.
    # After that conversion, the validator could no longer tell true from 1.0.
    @field_validator("temperature", mode="before")
    @classmethod
    def reject_boolean_temperature(cls, value):
        # bool must be checked by type: in Python, True == 1, so a value check can't catch it.
        if isinstance(value, bool):
            # The message names the rule, not the value (spec: never echo input).
            raise ValueError("temperature must be a number, not true or false")
        return value  # anything else goes on to the normal float checks

    # mode="after" (the default): runs once Pydantic has confirmed it's a str,
    # so .strip() is safe. In "before" mode, a number like 5 would crash .strip().
    @field_validator("input_data")
    @classmethod
    def strip_and_reject_blank(cls, value: str) -> str:
        stripped = value.strip()  # removes spaces, tabs and newlines at both ends
        # "   " passes min_length=1 (spaces are characters), so only this check catches it.
        if not stripped:  # an empty string counts as False in Python
            raise ValueError("input_data must not be blank")
        return stripped  # the stripped text replaces the original

    # mode="after": runs once every field has passed its own checks, so
    # input_data is already stripped and max_tokens is a valid int.
    # A rule that involves two fields can only be checked at this point.
    @model_validator(mode="after")
    def check_fits_context(self) -> "PredictionRequest":
        # ">" not ">=": exactly CONTEXT_LIMIT is allowed (row C1), one more is not (row C2).
        if len(self.input_data) + self.max_tokens > CONTEXT_LIMIT:
            raise ValueError(
                f"input_data length plus max_tokens must not exceed {CONTEXT_LIMIT}"
            )
        return self  # an after-validator must return the model itself


# Typed on the way out too: FastAPI checks the return value against this
# and documents the 200 shape in /docs.
class PredictionResponse(BaseModel):
    prediction: str


@app.post("/predict", response_model=PredictionResponse)
async def predict(request: PredictionRequest) -> PredictionResponse:
    # The check lives INSIDE predict(), not in Depends(): FastAPI validates the body
    # first, so a bad request gets 422 even while the model is down (Stage 2, attack 1).
    if not model_loaded:
        raise ModelNotLoadedError(name="MyModel")
    return PredictionResponse(prediction="some_prediction_based_on_input_data")


# Replaces FastAPI's default 422, which echoes the client's input back (row E4).
@app.exception_handler(RequestValidationError)
async def validation_error_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    # WHITELIST: build each entry from only field + msg. Never pass "input" (it leaks data)
    # or "ctx" (it can hold a ValueError object, which can't become JSON, so it would turn into a 500, row E3).
    details = [{"field": field_name(err), "issue": err["msg"]} for err in exc.errors()]
    return error_response(
        422, "validation_error", "Request body failed validation.", details
    )


# Turns ModelNotLoadedError (raised in predict()) into a clean 503 in the same shape.
# 503 = "Service Unavailable": the request was fine, but the server can't serve it right now.
@app.exception_handler(ModelNotLoadedError)
async def model_not_loaded_handler(
    request: Request, exc: ModelNotLoadedError
) -> JSONResponse:
    # exc.message was built in ModelNotLoadedError.__init__ from the model's name, not from
    # client input, so it's safe to send back. No details: there's no field to blame.
    return error_response(503, "model_not_loaded", exc.message)


# Fixed lookup, so codes stay predictable (spec #1). Any status not listed still gets
# the right shape, with the general code "http_error".
HTTP_ERROR_CODES = {404: "not_found", 405: "method_not_allowed"}


# Router errors (404/405) and any HTTPException, in the same shape as every other error.
@app.exception_handler(StarletteHTTPException)
async def http_error_handler(
    request: Request, exc: StarletteHTTPException
) -> JSONResponse:
    code = HTTP_ERROR_CODES.get(exc.status_code, "http_error")  # .get(key, fallback)
    # exc.headers holds {"Allow": "POST"} for a 405; passing it on keeps the header (row G1).
    return error_response(exc.status_code, code, str(exc.detail), headers=exc.headers)
