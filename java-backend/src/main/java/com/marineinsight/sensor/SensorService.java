package com.marineinsight.sensor;

import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.marineinsight.config.AppPaths;
import com.marineinsight.config.SettingsService;
import jakarta.annotation.PostConstruct;
import jakarta.annotation.PreDestroy;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.file.Files;
import java.time.Duration;
import java.time.LocalTime;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.Executors;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.ThreadLocalRandom;
import java.util.concurrent.TimeUnit;
import org.springframework.stereotype.Service;

@Service
public class SensorService {
    private final AppPaths paths;
    private final ObjectMapper mapper;
    private final SettingsService settings;
    private final UciNavalService uci;
    private final HttpClient http = HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(5)).build();
    private final DateTimeFormatter clock = DateTimeFormatter.ofPattern("HH:mm:ss");
    private Map<String, Object> snapshot = new LinkedHashMap<>();
    private final ScheduledExecutorService poller = Executors.newSingleThreadScheduledExecutor(r -> {
        Thread thread = new Thread(r, "java-sensor-poller"); thread.setDaemon(true); return thread;
    });
    private volatile long lastPollMillis;

    public SensorService(AppPaths paths, ObjectMapper mapper, SettingsService settings, UciNavalService uci) {
        this.paths = paths; this.mapper = mapper; this.settings = settings; this.uci = uci;
    }

    @PostConstruct
    void init() {
        snapshot = load();
        poller.scheduleWithFixedDelay(() -> {
            long now = System.currentTimeMillis();
            int interval = Math.max(1, settings.integer("sensor_interval", 10));
            if (now - lastPollMillis < interval * 1000L) return;
            lastPollMillis = now;
            String url = SettingsService.env("MARINE_SENSOR_URL", settings.string("sensor_url", ""));
            if (!url.isBlank()) fetchRemote();
        }, 1, 1, TimeUnit.SECONDS);
    }

    private Map<String, Object> load() {
        var file = paths.data().resolve("sensor_snapshot.json");
        if (Files.exists(file)) {
            try { return mapper.readValue(file.toFile(), new TypeReference<LinkedHashMap<String, Object>>() {}); }
            catch (Exception ignored) { }
        }
        return seed();
    }

    private static Map<String, Object> seed() {
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("vessel", "“远海”轮"); result.put("source", "simulation"); result.put("generated_at", now());
        result.put("metrics", new ArrayList<>());
        return result;
    }

    private static String now() { return LocalTime.now().format(DateTimeFormatter.ofPattern("HH:mm:ss")); }

    @SuppressWarnings("unchecked")
    public synchronized Map<String, Object> snapshot() {
        try { return mapper.readValue(mapper.writeValueAsBytes(snapshot), new TypeReference<LinkedHashMap<String, Object>>() {}); }
        catch (Exception error) { return new LinkedHashMap<>(snapshot); }
    }

    public synchronized Map<String, Object> refresh() {
        if (fetchRemote()) return snapshot();
        List<Map<String, Object>> metrics = metrics(snapshot);
        for (Map<String, Object> metric : metrics) {
            double value = number(metric.get("value"), 0), max = number(metric.get("max"), value), min = number(metric.get("min"), value);
            double step = (max - min) * .012;
            double next = Math.max(0, value + ThreadLocalRandom.current().nextDouble(-step, step));
            metric.put("value", round(next, 2)); metric.put("status", statusFor(metric));
        }
        snapshot.put("source", "simulation"); snapshot.put("generated_at", now());
        return snapshot();
    }

    private Map<String, Object> fetchRemoteSafe() { return snapshot; }

    private boolean fetchRemote() {
        String url = SettingsService.env("MARINE_SENSOR_URL", settings.string("sensor_url", ""));
        if (url.isBlank()) return false;
        if (url.startsWith("uci://")) {
            synchronized (this) { snapshot = uci.nextSnapshot(); }
            return true;
        }
        String token = SettingsService.env("MARINE_SENSOR_TOKEN", settings.string("sensor_token", ""));
        try {
            HttpRequest.Builder request = HttpRequest.newBuilder(URI.create(url)).timeout(Duration.ofSeconds(5)).GET();
            if (!token.isBlank()) request.header("Authorization", "Bearer " + token);
            HttpResponse<String> response = http.send(request.build(), HttpResponse.BodyHandlers.ofString());
            if (response.statusCode() / 100 != 2) return false;
            Map<String, Object> data = mapper.readValue(response.body(), new TypeReference<LinkedHashMap<String, Object>>() {});
            if (!(data.get("metrics") instanceof List<?>)) return false;
            data.put("source", data.getOrDefault("source", "remote")); data.put("generated_at", now());
            synchronized (this) { snapshot = data; }
            return true;
        } catch (Exception error) { return false; }
    }

    @SuppressWarnings("unchecked")
    public synchronized Map<String, Object> ingest(Map<String, Object> payload) {
        if (payload == null || !(payload.get("metrics") instanceof List<?>)) throw new IllegalArgumentException("payload 必须包含 metrics 数组");
        List<Map<String, Object>> metrics = new ArrayList<>();
        for (Object raw : (List<?>) payload.get("metrics")) {
            if (!(raw instanceof Map<?, ?> rawMap) || !rawMap.containsKey("id")) continue;
            @SuppressWarnings("unchecked") Map<String, Object> map = (Map<String, Object>) rawMap;
            Map<String, Object> metric = new LinkedHashMap<>();
            double value = number(map.get("value"), 0);
            metric.put("id", String.valueOf(map.get("id")));
            metric.put("name", String.valueOf(map.getOrDefault("name", map.get("id"))));
            metric.put("unit", String.valueOf(map.getOrDefault("unit", "")));
            metric.put("value", value); metric.put("min", number(map.get("min"), 0)); metric.put("max", number(map.get("max"), 0));
            metric.put("baseline", number(map.get("baseline"), value)); metric.put("trend", String.valueOf(map.getOrDefault("trend", "stable")));
            metric.put("status", map.get("status") != null ? String.valueOf(map.get("status")) : statusFor(metric));
            metrics.add(metric);
        }
        Map<String, Object> next = new LinkedHashMap<>();
        next.put("vessel", String.valueOf(payload.getOrDefault("vessel", "“远海”轮")));
        next.put("source", String.valueOf(payload.getOrDefault("source", "push")));
        next.put("generated_at", now()); next.put("metrics", metrics);
        snapshot = next;
        return snapshot();
    }

    public List<Map<String, Object>> metricsFor(Map<String, Object> entry) {
        Map<String, Object> snap = snapshot();
        List<Map<String, Object>> metrics = metrics(snap);
        if (entry == null) return metrics.stream().filter(metric -> Set.of("warning", "danger").contains(String.valueOf(metric.get("status")))).toList();
        String id = com.marineinsight.data.KnowledgeRepository.text(entry, "id");
        Set<String> ids = switch (id) {
            case "KB-00184" -> Set.of("me-lube-pressure", "me-lube-temperature");
            case "KB-00217" -> Set.of("me-lube-temperature", "tc-vibration");
            case "KB-00306" -> Set.of("tc-vibration");
            case "KB-00412" -> Set.of("sw-cooling-flow", "me-lube-temperature");
            case "KB-00538" -> Set.of("tc-vibration");
            default -> Set.of();
        };
        return metrics.stream().filter(metric -> ids.contains(String.valueOf(metric.get("id")))).toList();
    }

    @SuppressWarnings("unchecked")
    public static List<Map<String, Object>> metrics(Map<String, Object> snapshot) {
        Object value = snapshot.get("metrics");
        return value instanceof List<?> list ? (List<Map<String, Object>>) list : List.of();
    }

    private static String statusFor(Map<String, Object> metric) {
        double value = number(metric.get("value"), 0), low = number(metric.get("min"), 0), high = number(metric.get("max"), 0);
        if (value < low || value > high) return "danger";
        double threshold = (high - low) * .15;
        if (value < low + threshold || value > high - threshold) return "warning";
        return "normal";
    }
    private static double number(Object value, double fallback) {
        if (value instanceof Number n) return n.doubleValue();
        try { return Double.parseDouble(String.valueOf(value)); } catch (Exception error) { return fallback; }
    }
    private static double round(double value, int digits) {
        double factor = Math.pow(10, digits); return Math.round(value * factor) / factor;
    }

    @PreDestroy void close() { poller.shutdownNow(); }
}
