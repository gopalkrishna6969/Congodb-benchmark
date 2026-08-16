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

    print("Connected to local Neo4j successfully!")

    with driver.session(database="neo4j") as session:

        result = session.run("""
            RETURN 1 AS test
        """)

        print("Test result:", result.single()["test"])

finally:
    driver.close()