from app.models.schema import ProcessInput, StrategyOutput


def validate_input_size(payload: ProcessInput, max_chars: int) -> None:
    if len(payload.raw_text) > max_chars:
        raise ValueError(f"raw_text exceeds limit of {max_chars} characters")


def validate_output(output_payload: dict) -> StrategyOutput:
    return StrategyOutput.model_validate(output_payload)