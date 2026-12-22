"""Write docs/openapi.json from the models. Run after every agreed contract change.

    python -m scripts.export_openapi
"""

import json

from app.config import PROJECT_ROOT
from app.main import create_app

TARGET = PROJECT_ROOT / "docs" / "openapi.json"


def main() -> None:
    text = json.dumps(create_app().openapi(), indent=2, ensure_ascii=False) + "\n"
    TARGET.write_text(text, encoding="utf-8", newline="\n")
    print(f"Wrote {TARGET}")


if __name__ == "__main__":
    main()
