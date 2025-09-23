import networkx as nx
from typing import Dict, Tuple

class DepGraph:
    def __init__(self):
        self.g = nx.DiGraph()

    def add_edge(self, a: str, b: str):
        self.g.add_edge(a, b)

    def root_cause(self, fail_service: str):
        # naive: return predecessors of the failing service without incoming healthy paths
        preds = list(self.g.predecessors(fail_service))
        return preds or [fail_service]

    def to_dict(self):
        return nx.readwrite.json_graph.node_link_data(self.g)
