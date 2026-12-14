package de.legendeninsel.gui;

import de.legendeninsel.modules.CosmeticsModule;
import net.fabricmc.loader.api.FabricLoader;

import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.function.Predicate;

/** Die 8 Plaetze eines Rads (Emotes oder Kosmetik), gespeichert in config/legendeninsel_<name>.txt. */
public final class EmoteWheel {
    public static final int SLOTS = 8;

    public static final EmoteWheel EMOTES = new EmoteWheel("wheel", "Emotes", false,
            new String[] {"wave", "applause", "sit", "highfive", "dance", "island", "hug", "bow"},
            it -> it.type == CosmeticsModule.Type.EMOTE);
    public static final EmoteWheel COSMETICS = new EmoteWheel("cosmewheel", "Kosmetik", true,
            new String[] {"wings_angel", "crown", "cape_legend", "hat_pirate", "cape_galaxy", "glasses", "pet_slime", "halo"},
            it -> it.type != CosmeticsModule.Type.EMOTE);

    public final String title;
    public final boolean cosmetic;
    public final Predicate<CosmeticsModule.Item> filter;
    private final String file;
    private final String[] defaults;
    private String[] slots;

    private EmoteWheel(String file, String title, boolean cosmetic, String[] defaults, Predicate<CosmeticsModule.Item> filter) {
        this.file = file;
        this.title = title;
        this.cosmetic = cosmetic;
        this.defaults = defaults;
        this.filter = filter;
    }

    private Path path() {
        return FabricLoader.getInstance().getConfigDir().resolve("legendeninsel_" + file + ".txt");
    }

    private synchronized void load() {
        if (slots != null) return;
        slots = defaults.clone();
        try {
            Path f = path();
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

    public String get(int i) {
        load();
        return slots[Math.floorMod(i, SLOTS)];
    }

    public void set(int i, String id) {
        load();
        slots[Math.floorMod(i, SLOTS)] = id == null ? "" : id;
        try {
            Files.writeString(path(), String.join(",", slots), StandardCharsets.UTF_8);
        } catch (Exception ignored) {
            // nicht schlimm - dann gilt es nur bis zum Neustart
        }
    }
}
