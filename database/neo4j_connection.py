# database/neo4j_connection.py
from neo4j import GraphDatabase
from config.settings import Config
import logging

logger = logging.getLogger(__name__)

class Neo4jConnection:
    def __init__(self):
        self.uri = Config.NEO4J_URI
        self.user = Config.NEO4J_USER
        self.password = Config.NEO4J_PASSWORD
        self.driver = None
        self._connect()
    
    def _connect(self):
        """Establish connection to Neo4j Aura"""
        try:
            self.driver = GraphDatabase.driver(
                self.uri,
                auth=(self.user, self.password),
                max_connection_lifetime=3600,
                max_connection_pool_size=50,
                connection_acquisition_timeout=60
            )
            # Verify connection
            self.driver.verify_connectivity()
            logger.info("✅ Successfully connected to Neo4j Aura")
        except Exception as e:
            logger.error(f"❌ Failed to connect to Neo4j Aura: {str(e)}")
            raise
    
    def close(self):
        """Close database connection"""
        if self.driver:
            self.driver.close()
            logger.info("🔒 Neo4j connection closed")
    
    def get_session(self):
        """Get a database session"""
        return self.driver.session()
    
    def execute_query(self, query, parameters=None):
        """Execute a Cypher query"""
        with self.get_session() as session:
            result = session.run(query, parameters or {})
            return [record.data() for record in result]
