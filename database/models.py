# database/models.py
class Neo4jSchema:
    """Cypher queries for schema creation and data operations"""
    
    # Individual constraint creation statements
    CREATE_BROKER_CONSTRAINT = """
    CREATE CONSTRAINT broker_id IF NOT EXISTS 
    FOR (b:Broker) REQUIRE b.id IS UNIQUE;
    """
    
    CREATE_TOPIC_CONSTRAINT = """
    CREATE CONSTRAINT topic_name IF NOT EXISTS 
    FOR (t:Topic) REQUIRE t.name IS UNIQUE;
    """
    
    CREATE_COMPONENT_CONSTRAINT = """
    CREATE CONSTRAINT component_name IF NOT EXISTS 
    FOR (c:Component) REQUIRE c.name IS UNIQUE;
    """
    
    CREATE_METRIC_CONSTRAINT = """
    CREATE CONSTRAINT metric_id IF NOT EXISTS 
    FOR (m:Metric) REQUIRE m.id IS UNIQUE;
    """
    
    # Individual index creation statements
    CREATE_BROKER_INDEX = """
    CREATE INDEX broker_index IF NOT EXISTS 
    FOR (b:Broker) ON (b.id);
    """
    
    CREATE_TOPIC_INDEX = """
    CREATE INDEX topic_index IF NOT EXISTS 
    FOR (t:Topic) ON (t.name);
    """
    
    CREATE_TIMESTAMP_INDEX = """
    CREATE INDEX metric_timestamp IF NOT EXISTS 
    FOR (m:Metric) ON (m.timestamp);
    """
    
    CREATE_METRIC_NAME_INDEX = """
    CREATE INDEX metric_original_name IF NOT EXISTS 
    FOR (m:Metric) ON (m.original_metric);
    """
    
    # Vector index creation
    CREATE_VECTOR_INDEX = f"""
    CREATE VECTOR INDEX metric_embeddings IF NOT EXISTS
    FOR (m:Metric) ON (m.embedding)
    OPTIONS {{indexConfig: {{
      `vector.dimensions`: 384,
      `vector.similarity_function`: 'cosine'
    }}}};
    """
    
    # Single statement for inserting metric
    INSERT_METRIC = """
    // Merge entities
    MERGE (b:Broker {id: $broker_id})
    MERGE (t:Topic {name: $topic})
    MERGE (c:Component {name: $component})
    
    // Create metric
    CREATE (m:Metric {
        id: randomUUID(),
        description: $description,
        unit: $unit,
        typical_alert: $typical_alert,
        sample_value: $sample_value,
        timestamp: datetime($timestamp),
        original_metric: $original_metric,
        embedding: $embedding
    })
    
    // Create relationships
    CREATE (m)-[:MEASURED_ON]->(b)
    CREATE (m)-[:BELONGS_TO]->(t)
    CREATE (m)-[:HAS_COMPONENT]->(c)
    
    // Link to previous metric of same type (optional)
    WITH m
    OPTIONAL MATCH (prev:Metric)
    WHERE prev.original_metric = m.original_metric
      AND prev.timestamp < m.timestamp
      AND EXISTS((prev)-[:MEASURED_ON]->(:Broker {id: $broker_id}))
    WITH m, prev
    ORDER BY prev.timestamp DESC
    LIMIT 1
    FOREACH (ignore IN CASE WHEN prev IS NOT NULL THEN [1] ELSE [] END |
        CREATE (prev)-[:NEXT]->(m)
    )
    
    RETURN m.id as metric_id
    """
    
    # Find similar metrics using vector similarity
    FIND_SIMILAR_METRICS = """
    MATCH (m:Metric)
    WHERE m.embedding IS NOT NULL
    WITH m, gds.similarity.cosine(m.embedding, $embedding) AS similarity
    ORDER BY similarity DESC
    LIMIT $limit
    OPTIONAL MATCH (m)-[:MEASURED_ON]->(b:Broker)
    OPTIONAL MATCH (m)-[:BELONGS_TO]->(t:Topic)
    OPTIONAL MATCH (m)-[:HAS_COMPONENT]->(c:Component)
    RETURN 
        m.description AS description,
        m.sample_value AS value,
        m.unit AS unit,
        m.timestamp AS timestamp,
        b.id AS broker,
        COALESCE(t.name, 'N/A') AS topic,
        COALESCE(c.name, 'unknown') AS component,
        m.original_metric AS metric_name,
        m.typical_alert AS alert_condition,
        similarity
    """
    
    # Get cluster summary
    GET_CLUSTER_SUMMARY = """
    // Broker count
    MATCH (b:Broker)
    WITH count(b) AS broker_count
    
    // Topic count
    MATCH (t:Topic)
    WITH broker_count, count(t) AS topic_count
    
    // Active controller
    OPTIONAL MATCH (m:Metric)
    WHERE m.original_metric = 'kafka_controller_kafkacontroller_activecontrollercount'
      AND m.sample_value = 1
    OPTIONAL MATCH (m)-[:MEASURED_ON]->(controller:Broker)
    
    // Under-replicated partitions
    OPTIONAL MATCH (m2:Metric)
    WHERE m2.original_metric CONTAINS 'underreplicatedpartitions'
    WITH broker_count, topic_count, controller, 
         COALESCE(SUM(m2.sample_value), 0) AS under_replicated
    
    RETURN 
        broker_count,
        topic_count,
        controller.id AS active_controller,
        under_replicated AS under_replicated_partitions
    """
    
    # Get metrics by topic
    GET_METRICS_BY_TOPIC = """
    MATCH (t:Topic {name: $topic})<-[:BELONGS_TO]-(m:Metric)
    MATCH (m)-[:MEASURED_ON]->(b:Broker)
    WHERE m.timestamp > datetime() - duration({hours: $hours})
    RETURN 
        t.name AS topic,
        b.id AS broker,
        m.original_metric AS metric_type,
        avg(m.sample_value) AS avg_value,
        max(m.sample_value) AS max_value,
        min(m.sample_value) AS min_value,
        count(m) AS sample_count
    GROUP BY t.name, b.id, m.original_metric
    ORDER BY avg_value DESC
    LIMIT $limit
    """
    
    # Detect anomalies
    DETECT_ANOMALIES = """
    MATCH (m:Metric)
    WHERE m.original_metric = $metric_name
      AND m.timestamp > datetime() - duration({hours: $hours})
    WITH m
    ORDER BY m.timestamp
    WITH collect(m.sample_value) AS values,
         collect(m.timestamp) AS timestamps,
         avg(m.sample_value) AS mean,
         stdev(m.sample_value) AS stddev
    UNWIND range(0, size(values)-1) AS i
    WITH i, timestamps[i] AS timestamp, values[i] AS value, mean, stddev
    WHERE stddev > 0 AND abs(value - mean) > 2 * stddev
    RETURN timestamp, value, mean, stddev,
           value - mean AS deviation
    ORDER BY timestamp
    """
