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
                s.filter(p -> p.getFileName().toString().endsWith(".png")
                        && !p.getFileName().toString().matches(".*_f\\d+\\.png")).sorted().forEach(p -> {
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

    /** Textur des ersten Bildes eines eigenen Capes. */
    public static Identifier texture(String id) {
        return id == null || !id.startsWith(PREFIX) ? null : load(id.substring(PREFIX.length()));
    }

    /** Anzahl Einzelbilder (Dateien slug.png, slug_f1.png, ...). */
    private static int frameCount(String slug) {
        int n = 1;
        while (Files.isRegularFile(dir().resolve(slug + "_f" + n + ".png"))) n++;
        return n;
    }

    private static int ticksPerFrame(String slug) {
        try {
            return Math.max(1, Math.min(40, Integer.parseInt(Files.readString(dir().resolve(slug + ".txt")).trim())));
        } catch (Exception e) {
            return 3;
        }
    }

    private static final Map<String, long[]> META = new HashMap<>();   // slug -> {Bilder, Ticks, Zeitpunkt}

    /** Textur zum aktuellen Zeitpunkt (animierte Capes wechseln die Bilder). */
    public static synchronized Identifier frameTexture(String id, float age) {
        if (id == null || !id.startsWith(PREFIX)) return null;
        String slug = id.substring(PREFIX.length());
        long now = System.currentTimeMillis();
        long[] m = META.get(slug);
        if (m == null || now - m[2] > 5000) {
            m = new long[] {frameCount(slug), ticksPerFrame(slug), now};
            META.put(slug, m);
        }
        int frames = (int) m[0];
        int idx = frames <= 1 ? 0 : ((int) (age / (int) m[1]) % frames + frames) % frames;
        return load(idx == 0 ? slug : slug + "_f" + idx);
    }

    private static synchronized Identifier load(String key) {
        Path p = dir().resolve(key + ".png");
        try {
            if (!Files.isRegularFile(p)) return null;
            long m = Files.getLastModifiedTime(p).toMillis();
            Entry e = LOADED.computeIfAbsent(key, k -> new Entry());
            if (e.id != null && e.modified == m) return e.id;
            try (InputStream in = Files.newInputStream(p)) {
                NativeImage img = NativeImage.read(in);
                if (img.getWidth() != 64 || img.getHeight() != 64) {
                    img.close();
                    return null;
                }
                Identifier ident = Identifier.fromNamespaceAndPath("legendeninsel",
                        "customcape/" + key.toLowerCase(java.util.Locale.ROOT).replaceAll("[^a-z0-9_.-]", "_"));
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
