# CognoDB vs Neo4j Benchmark

## Current status

Completed platforms: CognoDB and Neo4j  
Dataset: ca-HepPh  
Nodes: 12,008  
Unique undirected relationships: 118,521

## Completed workloads

- 1-hop traversal
- 2-hop traversal
- 3-hop traversal
- Point lookup
- Aggregation

Traversal used 10 reproducible starting authors (seed 42), 10 warm-up runs, and 100 measured runs per author.

## Results

### Traversal

| Workload | CognoDB p50 | Neo4j p50 | CognoDB p95 | Neo4j p95 |
|---|---:|---:|---:|---:|
| 1-hop | 306.80 ms | 4.75 ms | 469.26 ms | 6.85 ms |
| 2-hop | 307.24 ms | 4.64 ms | 401.71 ms | 19.62 ms |
| 3-hop | 327.59 ms | 32.90 ms | 1097.83 ms | 1537.61 ms |

### Point lookup

| Database | Average | p50 | p95 | Throughput |
|---|---:|---:|---:|---:|
| CognoDB | 317.14 ms | 302.73 ms | 414.84 ms | 3.15 q/s |
| Neo4j | 3.66 ms | 3.34 ms | 4.96 ms | 273.46 q/s |

### Aggregation

| Database | Average | p50 | p95 | Throughput |
|---|---:|---:|---:|---:|
| CognoDB | 9237.91 ms | 8236.03 ms | 14095.77 ms | 0.11 q/s |
| Neo4j | 438.86 ms | 463.07 ms | 571.49 ms | 2.28 q/s |

## Caveats

CognoDB experienced remote Bolt connection resets/timeouts during earlier heavy traversal experiments. These are part of the experimental record.

Neo4j's initial clean-load time was not preserved after its terminal output was deleted, so no loading-time value is fabricated.

## Outstanding assignment scope

The assignment requires CognoDB plus at least four other graph databases and a concurrent mixed read/write workload. Those are not claimed as completed here.

## Important result files

- `cognodb_traversal_v3_results.csv`
- `cognodb_traversal_v3_failures.csv`
- `neo4j_traversal_v2_results.csv`
- `cognodb_point_lookup_results.csv`
- `neo4j_point_lookup_results.csv`
- `cognodb_aggregation_results.csv`
- `neo4j_aggregation_results.csv`
