package com.marineinsight.data;

import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.marineinsight.config.AppPaths;
import jakarta.annotation.PostConstruct;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import org.springframework.stereotype.Component;

@Component
public class KnowledgeRepository {
    private final AppPaths paths;
    private final ObjectMapper mapper;
    private final List<Map<String, Object>> entries = new ArrayList<>();
    private final Map<String, Map<String, Object>> byId = new LinkedHashMap<>();

    public KnowledgeRepository(AppPaths paths, ObjectMapper mapper) {
        this.paths = paths;
        this.mapper = mapper;
    }

    @PostConstruct
    void load() throws IOException {
        entries.clear();
        byId.clear();
        var file = paths.data().resolve("knowledge_units.jsonl");
        for (String line : Files.readAllLines(file, StandardCharsets.UTF_8)) {
            if (line.isBlank()) continue;
            Map<String, Object> item = mapper.readValue(line, new TypeReference<LinkedHashMap<String, Object>>() {});
            entries.add(item);
            byId.put(text(item, "id"), item);
        }
    }

    public List<Map<String, Object>> all() { return Collections.unmodifiableList(entries); }
    public Optional<Map<String, Object>> find(String id) { return Optional.ofNullable(byId.get(id)); }
    public int size() { return entries.size(); }

    @SuppressWarnings("unchecked")
    public static List<Map<String, Object>> listOfMaps(Map<String, Object> item, String key) {
        Object value = item.get(key);
        return value instanceof List<?> list ? (List<Map<String, Object>>) list : List.of();
    }

    public static List<String> strings(Map<String, Object> item, String key) {
        Object value = item.get(key);
        if (!(value instanceof List<?> list)) return List.of();
        return list.stream().map(String::valueOf).toList();
    }

    public static String text(Map<String, Object> item, String key) {
        Object value = item.get(key);
        return value == null ? "" : String.valueOf(value);
    }
}
