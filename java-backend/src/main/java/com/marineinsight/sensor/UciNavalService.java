package com.marineinsight.sensor;

import com.marineinsight.config.AppPaths;
import jakarta.annotation.PostConstruct;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.atomic.AtomicInteger;
import org.springframework.stereotype.Service;

@Service
public class UciNavalService {
    private static final String[][] FEATURES = {
            {"lever-position", "操纵杆位置", ""}, {"ship-speed", "航速", "kn"},
            {"gt-torque", "燃气轮机轴扭矩", "kN·m"}, {"gt-rpm", "燃气轮机转速", "rpm"},
            {"gg-rpm", "燃气发生器转速", "rpm"}, {"starboard-torque", "右舷螺旋桨扭矩", "kN"},
            {"port-torque", "左舷螺旋桨扭矩", "kN"}, {"hp-turbine-exit-temp", "高压涡轮出口温度", "°C"},
            {"compressor-inlet-temp", "压气机进口温度", "°C"}, {"compressor-outlet-temp", "压气机出口温度", "°C"},
            {"hp-turbine-exit-pressure", "高压涡轮出口压力", "bar"}, {"compressor-inlet-pressure", "压气机进口压力", "bar"},
            {"compressor-outlet-pressure", "压气机出口压力", "bar"}, {"exhaust-pressure", "排气压力", "bar"},
            {"turbine-injection-control", "涡轮喷射控制", "%"}, {"fuel-flow", "燃油流量", "kg/s"},
            {"compressor-decay", "压气机性能衰减系数", ""}, {"turbine-decay", "涡轮性能衰减系数", ""}
    };
    private final AppPaths paths;
    private final List<double[]> records = new ArrayList<>();
    private final AtomicInteger index = new AtomicInteger();

    public UciNavalService(AppPaths paths) { this.paths = paths; }

    @PostConstruct
    void load() {
        try {
            for (String line : Files.readAllLines(paths.data().resolve("uci_naval_propulsion.txt"), StandardCharsets.UTF_8)) {
                String[] parts = line.trim().split("\\s+");
                if (parts.length != 18) continue;
                try {
                    double[] row = new double[18];
                    for (int i = 0; i < 18; i++) row[i] = Double.parseDouble(parts[i]);
                    records.add(row);
                } catch (NumberFormatException ignored) { }
            }
        } catch (Exception ignored) { }
    }

    public synchronized Map<String, Object> nextSnapshot() {
        if (records.isEmpty()) throw new IllegalStateException("UCI 数据为空");
        int sequence = index.getAndIncrement();
        double[] row = records.get(sequence % records.size());
        List<Map<String, Object>> metrics = new ArrayList<>();
        for (int col = 0; col < FEATURES.length; col++) {
            double low = Double.MAX_VALUE, high = -Double.MAX_VALUE;
            for (double[] record : records) { low = Math.min(low, record[col]); high = Math.max(high, record[col]); }
            String id = FEATURES[col][0];
            double value = round(row[col], 4);
            Map<String, Object> metric = new LinkedHashMap<>();
            metric.put("id", id); metric.put("name", FEATURES[col][1]); metric.put("unit", FEATURES[col][2]);
            metric.put("value", value); metric.put("min", round(low, 4)); metric.put("max", round(high, 4));
            metric.put("baseline", round(records.get(0)[col], 4));
            metric.put("status", status(id, value)); metric.put("trend", "stable");
            metrics.add(metric);
        }
        Map<String, Object> snapshot = new LinkedHashMap<>();
        snapshot.put("vessel", "UCI Naval Propulsion Plant"); snapshot.put("source", "uci-naval-propulsion");
        snapshot.put("generated_at", "sample-" + (sequence % records.size())); snapshot.put("metrics", metrics);
        return snapshot;
    }

    private static String status(String id, double value) {
        if (("compressor-decay".equals(id) || "turbine-decay".equals(id))) {
            if (value < .95) return "danger"; if (value < .98) return "warning";
        }
        return "normal";
    }
    private static double round(double value, int digits) {
        double factor = Math.pow(10, digits); return Math.round(value * factor) / factor;
    }
    public int count() { return records.size(); }
}
