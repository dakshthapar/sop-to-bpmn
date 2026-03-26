import logging
from models import RawLine, StepNode, DecisionNode, ProcessNode

# Signal 1: line contains a condition verb
CONDITION_VERBS = [
    "check if", "check whether",
    "determine if", "determine whether",
    "verify if", "verify whether",
    "decide if", "decide whether",
    "confirm if", "confirm whether",
    "evaluate if", "evaluate whether",
    "assess if", "assess whether",
]

# Signal 2: branch trigger phrases
YES_TRIGGERS = ["if yes", "if so", "if applicable", "if true", "in this case", "in that case", "if this is the case"]
NO_TRIGGERS  = ["if no", "if not", "otherwise", "if neither", "if this is not the case", "if none of the above"]


import re

def _strip_numbering(text: str) -> str:
    # remove leading "1." / "1)" / "a." style prefixes
    return re.sub(r"^\s*[\w]+[.)]\s*", "", text)

def _signal1(text: str) -> bool:
    t = text.lower()
    return any(v in t for v in CONDITION_VERBS)

def _is_yes(text: str) -> bool:
    t = _strip_numbering(text).lower()
    return any(t.startswith(tr) for tr in YES_TRIGGERS)

def _is_no(text: str) -> bool:
    t = _strip_numbering(text).lower()
    return any(t.startswith(tr) for tr in NO_TRIGGERS)

def _strip_branch_label(text: str) -> str:
    # remove only the trigger phrase ("If yes,"), keep leading number if present
    stripped = _strip_numbering(text)
    for tr in YES_TRIGGERS + NO_TRIGGERS:
        if stripped.lower().startswith(tr):
            remainder = stripped[len(tr):].lstrip(" ,")
            remainder = remainder[0].upper() + remainder[1:] if remainder else remainder
            prefix = text[:len(text) - len(text.lstrip("0123456789. "))]
            return (prefix + remainder) if prefix else remainder
    return text


class SOPParser:
    def parse(self, lines: list[RawLine]) -> list[ProcessNode]:
        nodes = []
        i = 0
        while i < len(lines):
            line = lines[i]
            s1 = _signal1(line.text)
            # Signal 2 lookahead: next line is a branch trigger
            s2 = (i + 1 < len(lines)) and (_is_yes(lines[i + 1].text) or _is_no(lines[i + 1].text))

            if s1 or s2:
                # S1 checks current line, S2 checks next — they can't truly conflict; both firing means high confidence
                if s1 and s2:
                    pass
                elif s1 and not s2:
                    logging.warning(f"Assumption: decision via Signal 1 only: '{line.text}'")
                elif s2 and not s1:
                    logging.warning(f"Assumption: decision via Signal 2 only: '{line.text}'")

                condition = line.text
                yes_branch, no_branch = [], []
                i += 1

                # Collect branch lines — consume consecutive yes/no trigger lines and their steps
                while i < len(lines):
                    bl = lines[i]
                    if _is_yes(bl.text):
                        yes_branch.append(StepNode(_strip_branch_label(bl.text)))
                        i += 1
                    elif _is_no(bl.text):
                        no_branch.append(StepNode(_strip_branch_label(bl.text)))
                        i += 1
                    else:
                        break  # back to main flow

                nodes.append(DecisionNode(condition, yes_branch, no_branch))
            else:
                nodes.append(StepNode(line.text))
                i += 1
        return nodes
