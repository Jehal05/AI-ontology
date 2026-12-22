# Components and licences

Add a row whenever you add a package, model or file. Licences were read from each
package's own metadata on 22 December 2026. Checksums are still to be added for the
installer (DI-203).

## Shipped with the app

| Component | Version | Licence | Source |
|---|---|---|---|
| fastapi | 0.168.4 | MIT | PyPI |
| uvicorn | 0.58.0 | BSD-3-Clause | PyPI |
| python-multipart | 0.0.37 | Apache-2.0 | PyPI |
| pydantic | 2.14.4 | MIT | PyPI |
| pydantic-core | 2.50.5 | MIT | PyPI |
| starlette | 1.11.2 | BSD-3-Clause | PyPI |
| annotated-doc | 0.0.7 | MIT | PyPI |
| annotated-types | 0.8.0 | MIT | PyPI |
| anyio | 4.16.0 | MIT | PyPI |
| click | 8.5.1 | BSD-3-Clause | PyPI |
| colorama (Windows only) | 0.4.6 | BSD-3-Clause | PyPI |
| h11 | 0.16.0 | MIT | PyPI |
| idna | 3.22 | BSD-3-Clause | PyPI |
| opentelemetry-api | 1.46.2 | Apache-2.0 | PyPI. Required by FastAPI; sending is switched off |
| typing-extensions | 4.16.0 | PSF-2.0 | PyPI |
| typing-inspection | 0.4.5 | MIT | PyPI |
| swagger-ui-dist (`app/swagger_ui`) | 5.36.0 | Apache-2.0 | npm. Licence files are in the folder |
| Python | 3.11 | PSF-2.0 | python.org |

## Developers only, not shipped

| Component | Version | Licence |
|---|---|---|
| pytest | 9.2.0 | MIT |
| httpx2, httpcore2 | 2.18.1 | BSD-3-Clause |
| pillow | 13.0.0 | MIT-CMU |
| iniconfig | 2.3.1 | MIT |
| packaging | 26.4 | Apache-2.0 or BSD-2-Clause |
| pluggy | 1.7.0 | MIT |
| pygments | 2.21.0 | BSD-2-Clause |
| truststore | 0.10.5 | MIT |

Not allowed: PyMuPDF (AGPL).
