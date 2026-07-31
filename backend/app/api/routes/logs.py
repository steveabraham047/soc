from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.core.config import get_settings
from app.core.database import get_db
from app.models.log_enums import LogSourceType
from app.models.user import User
from app.schemas.logs import IngestionOutcome, LogIngestRequest, UploadSummary
from app.services.detection_service import DetectionService
from app.services.log_ingestion_service import LogIngestionService

router = APIRouter(prefix="/logs", tags=["Log Collection"])
settings = get_settings()


def _client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


@router.post("/ingest", response_model=IngestionOutcome, status_code=status.HTTP_201_CREATED)
def ingest_log(
    payload: LogIngestRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> IngestionOutcome:
    """Ingest a single log event over REST — for agents/forwarders that push one event at a time."""
    service = LogIngestionService(db)
    result = service.ingest(
        source_type=payload.source_type.value,
        raw_content=payload.content,
        ingestion_method="api",
        submitted_by_ip=_client_ip(request),
        submitted_by_user_id=current_user.id,
    )

    alerts_triggered = 0
    if result.parsed_event is not None and not result.raw_duplicate:
        alerts_triggered = len(DetectionService(db).evaluate(result.parsed_event))

    return IngestionOutcome(
        raw_log_id=result.raw_log.id,
        source_type=LogSourceType(result.raw_log.source_type),
        raw_duplicate=result.raw_duplicate,
        parsed=result.parsed_event is not None,
        event_duplicate=result.event_duplicate,
        parsed_event_id=result.parsed_event.id if result.parsed_event else None,
        parse_error=result.raw_log.parse_error,
        alerts_triggered=alerts_triggered,
    )


@router.post("/upload", response_model=UploadSummary, status_code=status.HTTP_201_CREATED)
async def upload_log_file(
    request: Request,
    source_type: LogSourceType,
    file: UploadFile,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UploadSummary:
    """Upload a text log file — one log entry per line. Works for Windows Event XML
    exports, Linux syslog files, and Apache access logs alike (source_type selects
    the parser)."""
    raw_bytes = await file.read()
    if len(raw_bytes) == 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty")
    if len(raw_bytes) > settings.max_log_upload_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Uploaded file exceeds the {settings.max_log_upload_bytes} byte limit",
        )

    try:
        text = raw_bytes.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="File must be UTF-8 text"
        ) from exc

    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No log lines found in file")

    oversized = [line for line in lines if len(line) > settings.max_log_line_length]
    if oversized:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"{len(oversized)} line(s) exceed the {settings.max_log_line_length} character limit",
        )

    service = LogIngestionService(db)
    detection_service = DetectionService(db)

    # Ingest and detect one line at a time (not ingest-all-then-detect-all): for
    # lines that dedupe onto the same ParsedEvent row, detection must see the
    # occurrence_count as it stood at that point in the file, not the final count
    # every duplicate line eventually converges to.
    results = []
    alerts_triggered = 0
    for line in lines:
        result = service.ingest(
            source_type=source_type.value,
            raw_content=line,
            ingestion_method="upload",
            source_filename=file.filename,
            submitted_by_ip=_client_ip(request),
            submitted_by_user_id=current_user.id,
        )
        results.append(result)
        if result.parsed_event is not None and not result.raw_duplicate:
            alerts_triggered += len(detection_service.evaluate(result.parsed_event))

    return UploadSummary(
        filename=file.filename or "unknown",
        source_type=source_type,
        lines_received=len(lines),
        raw_logs_stored=sum(1 for r in results if not r.raw_duplicate),
        raw_duplicates_skipped=sum(1 for r in results if r.raw_duplicate),
        events_parsed=sum(1 for r in results if r.parsed_event is not None and not r.event_duplicate),
        event_duplicates=sum(1 for r in results if r.event_duplicate),
        parse_failures=sum(1 for r in results if not r.raw_duplicate and r.parsed_event is None),
        alerts_triggered=alerts_triggered,
    )
