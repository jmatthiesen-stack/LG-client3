package de.legendeninsel.gui;

import de.legendeninsel.modules.CosmeticsModule;
import net.fabricmc.loader.api.FabricLoader;

import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;

/** Die 8 Plaetze des Emote-Rads (gespeichert in config/legendeninsel_wheel.txt). */
public final class EmoteWheel {
    public static final int SLOTS = 8;
    private static final String[] DEFAULT = {"wave", "applause", "sit", "highfive", "dance", "island", "hug", "bow"};
    private static String[] slots;

    private EmoteWheel() {}

    private static Path file() {
        return FabricLoader.getInstance().getConfigDir().resolve("legendeninsel_wheel.txt");
    }

    private static synchronized void load() {
        if (slots != null) return;
        slots = DEFAULT.clone();
        try {
            Path f = file();
            if (Files.exists(f)) {
                String[] p = Files.readString(f, StandardCharsets.UTF_8).trim().split(",", -1);
                for (int i = 0; i < SLOTS && i < p.length; i++) {
                    String id = p[i].trim();
                    slots[i] = CosmeticsModule.find(id) != null ? id : "";
                }
            }
        } catch (Exception ignored) {
            // bleibt bei den Standardwerten
        }
    }

    public static String get(int i) {
        load();
        return slots[Math.floorMod(i, SLOTS)];
    }

    public static void set(int i, String id) {
        load();
        slots[Math.floorMod(i, SLOTS)] = id == null ? "" : id;
        try {
            Files.writeString(file(), String.join(",", slots), StandardCharsets.UTF_8);
        } catch (Exception ignored) {
            // nicht schlimm - dann gilt es nur bis zum Neustart
        }
    }
}
