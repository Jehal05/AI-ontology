"""Irai: metadata, search, review items and the activity log."""

from __future__ import annotations

import csv
import io
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, Response

from app import models as m
from app.api.common import SAMPLE, SAMPLE_HEADER, SliceQuery
from app.api.jehal import find_document
from app.errors import ApiError
from app.samples import data as sample

router = APIRouter()

SearchText = Annotated[str, Query(min_length=1, max_length=200)]
CSV_COLUMNS = ["file_name", "report_name", "unit", "year", "page_number", "match_type",
               "page_confidence", "snippet", "document_id"]


# -------------------------------------------------------------------- metadata


@router.get("/documents/{document_id}/metadata", tags=["Metadata"], dependencies=SAMPLE)
def get_metadata(document_id: UUID) -> m.DocumentMetadata:
    find_document(document_id)
    return sample.metadata(document_id)


@router.patch("/documents/{document_id}/metadata", tags=["Metadata"], dependencies=SAMPLE)
def correct_metadata(document_id: UUID, patch: m.MetadataPatch) -> m.DocumentMetadata:
    """Correct some fields. Sample: returns the result but does not save it."""
    find_document(document_id)
    unknown = sorted(patch.fields.keys() - sample.metadata(document_id).fields.keys())
    if unknown:
        raise ApiError(422, "UNKNOWN_FIELD", "This field is not configured.", fields=unknown)
    return sample.corrected(document_id, patch)


# ---------------------------------------------------------------------- search


@router.get("/search", tags=["Search"], dependencies=SAMPLE)
def search(
    q: SearchText,
    slice: SliceQuery,
    unit: str | None = None,
    year: int | None = None,
    match_type: m.MatchType | None = None,
) -> m.SearchResponse:
    """Ranked matches. Sample: always the E-101 results, whatever the text or
    filters. Search for 'nothing' to see an empty answer."""
    empty = q.strip().lower() == "nothing"
    return m.SearchResponse(
        query=q,
        facets=sample.NO_FACETS if empty else sample.FACETS,
        **slice.of([] if empty else sample.SEARCH_RESULTS),
    )


def csv_cell(value: object) -> str:
    """Stop Excel from running text from a report as a formula."""
    text = "" if value is None else str(value)
    return "'" + text if text.startswith(("=", "+", "-", "@", "\t", "\r")) else text


@router.get(
    "/search/export",
    tags=["Search"],
    response_class=Response,
    responses={200: {"content": {"text/csv": {}}, "description": "All matches as CSV"}},
)
def export_search(
    q: SearchText,
    unit: str | None = None,
    year: int | None = None,
    match_type: m.MatchType | None = None,
) -> Response:
    """The same results as /v1/search, all of them, as a CSV file."""
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(CSV_COLUMNS)
    for result in sample.SEARCH_RESULTS if q.strip().lower() != "nothing" else []:
        writer.writerow([csv_cell(getattr(result, column)) for column in CSV_COLUMNS])
    return Response(
        out.getvalue().encode("utf-8-sig"),  # The marker makes Excel read it as UTF-8.
        media_type="text/csv; charset=utf-8",
        headers=SAMPLE_HEADER | {"Content-Disposition": 'attachment; filename="search.csv"'},
    )


# --------------------------------------------------------- review and activity


@router.get("/review-items", tags=["Review"], dependencies=SAMPLE)
def list_review_items(
    slice: SliceQuery, status: m.ReviewStatus | None = None
) -> m.ItemList[m.ReviewItem]:
    found = [i for i in sample.REVIEW_ITEMS if status in (None, i.status)]
    return m.ItemList[m.ReviewItem](**slice.of(found))


@router.post(
    "/review-items/{item_id}/resolve",
    tags=["Review"],
    dependencies=SAMPLE,
    responses={409: {"model": m.ErrorResponse}},
)
def resolve_review_item(item_id: UUID, resolution: m.ReviewResolution) -> m.ReviewItem:
    """Save a correction, mark a page unreadable or retry a job. Sample: not saved."""
    item = next((i for i in sample.REVIEW_ITEMS if i.id == item_id), None)
    if item is None:
        raise ApiError(404, "REVIEW_ITEM_NOT_FOUND", "This review item does not exist.")
    if item.status == m.ReviewStatus.resolved:
        raise ApiError(409, "ALREADY_RESOLVED", "This item has already been resolved.")
    return sample.resolved(item, resolution)


@router.get("/activity", tags=["Activity"], dependencies=SAMPLE)
def list_activity(slice: SliceQuery) -> m.ItemList[m.ActivityEntry]:
    """Newest first."""
    return m.ItemList[m.ActivityEntry](**slice.of(sample.ACTIVITY))
