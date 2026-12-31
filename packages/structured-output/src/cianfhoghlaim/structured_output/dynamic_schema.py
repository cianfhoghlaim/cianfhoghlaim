"""Runtime dynamic Pydantic v2 schema builder (`pydantic.create_model`)."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field, create_model

from .base import StructuredModel

_PRIMITIVE_TYPE_MAP: dict[str, type[Any]] = {
    "string": str,
    "str": str,
    "int": int,
    "integer": int,
    "float": float,
    "number": float,
    "bool": bool,
    "boolean": bool,
    "dict": dict[str, Any],
    "list": list[Any],
}


class DynamicClassBuilder:
    """Mutable field registry for a single dynamic Pydantic v2 model."""

    def __init__(self, name: str, base: type[BaseModel] = StructuredModel) -> None:
        self.name = name
        self.base = base
        self._fields: dict[str, tuple[Any, Any]] = {}

    def add_property(
        self,
        name: str,
        field_type: str | type[Any] = str,
        *,
        default: Any = None,
        description: str | None = None,
    ) -> DynamicClassBuilder:
        resolved = (
            _PRIMITIVE_TYPE_MAP.get(field_type.lower(), Any)
            if isinstance(field_type, str)
            else field_type
        )
        if default is None:
            resolved_optional = resolved | None
            self._fields[name] = (
                resolved_optional,
                Field(default=None, description=description),
            )
        else:
            self._fields[name] = (
                resolved,
                Field(default=default, description=description),
            )
        return self

    def build(self) -> type[BaseModel]:
        return create_model(self.name, __base__=self.base, **self._fields)  # type: ignore[call-overload]


class DynamicSchemaBuilder:
    """Runtime dynamic schema builder using `pydantic.create_model()`.

    Dynamically constructed schemas immediately produce valid Pydantic v2 classes
    and JSON Schema 2020-12 payloads for constrained decoding.
    """

    def __init__(self) -> None:
        self._classes: dict[str, DynamicClassBuilder] = {}

    def class_builder(
        self,
        name: str,
        base: type[BaseModel] = StructuredModel,
    ) -> DynamicClassBuilder:
        if name not in self._classes:
            self._classes[name] = DynamicClassBuilder(name, base=base)
        return self._classes[name]

    def __getattr__(self, name: str) -> DynamicClassBuilder:
        if name.startswith("_"):
            raise AttributeError(name)
        return self.class_builder(name)

    @staticmethod
    def string() -> type[str]:
        return str

    @staticmethod
    def int() -> type[int]:
        return int

    @staticmethod
    def float() -> type[float]:
        return float

    @staticmethod
    def bool() -> type[bool]:
        return bool

    def build_model(self, name: str) -> type[BaseModel]:
        return self.class_builder(name).build()

    def build_all(self) -> dict[str, type[BaseModel]]:
        return {name: builder.build() for name, builder in self._classes.items()}


__all__ = ["DynamicClassBuilder", "DynamicSchemaBuilder"]
