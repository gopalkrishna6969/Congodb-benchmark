from neo4j import GraphDatabase


URI = "neo4j://127.0.0.1:7687"
USERNAME = "neo4j"
PASSWORD = "Gopal@156"


driver = GraphDatabase.driver(
    URI,
    auth=(USERNAME, PASSWORD)
)


try:
    driver.verify_connectivity()

    with driver.session(database="neo4j") as session:

        # Count Author nodes
        result = session.run("""
            MATCH (a:Author)
            RETURN count(a) AS node_count
        """)

        node_count = result.single()["node_count"]

        # Count relationships
        result = session.run("""
            MATCH ()-[r:COLLABORATED_WITH]-()
            RETURN count(DISTINCT r) AS relationship_count
        """)

        relationship_count = result.single()["relationship_count"]

        print("Author nodes:", node_count)
        print(
            "Distinct COLLABORATED_WITH relationships:",
            relationship_count
        )

finally:
    driver.close()