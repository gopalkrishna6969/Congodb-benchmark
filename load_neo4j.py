import gzip
import time

from neo4j import GraphDatabase


# --------------------------------------------------
# Neo4j connection
# --------------------------------------------------

URI = "neo4j://127.0.0.1:7687"
USERNAME = "neo4j"
PASSWORD = "Gopal@156"

DATABASE = "neo4j"

DATASET_FILE = "data/ca-HepPh.txt.gz"

BATCH_SIZE = 1000


# --------------------------------------------------
# Read dataset
# --------------------------------------------------

def read_edges():

    edges = set()

    with gzip.open(DATASET_FILE, "rt") as file:

        for line in file:

            # Ignore header lines
            if line.startswith("#"):
                continue

            from_node, to_node = map(int, line.split())

            # Treat relationship as undirected
            edge = tuple(sorted((from_node, to_node)))

            edges.add(edge)

    return edges


# --------------------------------------------------
# Create nodes
# --------------------------------------------------

def create_nodes(session, node_ids):

    query = """
    UNWIND $nodes AS node_id
    MERGE (:Author {id: node_id})
    """

    session.run(
        query,
        nodes=list(node_ids)
    ).consume()


# --------------------------------------------------
# Create relationships
# --------------------------------------------------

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

    session.run(
        query,
        edges=data
    ).consume()


# --------------------------------------------------
# Read dataset
# --------------------------------------------------

print("Reading dataset...")

edges = read_edges()

print("Unique relationships:", len(edges))


# Find unique nodes
node_ids = set()

for from_id, to_id in edges:

    node_ids.add(from_id)
    node_ids.add(to_id)


print("Unique nodes:", len(node_ids))


# --------------------------------------------------
# Connect to Neo4j
# --------------------------------------------------

driver = GraphDatabase.driver(
    URI,
    auth=(USERNAME, PASSWORD)
)

try:

    driver.verify_connectivity()

    print("Connected to local Neo4j successfully!")

    with driver.session(database=DATABASE) as session:

        # ------------------------------------------
        # Create nodes
        # ------------------------------------------

        print("Creating nodes...")

        start_time = time.perf_counter()

        node_list = list(node_ids)

        for start in range(
            0,
            len(node_list),
            BATCH_SIZE
        ):

            batch = node_list[
                start:start + BATCH_SIZE
            ]

            create_nodes(
                session,
                batch
            )

            print(
                f"Nodes processed: "
                f"{min(start + BATCH_SIZE, len(node_list))}"
                f"/{len(node_list)}"
            )

        node_time = (
            time.perf_counter()
            - start_time
        )

        print(
            f"Node loading time: "
            f"{node_time:.2f} seconds"
        )


        # ------------------------------------------
        # Create relationships
        # ------------------------------------------

        print("Creating relationships...")

        start_time = time.perf_counter()

        edge_list = list(edges)

        for start in range(
            0,
            len(edge_list),
            BATCH_SIZE
        ):

            batch = edge_list[
                start:start + BATCH_SIZE
            ]

            create_relationships(
                session,
                batch
            )

            print(
                f"Relationships processed: "
                f"{min(start + BATCH_SIZE, len(edge_list))}"
                f"/{len(edge_list)}"
            )

        relationship_time = (
            time.perf_counter()
            - start_time
        )

        print(
            f"Relationship loading time: "
            f"{relationship_time:.2f} seconds"
        )

finally:

    driver.close()


print("Neo4j loading completed!")