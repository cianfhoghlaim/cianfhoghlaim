"""Pydantic v2 schema contract test for `UoGAssignment` (`schemas_src.types`)."""
from __future__ import annotations

from pydantic import BaseModel

from schemas_src import types


def test_structured_assignment_schema_contract() -> None:
    model_cls = getattr(types, "UoGAssignment")
    assert issubclass(model_cls, BaseModel)
    schema = model_cls.model_json_schema()
    assert schema.get("title") == "UoGAssignment"
    assert isinstance(schema.get("properties"), dict) and len(schema["properties"]) >= 1
