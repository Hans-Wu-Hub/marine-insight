package com.marineinsight.config;

import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import jakarta.annotation.PostConstruct;
import java.io.IOException;
import java.nio.file.Files;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Set;
import org.springframework.stereotype.Service;

@Service
public class SettingsService {
    private static final Set<String> STRING_KEYS = Set.of(
            "llm_base_url", "llm_api_key", "llm_model", "sensor_url", "sensor_token", "retriever");
    private final AppPaths paths;
    private final ObjectMapper mapper;
    private final Map<String, Object> values = new LinkedHashMap<>();

    public SettingsService(AppPaths paths, ObjectMapper mapper) {
        this.paths = paths; this.mapper = mapper;
    }

    private static Map<String, Object> defaults() {
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("llm_base_url", ""); result.put("llm_api_key", ""); result.put("llm_model", "gpt-4o-mini");
        result.put("sensor_url", ""); result.put("sensor_token", ""); result.put("sensor_interval", 10);
        result.put("retriever", "semantic"); result.put("deep_search", true);
        return result;
    }

    @PostConstruct
    public synchronized void load() {
        values.clear(); values.putAll(defaults());
        var file = paths.data().resolve("settings.json");
        if (Files.exists(file)) {
            try {
                Map<String, Object> stored = mapper.readValue(file.toFile(), new TypeReference<LinkedHashMap<String, Object>>() {});
                values.putAll(stored);
            } catch (IOException ignored) { }
        }
    }

    public synchronized Map<String, Object> all(boolean maskSecrets) {
        Map<String, Object> copy = new LinkedHashMap<>(values);
        if (maskSecrets) {
            copy.computeIfPresent("llm_api_key", (k, v) -> mask(String.valueOf(v)));
            copy.computeIfPresent("sensor_token", (k, v) -> mask(String.valueOf(v)));
        }
        return copy;
    }

    private static String mask(String secret) {
        if (secret == null || secret.isBlank()) return "";
        return "••••••••" + secret.substring(Math.max(0, secret.length() - 4));
    }

    public synchronized Map<String, Object> update(Map<String, Object> payload) {
        for (var item : payload.entrySet()) {
            String key = item.getKey();
            if (!values.containsKey(key)) continue;
            Object value = item.getValue();
            if ("llm_api_key".equals(key) || "sensor_token".equals(key)) {
                String secret = value == null ? "" : String.valueOf(value).trim();
                if (!secret.isEmpty() && !secret.startsWith("••")) values.put(key, secret);
            } else if (STRING_KEYS.contains(key)) values.put(key, value == null ? "" : String.valueOf(value).trim());
            else if ("sensor_interval".equals(key)) {
                try { values.put(key, Math.max(1, Integer.parseInt(String.valueOf(value)))); } catch (Exception ignored) { }
            } else if ("deep_search".equals(key)) values.put(key, value instanceof Boolean b ? b : Boolean.parseBoolean(String.valueOf(value)));
        }
        try {
            Files.createDirectories(paths.data());
            mapper.writerWithDefaultPrettyPrinter().writeValue(paths.data().resolve("settings.json").toFile(), values);
        } catch (IOException error) { throw new IllegalStateException("Unable to save settings", error); }
        return all(true);
    }

    public synchronized Object get(String key, Object fallback) { return values.getOrDefault(key, fallback); }
    public String string(String key, String fallback) {
        Object value = get(key, fallback); return value == null ? fallback : String.valueOf(value);
    }
    public int integer(String key, int fallback) {
        try { return Integer.parseInt(String.valueOf(get(key, fallback))); } catch (Exception error) { return fallback; }
    }
    public boolean bool(String key, boolean fallback) {
        Object value = get(key, fallback); return value instanceof Boolean b ? b : Boolean.parseBoolean(String.valueOf(value));
    }
    public static String env(String name, String fallback) {
        String value = System.getenv(name); return value == null || value.isBlank() ? fallback : value.trim();
    }
}
