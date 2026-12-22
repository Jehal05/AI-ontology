# API contract v1: summary for Irai and Alisha

**Draft, 22 December 2026. Needs agreement from all three of us today.**

Start the API with `run.bat`, then open http://127.0.0.1:8765/docs to try every
endpoint. All of them return invented sample data for now, marked with the header
`X-Sample-Data: true`. The exact contract is `docs/openapi.json`.

## Rules

- Base address: `http://127.0.0.1:8765/v1`. It answers only on the same PC.
- Send `X-Session-Token` with every request. It is checked from 23 December. Never put
  it in a web address or a log.
- IDs are random UUIDs and never change. Times are UTC.
- Confidence is 0 to 1. Below 0.80, `low_confidence` is true.
- Word boxes have `x`, `y`, `width` and `height` as fractions of the page, from the top
  left. Multiply by the displayed image size at any zoom.
- Lists return `items`, `total`, `limit` and `offset`.
- Every error looks like this. Test `code`, show `message`:

```json
{"error": {"code": "PAGE_NOT_FOUND", "message": "This page does not exist...", "details": {}}}
```

## Endpoints

| Endpoint | Use | Owner |
|---|---|---|
| `POST /documents` | Add one PDF, as a form upload named `file` | Jehal |
| `GET /documents?status=` | All documents, with status and failure reason | Jehal |
| `POST /imports` | Import a folder: `{"folder_path": "..."}` | Jehal |
| `GET /imports/{id}` | Progress, counts by status, and each file | Jehal |
| `GET /jobs/{id}`, `POST /jobs/{id}/retry` | Job state; restart a failed job | Jehal |
| `GET /documents/{id}/file` | The original PDF | Jehal |
| `GET /documents/{id}/pages/{n}` | Text, word boxes, confidence, image link | Jehal |
| `GET /documents/{id}/pages/{n}/image` | The page as a PNG | Jehal |
| `GET /entities?type=`, `GET /entities/{id}` | Entities; one entity with its links | Jehal |
| `POST /backups`, `POST /restores` | Result, document count, hash check | Jehal |
| `GET`, `PATCH /documents/{id}/metadata` | Read or correct fields | Irai |
| `GET /search?q=&unit=&year=&match_type=` | Ranked matches and filter counts | Irai |
| `GET /search/export` | All matches as CSV | Irai |
| `GET /review-items?status=` | Items waiting for a person | Irai |
| `POST /review-items/{id}/resolve` | `save_correction`, `mark_unreadable` or `retry_job` | Irai |
| `GET /activity` | Activity log, newest first | Irai |
| `GET /ontology` | Version, types and links | Alisha |

## Useful samples

| To see | Use |
|---|---|
| Every status | `GET /documents` |
| Highlights on two pages | document `a97e15ec-208f-45e9-a3ac-872ee4e9d151` |
| Low-confidence page, missing year | document `86c9b4e6-bc63-4f16-87aa-d20f43ff5a0d` |
| E-101 in unit 5: three spellings, a finding and an action | entity `f0dcd481-90f0-4076-8659-ad501ee0cfee` |
| E-101 in unit 7: no findings | entity `0e58894e-8923-4cf1-bac8-fc0dd7bbf317` |
| No search results | `GET /search?q=nothing` |
| Duplicate upload | upload a file with "copy" in its name |

Samples do not react to search text or filters, and corrections are not saved.

## To decide together today

1. **Page images and the token.** An `<img>` tag cannot send a header. Proposed: fetch
   the image in code and show it as a blob URL. The alternative is a cookie.
2. **One address for screens and API.** Proposed: screens are served from `/ui`, so no
   CORS rules are needed.
3. **Duplicates.** Proposed: each duplicate gets its own document row, with
   `duplicate_of` and no job. This differs slightly from the plan's "a job for each file".
4. **Three attempts in total**, not one try plus three retries. A manual retry starts
   again from zero.
5. **Unit is text and year is a number**, for example `"5"` and `2023`.
6. **Page mentions are evidence, not links.** An entity lists its pages in `evidence`.
   `links` joins only units, equipment, findings and actions.
7. **Names in the ontology** (Alisha): link names such as `part_of` and `about`, and the
   finding and action statuses `open` and `closed`, are placeholders.
8. **Fixed port 8765.** Irai to decide whether the installed app should pick a free port.
