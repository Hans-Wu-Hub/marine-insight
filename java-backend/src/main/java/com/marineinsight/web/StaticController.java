package com.marineinsight.web;

import com.marineinsight.config.AppPaths;
import java.nio.file.Files;
import java.nio.file.Path;
import org.springframework.core.io.FileSystemResource;
import org.springframework.core.io.Resource;
import org.springframework.http.CacheControl;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.stereotype.Controller;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.ResponseBody;

@Controller
public class StaticController {
    private final AppPaths paths;
    public StaticController(AppPaths paths) { this.paths = paths; }

    @GetMapping("/")
    @ResponseBody
    public ResponseEntity<Resource> index() { return serve(paths.root().resolve("index.html")); }

    @GetMapping("/{filename:.+}")
    @ResponseBody
    public ResponseEntity<Resource> file(@PathVariable String filename) {
        Path root = paths.root().toAbsolutePath().normalize();
        Path target = root.resolve(filename).normalize();
        if (!target.startsWith(root)) return ResponseEntity.notFound().build();
        if (!Files.isRegularFile(target)) target = root.resolve("index.html");
        return serve(target);
    }

    private ResponseEntity<Resource> serve(Path file) {
        MediaType type = MediaType.APPLICATION_OCTET_STREAM;
        try {
            String detected = Files.probeContentType(file);
            if (detected != null) type = MediaType.parseMediaType(detected);
        } catch (Exception ignored) { }
        if (file.getFileName().toString().endsWith(".js")) type = MediaType.parseMediaType("application/javascript;charset=UTF-8");
        if (file.getFileName().toString().endsWith(".css")) type = MediaType.parseMediaType("text/css;charset=UTF-8");
        if (file.getFileName().toString().endsWith(".html")) type = MediaType.parseMediaType("text/html;charset=UTF-8");
        return ResponseEntity.ok().contentType(type).cacheControl(CacheControl.noCache()).body(new FileSystemResource(file));
    }
}
