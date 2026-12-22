"""Alisha: the ontology."""

from __future__ import annotations

from fastapi import APIRouter

from app import models as m
from app.api.common import SAMPLE
from app.samples import data as sample

router = APIRouter()


@router.get("/ontology", tags=["Ontology"], dependencies=SAMPLE)
def get_ontology() -> m.Ontology:
    """The current version and its types. Sample: a draft taken from the plan."""
    return sample.ONTOLOGY
