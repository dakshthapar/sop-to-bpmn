from dataclasses import dataclass, field
from typing import Union


@dataclass
class RawLine:
    text: str
    style: str
    indent_level: int


@dataclass
class StepNode:
    text: str


@dataclass
class DecisionNode:
    condition: str
    yes_branch: list
    no_branch: list


ProcessNode = Union[StepNode, DecisionNode]


@dataclass
class BPMNElement:
    id: str
    name: str
    element_type: str  # startEvent, endEvent, task, exclusiveGateway


@dataclass
class SequenceFlow:
    id: str
    source_ref: str
    target_ref: str
    name: str = ""


@dataclass
class BPMNGraph:
    elements: list = field(default_factory=list)
    flows: list = field(default_factory=list)
