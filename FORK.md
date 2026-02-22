# Fork Changes: gds-agent-native

This fork (`taika-st/gds-agent`) diverges from [`neo4j-contrib/gds-agent`](https://github.com/neo4j-contrib/gds-agent) with the following changes. Kept in a separate file to avoid merge conflicts on rebase.

## v0.7.0 — Result Limiting for Large Graphs

### Feature: `resultLimit` and `sortDirection` Parameters
- Added `resultLimit` (integer, optional) and `sortDirection` ("desc"/"asc", default "desc") to **24 tools** that return per-node results
- When `resultLimit` is set, results are sorted by the algorithm's primary output score and truncated to N rows
- When omitted, current behavior is preserved (all results returned)
- Auto-detects the sort column from the DataFrame's first numeric non-ID column

### Affected Tools (24 total)
**Centrality (8):** article_rank, betweenness_centrality, closeness_centrality, degree_centrality, eigenvector_centrality, pagerank, harmonic_centrality, HITS

**Community (14):** HDBSCAN, k_core_decomposition, k_1_coloring, k_means_clustering, label_propagation, leiden, local_clustering_coefficient, louvain, modularity_optimization, strongly_connected_components, triangle_count, weakly_connected_components, approximate_maximum_k_cut, speaker_listener_label_propagation

**Similarity (2):** node_similarity, k_nearest_neighbors

### Excluded Tools (already bounded)
CELF, conductance, modularity_metric, articulation_points, bridges, and all path/tree algorithms (return structured dicts, not per-node DataFrames)

### Implementation
- `apply_result_limit()` utility in `algorithm_handler.py` — sorts DataFrame by score column, returns `head(N)`
- Each applicable handler's `execute()` wraps its return value with `apply_result_limit()`
- Tool specs include the parameters in `inputSchema` so LLMs discover them via `tools/list`

## v0.6.1 — Schema Introspection Fix

### Performance: Schema Procedure Queries
- `get_node_properties_keys()`: Uses `CALL db.schema.nodeTypeProperties()` instead of `MATCH (n)` full node scan
- `get_relationship_properties_keys()`: Uses `CALL db.schema.relTypeProperties()` instead of `MATCH (n)-[r]->(m)` full relationship scan
- These are MCP tools called by the LLM for schema discovery — on 5.7M+ edge graphs the old pattern caused 110s+ hangs
- Removed now-dead `create_node_cypher_match_query()` and `create_relationship_cypher_match_query()`

## v0.6.0 — Native GDS Projection Rewrite

### Performance: Native Projections
- Replaced Cypher projections (`gds.graph.cypher.project`) with native `gds.graph.project()` in `projected_graph()`
- At 4.8M nodes: ~5 seconds vs ~5 minutes (60x improvement)
- All 42 algorithm handlers unchanged — they call `projected_graph_from_params()` which delegates internally

### Performance: Optimized Utility Functions
- `count_nodes()`: Simple `MATCH (n) RETURN count(n)` instead of projecting entire graph into GDS memory
- `get_node_labels()`: Uses `CALL db.labels()` procedure instead of scanning all nodes
- `get_relationship_types()`: Uses `CALL db.relationshipTypes()` procedure instead of scanning all relationships

### Performance: Batch Node Translation
- `translate_ids_to_identifiers()`: Single `UNWIND` Cypher query instead of N individual `gds.util.asNode()` calls (N+1 problem)

### Dead Code Removed
Removed 9 functions that only served Cypher projection or scanning:
- `validate_rel_properties()`, `validate_node_properties()`
- `create_projection_query()`
- `create_source_projection_properties()`, `create_target_projection_properties()`, `create_node_projection_properties()`
- `create_node_cypher_match_query()`, `create_relationship_cypher_match_query()`

### Packaging
- Renamed package to `gds-agent-native` (avoids PyPI conflict with upstream)
- Entry point: `gds-agent-native` (instead of `gds-agent`)
- Added `[tool.uv]` dev-dependencies section
- Version bumped to `0.7.0`

### Files Changed
| File | Change |
|------|--------|
| `mcp_server/src/mcp_server_neo4j_gds/gds.py` | Projection rewrite, utility optimization, dead code removal |
| `mcp_server/src/mcp_server_neo4j_gds/node_translator.py` | Batch node ID translation |
| `mcp_server/pyproject.toml` | Package rename, version bump, uv config |
| `mcp_server/tests/test_gds_functions.py` | Removed 5 validation tests, added 3 native projection tests |

### Usage
```json
{
    "mcpServers": {
      "neo4j-gds": {
        "command": "uvx",
        "args": ["gds-agent-native"],
        "env": {
          "NEO4J_URI": "bolt://localhost:7687",
          "NEO4J_USERNAME": "neo4j",
          "NEO4J_PASSWORD": ""
        }
      }
    }
}
```
