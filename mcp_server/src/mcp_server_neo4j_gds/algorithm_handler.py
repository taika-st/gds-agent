from abc import ABC, abstractmethod
from typing import Dict, Any
from graphdatascience import GraphDataScience
import pandas as pd


def clean_params(arguments: Dict[str, Any], forbidden):
    if len(forbidden) == 0:
        return arguments
    params = {
        k: v for k, v in arguments.items() if v is not None and k not in forbidden
    }
    return params


# Columns that are identifiers, not algorithm output scores
_ID_COLUMNS = {"nodeId", "nodeName", "node1", "node2", "node1Name", "node2Name"}


def apply_result_limit(result, result_limit=None, sort_direction="desc", sort_column=None):
    """Sort and limit a DataFrame result.

    Args:
        result: The algorithm result (DataFrame or other).
        result_limit: Max rows to return. None means no limit.
        sort_direction: "desc" (default) or "asc".
        sort_column: Column to sort by. If None, auto-detects the first
                     numeric non-ID column.

    Returns the (possibly sorted and truncated) result unchanged if not a DataFrame.
    """
    if not isinstance(result, pd.DataFrame) or result.empty:
        return result
    if result_limit is None:
        return result

    ascending = sort_direction == "asc"

    if sort_column is None:
        # Auto-detect: first numeric column that isn't an ID column
        numeric_cols = result.select_dtypes(include="number").columns
        score_cols = [c for c in numeric_cols if c not in _ID_COLUMNS]
        if score_cols:
            sort_column = score_cols[0]

    if sort_column and sort_column in result.columns:
        result = result.sort_values(by=sort_column, ascending=ascending)

    return result.head(result_limit)


class AlgorithmHandler(ABC):
    def __init__(self, gds: GraphDataScience):
        self.gds = gds

    @abstractmethod
    def execute(self, arguments: Dict[str, Any]) -> Any:
        pass
