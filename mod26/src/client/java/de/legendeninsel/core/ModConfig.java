package de.legendeninsel.core;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.google.gson.reflect.TypeToken;
import de.legendeninsel.LegendenInselClient;
import net.fabricmc.loader.api.FabricLoader;

import java.io.IOException;
import java.io.Reader;
import java.io.Writer;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.LinkedHashMap;
import java.util.Map;

/** Speichert Zustand und Position der Module in config/legendeninsel.json. */
public final class ModConfig {
    private static final Gson GSON = new GsonBuilder().setPrettyPrinting().create();

    private static final class Entry {
        Boolean enabled;
        Integer x;
        Integer y;
        Map<String, Integer> s;
        String data;
    }

    private ModConfig() {}

    private static Path file() {
        return FabricLoader.getInstance().getConfigDir().resolve("legendeninsel.json");
    }

    public static void load(ModuleManager manager) {
        Path f = file();
        if (!Files.exists(f)) return;
        try (Reader r = Files.newBufferedReader(f)) {
            Map<String, Entry> map = GSON.fromJson(r, new TypeToken<Map<String, Entry>>() {}.getType());
            if (map == null) return;
            for (Module m : manager.getModules()) {
                Entry e = map.get(m.getId());
                if (e != null) {
                    if (e.enabled != null) m.setEnabled(e.enabled);
                    if (e.x != null && e.y != null) m.setPos(e.x, e.y);
                    if (e.s != null) {
                        for (Setting st : m.getSettings()) {
                            Integer v = e.s.get(st.id());
                            if (v != null) st.set(v);
                        }
                    }
                    if (e.data != null) m.loadData(e.data);
                    m.onSettingChanged();
                }
            }
        } catch (Exception ex) {
            LegendenInselClient.LOGGER.warn("Konfiguration konnte nicht gelesen werden", ex);
        }
    }

    public static void save(ModuleManager manager) {
        Map<String, Entry> map = new LinkedHashMap<>();
        for (Module m : manager.getModules()) {
            Entry e = new Entry();
            e.enabled = m.isEnabledRaw();
            e.x = m.getX();
            e.y = m.getY();
            e.s = new LinkedHashMap<>();
            for (Setting st : m.getSettings()) {
                if (st.kind() != Setting.Kind.ACTION) e.s.put(st.id(), st.asInt());
            }
            e.data = m.saveData();
            map.put(m.getId(), e);
        }
        try (Writer w = Files.newBufferedWriter(file())) {
            GSON.toJson(map, w);
        } catch (IOException ex) {
            LegendenInselClient.LOGGER.warn("Konfiguration konnte nicht gespeichert werden", ex);
        }
    }
}
