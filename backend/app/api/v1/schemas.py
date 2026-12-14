import shlex
from datetime import datetime
from typing import Annotated, Any, Dict, Generic, List, Optional, TypeVar

from cronsim import CronSim, CronSimError
from pydantic import (
    AfterValidator,
    BaseModel,
    Field,
    field_validator,
    model_validator,
)
from typing_extensions import Self

from app import enums


class AccessTokenCreate(BaseModel):
    identifier: str


class WorkqueueUpdate(BaseModel):
    name: str = Field(min_length=1)
    description: str
    enabled: bool
    auto_clean_max_age_days: Optional[int] = Field(default=None, ge=1)


class WorkqueueCreate(BaseModel):
    name: str = Field(min_length=1)
    description: str
    enabled: bool
    auto_clean_max_age_days: Optional[int] = Field(default=None, ge=1)


class WorkqueueInformation(BaseModel):
    id: int
    name: str = Field(min_length=1)
    description: str
    enabled: bool
    auto_clean_max_age_days: Optional[int] = None
    new: int
    in_progress: int
    completed: int
    failed: int
    pending_user_action: int


class ProcessActivitySummary(BaseModel):
    process_id: int
    process_name: str
    completed: int
    failed: int
    in_progress: int
    new: int
    last_activity: datetime


class WorkItemCreate(BaseModel):
    data: Dict = {}
    reference: Optional[str] = ""


class WorkItemUpdate(BaseModel):
    data: Optional[Dict] = None
    reference: Optional[str] = None


class WorkItemStatusUpdate(BaseModel):
    status: enums.WorkItemStatus
    message: Optional[str] = None


class WorkItemRead(BaseModel):
    id: int
    data: Dict
    reference: str | None
    locked: bool
    status: enums.WorkItemStatus
    message: str
    workqueue_id: int
    started_at: datetime | None
    work_duration_seconds: int | None
    created_at: datetime
    updated_at: datetime


class ProcessCreate(BaseModel):
    name: str
    description: Optional[str] = ""
    requirements: Optional[str] = ""
    target_type: enums.TargetTypeEnum
    target_source: Optional[str] = ""
    git_options: Optional[str] = ""
    target_credentials_id: Optional[int] = None
    credentials_id: Optional[int] = None
    workqueue_id: Optional[int] = None
    requirements: Optional[str] = ""

    @field_validator("git_options")
    @classmethod
    def validate_git_options(cls, value: Optional[str]) -> Optional[str]:
        if not value:
            return value
        if "\n" in value or "\r" in value:
            raise ValueError("git_options must be a single line")
        try:
            shlex.split(value)
        except ValueError as e:
            raise ValueError(f"git_options is not parseable: {e}") from e
        return value


class ProcessUpdate(ProcessCreate):
    pass


class TriggerCreate(BaseModel):
    type: enums.TriggerType
    cron: Optional[str] = ""
    date: Optional[datetime] = None
    workqueue_id: int | None = None
    workqueue_resource_limit: int = 0
    workqueue_scale_up_threshold: int = 0

    parameters: Optional[str] = ""

    enabled: bool = False

    @field_validator("date")
    @classmethod
    def normalize_date(cls, value: Optional[datetime]) -> Optional[datetime]:
        if value is not None and value.utcoffset() is not None:
            return value.astimezone().replace(tzinfo=None)
        return value

    @model_validator(mode="after")
    def validate_trigger_type(self) -> Self:

        if self.type == enums.TriggerType.CRON:
            if self.cron is None or self.cron == "":
                raise ValueError("Cron must be set for cron triggers")
            try:
                # We use a dummy datetime just for validation
                CronSim(self.cron, datetime.now())
            except CronSimError:
                raise ValueError("Invalid cron expression")

        if self.type == enums.TriggerType.DATE and self.date is None:
            raise ValueError("Date must be set for date triggers")

        if self.type == enums.TriggerType.WORKQUEUE and self.workqueue_id is None:
            raise ValueError("Workqueue must be set for workqueue triggers")

        return self


class TriggerUpdate(TriggerCreate):
    pass


class CredentialCreate(BaseModel):
    name: str
    data: Optional[Dict] = None
    username: Optional[str] = ""
    password: Optional[str] = ""


class CredentialUpdate(CredentialCreate):
    pass


class CredentialSummary(BaseModel):
    """A credential without its password, for listings."""

    id: int
    name: str
    data: Optional[Dict] = None
    username: Optional[str] = None
    deleted: bool
    created_at: datetime
    updated_at: datetime
    # True when username and password are stored encrypted at rest
    encrypted: bool


class CredentialRead(CredentialSummary):
    # Only returned for a single credential: the worker (git credentials) and
    # automations (via /by_name) read passwords from these endpoints
    password: Optional[str] = None


class DatastoreSummary(BaseModel):
    """A datastore without its document, for listings."""

    id: int
    name: str
    description: Optional[str] = ""
    version: int
    size_bytes: int
    deleted: bool
    created_at: datetime
    updated_at: datetime


class DatastoreRead(DatastoreSummary):
    data: Dict


def check_no_nul(value: str) -> str:
    """PostgreSQL text can't hold NUL characters.

    (Lone surrogates can't be stored either, but they are refused by the
    service: a validation error echoes its input, and FastAPI can't encode
    a lone surrogate in the error response.)
    """
    if "\x00" in value:
        raise ValueError("cannot contain NUL characters")
    return value


def check_datastore_name(name: str) -> str:
    """A name automations can use in /datastores/by_name/{name}.

    Refused rather than cleaned up: trimming spaces on some paths and not
    others would let two names that look the same address different
    datastores.
    """
    check_no_nul(name)
    if not name:
        raise ValueError("cannot be empty")
    if name != name.strip():
        raise ValueError("cannot start or end with spaces")
    if "/" in name:
        raise ValueError("cannot contain /")
    if name in (".", ".."):
        raise ValueError("cannot be . or ..")
    return name


# Used for the body field and the by_name path parameter alike
DatastoreName = Annotated[str, AfterValidator(check_datastore_name)]
DatastoreDescription = Annotated[str, AfterValidator(check_no_nul)]


class DatastoreCreate(BaseModel):
    name: DatastoreName
    description: Optional[DatastoreDescription] = ""
    data: Dict = {}


class DatastoreUpdate(BaseModel):
    """Update by id (the UI). Fields left out are kept as they are."""

    data: Optional[Dict] = None
    name: Optional[DatastoreName] = None
    description: Optional[DatastoreDescription] = None
    # The version that was read; the write fails with 409 if it changed since.
    # Leave out to overwrite regardless (last writer wins).
    expected_version: Optional[int] = Field(default=None, ge=1)


class DatastoreWrite(BaseModel):
    """Write by name (automations): creates the datastore if it doesn't exist."""

    data: Dict
    # As for DatastoreUpdate; 0 means "must not exist yet"
    expected_version: Optional[int] = Field(default=None, ge=0)


class CredentialEncryptionStatus(BaseModel):
    # True when the server has an ENCRYPTION_KEY configured
    key_configured: bool
    # Credentials whose username or password is still stored as plaintext,
    # soft-deleted ones included
    unencrypted_count: int
    # Credentials holding ciphertext, whether or not it can be read
    encrypted_count: int
    # False when stored ciphertext cannot be decrypted with the configured
    # key — the key was removed or changed. Those credentials are unreadable
    # until the original key comes back.
    decryptable: bool


class CredentialReencryptResult(BaseModel):
    # Credentials rewritten as ciphertext by this call
    reencrypted: int
    # Credentials still stored as plaintext afterwards
    remaining: int


class DatastoreEncryptionStatus(CredentialEncryptionStatus):
    """The same fields as for credentials, counting datastore documents."""


class DatastoreReencryptResult(CredentialReencryptResult):
    """The same fields as for credentials, counting datastore documents."""


class ResourceCreate(BaseModel):
    name: str
    fqdn: str
    capabilities: str


class ResourceUpdate(ResourceCreate):
    pass


class SessionCreate(BaseModel):
    process_id: int
    parameters: Optional[str] = None


class SessionStatusUpdate(BaseModel):
    status: Optional[enums.SessionStatus] = None


class SessionResourceUpdate(BaseModel):
    resource_id: Optional[int] = None


class AuditLogCreate(BaseModel):
    # Foreign key relationships (both nullable)
    session_id: Optional[int] = None
    workitem_id: Optional[int] = None

    # Core logging fields
    message: str
    level: str = Field(default="INFO")
    logger_name: str = Field(default="")

    # Source location fields (from Python LogRecord)
    module: Optional[str] = None
    function_name: Optional[str] = None
    line_number: Optional[int] = None

    # Exception fields
    exception_type: Optional[str] = None
    exception_message: Optional[str] = None
    traceback: Optional[str] = None

    # Structured data for audit trail (HTTP calls, UI automation, etc.)
    structured_data: Optional[Dict[str, Any]] = None

    # Event timestamp (when the log event actually occurred)
    event_timestamp: datetime

    class Config:
        # Example for API documentation
        json_schema_extra = {
            "example": {
                "session_id": 123,
                "workitem_id": 456,
                "message": "API call completed successfully",
                "level": "INFO",
                "logger_name": "myapp.api",
                "module": "payment_processor.py",
                "function_name": "process_payment",
                "line_number": 45,
                "structured_data": {
                    "http": {
                        "method": "POST",
                        "url": "https://api.example.com/payment",
                        "response_status": 200,
                        "duration_ms": 1250,
                    }
                },
                "event_timestamp": "2025-07-23T10:30:00Z",
            }
        }


class AccessTokenRead(BaseModel):
    id: int = Field(default=None, primary_key=True)
    identifier: str = Field(index=True, unique=True)
    expires_at: datetime = None
    deleted: bool = Field(default=False)
    created_at: datetime = Field(default_factory=lambda: datetime.now())


# Schemas for the API
class PaginationParams(BaseModel):
    page: int = Field(1, ge=1, description="Page number, starting from 1")
    size: int = Field(50, ge=1, le=200, description="Number of items per page")


class SearchParams(BaseModel):
    search: Optional[str] = Field(None, description="Search term")


class PaginatedSearchParams(BaseModel):
    pagination: PaginationParams
    search: Optional[str]


T = TypeVar("T")


class PaginatedResponse(BaseModel, Generic[T]):
    page: int
    size: int
    total_items: int
    total_pages: int
    items: List[T]


class WorkqueueClear(BaseModel):
    workitem_status: Optional[enums.WorkItemStatus] = None
    days_older_than: Optional[int] = None


class IncidentResolve(BaseModel):
    status: enums.IncidentStatus
    resolution_note: Optional[str] = None


class IncidentDismiss(BaseModel):
    ids: List[int] = Field(min_length=1, max_length=200)


class UpcomingExecutionRead(BaseModel):
    trigger_id: int = Field(description="Unique identifier for the trigger")
    process_id: int = Field(description="Unique identifier for the associated process")
    process_name: str = Field(description="Name of the process")
    process_description: str = Field(description="Description of the process")
    next_execution: str = Field(description="Next execution time in ISO format")
    trigger_type: enums.TriggerType = Field(
        description="Type of trigger (cron, date, workqueue)"
    )
    parameters: Optional[str] = Field(
        None, description="Optional parameters for the trigger"
    )
    cron: Optional[str] = Field(None, description="Cron expression for cron triggers")
    date: Optional[str] = Field(
        None, description="Target date in ISO format for date triggers"
    )
