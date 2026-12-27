package com.marineinsight.config;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import org.springframework.stereotype.Component;

@Component
public class AppPaths {
    private final Path projectRoot;

    public AppPaths() {
        String configured = System.getenv("MARINE_PROJECT_ROOT");
        Path root;
        if (configured != null && !configured.isBlank()) {
            root = Paths.get(configured).toAbsolutePath().normalize();
        } else {
            Path cwd = Paths.get(System.getProperty("user.dir")).toAbsolutePath().normalize();
            if (looksLikeRoot(cwd)) {
                root = cwd;
            } else if (cwd.getParent() != null && looksLikeRoot(cwd.getParent())) {
                root = cwd.getParent();
            } else if (cwd.getParent() != null && cwd.getParent().getParent() != null
                    && looksLikeRoot(cwd.getParent().getParent())) {
                root = cwd.getParent().getParent();
            } else {
                root = cwd;
            }
        }
        this.projectRoot = root;
    }

    private static boolean looksLikeRoot(Path path) {
        return Files.exists(path.resolve("data/knowledge_units.jsonl"))
                && Files.exists(path.resolve("index.html"));
    }

    public Path root() { return projectRoot; }
    public Path data() { return projectRoot.resolve("data"); }
    public Path docs() { return projectRoot.resolve("docs"); }
    public Path file(String relative) { return projectRoot.resolve(relative).normalize(); }

    public Path firstExisting(Path preferred, Path... fallbacks) {
        if (preferred != null && Files.exists(preferred)) return preferred;
        for (Path fallback : fallbacks) if (fallback != null && Files.exists(fallback)) return fallback;
        return preferred;
    }
}
