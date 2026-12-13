package de.legendeninsel.render;

import com.mojang.blaze3d.platform.NativeImage;
import net.fabricmc.loader.api.FabricLoader;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.texture.DynamicTexture;
import net.minecraft.resources.Identifier;

import java.io.InputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.HashMap;
import java.util.Map;

/** Laedt Server-Banner (vom Launcher nach legendeninsel/banners/ kopiert) als Texturen fuer die Serverliste. */
public final class ServerBanners {
    private ServerBanners() {}

    private static final class Entry {
        Identifier id;      // null = kein Banner
        long modified = -1;
        long checked = 0;
        DynamicTexture tex;
    }

    private static final Map<String, Entry> CACHE = new HashMap<>();

    /** Gleiche Regel wie launcher/backend.py server_slug. */
    public static String slug(String ip) {
        String s = ip == null ? "" : ip.trim().toLowerCase();
        if (s.endsWith(":25565")) s = s.substring(0, s.length() - 6);
        s = s.replaceAll("[^a-z0-9.\\-]+", "_");
        return s.length() > 80 ? s.substring(0, 80) : s;
    }

    /** Textur-ID des Banners fuer diese Adresse oder null. Prueft Datei hoechstens alle 2 Sekunden. */
    public static Identifier get(String ip) {
        String slug = slug(ip);
        if (slug.isEmpty()) return null;
        Entry e = CACHE.computeIfAbsent(slug, k -> new Entry());
        long now = System.currentTimeMillis();
        if (now - e.checked < 2000 && e.modified != -1) return e.id;
        if (now - e.checked < 2000) return e.id;
        e.checked = now;
        try {
            Path p = FabricLoader.getInstance().getGameDir().resolve("legendeninsel").resolve("banners")
                    .resolve(slug + ".png");
            if (!Files.isRegularFile(p)) {
                drop(slug, e);
                e.modified = 0;
                return null;
            }
            long m = Files.getLastModifiedTime(p).toMillis();
            if (m == e.modified && e.id != null) return e.id;
            drop(slug, e);
            try (InputStream in = Files.newInputStream(p)) {
                NativeImage img = NativeImage.read(in);
                DynamicTexture t = new DynamicTexture(() -> "legendeninsel banner", img);
                Identifier id = Identifier.fromNamespaceAndPath("legendeninsel", "banner/" + slug);
                Minecraft.getInstance().getTextureManager().register(id, t);
                e.tex = t;
                e.id = id;
                e.modified = m;
            }
        } catch (Throwable t) {
            e.id = null;
            e.modified = 0;
        }
        return e.id;
    }

    private static void drop(String slug, Entry e) {
        if (e.id != null) {
            try {
                Minecraft.getInstance().getTextureManager().release(e.id);
            } catch (Throwable ignored) {
            }
        }
        e.id = null;
        e.tex = null;
    }
}
