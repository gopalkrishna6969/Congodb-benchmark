import gzip

file_path = "data/ca-HepPh.txt.gz"

edges = set()

with gzip.open(file_path, "rt") as file:
    for line in file:

        # Skip comments/header lines
        if line.startswith("#"):
            continue

        from_node, to_node = map(int, line.split())

        # Treat the graph as undirected.
        # (10, 20) and (20, 10) represent the same relationship.
        edge = tuple(sorted((from_node, to_node)))

        edges.add(edge)

print("Unique undirected relationships:", len(edges))