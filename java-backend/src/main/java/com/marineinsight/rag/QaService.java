package com.marineinsight.rag;

import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.marineinsight.config.SettingsService;
import com.marineinsight.data.KnowledgeRepository;
import com.marineinsight.ml.LocalLlamaService;
import com.marineinsight.ml.OnnxEmbeddingService;
import com.marineinsight.retrieval.RetrieverService;
import com.marineinsight.sensor.SensorService;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import org.springframework.stereotype.Service;

@Service
public class QaService {
    private final RetrieverService retriever;
    private final SensorService sensors;
    private final LocalLlamaService local;
    private final SettingsService settings;
    private final ObjectMapper mapper;
    private final HttpClient http = HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(6)).build();

    public QaService(RetrieverService retriever, SensorService sensors, LocalLlamaService local,
                     SettingsService settings, ObjectMapper mapper) {
        this.retriever = retriever; this.sensors = sensors; this.local = local; this.settings = settings; this.mapper = mapper;
    }

    public Map<String, Object> query(String question) {
        long started = System.nanoTime();
        List<Map<String, Object>> ranked = retriever.rank(question, 10);
        Map<String, Object> top = ranked.isEmpty() || !Boolean.TRUE.equals(ranked.get(0).get("matched")) ? null : RetrieverService.entry(ranked.get(0));
        List<Map<String, Object>> evidence = new ArrayList<>();
        for (Map<String, Object> item : ranked) {
            Map<String, Object> entry = RetrieverService.entry(item);
            Map<String, Object> row = new LinkedHashMap<>();
            row.put("id", entry.get("id")); row.put("title", entry.get("title"));
            row.put("score", round(number(item.get("score")), 4));
            row.put("semantic_score", round(number(item.get("semantic_score")), 4));
            row.put("keyword_score", round(number(item.get("keyword_score")), 2));
            row.put("graph_score", round(number(item.get("graph_score")), 4));
            evidence.add(row);
        }
        List<Map<String, Object>> liveMetrics = sensors.metricsFor(top);
        Map<String, Object> result = top == null ? answerWithoutEntry(question, evidence, liveMetrics)
                : answerWithEntry(question, top, evidence, liveMetrics);
        result.put("elapsed_ms", round((System.nanoTime() - started) / 1_000_000.0, 1));
        return result;
    }

    private Map<String, Object> answerWithoutEntry(String question, List<Map<String, Object>> evidence,
                                                   List<Map<String, Object>> liveMetrics) {
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("title", "故障信息不足，需要补充设备工况"); result.put("confidence", 58);
        result.put("intro", "当前问题未匹配到可靠的知识条目，暂时不能形成诊断结论。");
        result.put("assessment", "请补充设备名称、当前工况、关键参数及报警出现时间，以便缩小排查范围。");
        result.put("causes", List.of(
                Map.of("label", "设备与工况信息缺失", "percent", 46),
                Map.of("label", "故障现象描述不完整", "percent", 32),
                Map.of("label", "实时数据尚未关联", "percent", 22)));
        result.put("reason", "问题与知识库条目的关键词和语义匹配度均低于检索阈值。");
        result.put("actions", List.of("补充设备名称、型号和当前负荷。", "记录关键压力、温度、振动或流量参数。", "说明报警首次出现时间及是否伴随异常噪声。"));
        result.put("sources", List.of("检索阈值说明", "系统使用指南"));
        result.put("model", "not-generated"); result.put("model_provider", "none");
        result.put("retriever", retriever.name()); result.put("matched_id", null);
        result.put("retrieved", evidence); result.put("live_metrics", liveMetrics);
        return result;
    }

    private Map<String, Object> answerWithEntry(String question, Map<String, Object> entry,
                                                List<Map<String, Object>> evidence,
                                                List<Map<String, Object>> liveMetrics) {
        Map<String, Object> generated = generate(question, entry);
        String liveReason;
        if (liveMetrics.isEmpty()) liveReason = "当前未匹配到可用的实时工况数据。";
        else {
            List<String> parts = new ArrayList<>();
            for (Map<String, Object> metric : liveMetrics) {
                String value = metric.get("name") + " " + metric.get("value") + " " + metric.get("unit");
                if (metric.get("min") != null && metric.get("max") != null)
                    value += "（阈值 " + metric.get("min") + "–" + metric.get("max") + " " + metric.get("unit") + "）";
                parts.add(value);
            }
            liveReason = "当前工况：" + String.join("；", parts);
        }
        List<String> sources = new ArrayList<>();
        sources.add("知识条目 " + entry.get("id"));
        sources.add(KnowledgeRepository.text(entry, "source"));
        if (!liveMetrics.isEmpty()) sources.add("船端实时工况");
        double topScore = evidence.isEmpty() ? .87 : number(evidence.get(0).get("score"));
        int confidence = (int) Math.round(Math.min(.98, Math.max(.60, topScore)) * 100);
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("title", entry.get("title")); result.put("confidence", confidence);
        result.put("intro", "已检索到 " + entry.get("id") + " 等 " + evidence.size() + " 条相关知识，并结合结构化知识生成诊断建议。");
        result.put("assessment", generated.get("text"));
        result.put("causes", entry.get("causes"));
        result.put("reason", "条目“" + entry.get("title") + "”的典型表现为：" + String.join("、", KnowledgeRepository.strings(entry, "symptoms"))
                + "；" + liveReason + "。因果排序来自知识条目中的结构化原因。");
        result.put("actions", entry.get("actions")); result.put("sources", sources);
        result.put("model", generated.get("model")); result.put("model_provider", generated.get("provider"));
        result.put("generation_ms", generated.get("latency_ms")); result.put("generation_cached", generated.get("cached"));
        result.put("retriever", retriever.name()); result.put("retrieval_fusion", "semantic+keyword+knowledge_graph");
        result.put("matched_id", entry.get("id")); result.put("retrieved", evidence); result.put("live_metrics", liveMetrics);
        if (generated.get("engine") != null) result.put("generation_engine", generated.get("engine"));
        return result;
    }

    private Map<String, Object> generate(String question, Map<String, Object> entry) {
        Map<String, Object> remote = tryRemote(question, entry);
        if (remote != null) return remote;
        Map<String, Object> localResult = local.generate(question, entry);
        if (localResult != null) return localResult;
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("text", KnowledgeRepository.text(entry, "summary"));
        result.put("model", "grounded-template-fallback"); result.put("provider", "template");
        result.put("latency_ms", null); result.put("cached", false);
        return result;
    }

    private Map<String, Object> tryRemote(String question, Map<String, Object> entry) {
        String base = SettingsService.env("MARINE_LLM_BASE_URL", settings.string("llm_base_url", "")).replaceAll("/+$", "");
        String key = SettingsService.env("MARINE_LLM_API_KEY", settings.string("llm_api_key", ""));
        if (base.isBlank() || key.isBlank()) return null;
        String model = SettingsService.env("MARINE_LLM_MODEL", settings.string("llm_model", "gpt-4o-mini"));
        StringBuilder causes = new StringBuilder();
        for (Map<String, Object> cause : KnowledgeRepository.listOfMaps(entry, "causes")) {
            if (!causes.isEmpty()) causes.append("；");
            causes.append(cause.get("label"));
        }
        String context = "现象：" + entry.get("title") + "。" + entry.get("summary")
                + "可能原因：" + causes + "。处置步骤：" + String.join("；", KnowledgeRepository.strings(entry, "actions"));
        try {
            Map<String, Object> body = new LinkedHashMap<>();
            body.put("model", model); body.put("temperature", .2); body.put("max_tokens", 90);
            body.put("messages", List.of(
                    Map.of("role", "system", "content", "你是船舶装备故障诊断专家，只能依据给定知识回答。"),
                    Map.of("role", "user", "content", "知识：" + context + "\n问题：" + question + "\n请用一句不超过50个汉字的话概括诊断结论，只输出这句话。")));
            HttpRequest request = HttpRequest.newBuilder(URI.create(base + "/chat/completions"))
                    .timeout(Duration.ofSeconds(6)).header("Authorization", "Bearer " + key)
                    .header("Content-Type", "application/json")
                    .POST(HttpRequest.BodyPublishers.ofString(mapper.writeValueAsString(body))).build();
            HttpResponse<String> response = http.send(request, HttpResponse.BodyHandlers.ofString());
            if (response.statusCode() / 100 != 2) return null;
            Map<String, Object> root = mapper.readValue(response.body(), new TypeReference<LinkedHashMap<String, Object>>() {});
            List<?> choices = (List<?>) root.get("choices");
            Map<?, ?> first = (Map<?, ?>) choices.get(0);
            String text = String.valueOf(((Map<?, ?>) first.get("message")).get("content")).trim();
            if (text.isBlank()) return null;
            Map<String, Object> result = new LinkedHashMap<>();
            result.put("text", text); result.put("model", model); result.put("provider", "remote");
            result.put("latency_ms", null); result.put("cached", false);
            return result;
        } catch (Exception error) { return null; }
    }

    private static double number(Object value) {
        if (value instanceof Number n) return n.doubleValue();
        try { return Double.parseDouble(String.valueOf(value)); } catch (Exception error) { return 0; }
    }
    private static double round(double value, int digits) {
        double factor = Math.pow(10, digits); return Math.round(value * factor) / factor;
    }
}
