from sqlalchemy import select

from app.db.database import ProcessLog, get_session_factory


SessionLocal = get_session_factory()


def create_process_log(
    request_id: str,
    source_type: str,
    metadata: dict,
    raw_text: str,
    output: dict | None,
    status: str,
    error_message: str | None = None,
) -> None:
    with SessionLocal() as session:
        log = ProcessLog(
            request_id=request_id,
            source_type=source_type,
            request_metadata=metadata,
            raw_text=raw_text,
            output=output,
            status=status,
            error_message=error_message,
        )
        session.add(log)
        session.commit()


def list_process_logs(limit: int = 20) -> list[ProcessLog]:
    with SessionLocal() as session:
        query = select(ProcessLog).order_by(ProcessLog.created_at.desc()).limit(limit)
        return list(session.scalars(query).all())