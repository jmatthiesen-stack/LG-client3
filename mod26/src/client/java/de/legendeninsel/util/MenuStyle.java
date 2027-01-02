package de.legendeninsel.util;

import net.fabricmc.loader.api.FabricLoader;

import java.nio.file.Files;
import java.nio.file.Path;

/** Gemeinsame Darstellung der Menues: Durchsichtigkeit (25-100 %), wird in config/legendeninsel_menu.txt gemerkt. */
public final class MenuStyle {
    public static final int MIN = 25, MAX = 100;
    private static int percent = 100;
    private static boolean loaded;

    private MenuStyle() {}

    private static Path file() {
        return FabricLoader.getInstance().getConfigDir().resolve("legendeninsel_menu.txt");
    }

    public static synchronized int percent() {
        if (!loaded) {
            loaded = true;
            try {
                Path f = file();
                if (Files.exists(f)) percent = clamp(Integer.parseInt(Files.readString(f).trim()));
            } catch (Exception ignored) {
                // Standardwert bleibt
            }
        }
        return percent;
    }

    public static synchronized void set(int p) {
        loaded = true;
        percent = clamp(p);
    }

    public static synchronized void save() {
        try {
            Files.writeString(file(), String.valueOf(percent));
        } catch (Exception ignored) {
            // nicht schlimm
        }
    }

    private static int clamp(int p) {
        return Math.max(MIN, Math.min(MAX, p));
    }

    /** Faktor 0.25 .. 1.0 */
    public static float a() {
        return percent() / 100f;
    }

    /** Flaeche (Hintergrund, Karten, Tasten) entsprechend der Durchsichtigkeit abdunkeln. */
    public static int f(int argb) {
        return Theme.withAlpha(argb, a());
    }
}
