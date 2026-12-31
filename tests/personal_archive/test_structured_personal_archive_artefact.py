"""Pydantic v2 schema contract test for `UoGPersonalArchiveArtefact` (`schemas_src.types`)."""
from __future__ import annotations

from pydantic import BaseModel

from schemas_src import types


def test_structured_personal_archive_artefact_schema_contract() -> None:
    model_cls = getattr(types, "UoGPersonalArchiveArtefact")
    assert issubclass(model_cls, BaseModel)
    schema = model_cls.model_json_schema()
    assert schema.get("title") == "UoGPersonalArchiveArtefact"
    assert isinstance(schema.get("properties"), dict) and len(schema["properties"]) >= 1
