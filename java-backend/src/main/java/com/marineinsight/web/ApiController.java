package com.marineinsight.web;

import com.marineinsight.config.SettingsService;
import com.marineinsight.data.KnowledgeRepository;
import com.marineinsight.graph.GraphDatabaseService;
import com.marineinsight.graph.OntologyService;
import com.marineinsight.ml.LocalLlamaService;
import com.marineinsight.ml.OnnxEmbeddingService;
import com.marineinsight.rag.QaService;
import com.marineinsight.retrieval.RetrieverService;
import com.marineinsight.sensor.SensorService;
import java.time.Instant;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/api")
public class ApiController {
    private final KnowledgeRepository knowledge;
    private final RetrieverService retriever;
    private final QaService qa;
    private final OntologyService ontology;
    private final GraphDatabaseService graph;
    private final SettingsService settings;
    private final SensorService sensors;
    private final LocalLlamaService local;
    private final OnnxEmbeddingService onnx;

    public ApiController(KnowledgeRepository knowledge, RetrieverService retriever, QaService qa,
                         OntologyService ontology, GraphDatabaseService graph, SettingsService settings,
                         SensorService sensors, LocalLlamaService local, OnnxEmbeddingService onnx) {
        this.knowledge = knowledge; this.retriever = retriever; this.qa = qa; this.ontology = ontology;
        this.graph = graph; this.settings = settings; this.sensors = sensors; this.local = local; this.onnx = onnx;
    }

    @GetMapping("/health")
    public Map<String, Object> health() {
        boolean remote = !settings.string("llm_base_url", "").isBlank() && !settings.string("llm_api_key", "").isBlank();
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("status", "ok"); result.put("service", "marine-insight-java-api");
        result.put("language", "Java " + System.getProperty("java.version"));
        result.put("knowledge_count", knowledge.size()); result.put("retriever", retriever.configuredMode());
        result.put("graph", graph.stats()); result.put("llm_configured", local.info().get("available") == Boolean.TRUE || remote);
        result.put("local_llm", local.info()); result.put("embedding", onnx.info());
        result.put("timestamp", Instant.now().getEpochSecond());
        return result;
    }

    @GetMapping("/knowledge")
    public Map<String, Object> knowledge(@RequestParam(defaultValue = "") String query,
                                         @RequestParam(defaultValue = "") String category,
                                         @RequestParam(defaultValue = "20") int limit,
                                         @RequestParam(defaultValue = "0") int offset) {
        limit = Math.max(1, Math.min(limit, 100)); offset = Math.max(0, offset);
        List<Map<String, Object>> items = retriever.search(query.trim(), category.trim());
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("items", items.subList(Math.min(offset, items.size()), Math.min(offset + limit, items.size())));
        result.put("total", items.size()); result.put("limit", limit); result.put("offset", offset);
        return result;
    }

    @GetMapping("/knowledge/{id}")
    public ResponseEntity<Map<String, Object>> detail(@PathVariable String id) {
        return knowledge.find(id).map(ResponseEntity::ok)
                .orElseGet(() -> ResponseEntity.status(404).body(Map.of("error", "not found")));
    }

    @PostMapping("/query")
    public ResponseEntity<Map<String, Object>> query(@RequestBody(required = false) Map<String, Object> payload) {
        String question = payload == null ? "" : String.valueOf(payload.getOrDefault("question", "")).trim();
        if (question.isBlank() || "null".equals(question)) return ResponseEntity.badRequest().body(Map.of("error", "question is required"));
        return ResponseEntity.ok(qa.query(question));
    }

    @GetMapping("/graph/stats") public Map<String, Object> graphStats() { return graph.stats(); }
    @GetMapping("/graph/ontology") public Map<String, Object> graphOntology() { return ontology.schema(); }
    @GetMapping("/graph/subgraph/{id}") public Map<String, Object> graphSubgraph(@PathVariable String id) { return ontology.subgraph(id); }
    @GetMapping("/settings") public Map<String, Object> getSettings() { return settings.all(true); }
    @PutMapping("/settings")
    public Map<String, Object> updateSettings(@RequestBody Map<String, Object> payload) {
        Map<String, Object> saved = settings.update(payload); retriever.rebuild(); return saved;
    }
    @PostMapping("/rebuild-index")
    public Map<String, Object> rebuild() {
        settings.load(); retriever.rebuild();
        return Map.of("status", "ok", "retriever", retriever.name(), "knowledge_count", knowledge.size());
    }

    @GetMapping("/sensors") public Map<String, Object> sensorSnapshot() { return sensors.snapshot(); }
    @PostMapping("/sensors/refresh") public Map<String, Object> sensorRefresh() { return sensors.refresh(); }
    @PostMapping("/sensors/ingest")
    public ResponseEntity<Map<String, Object>> sensorIngest(@RequestBody(required = false) Map<String, Object> payload) {
        try { return ResponseEntity.ok(sensors.ingest(payload)); }
        catch (IllegalArgumentException error) { return ResponseEntity.badRequest().body(Map.of("error", error.getMessage())); }
    }

    @GetMapping("/monitoring")
    public Map<String, Object> monitoring() {
        Map<String, Object> snap = sensors.snapshot();
        List<Map<String, Object>> metrics = SensorService.metrics(snap);
        List<Map<String, Object>> equipment = new ArrayList<>();
        for (Map<String, Object> metric : metrics) {
            String id = String.valueOf(metric.get("id"));
            if ("me-lube-pressure".equals(id)) equipment.add(equipmentItem("main-engine", "主机滑油系统", "ME-LUBE-01",
                    metric, number(metric.get("value")), "MPa", "供油压力", number(metric.get("value")) < number(metric.get("min"))
                            ? "较阈值低 " + round((1 - number(metric.get("value")) / Math.max(1e-9, number(metric.get("min")))) * 100) + "%" : "接近阈值"));
            else if ("tc-vibration".equals(id)) {
                Map<String, Object> item = new LinkedHashMap<>();
                item.put("id", "turbocharger"); item.put("name", "主增压器"); item.put("code", "TC-A-01");
                item.put("status", metric.get("status")); item.put("status_text", statusText(String.valueOf(metric.get("status"))));
                item.put("reading", "12,680"); item.put("unit", "r/min");
                item.put("label", "转子转速 · 振动 " + metric.get("value") + " " + metric.get("unit")); item.put("delta", "波动范围 1.8%");
                equipment.add(item);
            } else if ("sw-cooling-flow".equals(id)) equipment.add(equipmentItem("cooling", "海水冷却系统", "SW-CLG-01",
                    metric, number(metric.get("value")), "m³/h", "冷却流量", number(metric.get("value")) < number(metric.get("baseline"))
                            ? "较基线低 " + round((1 - number(metric.get("value")) / Math.max(1e-9, number(metric.get("baseline")))) * 100) + "%" : "接近基线"));
            else if ("me-lube-temperature".equals(id)) {
                Map<String, Object> item = new LinkedHashMap<>();
                item.put("id", "steering"); item.put("name", "舵机液压系统"); item.put("code", "ST-HYD-02");
                item.put("status", "normal"); item.put("status_text", "正常"); item.put("reading", "16.2"); item.put("unit", "MPa");
                item.put("label", "工作压力 · 滑油温度 " + metric.get("value") + " " + metric.get("unit")); item.put("delta", "波动范围 0.4%");
                equipment.add(item);
            }
        }
        if (equipment.isEmpty()) {
            int count = 0;
            for (Map<String, Object> metric : metrics) {
                if (count++ >= 4) break;
                Map<String, Object> item = new LinkedHashMap<>();
                item.put("id", metric.get("id")); item.put("name", metric.get("name")); item.put("code", String.format("UCI-%02d", count));
                item.put("status", metric.get("status")); item.put("status_text", statusText(String.valueOf(metric.get("status"))));
                item.put("reading", String.valueOf(metric.get("value"))); item.put("unit", metric.get("unit"));
                item.put("label", "实时值"); item.put("delta", "外部公开数据集"); equipment.add(item);
            }
        }
        List<Map<String, Object>> alerts = new ArrayList<>();
        for (Map<String, Object> metric : metrics) {
            if ("normal".equals(String.valueOf(metric.get("status")))) continue;
            Map<String, Object> alert = new LinkedHashMap<>();
            alert.put("level", metric.get("status")); alert.put("title", metric.get("name")
                    + (number(metric.get("value")) < number(metric.get("min")) ? "低于预警阈值" : "偏离基线"));
            alert.put("detail", metric.get("name") + " 当前 " + metric.get("value") + " " + metric.get("unit")
                    + "，来源：" + snap.getOrDefault("source", "simulation") + "。");
            alert.put("time", snap.getOrDefault("generated_at", "")); alerts.add(alert);
        }
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("refreshed_at", snap.getOrDefault("generated_at", "")); result.put("source", snap.getOrDefault("source", "simulation"));
        result.put("vessel", snap.getOrDefault("vessel", "")); result.put("metrics", metrics);
        result.put("equipment", equipment); result.put("alerts", alerts);
        return result;
    }

    private static Map<String, Object> equipmentItem(String id, String name, String code, Map<String, Object> metric,
                                                      double reading, String unit, String label, String delta) {
        Map<String, Object> item = new LinkedHashMap<>();
        item.put("id", id); item.put("name", name); item.put("code", code); item.put("status", metric.get("status"));
        item.put("status_text", statusText(String.valueOf(metric.get("status")))); item.put("reading", String.valueOf(metric.get("value")));
        item.put("unit", unit); item.put("label", label); item.put("delta", delta); return item;
    }
    private static String statusText(String status) { return "danger".equals(status) ? "告警" : "warning".equals(status) ? "关注" : "正常"; }
    private static double number(Object value) { return value instanceof Number n ? n.doubleValue() : 0; }
    private static double round(double value) { return Math.round(value * 10) / 10.0; }
}
