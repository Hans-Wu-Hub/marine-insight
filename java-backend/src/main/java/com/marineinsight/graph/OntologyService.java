package com.marineinsight.graph;

import com.marineinsight.data.KnowledgeRepository;
import jakarta.annotation.PostConstruct;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import org.springframework.stereotype.Service;

@Service
public class OntologyService {
    public static final Map<String, String> ENTITY_TYPES = new LinkedHashMap<>();
    public static final Map<String, String> ENTITY_NAMES = new LinkedHashMap<>();
    public static final Map<String, String> RELATION_TYPES = new LinkedHashMap<>();
    public static final Map<String, String[]> RELATION_SCHEMA = new LinkedHashMap<>();
    public static final Map<String, List<String>> CATEGORY_PRECAUTIONS = new LinkedHashMap<>();

    static {
        addEntity("Equipment", "设备系统", "发生故障的船舶关键装备或系统");
        addEntity("Component", "零部件", "设备系统的组成部件或监测元件");
        addEntity("FaultPhenomenon", "故障现象", "可观察的参数偏差、报警或异常状态");
        addEntity("FaultCause", "故障原因", "可能导致故障现象的失效模式或诱因");
        addEntity("RepairStep", "维修步骤", "经过整理的检查、隔离、修理或验证步骤");
        addEntity("Precaution", "注意事项", "作业前、作业中和恢复运行时的安全要求");
        addRelation("HAS_COMPONENT", "包含部件", "Equipment", "Component");
        addRelation("OCCURS_ON", "发生于", "FaultPhenomenon", "Component");
        addRelation("CAUSES", "导致", "FaultCause", "FaultPhenomenon");
        addRelation("SOLUTION_FOR", "解决方案", "RepairStep", "FaultPhenomenon");
        addRelation("HAS_PRECAUTION", "安全注意", "FaultPhenomenon", "Precaution");
        CATEGORY_PRECAUTIONS.put("动力系统", List.of(
                "检修前执行上锁挂牌，确认主机已停机、盘车机已脱开并防止误启动。",
                "涉及高温、高压滑油或燃油管路时，先泄压并等待部件冷却至允许温度。",
                "调整或复位保护装置后，按规程盘车、试运转并记录压力、温度和振动。"));
        CATEGORY_PRECAUTIONS.put("操纵系统", List.of(
                "检修舵机液压系统前先泄压并可靠锁定舵叶，防止舵叶受流作用摆动伤人。",
                "拆装液压管路和阀件时保持清洁，防止空气进入系统或杂质污染液压油。",
                "恢复运行后先进行低负荷试舵，确认无渗漏、压力稳定且舵角反馈一致。"));
        CATEGORY_PRECAUTIONS.put("辅助设备", List.of(
                "隔离故障设备并挂设警示牌，确认备用泵、备用滤器或旁通管路处于可用状态。",
                "拆检前排空或隔离介质并防止舱室进水、滑油泄漏和高温介质喷溅。",
                "作业结束后恢复阀门与联锁状态，观察运行参数并填写检修记录。"));
        CATEGORY_PRECAUTIONS.put("增压系统", List.of(
                "检查增压器前必须停机并等待转子完全惰转，严禁在高速旋转时靠近壳体。",
                "确认润滑油供应和进排气隔离状态，防止高温气体或高速碎屑伤人。",
                "复装后先检查润滑油压力和有无异常声响，再逐步升负荷观察振动与温度。"));
        CATEGORY_PRECAUTIONS.put("冷却系统", List.of(
                "拆检前隔离海水侧与机舱电器设备，做好接水措施，防止海水泄漏造成短路。",
                "切换备用滤器或泵组时缓慢操作阀门，避免管路发生水击。",
                "复装后检查气密性、流量和压差，确认无泄漏后再恢复自动控制。"));
        CATEGORY_PRECAUTIONS.put("电气系统", List.of(
                "严格执行上锁挂牌、停电验电和绝缘防护，禁止带电拆接线或更换保护元件。",
                "使用经校验的绝缘电阻表和万用表，作业前核对量程、极性和接地状态。",
                "恢复送电前确认绝缘、接地、防护罩和短路保护装置完好，并办理送电确认。"));
    }

    private static void addEntity(String code, String name, String desc) {
        ENTITY_TYPES.put(code, name);
        ENTITY_NAMES.put(code, name);
    }

    private static void addRelation(String code, String name, String domain, String range) {
        RELATION_TYPES.put(code, name);
        RELATION_SCHEMA.put(code, new String[]{domain, range});
    }

    private final KnowledgeRepository knowledge;
    private final Map<String, Map<String, Object>> nodes = new LinkedHashMap<>();
    private final Map<String, Map<String, Object>> links = new LinkedHashMap<>();
    private final Map<String, Map<String, Object>> byEntry = new LinkedHashMap<>();
    private final Map<String, Object> profiles = new LinkedHashMap<>();
    private final Set<String> coreIds = Set.of("KB-00184", "KB-00217", "KB-00306", "KB-00412", "KB-00538");

    public OntologyService(KnowledgeRepository knowledge) {
        this.knowledge = knowledge;
    }

    @PostConstruct
    public synchronized void build() {
        nodes.clear(); links.clear(); byEntry.clear(); profiles.clear();
        Map<String, String> precautionIds = new LinkedHashMap<>();
        for (var category : CATEGORY_PRECAUTIONS.entrySet()) {
            for (String statement : category.getValue()) {
                String id = nodeId("PRE", statement);
                addNode(id, "Precaution", statement, Map.of("category", category.getKey()));
                precautionIds.put(statement, id);
            }
        }
        for (Map<String, Object> entry : knowledge.all()) {
            String entryId = KnowledgeRepository.text(entry, "id");
            String equipment = KnowledgeRepository.text(entry, "equipment");
            String equipmentId = nodeId("EQU", equipment);
            addNode(equipmentId, "Equipment", equipment, Map.of());
            List<String> components = components(entry);
            List<String> componentIds = new ArrayList<>();
            for (String component : components) {
                String id = nodeId("CMP", component);
                addNode(id, "Component", component, Map.of("equipment", equipment));
                componentIds.add(id);
                addLink(equipmentId, id, "HAS_COMPONENT");
            }
            String phenomenonId = nodeId("PHE", entryId);
            Map<String, Object> phenomenonProps = new LinkedHashMap<>();
            phenomenonProps.put("knowledge_id", entryId);
            phenomenonProps.put("equipment", equipment);
            phenomenonProps.put("category", KnowledgeRepository.text(entry, "category"));
            phenomenonProps.put("summary", KnowledgeRepository.text(entry, "summary"));
            phenomenonProps.put("source", KnowledgeRepository.text(entry, "source"));
            addNode(phenomenonId, "FaultPhenomenon", KnowledgeRepository.text(entry, "title"), phenomenonProps);
            for (String componentId : componentIds) addLink(phenomenonId, componentId, "OCCURS_ON");
            List<String> causeIds = new ArrayList<>();
            for (Map<String, Object> cause : KnowledgeRepository.listOfMaps(entry, "causes")) {
                String label = KnowledgeRepository.text(cause, "label");
                String id = nodeId("CAU", label);
                addNode(id, "FaultCause", label, Map.of());
                addLink(id, phenomenonId, "CAUSES");
                causeIds.add(id);
            }
            List<String> stepIds = new ArrayList<>();
            for (String action : KnowledgeRepository.strings(entry, "actions")) {
                String id = nodeId("STP", action);
                addNode(id, "RepairStep", action, Map.of());
                addLink(id, phenomenonId, "SOLUTION_FOR");
                stepIds.add(id);
            }
            List<String> precaution = CATEGORY_PRECAUTIONS.getOrDefault(
                    KnowledgeRepository.text(entry, "category"), CATEGORY_PRECAUTIONS.get("辅助设备"));
            List<String> cautionIds = new ArrayList<>();
            for (String text : precaution) {
                String id = precautionIds.get(text);
                addLink(phenomenonId, id, "HAS_PRECAUTION");
                cautionIds.add(id);
            }
            Map<String, Object> ids = new LinkedHashMap<>();
            ids.put("phenomenon", phenomenonId);
            ids.put("equipment", equipmentId);
            ids.put("components", componentIds);
            ids.put("causes", causeIds);
            ids.put("steps", stepIds);
            ids.put("precautions", cautionIds);
            byEntry.put(entryId, ids);
            Map<String, Object> profile = new LinkedHashMap<>();
            profile.put("phenomenon", KnowledgeRepository.text(entry, "title"));
            profile.put("equipment", equipment);
            profile.put("components", components);
            profile.put("causes", causeLabels(entry));
            profile.put("steps", KnowledgeRepository.strings(entry, "actions"));
            profile.put("precautions", precaution);
            profiles.put(entryId, profile);
        }
    }

    private static List<String> causeLabels(Map<String, Object> entry) {
        return KnowledgeRepository.listOfMaps(entry, "causes").stream()
                .map(item -> KnowledgeRepository.text(item, "label")).toList();
    }

    private List<String> components(Map<String, Object> entry) {
        List<Object> relation = (List<Object>) entry.get("relation");
        LinkedHashSet<String> names = new LinkedHashSet<>();
        if (relation != null && relation.size() > 1) names.add(String.valueOf(relation.get(1)));
        if (coreIds.contains(KnowledgeRepository.text(entry, "id")) && relation != null) {
            for (int index = 2; index < relation.size(); index++) {
                String name = String.valueOf(relation.get(index));
                if (!Set.of("处置预案", "故障模式", "密封", "压力", "温度", "振动", "流量").contains(name)) names.add(name);
            }
        }
        return new ArrayList<>(names);
    }

    public static String nodeId(String prefix, String name) {
        try {
            byte[] digest = MessageDigest.getInstance("SHA-1").digest(name.getBytes(StandardCharsets.UTF_8));
            StringBuilder hex = new StringBuilder();
            for (int i = 0; i < 6; i++) hex.append(String.format("%02x", digest[i]));
            return prefix + "-" + hex;
        } catch (Exception error) {
            throw new IllegalStateException(error);
        }
    }

    private void addNode(String id, String type, String name, Map<String, Object> extra) {
        if (nodes.containsKey(id)) return;
        Map<String, Object> node = new LinkedHashMap<>();
        node.put("id", id); node.put("label", type); node.put("type", type);
        node.put("type_name", ENTITY_TYPES.get(type)); node.put("name", name);
        node.putAll(extra);
        nodes.put(id, node);
    }

    private void addLink(String source, String target, String relation) {
        String key = source + "\u0000" + target + "\u0000" + relation;
        if (links.containsKey(key)) return;
        Map<String, Object> link = new LinkedHashMap<>();
        link.put("source", source); link.put("target", target); link.put("relation", relation);
        link.put("relation_name", RELATION_TYPES.get(relation));
        links.put(key, link);
    }

    public List<Map<String, Object>> nodes() { return new ArrayList<>(nodes.values()); }
    public List<Map<String, Object>> links() { return new ArrayList<>(links.values()); }

    public Map<String, Object> statistics() {
        Map<String, Integer> entityCounts = new java.util.TreeMap<>();
        Map<String, Integer> relationCounts = new java.util.TreeMap<>();
        for (var node : nodes.values()) entityCounts.merge(String.valueOf(node.get("type")), 1, Integer::sum);
        for (var link : links.values()) relationCounts.merge(String.valueOf(link.get("relation")), 1, Integer::sum);
        Map<String, Object> stats = new LinkedHashMap<>();
        stats.put("entity_count", nodes.size()); stats.put("relation_count", links.size());
        stats.put("entity_types", entityCounts); stats.put("relation_types", relationCounts);
        return stats;
    }

    public Map<String, Object> schema() {
        Map<String, Object> entities = new LinkedHashMap<>();
        ENTITY_TYPES.forEach((key, name) -> entities.put(key, Map.of(
                "name", name,
                "description", switch (key) {
                    case "Equipment" -> "发生故障的船舶关键装备或系统";
                    case "Component" -> "设备系统的组成部件或监测元件";
                    case "FaultPhenomenon" -> "可观察的参数偏差、报警或异常状态";
                    case "FaultCause" -> "可能导致故障现象的失效模式或诱因";
                    case "RepairStep" -> "经过整理的检查、隔离、修理或验证步骤";
                    default -> "作业前、作业中和恢复运行时的安全要求";
                })));
        Map<String, Object> relations = new LinkedHashMap<>();
        RELATION_SCHEMA.forEach((key, value) -> relations.put(key, Map.of(
                "name", RELATION_TYPES.get(key), "domain", value[0], "range", value[1])));
        Map<String, Object> schema = new LinkedHashMap<>();
        schema.put("version", "1.0"); schema.put("namespace", "https://marine-insight.local/ontology#");
        schema.put("entities", entities); schema.put("relations", relations);
        return schema;
    }

    @SuppressWarnings("unchecked")
    public Map<String, Object> subgraph(String entryId) {
        Map<String, Object> ids = byEntry.get(entryId);
        if (ids == null) {
            Map<String, Object> empty = new LinkedHashMap<>();
            empty.put("focus", null); empty.put("nodes", List.of()); empty.put("links", List.of());
            return empty;
        }
        LinkedHashSet<String> selected = new LinkedHashSet<>();
        selected.add(String.valueOf(ids.get("phenomenon")));
        selected.add(String.valueOf(ids.get("equipment")));
        for (String key : List.of("components", "causes", "steps", "precautions")) {
            selected.addAll((List<String>) ids.get(key));
        }
        List<Map<String, Object>> subNodes = new ArrayList<>();
        for (String id : selected) if (nodes.containsKey(id)) subNodes.add(nodes.get(id));
        List<Map<String, Object>> subLinks = new ArrayList<>();
        for (var link : links.values()) {
            if (selected.contains(String.valueOf(link.get("source")))
                    && selected.contains(String.valueOf(link.get("target")))) subLinks.add(link);
        }
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("focus", ids.get("phenomenon")); result.put("nodes", subNodes); result.put("links", subLinks);
        return result;
    }

    public String normalizeQuery(String text) {
        return text == null ? "" : text.toLowerCase().replaceAll("[^0-9a-zA-Z\\u4e00-\\u9fff]+", "");
    }

    public double phraseSimilarity(String query, String phrase) {
        String p = normalizeQuery(phrase);
        if (query.isEmpty() || p.isEmpty()) return 0;
        if (p.contains(query) || query.contains(p)) return 1;
        if (query.length() < 2 || p.length() < 2) return 0;
        Set<String> q = grams(query), t = grams(p);
        q.retainAll(t);
        return q.size() / (double) Math.min(grams(query).size(), grams(p).size());
    }

    private static Set<String> grams(String value) {
        Set<String> result = new LinkedHashSet<>();
        for (int i = 0; i + 1 < value.length(); i++) result.add(value.substring(i, i + 2));
        return result;
    }

    public Map<String, Double> retrievalScores(String query) {
        String normalized = normalizeQuery(query);
        Map<String, Double> raw = new LinkedHashMap<>();
        if (normalized.isEmpty()) return raw;
        for (String entryId : byEntry.keySet()) {
            Map<String, Object> profile = (Map<String, Object>) profiles.get(entryId);
            double score = 0;
            double title = phraseSimilarity(normalized, String.valueOf(profile.get("phenomenon")));
            if (title >= 1) score += 8; else if (title >= .45) score += title * 3.5;
            if (normalized.contains(String.valueOf(profile.get("equipment")))) score += 1.5;
            for (String component : (List<String>) profile.get("components")) {
                if (normalized.contains(component)) score += Math.min(4.5, 1.2 + component.length() * .25);
                else {
                    double similarity = phraseSimilarity(normalized, component);
                    if (similarity >= .7) score += similarity * 1.2;
                }
            }
            for (String cause : (List<String>) profile.get("causes")) {
                double similarity = phraseSimilarity(normalized, cause);
                if (similarity >= .75) score += similarity * 3;
            }
            for (String step : (List<String>) profile.get("steps")) {
                if (step.length() >= 4 && normalized.contains(step)) score += 1;
            }
            if (score > 0) raw.put(entryId, score);
        }
        double maximum = raw.values().stream().mapToDouble(Double::doubleValue).max().orElse(0);
        Map<String, Double> normalizedScores = new LinkedHashMap<>();
        if (maximum > 0) raw.forEach((id, score) -> normalizedScores.put(id, score / maximum));
        return normalizedScores;
    }
}
