"""Generate one Blackhole instruction class per ISA dictionary entry."""
from abc import ABC, abstractmethod
from dataclasses import dataclass, make_dataclass
from typing import Any, ClassVar, Literal
from framework.pe.tensix.util import TensixInstructionDecoder

TensixInstructionDecoder.init()
instructions_dict = TensixInstructionDecoder.tensix_instructions


@dataclass(frozen=True, slots=True)
class Argument:
    name: str
    start_bit: int
    field_type: Literal["DEC", "HEX", "BIN"]
    description: str
    fcov_point_bins: dict[str, Any] | None = None
    fcov_point_bin_interval: dict[str, Any] | None = None
    fcov_point_bool: Any = None

    @property
    def python_name(self) -> str:
        return self.name.replace(" ", "_")

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Argument":
        data = data.copy()
        if "fcov_poit_bool" in data:
            data.setdefault("fcov_point_bool", data.pop("fcov_poit_bool"))
        return cls(**data)


class Instruction(ABC):
    __slots__ = ()
    name: ClassVar[str]
    op_binary: ClassVar[int]
    instrn_type: ClassVar[str]
    ex_resource: ClassVar[str]
    description: ClassVar[str]
    arguments: ClassVar[list[Argument]]
    source_mask: ClassVar[int | None] = None
    fcov: ClassVar[Any] = None
    mop_only: ClassVar[int | None] = None

    @abstractmethod
    def __init__(self) -> None:
        ...

    @property
    def operands(self) -> dict[str, int]:
        return {
            arg.name: getattr(self, arg.python_name)
            for arg in self.arguments
        }

    def __repr__(self) -> str:
        return


def create_instruction_class(name: str, definition: dict[str, Any]) -> type[Instruction]:
    metadata = definition.copy()
    arguments = [
        Argument.from_dict(arg) for arg in (metadata.pop('arguments', None) or ())
    ]
    metadata['name'] = name
    metadata['source_mask'] = metadata.pop('src_mask', None)
    metadata['arguments'] = arguments
    metadata['__module__'] = __name__
    metadata['__doc__'] = metadata['description']

    fields = [(arg.python_name, int) for arg in arguments]

    return make_dataclass(
        name,
        fields,
        bases=(Instruction,),
        namespace=metadata,
        frozen=True,
        slots=True,
    )


INSTRUCTIONS = {
    name: create_instruction_class(name, definition)
    for name, definition in instructions_dict.items()
}

globals().update(INSTRUCTIONS)

