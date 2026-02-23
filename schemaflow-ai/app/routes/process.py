from functools import lru_cache

from fastapi import APIRouter, Depends, HTTPException, Request

from app.config import get_settings
from app.db.crud import create_process_log, list_process_logs
from app.models.schema import ErrorResponse, ProcessInput, ProcessResponse
from app.services.llm_service import LLMService
from app.services.validation_service import validate_input_size, validate_output
from app.utils.retry import retry_async

router = APIRouter(tags=["processing"])
settings = get_settings()


@lru_cache
def get_llm_service() -> LLMService:
    return LLMService()


@router.post(
    "/process-input",
    response_model=ProcessResponse,
    responses={422: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
)
async def process_input(
    payload: ProcessInput,
    request: Request,
    llm_service: LLMService = Depends(get_llm_service),
) -> ProcessResponse:
    request_id = getattr(request.state, "request_id", "unknown")

    try:
        validate_input_size(payload, settings.max_input_chars)
    except ValueError as exc:
        create_process_log(
            request_id=request_id,
            source_type=payload.source_type,
            metadata=payload.metadata.model_dump(),
            raw_text=payload.raw_text,
            output=None,
            status="validation_error",
            error_message=str(exc),
        )
        raise HTTPException(
            status_code=422,
            detail=ErrorResponse(
                request_id=request_id,
                error_code="INPUT_TOO_LARGE",
                message=str(exc),
            ).model_dump(),
        ) from exc

    async def _generate_and_validate() -> dict:
        generated = await llm_service.generate_strategy(payload)
        return validate_output(generated).model_dump()

    try:
        strategy = await retry_async(_generate_and_validate, attempts=settings.llm_retry_attempts)
        create_process_log(
            request_id=request_id,
            source_type=payload.source_type,
            metadata=payload.metadata.model_dump(),
            raw_text=payload.raw_text,
            output=strategy,
            status="success",
        )
    except Exception as exc:
        create_process_log(
            request_id=request_id,
            source_type=payload.source_type,
            metadata=payload.metadata.model_dump(),
            raw_text=payload.raw_text,
            output=None,
            status="processing_error",
            error_message=str(exc),
        )
        raise HTTPException(
            status_code=500,
            detail=ErrorResponse(
                request_id=request_id,
                error_code="PROCESSING_FAILED",
                message="Could not produce valid structured output after retries.",
                details={"reason": str(exc)},
            ).model_dump(),
        ) from exc

    return ProcessResponse(
        request_id=request_id,
        source_type=payload.source_type,
        metadata=payload.metadata,
        strategy=strategy,
    )


@router.get("/admin/processed-inputs")
def get_processed_inputs(limit: int = 20) -> list[dict]:
    logs = list_process_logs(limit)
    return [
        {
            "request_id": item.request_id,
            "source_type": item.source_type,
            "metadata": item.request_metadata,
            "status": item.status,
            "error_message": item.error_message,
            "created_at": str(item.created_at),
        }
        for item in logs
    ]