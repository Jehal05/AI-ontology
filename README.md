# Offline Document Intelligence: starter

The database, the API contract and sample responses. **Every endpoint returns invented
sample data.** OCR, extraction, real search, the installer and the screens are not built.

## Start it on Windows

Install Python 3.11 (64-bit) from python.org, including the `py` launcher. 3.11.9 is the
last 3.11 version with a Windows installer. Then, in this
folder:

```bat
run.bat
```

The first run installs packages and needs the internet. Later runs work offline. Open
http://127.0.0.1:8765/docs, and stop with Ctrl+C.

## Test it

After the first `run.bat`:

```bat
.venv\Scripts\python -m pytest
```

## Where things are

| Path | What it holds |
|---|---|
| `app/models.py` | The contract. The source of truth |
| `app/api/jehal.py`, `irai.py`, `alisha.py` | Each owner's endpoints |
| `app/samples/` | All sample data, and nothing else |
| `app/security.py` | The one place the session token is checked |
| `app/database.py`, `app/migrations/` | SQLite connection and tables |
| `ui/` | Irai's and Alisha's screens, served at `/ui` |
| `docs/CONTRACT.md` | One-page summary and open decisions |
| `docs/openapi.json` | The generated contract file |
| `docs/LICENCES.md` | Every component and its licence |

App data is kept in `%LOCALAPPDATA%\DocIntel`. Set `DOCINTEL_DATA_DIR` to change it.

## Replace a sample with the real thing

1. In your route file, call your code instead of `sample`.
2. Remove `dependencies=SAMPLE` (or `SAMPLE_HEADER`) from that route.
3. Delete the sample when nothing uses it.

## Change the contract

All three of us must agree first. Then edit `app/models.py`, run the line below, and
commit both files in one pull request. A test fails if you forget.

```bat
.venv\Scripts\python -m scripts.export_openapi
```

## Rules

No customer documents, no secrets and no app data in this repository.
