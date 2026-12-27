package com.marineinsight.retrieval;

import com.marineinsight.config.SettingsService;
import com.marineinsight.data.KnowledgeRepository;
import com.marineinsight.graph.OntologyService;
import com.marineinsight.ml.OnnxEmbeddingService;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import org.springframework.stereotype.Service;

@Service
public class RetrieverService {
    private final KnowledgeRepository knowledge;
    private final KeywordRetriever keyword;
    private final OntologyService ontology;
    private final OnnxEmbeddingService onnx;
    private final SettingsService settings;

    public RetrieverService(KnowledgeRepository knowledge, KeywordRetriever keyword,
                            OntologyService ontology, OnnxEmbeddingService onnx, SettingsService settings) {
        this.knowledge = knowledge; this.keyword = keyword; this.ontology = ontology;
        this.onnx = onnx; this.settings = settings;
    }

    public String configuredMode() {
        String mode = SettingsService.env("MARINE_RETRIEVER", settings.string("retriever", "semantic")).toLowerCase();
        return List.of("keyword", "tfidf", "semantic", "qdrant").contains(mode) ? mode : "semantic";
    }

    public String name() {
        return switch (configuredMode()) {
            case "semantic", "qdrant" -> "hybrid";
            case "tfidf" -> "tfidf";
            default -> "keyword";
        };
    }

    public Map<String, Object> retrieve(String query) {
        List<Map<String, Object>> ranked = rank(query, 1);
        return ranked.isEmpty() || !Boolean.TRUE.equals(ranked.get(0).get("matched")) ? null : entry(ranked.get(0));
    }

    public List<Map<String, Object>> rank(String query, int limit) {
        String mode = configuredMode();
        if ("keyword".equals(mode)) return keywordMode(query, limit, "keyword");
        if ("tfidf".equals(mode)) return keywordMode(query, limit, "tfidf");
        try {
            double[] semantic = onnx.similarities(query);
            var graph = ontology.retrievalScores(query);
            List<Item> items = new ArrayList<>();
            double maxKeyword = 0, maxSemantic = -Double.MAX_VALUE;
            for (int i = 0; i < knowledge.size(); i++) {
                double kw = keyword.score(query, knowledge.all().get(i));
                double graphScore = graph.getOrDefault(KnowledgeRepository.text(knowledge.all().get(i), "id"), 0.0);
                double fused = semantic[i] + kw * .025 + graphScore * .08;
                maxKeyword = Math.max(maxKeyword, kw); maxSemantic = Math.max(maxSemantic, semantic[i]);
                items.add(new Item(i, knowledge.all().get(i), fused, semantic[i], kw, graphScore));
            }
            boolean allowed = !(maxKeyword == 0 && maxSemantic < .62);
            items.sort(Comparator.comparingDouble((Item item) -> item.fused).reversed());
            List<Map<String, Object>> result = new ArrayList<>();
            for (Item item : items.subList(0, Math.min(limit, items.size()))) {
                Map<String, Object> row = new LinkedHashMap<>();
                row.put("entry", item.entry); row.put("score", item.fused);
                row.put("semantic_score", item.semantic); row.put("keyword_score", item.keyword);
                row.put("graph_score", item.graph); row.put("matched", allowed && item.fused >= .32);
                if ("qdrant".equals(mode)) row.put("storage", "Java semantic cosine (Qdrant optional adapter not configured)");
                result.add(row);
            }
            return result;
        } catch (Exception error) {
            throw new IllegalStateException("Embedding retrieval failed: " + error.getMessage(), error);
        }
    }

    private List<Map<String, Object>> keywordMode(String query, int limit, String engine) {
        List<Map<String, Object>> result = keyword.rank(query, limit);
        for (var item : result) {
            item.put("score", (double) item.get("keyword_score"));
            item.put("semantic_score", 0.0);
            item.put("engine", engine);
        }
        return result;
    }

    @SuppressWarnings("unchecked")
    public static Map<String, Object> entry(Map<String, Object> ranked) {
        return (Map<String, Object>) ranked.get("entry");
    }

    public List<Map<String, Object>> search(String query, String category) {
        if (!"keyword".equals(configuredMode())) {
            if (query == null || query.isBlank()) {
                return knowledge.all().stream().filter(entry -> category == null || category.isBlank()
                        || "全部".equals(category) || category.equals(entry.get("category"))).toList();
            }
            List<Map<String, Object>> result = new ArrayList<>();
            for (var item : rank(query, 100)) {
                Map<String, Object> entry = entry(item);
                if (!(category == null || category.isBlank() || "全部".equals(category)
                        || category.equals(entry.get("category")))) continue;
                if (((Number) item.get("score")).doubleValue() >= .2) result.add(entry);
            }
            return result;
        }
        return keyword.search(query, category);
    }

    public void rebuild() {
        onnx.clearQueryCache();
        settings.load();
    }

    private record Item(int index, Map<String, Object> entry, double fused, double semantic,
                        double keyword, double graph) {}
}
