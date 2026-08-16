import os
from dotenv import load_dotenv
from neo4j import GraphDatabase

load_dotenv()

URI = os.getenv("COGNODB_URI")
USERNAME = os.getenv("COGNODB_USERNAME")
PASSWORD = os.getenv("COGNODB_PASSWORD")

driver = GraphDatabase.driver(
    URI,
    auth=(USERNAME, PASSWORD)
)

try:
    driver.verify_connectivity()

    print("Connected to CognoDB successfully!")

    with driver.session() as session:

        result = session.run("""
            MATCH (a:Author)
            RETURN count(a) AS author_count
        """)

        author_count = result.single()["author_count"]

        print("Author nodes:", author_count)

finally:
    driver.close()