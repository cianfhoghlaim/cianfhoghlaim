"""Pydantic v2 schema contract test for `UoGTopic` & `UoGSyllabusDescriptor` (`schemas_src.types`)."""
from __future__ import annotations

from pydantic import BaseModel

from schemas_src import types


def test_structured_topic_list_schema_contract() -> None:
    topic_cls = getattr(types, "UoGTopic")
    desc_cls = getattr(types, "UoGSyllabusDescriptor")
    assert issubclass(topic_cls, BaseModel)
    assert issubclass(desc_cls, BaseModel)
    schema = topic_cls.model_json_schema()
    assert schema.get("title") == "UoGTopic"
    assert isinstance(schema.get("properties"), dict) and len(schema["properties"]) >= 1
