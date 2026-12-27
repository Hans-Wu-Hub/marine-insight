package com.marineinsight.ml;

import ai.onnxruntime.OnnxTensor;
import ai.onnxruntime.OrtEnvironment;
import ai.onnxruntime.OrtSession;
import com.marineinsight.config.AppPaths;
import com.marineinsight.data.KnowledgeRepository;
import jakarta.annotation.PreDestroy;
import java.io.BufferedInputStream;
import java.io.BufferedOutputStream;
import java.io.DataInputStream;
import java.io.DataOutputStream;
import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.FloatBuffer;
import java.nio.LongBuffer;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.zip.ZipEntry;
import java.util.zip.ZipFile;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;

@Service
public class OnnxEmbeddingService {
    private static final Logger log = LoggerFactory.getLogger(OnnxEmbeddingService.class);
    private static final int DIM = 512;
    private static final int MAX_LENGTH = 256;
    private final KnowledgeRepository knowledge;
    private final AppPaths paths;
    private final BertTokenizer tokenizer;
    private final OrtEnvironment environment;
    private final OrtSession session;
    private final Path modelPath;
    private float[][] documentEmbeddings;
    private final Map<String, float[]> queryCache = Collections.synchronizedMap(
            new LinkedHashMap<>(128, .75f, true) {
                @Override protected boolean removeEldestEntry(Map.Entry<String, float[]> eldest) { return size() > 256; }
            });

    public OnnxEmbeddingService(KnowledgeRepository knowledge, AppPaths paths) throws Exception {
        this.knowledge = knowledge;
        this.paths = paths;
        Path modelDir = resolveModelDir();
        this.modelPath = resolveOnnx(modelDir);
        this.tokenizer = new BertTokenizer(modelDir.resolve("vocab.txt"));
        this.environment = OrtEnvironment.getEnvironment();
        OrtSession.SessionOptions options = new OrtSession.SessionOptions();
        options.setIntraOpNumThreads(Math.min(8, Runtime.getRuntime().availableProcessors()));
        options.setOptimizationLevel(OrtSession.SessionOptions.OptLevel.ALL_OPT);
        long started = System.currentTimeMillis();
        this.session = environment.createSession(modelPath.toString(), options);
        this.documentEmbeddings = loadJavaCache();
        if (documentEmbeddings == null) documentEmbeddings = loadNumpyCache();
        if (documentEmbeddings == null) {
            log.info("Embedding cache missing; computing {} document vectors with ONNX", knowledge.size());
            documentEmbeddings = new float[knowledge.size()][];
            for (int i = 0; i < knowledge.size(); i++) {
                documentEmbeddings[i] = embed(documentText(knowledge.all().get(i)));
            }
            saveJavaCache();
        }
        log.info("ONNX bge ready in {} ms, docs={}", System.currentTimeMillis() - started, documentEmbeddings.length);
    }

    private Path resolveModelDir() {
        String configured = System.getenv("MARINE_EMBEDDING_MODEL_PATH");
        List<Path> candidates = new ArrayList<>();
        if (configured != null && !configured.isBlank()) candidates.add(Path.of(configured));
        Path home = Path.of(System.getProperty("user.home"));
        candidates.add(home.resolve(".cache/modelscope/models/BAAI--bge-small-zh-v1.5/snapshots/master"));
        candidates.add(home.resolve(".cache/modelscope/models/BAAI--bge-small-zh-v1.5"));
        candidates.add(paths.root().resolve("models/bge-small-zh-v1.5"));
        for (Path candidate : candidates) if (Files.exists(candidate.resolve("vocab.txt"))) return candidate;
        return candidates.get(0);
    }

    private Path resolveOnnx(Path dir) {
        String configured = System.getenv("MARINE_EMBEDDING_ONNX_PATH");
        if (configured != null && !configured.isBlank()) return Path.of(configured);
        return dir.resolve("onnx/model.onnx");
    }

    public static String documentText(Map<String, Object> entry) {
        return KnowledgeRepository.text(entry, "title") + " "
                + KnowledgeRepository.text(entry, "summary") + " "
                + KnowledgeRepository.text(entry, "equipment") + " "
                + String.join(" ", KnowledgeRepository.strings(entry, "tags")) + " "
                + String.join(" ", KnowledgeRepository.strings(entry, "symptoms"));
    }

    public synchronized float[] embed(String text) throws Exception {
        List<Integer> ids = tokenizer.encode(text, MAX_LENGTH);
        long[] idValues = new long[ids.size()];
        long[] maskValues = new long[ids.size()];
        long[] typeValues = new long[ids.size()];
        for (int i = 0; i < ids.size(); i++) { idValues[i] = ids.get(i); maskValues[i] = 1; }
        long[] shape = {1, ids.size()};
        try (OnnxTensor idsTensor = OnnxTensor.createTensor(environment, LongBuffer.wrap(idValues), shape);
             OnnxTensor maskTensor = OnnxTensor.createTensor(environment, LongBuffer.wrap(maskValues), shape);
             OnnxTensor typeTensor = OnnxTensor.createTensor(environment, LongBuffer.wrap(typeValues), shape);
             OrtSession.Result result = session.run(Map.of(
                     "input_ids", idsTensor, "attention_mask", maskTensor, "token_type_ids", typeTensor))) {
            float[][][] output = (float[][][]) result.get(0).getValue();
            float[] vector = output[0][0].clone();
            normalize(vector);
            return vector;
        }
    }

    private static void normalize(float[] vector) {
        double sum = 0;
        for (float v : vector) sum += v * v;
        float norm = (float) Math.sqrt(sum);
        if (norm > 0) for (int i = 0; i < vector.length; i++) vector[i] /= norm;
    }

    public float[] queryEmbedding(String query) throws Exception {
        String key = query.trim();
        float[] cached = queryCache.get(key);
        if (cached != null) return cached;
        float[] vector = embed(key);
        queryCache.put(key, vector);
        return vector;
    }

    public double[] similarities(String query) throws Exception {
        float[] vector = queryEmbedding(query);
        double[] scores = new double[documentEmbeddings.length];
        for (int i = 0; i < scores.length; i++) scores[i] = dot(documentEmbeddings[i], vector);
        return scores;
    }

    private static double dot(float[] a, float[] b) {
        double sum = 0;
        int length = Math.min(a.length, b.length);
        for (int i = 0; i < length; i++) sum += a[i] * b[i];
        return sum;
    }

    private Path javaCache() { return paths.data().resolve("java_bge_embeddings.bin"); }

    private float[][] loadJavaCache() {
        Path cache = javaCache();
        if (!Files.exists(cache)) return null;
        try (DataInputStream input = new DataInputStream(new BufferedInputStream(Files.newInputStream(cache)))) {
            int rows = input.readInt(), cols = input.readInt();
            if (rows != knowledge.size() || cols != DIM) return null;
            float[][] result = new float[rows][cols];
            for (int r = 0; r < rows; r++) for (int c = 0; c < cols; c++) result[r][c] = input.readFloat();
            return result;
        } catch (IOException error) { return null; }
    }

    private void saveJavaCache() {
        try (DataOutputStream output = new DataOutputStream(new BufferedOutputStream(Files.newOutputStream(javaCache())))) {
            output.writeInt(documentEmbeddings.length); output.writeInt(DIM);
            for (float[] row : documentEmbeddings) for (float value : row) output.writeFloat(value);
        } catch (IOException error) { log.warn("Unable to save Java embedding cache", error); }
    }

    private float[][] loadNumpyCache() {
        Path cache = paths.data().resolve("BAAI__bge-small-zh-v1.5_embeddings.npz");
        if (!Files.exists(cache)) return null;
        try (ZipFile zip = new ZipFile(cache.toFile())) {
            ZipEntry entry = zip.getEntry("embeddings.npy");
            if (entry == null) return null;
            byte[] bytes = zip.getInputStream(entry).readAllBytes();
            byte[] embeddings = npyPayload(bytes);
            FloatBuffer buffer = ByteBuffer.wrap(embeddings).order(ByteOrder.LITTLE_ENDIAN).asFloatBuffer();
            int rows = buffer.remaining() / DIM;
            if (rows != knowledge.size()) return null;
            float[][] result = new float[rows][DIM];
            for (float[] row : result) buffer.get(row);
            return result;
        } catch (Exception error) {
            log.debug("NPZ cache not usable: {}", error.getMessage());
            return null;
        }
    }

    private static byte[] npyPayload(byte[] bytes) {
        int major = bytes[6] & 0xff;
        int headerLength;
        int start;
        if (major == 1) {
            headerLength = (bytes[8] & 0xff) | ((bytes[9] & 0xff) << 8);
            start = 10 + headerLength;
        } else {
            headerLength = ByteBuffer.wrap(bytes, 8, 4).order(ByteOrder.LITTLE_ENDIAN).getInt();
            start = 12 + headerLength;
        }
        byte[] payload = new byte[bytes.length - start];
        System.arraycopy(bytes, start, payload, 0, payload.length);
        return payload;
    }

    public Map<String, Object> info() {
        Map<String, Object> info = new LinkedHashMap<>();
        info.put("available", Files.exists(modelPath)); info.put("model", "BAAI/bge-small-zh-v1.5");
        info.put("engine", "ONNX Runtime Java " + OrtEnvironment.getEnvironment().getVersion());
        info.put("dimension", DIM); info.put("documents", documentEmbeddings == null ? 0 : documentEmbeddings.length);
        return info;
    }

    public int size() { return documentEmbeddings == null ? 0 : documentEmbeddings.length; }
    public void clearQueryCache() { queryCache.clear(); }

    @PreDestroy void close() throws Exception { session.close(); }
}
