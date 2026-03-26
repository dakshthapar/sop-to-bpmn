import xml.etree.ElementTree as ET
from models import BPMNGraph

BPMN  = "http://www.omg.org/spec/BPMN/20100524/MODEL"
BPMNDI = "http://www.omg.org/spec/BPMN/20100524/DI"
DC    = "http://www.omg.org/spec/DD/20100524/DC"
DI    = "http://www.omg.org/spec/DD/20100524/DI"

# Register so ET uses clean prefixes instead of ns0, ns1, ns2
ET.register_namespace("",       BPMN)
ET.register_namespace("bpmndi", BPMNDI)
ET.register_namespace("dc",     DC)
ET.register_namespace("di",     DI)

X_GAP    = 150
Y_MAIN   = 200
Y_OFFSET = 80
W_TASK   = 100
H_TASK   = 80
W_SM     = 50
H_SM     = 50


class BPMNGenerator:
    def generate(self, graph: BPMNGraph, output_path: str):
        layout = self._compute_layout(graph)

        root = ET.Element(f"{{{BPMN}}}definitions", {
            "targetNamespace": "http://example.com/bpmn",
        })

        process = ET.SubElement(root, f"{{{BPMN}}}process", {"id": "Process_1", "isExecutable": "false"})
        self._write_process(process, graph)

        diagram = ET.SubElement(root, f"{{{BPMNDI}}}BPMNDiagram")
        plane = ET.SubElement(diagram, f"{{{BPMNDI}}}BPMNPlane", {"bpmnElement": "Process_1"})
        self._write_diagram(plane, graph, layout)

        ET.indent(root)
        ET.ElementTree(root).write(output_path, xml_declaration=True, encoding="UTF-8")

    def _write_process(self, process, graph: BPMNGraph):
        tag_map = {
            "startEvent":       f"{{{BPMN}}}startEvent",
            "endEvent":         f"{{{BPMN}}}endEvent",
            "task":             f"{{{BPMN}}}task",
            "exclusiveGateway": f"{{{BPMN}}}exclusiveGateway",
        }
        for el in graph.elements:
            ET.SubElement(process, tag_map[el.element_type], {"id": el.id, "name": el.name})
        for fl in graph.flows:
            ET.SubElement(process, f"{{{BPMN}}}sequenceFlow", {
                "id": fl.id, "sourceRef": fl.source_ref, "targetRef": fl.target_ref, "name": fl.name
            })

    def _write_diagram(self, plane, graph: BPMNGraph, layout: dict):
        for el in graph.elements:
            x, y, w, h = layout[el.id]
            shape = ET.SubElement(plane, f"{{{BPMNDI}}}BPMNShape", {"bpmnElement": el.id})
            ET.SubElement(shape, f"{{{DC}}}Bounds", {"x": str(x), "y": str(y), "width": str(w), "height": str(h)})

        for fl in graph.flows:
            edge = ET.SubElement(plane, f"{{{BPMNDI}}}BPMNEdge", {"bpmnElement": fl.id})
            sx, sy, sw, sh = layout[fl.source_ref]
            tx, ty, tw, th = layout[fl.target_ref]
            ET.SubElement(edge, f"{{{DI}}}waypoint", {"x": str(sx + sw), "y": str(sy + sh // 2)})
            ET.SubElement(edge, f"{{{DI}}}waypoint", {"x": str(tx),      "y": str(ty + th // 2)})

    def _compute_layout(self, graph: BPMNGraph) -> dict:
        layout = {}
        x = 50
        # track which elements are yes/no branch tasks (offset vertically)
        yes_tasks, no_tasks = self._find_branch_tasks(graph)

        for el in graph.elements:
            w, h = (W_TASK, H_TASK) if el.element_type == "task" else (W_SM, H_SM)
            if el.id in yes_tasks:
                layout[el.id] = (x, Y_MAIN - Y_OFFSET - h // 2, w, h)
            elif el.id in no_tasks:
                layout[el.id] = (x, Y_MAIN + Y_OFFSET - h // 2, w, h)
            else:
                layout[el.id] = (x, Y_MAIN - h // 2, w, h)
            x += X_GAP
        return layout

    def _find_branch_tasks(self, graph: BPMNGraph):
        # find tasks that are directly after a "Yes" or "No" gateway flow
        yes_tasks, no_tasks = set(), set()
        for fl in graph.flows:
            if fl.name == "Yes":
                yes_tasks.add(fl.target_ref)
            elif fl.name == "No":
                no_tasks.add(fl.target_ref)
        return yes_tasks, no_tasks
