package com.marineinsight;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.web.client.TestRestTemplate;
import org.springframework.core.ParameterizedTypeReference;
import org.springframework.http.HttpEntity;
import org.springframework.http.HttpMethod;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;

@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
class JavaBackendIntegrationTest {
    private static final ParameterizedTypeReference<Map<String, Object>> MAP =
            new ParameterizedTypeReference<>() {};

    @Autowired TestRestTemplate rest;

    @SuppressWarnings("unchecked")
    private Map<String, Object> getMap(String path) {
        ResponseEntity<Map<String, Object>> response = rest.exchange(path, HttpMethod.GET, null, MAP);
        assertThat(response.getStatusCode()).isEqualTo(HttpStatus.OK);
        return response.getBody();
    }

    @SuppressWarnings("unchecked")
    private Map<String, Object> query(String question) {
        ResponseEntity<Map<String, Object>> response = rest.exchange("/api/query", HttpMethod.POST,
                new HttpEntity<>(Map.of("question", question, "deep", true)), MAP);
        assertThat(response.getStatusCode()).isEqualTo(HttpStatus.OK);
        return response.getBody();
    }

    @Test
    void healthReportsJavaLocalModelsAndGraphScale() {
        Map<String, Object> health = getMap("/api/health");
        assertThat(health.get("language")).asString().startsWith("Java 17");
        assertThat(health.get("knowledge_count")).isEqualTo(645);
        Map<String, Object> local = (Map<String, Object>) health.get("local_llm");
        assertThat(local.get("loaded")).isEqualTo(true);
        assertThat(local.get("provider")).isEqualTo("local");
        assertThat(local.get("engine")).asString().contains("llama.cpp");
        Map<String, Object> embedding = (Map<String, Object>) health.get("embedding");
        assertThat(embedding.get("engine")).asString().contains("ONNX Runtime Java");
        Map<String, Object> graph = (Map<String, Object>) health.get("graph");
        assertThat(graph.get("entity_count")).isEqualTo(1096);
        assertThat(graph.get("relation_count")).isEqualTo(7248);
    }

    @Test
    void knowledgeAndGraphApisKeepContract() {
        Map<String, Object> list = getMap("/api/knowledge?limit=20&offset=0");
        assertThat(list.get("total")).isEqualTo(645);
        assertThat((List<?>) list.get("items")).hasSize(20);
        Map<String, Object> detail = getMap("/api/knowledge/KB-200010");
        assertThat(detail.get("title")).isEqualTo("发电机定子绕组绝缘降低");
        Map<String, Object> ontology = getMap("/api/graph/ontology");
        assertThat((Map<?, ?>) ontology.get("entities")).hasSize(6);
        assertThat((Map<?, ?>) ontology.get("relations")).hasSize(5);
        Map<String, Object> subgraph = getMap("/api/graph/subgraph/KB-00184");
        assertThat((List<?>) subgraph.get("nodes")).hasSize(15);
        assertThat((List<?>) subgraph.get("links")).hasSize(16);
    }

    @Test
    void localRagAnswersWithThreeChannelEvidence() {
        Map<String, Object> answer = query("主机滑油压力持续偏低，伴随滑油温度升高，可能是什么原因？");
        assertThat(answer.get("matched_id")).isEqualTo("KB-00184");
        assertThat(answer.get("model_provider")).isEqualTo("local");
        assertThat(answer.get("retriever")).isEqualTo("hybrid");
        assertThat(answer.get("retrieval_fusion")).isEqualTo("semantic+keyword+knowledge_graph");
        assertThat(answer.get("assessment")).asString().isNotBlank();
        assertThat((List<?>) answer.get("causes")).hasSize(3);
        assertThat((List<?>) answer.get("actions")).hasSize(4);
        assertThat((List<?>) answer.get("sources")).asList().anyMatch(s -> String.valueOf(s).contains("KB-00184"));
        Map<String, Object> top = ((List<Map<String, Object>>) answer.get("retrieved")).get(0);
        assertThat(((Number) top.get("semantic_score")).doubleValue()).isGreaterThan(.6);
        assertThat(((Number) top.get("keyword_score")).doubleValue()).isGreaterThan(0);
        assertThat(((Number) top.get("graph_score")).doubleValue()).isEqualTo(1.0);
    }

    @Test
    void electricalQuestionAndOutOfDomainRejectionWork() {
        Map<String, Object> electrical = query("发电机定子绕组绝缘电阻偏低怎么处理？");
        assertThat(electrical.get("matched_id")).isEqualTo("KB-200010");
        assertThat(electrical.get("title")).isEqualTo("发电机定子绕组绝缘降低");
        assertThat(electrical.get("model_provider")).isEqualTo("local");
        Map<String, Object> negative = query("请写一首关于大海的诗");
        assertThat(negative.get("matched_id")).isNull();
        assertThat(negative.get("model_provider")).isEqualTo("none");
    }

    @Test
    void monitoringRefreshAndSettingsEndpointsWork() {
        Map<String, Object> monitoring = getMap("/api/monitoring");
        assertThat((List<?>) monitoring.get("equipment")).hasSize(4);
        assertThat((List<?>) monitoring.get("alerts")).hasSizeGreaterThanOrEqualTo(2);
        ResponseEntity<Map<String, Object>> refreshed = rest.exchange("/api/sensors/refresh", HttpMethod.POST,
                new HttpEntity<>(Map.of()), MAP);
        assertThat(refreshed.getStatusCode()).isEqualTo(HttpStatus.OK);
        assertThat((List<?>) refreshed.getBody().get("metrics")).hasSize(4);
        Map<String, Object> settings = getMap("/api/settings");
        assertThat(settings).containsKeys("retriever", "sensor_interval", "deep_search");
    }
}
