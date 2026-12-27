package com.marineinsight.graph;

import jakarta.annotation.PostConstruct;
import jakarta.annotation.PreDestroy;
import java.time.Duration;
import java.util.concurrent.TimeUnit;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import org.neo4j.driver.AuthTokens;
import org.neo4j.driver.Config;
import org.neo4j.driver.Driver;
import org.neo4j.driver.GraphDatabase;
import org.neo4j.driver.Session;
import org.neo4j.driver.Value;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;

@Service
public class GraphDatabaseService {
    private static final Logger log = LoggerFactory.getLogger(GraphDatabaseService.class);
    private final OntologyService ontology;
    private final String uri;
    private Driver driver;
    private String backend = "java-memory";

    public GraphDatabaseService(OntologyService ontology) {
        this.ontology = ontology;
        this.uri = System.getenv().getOrDefault("NEO4J_URI", "").trim();
    }

    @PostConstruct
    void init() {
        if (uri.isBlank()) return;
        try {
            driver = GraphDatabase.driver(uri,
                    AuthTokens.basic(System.getenv().getOrDefault("NEO4J_USER", "neo4j"),
                            System.getenv().getOrDefault("NEO4J_PASSWORD", "password")),
                    Config.builder().withConnectionTimeout(8, TimeUnit.SECONDS).build());
            driver.verifyConnectivity();
            backend = "neo4j";
            syncNeo4j();
            log.info("Neo4j Java Driver connected and ontology synchronized");
        } catch (Exception error) {
            log.warn("Neo4j unavailable, using Java in-memory ontology: {}", error.getMessage());
            if (driver != null) { try { driver.close(); } catch (Exception ignored) { } driver = null; }
            backend = "java-memory";
        }
    }

    private void syncNeo4j() {
        try (Session session = driver.session()) {
            for (String type : OntologyService.ENTITY_TYPES.keySet()) {
                session.run("CREATE CONSTRAINT " + type.toLowerCase() + "_id IF NOT EXISTS FOR (n:" + type + ") REQUIRE n.id IS UNIQUE").consume();
            }
            for (String type : OntologyService.ENTITY_TYPES.keySet()) {
                List<Map<String, Object>> rows = new ArrayList<>();
                for (Map<String, Object> node : ontology.nodes()) {
                    if (!type.equals(node.get("type"))) continue;
                    Map<String, Object> row = new LinkedHashMap<>();
                    row.put("id", node.get("id")); row.put("name", node.get("name"));
                    Map<String, Object> props = new LinkedHashMap<>();
                    for (var entry : node.entrySet()) {
                        if (!List.of("id", "name", "label", "type", "type_name").contains(entry.getKey())
                                && (entry.getValue() instanceof String || entry.getValue() instanceof Number || entry.getValue() instanceof Boolean)) {
                            props.put(entry.getKey(), entry.getValue());
                        }
                    }
                    row.put("props", props);
                    rows.add(row);
                }
                for (int offset = 0; offset < rows.size(); offset += 200) {
                    session.run("UNWIND $rows AS row MERGE (n:" + type + " {id: row.id}) SET n.name = row.name, n += row.props",
                            Map.of("rows", rows.subList(offset, Math.min(offset + 200, rows.size())))).consume();
                }
            }
            for (String relation : OntologyService.RELATION_TYPES.keySet()) {
                List<Map<String, Object>> rows = new ArrayList<>();
                for (Map<String, Object> link : ontology.links()) {
                    if (!relation.equals(link.get("relation"))) continue;
                    rows.add(Map.of("source", link.get("source"), "target", link.get("target")));
                }
                for (int offset = 0; offset < rows.size(); offset += 500) {
                    session.run("UNWIND $rows AS row MATCH (s {id: row.source}) MATCH (t {id: row.target}) MERGE (s)-[:" + relation + "]->(t)",
                            Map.of("rows", rows.subList(offset, Math.min(offset + 500, rows.size())))).consume();
                }
            }
        }
    }

    public Map<String, Object> stats() {
        Map<String, Object> stats = new LinkedHashMap<>(ontology.statistics());
        long entities = ((Number) stats.get("entity_count")).longValue();
        long relations = ((Number) stats.get("relation_count")).longValue();
        if ("neo4j".equals(backend) && driver != null) {
            try (Session session = driver.session()) {
                entities = session.run("MATCH (n) RETURN count(n) AS count").single().get("count").asLong();
                relations = session.run("MATCH ()-[r]->() RETURN count(r) AS count").single().get("count").asLong();
            } catch (Exception error) { backend = "java-memory"; }
        }
        stats.put("backend", backend); stats.put("entity_count", entities); stats.put("relation_count", relations);
        stats.put("meets_entity_target", entities >= 500); stats.put("meets_relation_target", relations >= 80);
        return stats;
    }

    @PreDestroy void close() { if (driver != null) driver.close(); }
}
