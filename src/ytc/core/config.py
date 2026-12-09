# Config models
from __future__ import annotations

from abc import abstractmethod
from functools import cached_property
from typing import TYPE_CHECKING, Annotated, ClassVar, Literal, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    SerializationInfo,
    SerializerFunctionWrapHandler,
    model_serializer,
    model_validator,
)

from ytc.core.hashing import stable_hash

if TYPE_CHECKING:
    from transformers import BitsAndBytesConfig


# Errors
class InvalidConfigError(Exception):
    pass


# Classes
class _ConfigBase(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    RUNTIME_FIELDS: ClassVar[frozenset[str]] = frozenset()

    @classmethod
    def __pydantic_init_subclass__(cls, **kwargs):
        super().__pydantic_init_subclass__(**kwargs)

        if cls.__name__.startswith("_"):
            return

        if "RUNTIME_FIELDS" not in cls.__dict__:
            raise TypeError(f"{cls.__name__} must declare RUNTIME_FIELDS!")

        unknown = cls.RUNTIME_FIELDS - cls.model_fields.keys()

        if unknown:
            raise TypeError(f"{cls.__name__}.RUNTIME_FIELDS has unknown fields: {sorted(unknown)}")

    @model_serializer(mode="wrap")
    def _serialize(self, handler: SerializerFunctionWrapHandler, info: SerializationInfo) -> dict:
        data = handler(self)

        if info.context and info.context.get("identity"):
            for name in self.RUNTIME_FIELDS:
                data.pop(name, None)

        return data

    @property
    def identity(self) -> dict:
        return self.model_dump(mode="json", context={"identity": True})

    @cached_property
    def identity_hash(self) -> str:
        return stable_hash(self.identity)


## Quantization Classes
class _QuantBase(_ConfigBase):
    @abstractmethod
    def to_bnb(self) -> BitsAndBytesConfig:
        pass


class Quant4Bit(_QuantBase):
    RUNTIME_FIELDS: ClassVar[frozenset[str]] = frozenset()

    bit: Annotated[Literal[4], Field(default=4)]
    quant_type: Annotated[Literal["nf4", "fp4"], Field(default="nf4")]
    compute_dtype: Annotated[Literal["float16", "bfloat16"], Field(default="bfloat16")]

    def to_bnb(self) -> BitsAndBytesConfig:
        from transformers import BitsAndBytesConfig

        return BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type=self.quant_type,
            bnb_4bit_compute_dtype=self.compute_dtype,
        )


class Quant8Bit(_QuantBase):
    RUNTIME_FIELDS: ClassVar[frozenset[str]] = frozenset()

    bit: Annotated[Literal[8], Field(default=8)]

    def to_bnb(self) -> BitsAndBytesConfig:
        from transformers import BitsAndBytesConfig

        return BitsAndBytesConfig(load_in_8bit=True)


QuantizationConfig = Annotated[Quant4Bit | Quant8Bit, Field(discriminator="bit")]


## Model Classes
class ModelSpec(_ConfigBase):
    RUNTIME_FIELDS: ClassVar[frozenset[str]] = frozenset({"device"})

    name: str
    quantization_config: Annotated[QuantizationConfig | None, Field(default=None)]
    device: Annotated[Literal["cpu", "cuda", "auto"], Field(default="auto")]

    @model_validator(mode="after")
    def validate_quant_device_pair(self) -> Self:
        if self.device == "cpu" and self.quantization_config is not None:
            raise ValueError("Cannot quantize when device is set to 'cpu'")

        return self


# Chunker Classes
class CharacterChunkerConfig(_ConfigBase):
    RUNTIME_FIELDS: ClassVar[frozenset[str]] = frozenset()

    kind: Annotated[Literal["recursive"], Field(default="recursive")]
    chunk_size: Annotated[
        int, Field(default=512, gt=0, description="maximum chunk length in characters")
    ]
    chunk_overlap: Annotated[
        int, Field(default=64, ge=0, description="maximum overlap in characters")
    ]

    @model_validator(mode="after")
    def validate_size_overlap_pair(self) -> Self:
        if self.chunk_overlap >= self.chunk_size:
            raise ValueError("chunk_overlap must be less than chunk_size")

        return self


ChunkerConfig = Annotated[CharacterChunkerConfig, Field(discriminator="kind")]


# IndexConfig

DEFAULT_EMBEDDER = ModelSpec(name="BAAI/bge-small-en-v1.5", quantization_config=None, device="cpu")
DEFAULT_CHUNKER = CharacterChunkerConfig()


class IndexConfig(_ConfigBase):
    RUNTIME_FIELDS: ClassVar[frozenset[str]] = frozenset()

    embedder: Annotated[ModelSpec, Field(default=DEFAULT_EMBEDDER)]
    chunker: Annotated[ChunkerConfig, Field(default=DEFAULT_CHUNKER)]
