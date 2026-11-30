from pydantic import AliasChoices, BaseModel, ConfigDict, Field, field_validator

# Longest input_data we accept. A named constant so the limit lives in one place,
# and the model_validator (task 3) can reuse the same number.
MAX_INPUT_CHARS = 4000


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
