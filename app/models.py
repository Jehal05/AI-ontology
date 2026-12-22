"""The API contract, version 1. This file is the single source of truth.

docs/openapi.json is generated from it. After 22 December, a change here needs
Jehal, Irai and Alisha to agree, and a new openapi.json in the same pull request.
"""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any, Generic, TypeVar
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

T = TypeVar("T")


class Contract(BaseModel):
    """Base class: a field nobody agreed on is an error, not a surprise."""

    model_config = ConfigDict(extra="forbid")


# ---------------------------------------------------------------- shared types

Confidence = Field(ge=0, le=1, description="0 to 1. The review threshold starts at 0.80.")


class DocumentStatus(StrEnum):
    queued = "queued"
    reading = "reading"
    indexed = "indexed"
    needs_review = "needs_review"
    duplicate = "duplicate"
    failed = "failed"


class JobStatus(StrEnum):
    queued = "queued"
    running = "running"
    succeeded = "succeeded"
    failed = "failed"


class JobStage(StrEnum):
    intake = "intake"
    ocr = "ocr"
    tagging = "tagging"
    extraction = "extraction"
    indexing = "indexing"


class ErrorDetail(Contract):
    code: str = Field(description="Machine-readable, for example DOCUMENT_NOT_FOUND.")
    message: str = Field(description="Plain language, safe to show to the user.")
    details: dict[str, Any] = Field(default_factory=dict)


class ErrorResponse(Contract):
    error: ErrorDetail


class ItemList(Contract, Generic[T]):
    items: list[T]
    total: int = Field(ge=0, description="All matching items, not only this slice.")
    limit: int
    offset: int


class Box(Contract):
    """A rectangle as fractions of the page. Origin is the top left corner."""

    x: float = Field(ge=0, le=1)
    y: float = Field(ge=0, le=1)
    width: float = Field(gt=0, le=1)
    height: float = Field(gt=0, le=1)

    @model_validator(mode="after")
    def stays_on_the_page(self) -> Box:
        if self.x + self.width > 1.000001 or self.y + self.height > 1.000001:
            raise ValueError("box runs off the page")
        return self


class WordBox(Box):
    text: str
    confidence: float = Confidence


class Evidence(Contract):
    """Where a value came from. Every derived value has at least one."""

    document_id: UUID
    document_name: str
    year: int | None = Field(description="Year of the document; null until it is known.")
    page_number: int = Field(ge=1)
    source_text: str = Field(description="The words exactly as read from the page.")
    confidence: float = Confidence
    method: str = Field(description="The rule that found it, for example rule:equipment_tag.")
    boxes: list[WordBox] = Field(description="The matching words, ready to highlight.")


# ----------------------------------------------- Jehal: documents, imports, jobs


class Document(Contract):
    id: UUID
    file_name: str
    folder_path: str | None = Field(description="Folder it was imported from, if any.")
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    size_bytes: int = Field(ge=0)
    page_count: int | None = Field(description="Null until the file has been opened.")
    status: DocumentStatus
    failure_code: str | None = None
    failure_reason: str | None = Field(default=None, description="Plain language.")
    duplicate_of: UUID | None = Field(
        default=None, description="The first document with the same content."
    )
    job_id: UUID | None = Field(description="Latest job. Null for a duplicate.")
    created_at: datetime


class DocumentAccepted(Contract):
    document_id: UUID
    job_id: UUID | None = Field(description="Null when the file is a duplicate.")
    status: DocumentStatus
    duplicate_of: UUID | None = None


class ImportRequest(Contract):
    folder_path: str = Field(min_length=1, description="Full path of a folder on this PC.")


class ImportStatus(StrEnum):
    running = "running"
    completed = "completed"


class ImportFile(Contract):
    file_name: str
    document_id: UUID
    job_id: UUID | None = Field(description="Null when the file is a duplicate.")
    status: DocumentStatus


class ImportProgress(Contract):
    id: UUID
    folder_path: str
    status: ImportStatus
    total_files: int
    counts: dict[DocumentStatus, int] = Field(
        description="Files in each status. Every status is present, even at zero."
    )
    files: list[ImportFile]
    created_at: datetime
    finished_at: datetime | None


class Job(Contract):
    id: UUID
    document_id: UUID
    status: JobStatus
    stage: JobStage
    attempts: int = Field(ge=0, le=3, description="Stops as failed after the third.")
    max_attempts: int = 3
    error_code: str | None
    error_message: str | None
    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None


# ------------------------------------------------------------------ Jehal: pages


class TextSource(StrEnum):
    digital = "digital"
    ocr = "ocr"


class Page(Contract):
    document_id: UUID
    page_number: int = Field(ge=1)
    page_count: int = Field(ge=1)
    text: str
    text_source: TextSource
    confidence: float = Confidence
    low_confidence: bool = Field(description="True when below the review threshold.")
    engine: str | None = Field(description="OCR engine and version. Null for digital text.")
    image_url: str
    image_width: int = Field(gt=0, description="Pixels.")
    image_height: int = Field(gt=0, description="Pixels.")
    words: list[WordBox] = Field(description="In reading order.")


# --------------------------------------------------------------- Jehal: entities


class ObjectType(StrEnum):
    document = "document"
    page = "page"
    unit = "unit"
    equipment = "equipment"
    finding = "finding"
    action = "action"


class Entity(Contract):
    id: UUID
    type: ObjectType
    label: str
    properties: dict[str, Any] = Field(
        description="Defined per type by GET /v1/ontology. Equipment has tag, "
        "normalized_tag, unit, equipment_type and spellings."
    )
    ontology_version: str
    evidence: list[Evidence] = Field(min_length=1)


class LinkDirection(StrEnum):
    outgoing = "outgoing"
    incoming = "incoming"


class EntityLink(Contract):
    type: str = Field(description="Link name from the ontology, for example part_of.")
    direction: LinkDirection
    entity_id: UUID = Field(description="The entity at the other end.")
    entity_type: ObjectType
    entity_label: str
    evidence: list[Evidence] = Field(min_length=1)


class EntityWithLinks(Entity):
    links: list[EntityLink]


# ----------------------------------------------------- Jehal: backup and restore


class BackupRequest(Contract):
    destination_folder: str = Field(min_length=1)


class RestoreRequest(Contract):
    backup_path: str = Field(min_length=1)


class HashCheck(Contract):
    files_checked: int
    files_matched: int
    passed: bool


class BackupResult(Contract):
    id: UUID
    backup_path: str
    document_count: int
    hash_check: HashCheck
    completed_at: datetime


# --------------------------------------------------------------- Irai: metadata


class Origin(StrEnum):
    folder = "folder"
    file_name = "file_name"
    page_content = "page_content"
    person = "person"


class MetadataCandidate(Contract):
    value: str | int
    origin: Origin
    page_number: int | None = Field(default=None, description="Set for page_content.")
    confidence: float | None = Field(default=None, ge=0, le=1)


class MetadataChange(Contract):
    old_value: str | int | None
    new_value: str | int | None
    changed_by: str
    changed_at: datetime


class MetadataField(Contract):
    value: str | int | None = Field(description="Null when missing or in conflict.")
    origin: Origin | None
    page_number: int | None = Field(default=None, description="Set for page_content.")
    confidence: float | None = Field(default=None, ge=0, le=1)
    changed_by: str | None = Field(default=None, description="Windows user, if corrected.")
    changed_at: datetime | None = None
    candidates: list[MetadataCandidate] = Field(
        default_factory=list, description="Both values, when sources disagree."
    )
    history: list[MetadataChange] = Field(default_factory=list)


class DocumentMetadata(Contract):
    document_id: UUID
    fields: dict[str, MetadataField] = Field(
        description="unit, year, report_name and report_date today. New fields can "
        "be added by configuration, so do not hard-code the list."
    )


class MetadataPatch(Contract):
    fields: dict[str, str | int | None] = Field(
        min_length=1, examples=[{"year": 2023}], description="Only the fields to change."
    )


# ----------------------------------------------------------------- Irai: search


class MatchType(StrEnum):
    tag = "tag"
    phrase = "phrase"
    keyword = "keyword"
    partial = "partial"
    report_name = "report_name"


class SearchResult(Contract):
    document_id: UUID
    file_name: str
    report_name: str | None
    unit: str | None
    year: int | None
    page_number: int
    match_type: MatchType
    score: float = Field(description="Higher is better. Only for ordering.")
    snippet: str
    boxes: list[WordBox] = Field(description="The matching words, ready to highlight.")
    page_confidence: float = Confidence
    low_confidence: bool


class FacetValue(Contract):
    value: str | int
    count: int


class Facets(Contract):
    unit: list[FacetValue]
    year: list[FacetValue]
    match_type: list[FacetValue]


class SearchResponse(ItemList[SearchResult]):
    query: str
    facets: Facets


# ----------------------------------------------------- Irai: review and activity


class ReviewReason(StrEnum):
    missing_field = "missing_field"
    conflicting_field = "conflicting_field"
    low_confidence_page = "low_confidence_page"
    unknown_unit = "unknown_unit"
    equipment_conflict = "equipment_conflict"
    failed_job = "failed_job"


class ReviewStatus(StrEnum):
    open = "open"
    resolved = "resolved"


class ReviewAction(StrEnum):
    save_correction = "save_correction"
    mark_unreadable = "mark_unreadable"
    retry_job = "retry_job"


class ReviewResolution(Contract):
    action: ReviewAction
    fields: dict[str, str | int | None] = Field(
        default_factory=dict, description="Needed for save_correction only."
    )

    @model_validator(mode="after")
    def correction_has_fields(self) -> ReviewResolution:
        if (self.action == ReviewAction.save_correction) != bool(self.fields):
            raise ValueError("send fields with save_correction, and only then")
        return self


class ReviewItem(Contract):
    id: UUID
    reason: ReviewReason
    message: str = Field(description="Plain language.")
    status: ReviewStatus
    document_id: UUID
    file_name: str
    page_number: int | None
    job_id: UUID | None
    field_name: str | None
    candidates: list[MetadataCandidate] = Field(default_factory=list)
    resolution: ReviewResolution | None = None
    resolved_by: str | None = None
    created_at: datetime
    resolved_at: datetime | None = None


class ActivityEntry(Contract):
    id: int
    at: datetime
    windows_user: str
    action: str = Field(description="For example document.imported or metadata.corrected.")
    subject_type: str | None
    subject_id: str | None
    details: dict[str, Any] = Field(default_factory=dict)


# -------------------------------------------------------------- Alisha: ontology


class PropertyDefinition(Contract):
    name: str
    data_type: str
    required: bool
    allowed_values: list[str] | None = None


class LinkDefinition(Contract):
    name: str
    target: ObjectType
    minimum: int = Field(ge=0)
    maximum: int | None = Field(description="Null means any number.")


class ObjectTypeDefinition(Contract):
    name: ObjectType
    description: str
    properties: list[PropertyDefinition]
    links: list[LinkDefinition]


class Ontology(Contract):
    version: str
    object_types: list[ObjectTypeDefinition]
    link_properties: list[PropertyDefinition] = Field(description="Carried by every link.")
