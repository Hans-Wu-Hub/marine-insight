package com.marineinsight.ml;

import com.marineinsight.config.AppPaths;
import com.marineinsight.data.KnowledgeRepository;
import de.kherud.llama.InferenceParameters;
import de.kherud.llama.LlamaModel;
import de.kherud.llama.ModelParameters;
import de.kherud.llama.Pair;
import jakarta.annotation.PostConstruct;
import jakarta.annotation.PreDestroy;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;

@Service
public class LocalLlamaService {
    public static final String MODEL_ID = "Qwen/Qwen2.5-0.5B-Instruct";
    private static final Logger log = LoggerFactory.getLogger(LocalLlamaService.class);
    private static final String SYSTEM = "你是船舶装备故障诊断专家。只能使用用户消息中提供的知识，不得补充知识外的事实、参数或原因。";
    private final AppPaths paths;
    private final KnowledgeRepository knowledge;
    private final Map<String, Map<String, Object>> cache = Collections.synchronizedMap(
            new LinkedHashMap<>(128, .75f, true) {
                @Override protected boolean removeEldestEntry(Map.Entry<String, Map<String, Object>> eldest) { return size() > 256; }
            });
    private Path modelPath;
    private LlamaModel model;
    private boolean loaded;
    private String loadError = "";
    private double loadSeconds;
    private final int threads;

    public LocalLlamaService(AppPaths paths, KnowledgeRepository knowledge) {
        this.paths = paths;
        this.knowledge = knowledge;
        this.threads = Math.max(1, parseInt(System.getenv("MARINE_LLM_THREADS"), 12));
    }

    @PostConstruct
    synchronized void init() {
        String flag = System.getenv().getOrDefault("MARINE_LOCAL_LLM", "1").toLowerCase();
        if (List.of("0", "false", "off", "no").contains(flag)) return;
        modelPath = resolveModel();
        if (modelPath == null || !Files.exists(modelPath)) {
            loadError = "Qwen2.5-0.5B-Instruct GGUF model is not available";
            log.warn(loadError);
            return;
        }
        long started = System.currentTimeMillis();
        try {
            Path nativeTemp = Path.of(System.getProperty("java.io.tmpdir"), "marine-jllama-" + ProcessHandle.current().pid());
            Files.createDirectories(nativeTemp);
            System.setProperty("de.kherud.llama.tmpdir", nativeTemp.toString());
        } catch (Exception error) {
            log.debug("Unable to set dedicated llama native temp directory: {}", error.getMessage());
        }
        ModelParameters parameters = new ModelParameters()
                .setModel(modelPath.toString())
                .setThreads(threads)
                .setCtxSize(2048)
                .setGpuLayers(0)
                .disableLog();
        model = new LlamaModel(parameters);
        loaded = true;
        loadSeconds = (System.currentTimeMillis() - started) / 1000.0;
        try {
            long warmStart = System.currentTimeMillis();
            Map<String, Object> entry = knowledge.all().get(0);
            Map<String, Object> result = generate("主机润滑油压力偏低通常有哪些原因？", entry);
            log.info("Local Qwen GGUF ready in {} ms, warmup={} ms, sample={}",
                    System.currentTimeMillis() - started, System.currentTimeMillis() - warmStart,
                    result == null ? "" : result.get("text"));
        } catch (Exception error) {
            loadError = "warmup: " + error.getMessage();
            log.warn(loadError);
        }
    }

    private Path resolveModel() {
        String configured = System.getenv("MARINE_LOCAL_LLM_GGUF_PATH");
        List<Path> candidates = new ArrayList<>();
        if (configured != null && !configured.isBlank()) candidates.add(Path.of(configured));
        Path home = Path.of(System.getProperty("user.home"));
        candidates.add(home.resolve(".cache/modelscope/models/Qwen--Qwen2.5-0.5B-Instruct-GGUF/snapshots/master/qwen2.5-0.5b-instruct-q4_k_m.gguf"));
        candidates.add(home.resolve(".cache/modelscope/models/Qwen--Qwen2.5-0.5B-Instruct-GGUF/qwen2.5-0.5b-instruct-q4_k_m.gguf"));
        candidates.add(paths.root().resolve("models/qwen2.5-0.5b-instruct-q4_k_m.gguf"));
        return candidates.stream().filter(Files::exists).findFirst().orElse(candidates.get(0));
    }

    private static int parseInt(String value, int fallback) {
        try { return value == null ? fallback : Integer.parseInt(value.trim()); }
        catch (NumberFormatException error) { return fallback; }
    }

    public boolean enabled() {
        String flag = System.getenv().getOrDefault("MARINE_LOCAL_LLM", "1").toLowerCase();
        return !List.of("0", "false", "off", "no").contains(flag);
    }

    public Map<String, Object> generate(String question, Map<String, Object> entry) {
        if (!enabled() || !loaded || entry == null) return null;
        String entryId = KnowledgeRepository.text(entry, "id");
        String key = question.trim() + "\u0000" + entryId;
        Map<String, Object> cached = cache.get(key);
        if (cached != null) {
            Map<String, Object> copy = new LinkedHashMap<>(cached);
            copy.put("cached", true);
            return copy;
        }
        List<String> causeLabels = KnowledgeRepository.listOfMaps(entry, "causes").stream()
                .map(item -> KnowledgeRepository.text(item, "label")).toList();
        List<String> actions = KnowledgeRepository.strings(entry, "actions");
        String causes = String.join("；", causeLabels);
        String symptoms = String.join("；", KnowledgeRepository.strings(entry, "symptoms"));
        String treatment = String.join("；", actions.subList(0, Math.min(2, actions.size())));
        String user = "知识条目：" + KnowledgeRepository.text(entry, "title") + "。\n"
                + "现象与说明：" + KnowledgeRepository.text(entry, "summary") + "\n"
                + "典型表现：" + symptoms + "\n"
                + "可能原因：" + causes + "\n"
                + "处置要点：" + treatment + "\n"
                + "用户问题：" + question + "\n"
                + "请直接回答最可能的一项原因，不超过24个汉字；不要罗列其他原因，"
                + "不要包含处置步骤、编号、标题、解释或免责声明。";
        long started = System.nanoTime();
        try {
            synchronized (this) {
                InferenceParameters messages = new InferenceParameters("")
                        .setMessages(SYSTEM, List.of(new Pair<>("user", user)));
                String prompt = model.applyTemplate(messages);
                InferenceParameters inference = new InferenceParameters(prompt)
                        .setNPredict(28)
                        .setTemperature(0f)
                        .setTopK(1)
                        .setRepeatPenalty(1.05f)
                        .setSeed(42);
                String raw = model.complete(inference);
                String text = clean(raw);
                if (text.length() < 4) return null;
                Map<String, Object> result = new LinkedHashMap<>();
                result.put("text", text);
                result.put("model", MODEL_ID);
                result.put("provider", "local");
                result.put("engine", "llama.cpp Java " + threads + " threads / Q4_K_M");
                result.put("tokens", 0);
                result.put("latency_ms", Math.round((System.nanoTime() - started) / 1_000_000.0 * 10) / 10.0);
                result.put("cached", false);
                Map<String, Object> stored = new LinkedHashMap<>(result);
                cached = stored;
                cache.put(key, stored);
                return result;
            }
        } catch (Exception error) {
            loadError = "generate: " + error.getClass().getSimpleName() + ": " + error.getMessage();
            log.warn("Local GGUF generation failed", error);
            return null;
        }
    }

    private static String clean(String raw) {
        if (raw == null) return "";
        String value = raw.replaceAll("^\\s*(?:答|结论|诊断结论)[：:]\\s*", "");
        value = value.replaceAll("\\s+", "").replaceAll("^[“”\"'。 ]+|[“”\"'。 ]+$", "");
        if (value.length() > 100) value = value.substring(0, 100).replaceAll("[，；、]+$", "") + "。";
        else if (!value.matches(".*[。！？]$") && !value.isEmpty()) value += "。";
        return value;
    }

    public Map<String, Object> info() {
        Map<String, Object> info = new LinkedHashMap<>();
        info.put("provider", "local"); info.put("model", MODEL_ID);
        info.put("parameters_b", .49); info.put("license", "Apache-2.0");
        info.put("available", modelPath != null && Files.exists(modelPath));
        info.put("loaded", loaded); info.put("offline", true);
        info.put("engine", "llama.cpp via de.kherud:llama " + threads + " CPU threads");
        info.put("quantization", "Q4_K_M"); info.put("path", modelPath == null ? "" : modelPath.toString());
        info.put("load_seconds", loadSeconds); info.put("error", loadError);
        return info;
    }

    @PreDestroy synchronized void close() {
        if (model != null) { model.close(); model = null; loaded = false; }
    }
}
