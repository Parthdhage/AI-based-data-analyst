import inspect
from analyst.analysis.aggregate import group_by, time_trend, top_n
from analyst.llm.tools import TOOLS

def test_tool_required_arguments_match_dispatch():
    functions = {f.__name__: f for f in (group_by, time_trend, top_n)}
    for tool in TOOLS:
        definition = tool["function"]
        params = definition["parameters"]
        assert set(params["required"]) == set(params["properties"])
        assert set(params["required"]) == set(inspect.signature(functions[definition["name"]]).parameters) - {"df"}
