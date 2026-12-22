"""Small helpers shared by the three route files."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Annotated, Any

from fastapi import Depends, Query, Response


def _mark(response: Response) -> None:
    response.headers["X-Sample-Data"] = "true"


# Put on every route that still returns sample data. Remove it with the sample.
SAMPLE = [Depends(_mark)]
SAMPLE_HEADER = {"X-Sample-Data": "true"}  # For file responses.


class Slice:
    """?limit= and ?offset= for every list."""

    def __init__(
        self,
        limit: Annotated[int, Query(ge=1, le=500)] = 100,
        offset: Annotated[int, Query(ge=0)] = 0,
    ) -> None:
        self.limit = limit
        self.offset = offset

    def of(self, items: Sequence[Any]) -> dict[str, Any]:
        return {
            "items": items[self.offset : self.offset + self.limit],
            "total": len(items),
            "limit": self.limit,
            "offset": self.offset,
        }


SliceQuery = Annotated[Slice, Depends()]
