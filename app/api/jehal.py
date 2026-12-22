"""Jehal: documents, imports, jobs, pages, entities, backup and restore."""

from __future__ import annotations

from pathlib import PureWindowsPath
from uuid import UUID

from fastapi import APIRouter, UploadFile
from fastapi.responses import FileResponse

from app import models as m
from app.api.common import SAMPLE, SAMPLE_HEADER, SliceQuery
from app.errors import ApiError
from app.samples import data as sample

router = APIRouter()


def find_document(document_id: UUID) -> m.Document:
    document = sample.DOCUMENT_BY_ID.get(document_id)
    if document is None:
        raise ApiError(404, "DOCUMENT_NOT_FOUND", "This document does not exist.",
                       document_id=str(document_id))
    return document


def find_page(document_id: UUID, page_number: int) -> m.Page:
    document = find_document(document_id)
    if document.duplicate_of:
        raise ApiError(404, "DOCUMENT_IS_DUPLICATE", "Open the first copy of this document.",
                       duplicate_of=str(document.duplicate_of))
    page = sample.page(document_id, page_number)
    if page is None:
        raise ApiError(404, "PAGE_NOT_FOUND", "This page does not exist or has not been read yet.",
                       page_number=page_number, document_status=document.status)
    return page


# ------------------------------------------------------------------- documents


@router.post("/documents", tags=["Documents"], status_code=202, dependencies=SAMPLE)
def add_document(file: UploadFile) -> m.DocumentAccepted:
    """Add one PDF. Sample: a file name containing 'copy' answers as a duplicate."""
    name = file.filename or ""
    if not name.lower().endswith(".pdf"):
        raise ApiError(422, "UNSUPPORTED_FILE_TYPE", "Only PDF files can be added.")
    return sample.ACCEPTED_DUPLICATE if "copy" in name.lower() else sample.ACCEPTED


@router.get("/documents", tags=["Documents"], dependencies=SAMPLE)
def list_documents(
    slice: SliceQuery, status: m.DocumentStatus | None = None
) -> m.ItemList[m.Document]:
    """Every document with its status and any failure reason."""
    found = [d for d in sample.DOCUMENTS if status in (None, d.status)]
    return m.ItemList[m.Document](**slice.of(found))


@router.get(
    "/documents/{document_id}/file",
    tags=["Documents"],
    response_class=FileResponse,
    responses={200: {"content": {"application/pdf": {}}, "description": "The original PDF"}},
)
def get_document_file(document_id: UUID) -> FileResponse:
    """The original PDF, unchanged. A duplicate returns the first copy."""
    document = find_document(document_id)
    path = sample.file_path(document.duplicate_of or document.id)
    if path is None:
        raise ApiError(404, "FILE_NOT_IN_SAMPLES", "This sample document has no file.")
    return FileResponse(path, media_type="application/pdf", filename=document.file_name,
                        content_disposition_type="inline", headers=SAMPLE_HEADER)


# ----------------------------------------------------------------------- pages


@router.get("/documents/{document_id}/pages/{page_number}", tags=["Pages"], dependencies=SAMPLE)
def get_page(document_id: UUID, page_number: int) -> m.Page:
    """Text, word boxes, confidence and the image link for one page."""
    return find_page(document_id, page_number)


@router.get(
    "/documents/{document_id}/pages/{page_number}/image",
    tags=["Pages"],
    response_class=FileResponse,
    responses={200: {"content": {"image/png": {}}, "description": "The page as a PNG"}},
)
def get_page_image(document_id: UUID, page_number: int) -> FileResponse:
    """The page image. Word boxes are fractions of this image."""
    find_page(document_id, page_number)
    return FileResponse(sample.image_path(document_id, page_number), media_type="image/png",
                        headers=SAMPLE_HEADER)


# --------------------------------------------------------------- imports, jobs


@router.post("/imports", tags=["Imports and jobs"], status_code=202, dependencies=SAMPLE)
def start_import(request: m.ImportRequest) -> m.ImportProgress:
    """Import a folder on this PC. Poll GET /v1/imports/{id} for progress."""
    return sample.IMPORT_PROGRESS.model_copy(update={"folder_path": request.folder_path})


@router.get("/imports/{import_id}", tags=["Imports and jobs"], dependencies=SAMPLE)
def get_import(import_id: UUID) -> m.ImportProgress:
    if import_id != sample.IMPORT:
        raise ApiError(404, "IMPORT_NOT_FOUND", "This import does not exist.")
    return sample.IMPORT_PROGRESS


def find_job(job_id: UUID) -> m.Job:
    job = sample.JOBS.get(job_id)
    if job is None:
        raise ApiError(404, "JOB_NOT_FOUND", "This job does not exist.")
    return job


@router.get("/jobs/{job_id}", tags=["Imports and jobs"], dependencies=SAMPLE)
def get_job(job_id: UUID) -> m.Job:
    return find_job(job_id)


@router.post(
    "/jobs/{job_id}/retry",
    tags=["Imports and jobs"],
    status_code=202,
    dependencies=SAMPLE,
    responses={409: {"model": m.ErrorResponse}},
)
def retry_job(job_id: UUID) -> m.Job:
    """Restart a failed job with its attempts set back to zero."""
    job = find_job(job_id)
    if job.status != m.JobStatus.failed:
        raise ApiError(409, "JOB_NOT_FAILED", "Only a failed job can be retried.",
                       status=job.status)
    return sample.restarted(job)


# -------------------------------------------------------------------- entities


@router.get("/entities", tags=["Entities"], dependencies=SAMPLE)
def list_entities(slice: SliceQuery, type: m.ObjectType | None = None) -> m.ItemList[m.Entity]:
    """Entities and the pages that support them. Links come with a single entity."""
    found = [
        m.Entity(**e.model_dump(exclude={"links"}))
        for e in sample.ENTITIES.values()
        if type in (None, e.type)
    ]
    return m.ItemList[m.Entity](**slice.of(found))


@router.get("/entities/{entity_id}", tags=["Entities"], dependencies=SAMPLE)
def get_entity(entity_id: UUID) -> m.EntityWithLinks:
    entity = sample.ENTITIES.get(entity_id)
    if entity is None:
        raise ApiError(404, "ENTITY_NOT_FOUND", "This item does not exist.")
    return entity


# ---------------------------------------------------------- backup and restore


@router.post("/backups", tags=["Backup"], status_code=201, dependencies=SAMPLE)
def create_backup(request: m.BackupRequest) -> m.BackupResult:
    """Back up the database and originals. Sample: writes nothing."""
    path = PureWindowsPath(request.destination_folder) / "docintel-backup-20261222.zip"
    return sample.backup(str(path))


@router.post("/restores", tags=["Backup"], dependencies=SAMPLE)
def restore_backup(request: m.RestoreRequest) -> m.BackupResult:
    """Restore from a backup. Sample: changes nothing."""
    return sample.backup(request.backup_path)
