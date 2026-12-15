package de.legendeninsel.render;

import com.mojang.blaze3d.platform.NativeImage;
import net.fabricmc.loader.api.FabricLoader;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.texture.DynamicTexture;
import net.minecraft.resources.Identifier;

import java.io.InputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.stream.Stream;

/** Eigene Capes: PNG-Dateien in legendeninsel/capes/ (vom Launcher auf 64x64 gebracht) werden als Cape-Kosmetik geladen. */
public final class CustomCapes {
    public static final String PREFIX = "custom_";

    private static final class Entry {
        long modified;
        Identifier id;
    }

    private static final Map<String, Entry> LOADED = new HashMap<>();
    private static long lastScan;
    private static List<String> names = new ArrayList<>();

    private CustomCapes() { }

    private static Path dir() {
        return FabricLoader.getInstance().getGameDir().resolve("legendeninsel").resolve("capes");
    }

    /** Alle vorhandenen Cape-Namen (ohne Endung), hoechstens alle 5 Sekunden neu eingelesen. */
    public static synchronized List<String> names() {
        long now = System.currentTimeMillis();
        if (now - lastScan > 5000) {
            lastScan = now;
            List<String> out = new ArrayList<>();
            try (Stream<Path> s = Files.isDirectory(dir()) ? Files.list(dir()) : Stream.<Path>empty()) {
                s.filter(p -> p.getFileName().toString().endsWith(".png")).sorted().forEach(p -> {
                    String n = p.getFileName().toString();
                    out.add(n.substring(0, n.length() - 4));
                });
            } catch (Exception ignored) {
            }
            names = out;
        }
        return names;
    }

    public static boolean isCustom(String id) {
        return id != null && id.startsWith(PREFIX) && names().contains(id.substring(PREFIX.length()));
    }

    /** Textur eines eigenen Capes (laedt sie bei Bedarf oder wenn die Datei sich geaendert hat). */
    public static synchronized Identifier texture(String id) {
        if (id == null || !id.startsWith(PREFIX)) return null;
        String slug = id.substring(PREFIX.length());
        Path p = dir().resolve(slug + ".png");
        try {
            if (!Files.isRegularFile(p)) return null;
            long m = Files.getLastModifiedTime(p).toMillis();
            Entry e = LOADED.computeIfAbsent(slug, k -> new Entry());
            if (e.id != null && e.modified == m) return e.id;
            try (InputStream in = Files.newInputStream(p)) {
                NativeImage img = NativeImage.read(in);
                if (img.getWidth() != 64 || img.getHeight() != 64) {
                    img.close();
                    return null;
                }
                Identifier ident = Identifier.fromNamespaceAndPath("legendeninsel", "customcape/" + slug.toLowerCase(java.util.Locale.ROOT));
                if (e.id != null) Minecraft.getInstance().getTextureManager().release(e.id);
                Minecraft.getInstance().getTextureManager().register(ident, new DynamicTexture(() -> "legendeninsel cape", img));
                e.id = ident;
                e.modified = m;
                return ident;
            }
        } catch (Throwable t) {
            return null;
        }
    }
}
