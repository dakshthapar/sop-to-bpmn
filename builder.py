from models import StepNode, DecisionNode, BPMNElement, SequenceFlow, BPMNGraph


class BPMNBuilder:
    def __init__(self):
        self._counter = 0

    def _id(self, prefix: str) -> str:
        self._counter += 1
        return f"{prefix}_{self._counter}"

    def build(self, nodes: list) -> BPMNGraph:
        graph = BPMNGraph()
        prev_id = self._add(graph, "start", "Start", "startEvent")

        for node in nodes:
            if isinstance(node, StepNode):
                tid = self._add(graph, "task", node.text, "task")
                self._flow(graph, prev_id, tid)
                prev_id = tid

            elif isinstance(node, DecisionNode):
                # diverging gateway
                gw_div = self._add(graph, "gw", node.condition, "exclusiveGateway")
                self._flow(graph, prev_id, gw_div)

                # add branch tasks first so layout places them before the converging gateway
                yes_id = self._add(graph, "task", node.yes_branch[0].text, "task") if node.yes_branch else None
                no_id  = self._add(graph, "task", node.no_branch[0].text,  "task") if node.no_branch  else None

                # converging gateway — added after branch tasks so x position lands to their right
                gw_con = self._add(graph, "gw", "", "exclusiveGateway")

                if yes_id:
                    self._flow(graph, gw_div, yes_id, "Yes")
                    self._flow(graph, yes_id, gw_con)
                else:
                    self._flow(graph, gw_div, gw_con, "Yes")

                if no_id:
                    self._flow(graph, gw_div, no_id, "No")
                    self._flow(graph, no_id, gw_con)
                else:
                    self._flow(graph, gw_div, gw_con, "No")

                prev_id = gw_con

        self._flow(graph, prev_id, self._add(graph, "end", "End", "endEvent"))
        return graph

    def _add(self, graph, prefix, name, etype) -> str:
        eid = self._id(prefix)
        graph.elements.append(BPMNElement(eid, name, etype))
        return eid

    def _flow(self, graph, src, tgt, name=""):
        graph.flows.append(SequenceFlow(self._id("flow"), src, tgt, name))
