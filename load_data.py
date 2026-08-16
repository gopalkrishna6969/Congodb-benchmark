import os
import gzip
import time

from dotenv import load_dotenv
from neo4j import GraphDatabase


# Load credentials from .env
load_dotenv()

URI = os.getenv("COGNODB_URI")
USERNAME = os.getenv("COGNODB_USERNAME")
PASSWORD = os.getenv("COGNODB_PASSWORD")

DATASET_FILE = "data/ca-HepPh.txt.gz"
BATCH_SIZE = 1000


def read_edges():
    edges = set()

    with gzip.open(DATASET_FILE, "rt") as file:
        for line in file:

            # Skip comment/header lines
            if line.startswith("#"):
                continue

            from_node, to_node = map(int, line.split())

            # Treat the graph as undirected
            edge = tuple(sorted((from_node, to_node)))

            edges.add(edge)

    return edges


def create_nodes(session, node_ids):
    query = """
    UNWIND $nodes AS node_id
    MERGE (:Author {id: node_id})
    """

    session.run(query, nodes=list(node_ids)).consume()


def create_relationships(session, edges):
    query = """
    UNWIND $edges AS edge

    MATCH (a:Author {id: edge.from_id})
    MATCH (b:Author {id: edge.to_id})

    MERGE (a)-[:COLLABORATED_WITH]-(b)
    """

    data = [
        {
            "from_id": from_id,
            "to_id": to_id
        }
        for from_id, to_id in edges
    ]

    session.run(query, edges=data).consume()


# --------------------------------------------------
# Read dataset
# --------------------------------------------------

print("Reading dataset...")

edges = read_edges()

print("Unique relationships:", len(edges))


# Get all unique node IDs
node_ids = set()

for from_id, to_id in edges:
    node_ids.add(from_id)
    node_ids.add(to_id)

print("Unique nodes:", len(node_ids))


# --------------------------------------------------
# Connect to CognoDB
# --------------------------------------------------

driver = GraphDatabase.driver(
    URI,
    auth=(USERNAME, PASSWORD)
)

try:
    driver.verify_connectivity()
    print("Connected to CognoDB successfully!")

    with driver.session() as session:

        # ------------------------------------------
        # Create nodes
        # ------------------------------------------

        print("Creating nodes...")

        start_time = time.perf_counter()

        node_list = list(node_ids)

        for start in range(0, len(node_list), BATCH_SIZE):
            batch = node_list[start:start + BATCH_SIZE]

            create_nodes(session, batch)

            print(
                f"Nodes processed: "
                f"{min(start + BATCH_SIZE, len(node_list))}"
                f"/{len(node_list)}"
            )

        node_time = time.perf_counter() - start_time

        print(f"Node loading time: {node_time:.2f} seconds")


        # ------------------------------------------
        # Create relationships
        # ------------------------------------------

        print("Creating relationships...")

        start_time = time.perf_counter()

        edge_list = list(edges)

        for start in range(0, len(edge_list), BATCH_SIZE):
            batch = edge_list[start:start + BATCH_SIZE]

            create_relationships(session, batch)

            print(
                f"Relationships processed: "
                f"{min(start + BATCH_SIZE, len(edge_list))}"
                f"/{len(edge_list)}"
            )

        relationship_time = time.perf_counter() - start_time

        print(
            f"Relationship loading time: "
            f"{relationship_time:.2f} seconds"
        )

finally:
    driver.close()

print("Loading completed!")