from strands.multiagent import GraphBuilder
from strands.multiagent.graph import Graph, GraphState

from claim_checker.agents import analyst, searcher, skeptic

DEFAULT_MAX_REWRITES = 2


def structured(state: GraphState, node_id: str):
    node_result = state.results.get(node_id)
    return getattr(getattr(node_result, "result", None), "structured_output", None)


def analyst_runs(state: GraphState) -> int:
    return sum(1 for n in state.execution_order if n.node_id == "analyst")


def make_skeptic_rejected(max_rewrites: int):
    max_runs = 1 + max_rewrites  # the first draft plus the allowed rewrites

    def skeptic_rejected(state: GraphState) -> bool:
        review = structured(state, "skeptic")
        return bool(review and review.reject) and analyst_runs(state) < max_runs

    return skeptic_rejected


def build_graph(max_rewrites: int = DEFAULT_MAX_REWRITES) -> Graph:
    builder = GraphBuilder()
    builder.add_node(searcher(), "searcher")
    builder.add_node(analyst(), "analyst")
    builder.add_node(skeptic(), "skeptic")
    builder.add_edge("searcher", "analyst")
    builder.add_edge("analyst", "skeptic")
    builder.add_edge("skeptic", "analyst", condition=make_skeptic_rejected(max_rewrites))
    builder.set_entry_point("searcher")
    builder.reset_on_revisit(True)
    builder.set_max_node_executions(1 + 2 * (1 + max_rewrites))
    builder.set_execution_timeout(110)
    return builder.build()
