"""SAMPLE DATA. Everything here is invented. Nothing is read from the database.

Each route calls one name from this file. When the real feature is ready, change
the route and delete the sample. IDs are fixed so teammates can rely on them.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

from app import models as m
from app.config import REVIEW_THRESHOLD

ASSETS = Path(__file__).parent / "assets"
MANIFEST = json.loads((ASSETS / "manifest.json").read_text(encoding="utf-8"))
USER = "SAMPLE-PC\\sample.user"


def at(hour: int, minute: int = 0) -> datetime:
    return datetime(2026, 12, 22, hour, minute, tzinfo=UTC)


# ----------------------------------------------------------------- fixed IDs

PUMP = UUID("a97e15ec-208f-45e9-a3ac-872ee4e9d151")
EXCHANGER = UUID("68825268-597d-4a9c-b6fe-884c689b0e68")
NOTE = UUID("86c9b4e6-bc63-4f16-87aa-d20f43ff5a0d")
DUPLICATE = UUID("ffef304a-d653-4066-a6bc-2416ea212478")
CORRUPT = UUID("68eb38b7-9dea-4d6c-be6b-67971191c854")
QUEUED = UUID("6ee116fc-6d75-476e-b1ac-a68c2ae711dd")
READING = UUID("ff4e833a-7bdd-47e4-998f-fbc03f03aa48")

IMPORT = UUID("33cf9eab-90f1-4b87-8af3-773a852d42af")

UNIT_5 = UUID("24e08fc1-d503-46e9-aec4-00dda320c21f")
UNIT_7 = UUID("ec09564d-d493-4f7b-be0d-78595ec968f9")
E101_UNIT_5 = UUID("f0dcd481-90f0-4076-8659-ad501ee0cfee")
E101_UNIT_7 = UUID("0e58894e-8923-4cf1-bac8-fc0dd7bbf317")
FINDING = UUID("78d047cc-2222-4c63-961c-bf2dad6f60cd")
ACTION = UUID("4421de8a-f87b-4b21-8d3e-d544f3bc2ab0")

BACKUP = UUID("d722457f-ade3-4b88-ae13-fccb5cb8785d")

# ------------------------------------------------------------ documents, files

ASSET_OF = {
    PUMP: "pump-unit5-2023",
    EXCHANGER: "exchanger-unit7-2024",
    NOTE: "maintenance-note-unit5",
    CORRUPT: "corrupt",
}

JOB_OF = {
    PUMP: UUID("c8f60b5b-d26b-4105-af1e-bf854f083576"),
    EXCHANGER: UUID("a34a9a8f-aa11-437d-a26c-01520d80e2a7"),
    NOTE: UUID("ecf9c28c-bb7e-4c71-8d7b-c5a3d66d620c"),
    CORRUPT: UUID("faff1a77-0797-464d-b61d-a8d57e1eb2e5"),
    QUEUED: UUID("2c82c81e-616d-4b9b-9ddf-4cea2e69f46f"),
    READING: UUID("f25ee2ba-7ce3-44c8-82f1-61a2bcfff648"),
}

FAILURE = "The file is damaged and cannot be opened."


def _document(
    id: UUID, folder: str | None, name: str, status: m.DocumentStatus, minute: int, **extra
) -> m.Document:
    asset = MANIFEST.get(ASSET_OF.get(id, ""), {})
    values = {
        "sha256": asset.get("sha256"),
        "size_bytes": asset.get("size_bytes"),
        "page_count": len(asset["pages"]) if asset.get("pages") else None,
    } | extra
    return m.Document(
        id=id,
        file_name=name,
        folder_path=folder,
        status=status,
        job_id=JOB_OF.get(id),
        created_at=at(9, minute),
        **values,
    )


S = m.DocumentStatus
DOCUMENTS = [
    _document(PUMP, r"Unit 5\2023", "Pump Inspection Report.pdf", S.indexed, 0),
    _document(EXCHANGER, r"Unit 7\2024", "Exchanger Inspection Report.pdf", S.indexed, 1),
    _document(NOTE, "Unit 5", "Maintenance Note.pdf", S.needs_review, 2),
    _document(
        DUPLICATE,
        r"Unit 5\2023",
        "Pump Inspection Report - Copy.pdf",
        S.duplicate,
        3,
        sha256=MANIFEST["pump-unit5-2023"]["sha256"],
        size_bytes=MANIFEST["pump-unit5-2023"]["size_bytes"],
        page_count=2,
        duplicate_of=PUMP,
    ),
    _document(
        CORRUPT,
        r"Unit 7\2024",
        "Valve Report.pdf",
        S.failed,
        4,
        failure_code="PDF_CORRUPT",
        failure_reason=FAILURE,
    ),
    _document(QUEUED, None, "Compressor Report.pdf", S.queued, 30, sha256="0" * 64, size_bytes=48211),
    _document(READING, None, "Vessel Report.pdf", S.reading, 31, sha256="1" * 64, size_bytes=90412,
              page_count=12),
]
DOCUMENT_BY_ID = {d.id: d for d in DOCUMENTS}


def file_path(document_id: UUID) -> Path | None:
    name = ASSET_OF.get(document_id)
    return ASSETS / MANIFEST[name]["file"] if name else None


ACCEPTED = m.DocumentAccepted(document_id=QUEUED, job_id=JOB_OF[QUEUED], status=S.queued)
ACCEPTED_DUPLICATE = m.DocumentAccepted(
    document_id=DUPLICATE, job_id=None, status=S.duplicate, duplicate_of=PUMP
)

# --------------------------------------------------------------- imports, jobs

_IMPORTED = [d for d in DOCUMENTS if d.folder_path]

IMPORT_PROGRESS = m.ImportProgress(
    id=IMPORT,
    folder_path=r"C:\Samples\Reports",
    status=m.ImportStatus.completed,
    total_files=len(_IMPORTED),
    counts={status: sum(d.status == status for d in _IMPORTED) for status in S},
    files=[
        m.ImportFile(file_name=d.file_name, document_id=d.id, job_id=d.job_id, status=d.status)
        for d in _IMPORTED
    ],
    created_at=at(9),
    finished_at=at(9, 12),
)


def _job(document_id: UUID, status: m.JobStatus, stage: m.JobStage, **extra) -> m.Job:
    done = status in (m.JobStatus.succeeded, m.JobStatus.failed)
    values = {
        "attempts": 0 if status == m.JobStatus.queued else 1,
        "error_code": None,
        "error_message": None,
        "started_at": None if status == m.JobStatus.queued else at(9, 32),
        "finished_at": at(9, 40) if done else None,
    } | extra
    return m.Job(
        id=JOB_OF[document_id],
        document_id=document_id,
        status=status,
        stage=stage,
        created_at=DOCUMENT_BY_ID[document_id].created_at,
        **values,
    )


JOBS = {
    job.id: job
    for job in [
        _job(PUMP, m.JobStatus.succeeded, m.JobStage.indexing),
        _job(EXCHANGER, m.JobStatus.succeeded, m.JobStage.indexing),
        _job(NOTE, m.JobStatus.succeeded, m.JobStage.indexing),
        _job(CORRUPT, m.JobStatus.failed, m.JobStage.intake, attempts=3,
             error_code="PDF_CORRUPT", error_message=FAILURE),
        _job(QUEUED, m.JobStatus.queued, m.JobStage.intake),
        _job(READING, m.JobStatus.running, m.JobStage.ocr),
    ]
}


def restarted(job: m.Job) -> m.Job:
    return job.model_copy(
        update={"status": m.JobStatus.queued, "attempts": 0, "error_code": None,
                "error_message": None, "started_at": None, "finished_at": None}
    )


# ----------------------------------------------------------------------- pages


def page(document_id: UUID, number: int) -> m.Page | None:
    pages = MANIFEST.get(ASSET_OF.get(document_id, ""), {}).get("pages", [])
    if not 1 <= number <= len(pages):
        return None
    raw = pages[number - 1]
    return m.Page(
        document_id=document_id,
        page_number=number,
        page_count=len(pages),
        text=raw["text"],
        text_source=m.TextSource.ocr,
        confidence=raw["confidence"],
        low_confidence=raw["confidence"] < REVIEW_THRESHOLD,
        engine="sample-engine 0.0",
        image_url=f"/v1/documents/{document_id}/pages/{number}/image",
        image_width=raw["width"],
        image_height=raw["height"],
        words=raw["words"],
    )


def image_path(document_id: UUID, number: int) -> Path:
    return ASSETS / MANIFEST[ASSET_OF[document_id]]["pages"][number - 1]["image_file"]


def boxes(document_id: UUID, number: int, phrase: str) -> list[m.WordBox]:
    """The word boxes for the first place a phrase appears on a sample page."""
    words = page(document_id, number).words
    wanted = phrase.split()
    for start in range(len(words)):
        run = words[start : start + len(wanted)]
        if [w.text for w in run] == wanted:
            return run
    raise LookupError(f"{phrase!r} is not on page {number}")


# -------------------------------------------------------------------- metadata


def _field(value, origin, **extra) -> m.MetadataField:
    return m.MetadataField(value=value, origin=origin, **extra)


O = m.Origin
METADATA = {
    PUMP: {
        "unit": _field("5", O.folder),
        "year": _field(2023, O.folder),
        "report_name": _field("Pump Inspection Report", O.file_name),
        "report_date": _field("2023-03-14", O.page_content, page_number=1, confidence=0.97),
    },
    # The folder said 2023 and the page said 2024. A person chose 2024.
    EXCHANGER: {
        "unit": _field("7", O.folder),
        "year": _field(
            2024,
            O.person,
            changed_by=USER,
            changed_at=at(10, 5),
            history=[
                m.MetadataChange(old_value=None, new_value=2024, changed_by=USER, changed_at=at(10, 5))
            ],
        ),
        "report_name": _field("Heat Exchanger Inspection Report", O.page_content, page_number=1,
                              confidence=0.95),
        "report_date": _field("2024-09-02", O.page_content, page_number=1, confidence=0.95),
    },
    NOTE: {
        "unit": _field("5", O.folder),
        "year": _field(None, None),
        "report_name": _field("Maintenance Note", O.file_name),
        "report_date": _field(None, None),
    },
}


def metadata(document_id: UUID) -> m.DocumentMetadata:
    empty = {name: _field(None, None) for name in ("unit", "year", "report_name", "report_date")}
    return m.DocumentMetadata(document_id=document_id, fields=METADATA.get(document_id, empty))


def corrected(document_id: UUID, patch: m.MetadataPatch) -> m.DocumentMetadata:
    fields = dict(metadata(document_id).fields)
    for name, value in patch.fields.items():
        old = fields[name]
        change = m.MetadataChange(
            old_value=old.value, new_value=value, changed_by=USER, changed_at=at(11)
        )
        fields[name] = _field(value, O.person, changed_by=USER, changed_at=at(11),
                              history=[*old.history, change])
    return m.DocumentMetadata(document_id=document_id, fields=fields)


# -------------------------------------------------------------------- entities


def _evidence(document_id: UUID, number: int, text: str, method: str) -> m.Evidence:
    found = boxes(document_id, number, text)
    return m.Evidence(
        document_id=document_id,
        document_name=DOCUMENT_BY_ID[document_id].file_name,
        year=metadata(document_id).fields["year"].value,
        page_number=number,
        source_text=text,
        confidence=min(w.confidence for w in found),
        method=method,
        boxes=found,
    )


TAG = "rule:equipment_tag"
UNIT = "rule:unit_heading"
FINDING_TEXT = "Outboard bearing of E-101 shows wear on the inner race."
ACTION_TEXT = "Replace the outboard bearing of E-101 at the next shutdown."


def _entity(id: UUID, type: m.ObjectType, label: str, properties: dict, evidence, links=()):
    return m.EntityWithLinks(
        id=id, type=type, label=label, properties=properties, ontology_version="0.1-draft",
        evidence=evidence, links=list(links),
    )


def _link(type: str, direction: str, id: UUID, target: m.ObjectType, label: str, evidence):
    return m.EntityLink(type=type, direction=direction, entity_id=id, entity_type=target,
                        entity_label=label, evidence=evidence)


def _equipment(unit: str, equipment_type: str, spellings: list[str]) -> dict:
    return {"tag": "E-101", "normalized_tag": "E101", "unit": unit,
            "equipment_type": equipment_type, "spellings": spellings}


OT = m.ObjectType
_unit5 = [_evidence(PUMP, 1, "Unit 5", UNIT), _evidence(NOTE, 1, "Unit 5", UNIT)]
_unit7 = [_evidence(EXCHANGER, 1, "Unit 7", UNIT)]
_pump = [
    _evidence(PUMP, 1, "E-101", TAG),
    _evidence(PUMP, 1, "E101", TAG),
    _evidence(PUMP, 2, "E-101", TAG),
    _evidence(NOTE, 1, "E 101", TAG),
]
_exchanger = [_evidence(EXCHANGER, 1, "E-101", TAG)]
_finding = [_evidence(PUMP, 2, FINDING_TEXT, "rule:finding_heading")]
_action = [_evidence(PUMP, 2, ACTION_TEXT, "rule:action_heading")]

ENTITIES = {
    e.id: e
    for e in [
        _entity(UNIT_5, OT.unit, "Unit 5", {"name": "Unit 5", "code": "5"}, _unit5, [
            _link("part_of", "incoming", E101_UNIT_5, OT.equipment, "E-101 (Unit 5)", _pump[:1])]),
        _entity(UNIT_7, OT.unit, "Unit 7", {"name": "Unit 7", "code": "7"}, _unit7, [
            _link("part_of", "incoming", E101_UNIT_7, OT.equipment, "E-101 (Unit 7)", _exchanger)]),
        _entity(E101_UNIT_5, OT.equipment, "E-101 (Unit 5)",
                _equipment("5", "pump", ["E-101", "E101", "E 101"]), _pump, [
            _link("part_of", "outgoing", UNIT_5, OT.unit, "Unit 5", _pump[:1]),
            _link("about", "incoming", FINDING, OT.finding, FINDING_TEXT, _finding)]),
        _entity(E101_UNIT_7, OT.equipment, "E-101 (Unit 7)",
                _equipment("7", "heat exchanger", ["E-101"]), _exchanger, [
            _link("part_of", "outgoing", UNIT_7, OT.unit, "Unit 7", _exchanger)]),
        _entity(FINDING, OT.finding, FINDING_TEXT,
                {"summary": FINDING_TEXT, "date": "2023-03-14", "status": "open"}, _finding, [
            _link("about", "outgoing", E101_UNIT_5, OT.equipment, "E-101 (Unit 5)", _finding),
            _link("addresses", "incoming", ACTION, OT.action, ACTION_TEXT, _action)]),
        _entity(ACTION, OT.action, ACTION_TEXT,
                {"summary": ACTION_TEXT, "status": "open"}, _action, [
            _link("addresses", "outgoing", FINDING, OT.finding, FINDING_TEXT, _action)]),
    ]
}

# ---------------------------------------------------------------------- search


def _result(document_id: UUID, number: int, words: str, snippet: str, score: float):
    fields, source = metadata(document_id).fields, page(document_id, number)
    return m.SearchResult(
        document_id=document_id,
        file_name=DOCUMENT_BY_ID[document_id].file_name,
        report_name=fields["report_name"].value,
        unit=fields["unit"].value,
        year=fields["year"].value,
        page_number=number,
        match_type=m.MatchType.tag,
        score=score,
        snippet=snippet,
        boxes=boxes(document_id, number, words),
        page_confidence=source.confidence,
        low_confidence=source.low_confidence,
    )


SEARCH_RESULTS = [
    _result(PUMP, 1, "E-101", "Equipment E-101 was inspected during the planned shutdown.", 9.4),
    _result(PUMP, 2, "E-101", FINDING_TEXT, 8.9),
    _result(EXCHANGER, 1, "E-101", "Exchanger E-101 was hydrotested and no leaks were seen.", 8.7),
    _result(NOTE, 1, "E 101", "Checked E 101 after a noise complaint from the night shift.", 6.1),
]


def _facet(name: str) -> list[m.FacetValue]:
    values = [getattr(r, name) for r in SEARCH_RESULTS if getattr(r, name) is not None]
    return [m.FacetValue(value=v, count=values.count(v)) for v in sorted(set(values))]


FACETS = m.Facets(unit=_facet("unit"), year=_facet("year"), match_type=_facet("match_type"))
NO_FACETS = m.Facets(unit=[], year=[], match_type=[])

# --------------------------------------------------------- review and activity

REVIEW_ITEMS = [
    m.ReviewItem(
        id=UUID("c44e281e-707e-4f9d-a1eb-b08c09bd33ec"),
        reason=m.ReviewReason.missing_field,
        message="No year was found in the folder, the file name or the page.",
        status=m.ReviewStatus.open,
        document_id=NOTE, file_name="Maintenance Note.pdf",
        page_number=1, job_id=None, field_name="year", created_at=at(9, 41),
    ),
    m.ReviewItem(
        id=UUID("69c6cdb5-e561-41fe-8308-9b0f2ba695ed"),
        reason=m.ReviewReason.low_confidence_page,
        message="Page 1 was hard to read. Please check it.",
        status=m.ReviewStatus.open,
        document_id=NOTE, file_name="Maintenance Note.pdf",
        page_number=1, job_id=None, field_name=None, created_at=at(9, 41),
    ),
    m.ReviewItem(
        id=UUID("028bc4f3-6d0e-4d79-87d7-d66f4873ebb3"),
        reason=m.ReviewReason.failed_job,
        message=FAILURE,
        status=m.ReviewStatus.open,
        document_id=CORRUPT, file_name="Valve Report.pdf",
        page_number=None, job_id=JOB_OF[CORRUPT], field_name=None, created_at=at(9, 42),
    ),
    m.ReviewItem(
        id=UUID("503b9ed0-cbdd-4eb2-9cd7-9b3ef4d33805"),
        reason=m.ReviewReason.conflicting_field,
        message="The folder and the page give different years.",
        status=m.ReviewStatus.resolved,
        document_id=EXCHANGER, file_name="Exchanger Inspection Report.pdf",
        page_number=1, job_id=None, field_name="year",
        candidates=[
            m.MetadataCandidate(value=2023, origin=O.folder),
            m.MetadataCandidate(value=2024, origin=O.page_content, page_number=1, confidence=0.95),
        ],
        resolution=m.ReviewResolution(action=m.ReviewAction.save_correction, fields={"year": 2024}),
        resolved_by=USER, created_at=at(9, 43), resolved_at=at(10, 5),
    ),
]


def resolved(item: m.ReviewItem, resolution: m.ReviewResolution) -> m.ReviewItem:
    return item.model_copy(
        update={"status": m.ReviewStatus.resolved, "resolution": resolution,
                "resolved_by": USER, "resolved_at": at(11)}
    )


ACTIVITY = [
    m.ActivityEntry(id=4, at=at(10, 30), windows_user=USER, action="search.exported",
                    subject_type=None, subject_id=None, details={"rows": 4}),
    m.ActivityEntry(id=3, at=at(10, 5), windows_user=USER, action="metadata.corrected",
                    subject_type="document", subject_id=str(EXCHANGER),
                    details={"field": "year", "old": None, "new": 2024}),
    m.ActivityEntry(id=2, at=at(9, 12), windows_user=USER, action="import.completed",
                    subject_type="import", subject_id=str(IMPORT), details={"files": 5}),
    m.ActivityEntry(id=1, at=at(9), windows_user=USER, action="import.started",
                    subject_type="import", subject_id=str(IMPORT)),
]

# ---------------------------------------------------------- backup and restore


def backup(path: str) -> m.BackupResult:
    return m.BackupResult(
        id=BACKUP, backup_path=path, document_count=len(DOCUMENTS),
        hash_check=m.HashCheck(files_checked=6, files_matched=6, passed=True),
        completed_at=at(12),
    )


# -------------------------------------------------------------------- ontology
# Placeholder built from the plan's table. Alisha's schema file replaces it.


def _prop(name: str, data_type: str = "text", required: bool = True, allowed=None):
    return m.PropertyDefinition(name=name, data_type=data_type, required=required,
                                allowed_values=allowed)


def _rule(name: str, target: m.ObjectType, minimum: int, maximum: int | None = None):
    return m.LinkDefinition(name=name, target=target, minimum=minimum, maximum=maximum)


ONTOLOGY = m.Ontology(
    version="0.1-draft",
    object_types=[
        m.ObjectTypeDefinition(
            name=OT.document, description="One report file.",
            properties=[_prop("name"), _prop("year", "integer", False), _prop("date", "date", False)],
            links=[_rule("has_page", OT.page, 1), _rule("covers", OT.unit, 1)]),
        m.ObjectTypeDefinition(
            name=OT.page, description="One page of a document.",
            properties=[_prop("number", "integer"), _prop("confidence", "number")],
            links=[_rule("belongs_to", OT.document, 1, 1)]),
        m.ObjectTypeDefinition(
            name=OT.unit, description="A plant unit.",
            properties=[_prop("name"), _prop("code")],
            links=[_rule("contains", OT.equipment, 0)]),
        m.ObjectTypeDefinition(
            name=OT.equipment, description="One tagged item in one unit.",
            properties=[_prop("tag"), _prop("normalized_tag"), _prop("unit"),
                        _prop("equipment_type", required=False), _prop("spellings", "text list")],
            links=[_rule("part_of", OT.unit, 1, 1), _rule("mentioned_on", OT.page, 1)]),
        m.ObjectTypeDefinition(
            name=OT.finding, description="Something observed about equipment.",
            properties=[_prop("summary"), _prop("date", "date", False),
                        _prop("status", allowed=["open", "closed"])],
            links=[_rule("about", OT.equipment, 1), _rule("supported_by", OT.page, 1)]),
        m.ObjectTypeDefinition(
            name=OT.action, description="Work recommended to address a finding.",
            properties=[_prop("summary"), _prop("status", allowed=["open", "closed"])],
            links=[_rule("addresses", OT.finding, 1), _rule("supported_by", OT.page, 1)]),
    ],
    link_properties=[_prop("source_page"), _prop("source_text"), _prop("method"),
                     _prop("confidence", "number")],
)
