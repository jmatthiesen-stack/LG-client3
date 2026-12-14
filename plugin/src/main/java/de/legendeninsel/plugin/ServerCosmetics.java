package de.legendeninsel.plugin;

import org.bukkit.Bukkit;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.World;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.BlockDisplay;
import org.bukkit.entity.Player;
import org.bukkit.util.Transformation;
import org.joml.Quaternionf;
import org.joml.Vector3f;

import java.io.File;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;

/**
 * Zeigt die Kosmetik des Clients (Huete, Capes, Fluegel, Begleiter ...) auch Spielern OHNE Client:
 * aus kleinen Block-Anzeigen (BlockDisplay), die dem Spieler folgen. Spieler MIT Client sehen die
 * Kosmetik schon ueber den Mod und bekommen diese Anzeigen deshalb nicht doppelt.
 */
public final class ServerCosmetics {
    /** Ein Teil der Kosmetik (Quader in Pixeln, y nach oben, Fuesse bei y=0, Blick +z). */
    static final class Item {
        String id, name, group;
        int[] color;
        List<double[]> boxes = new ArrayList<>();
        Material block;
    }

    private static final class Part {
        final BlockDisplay entity;
        final double[] box;
        float lastYaw = Float.NaN;

        Part(BlockDisplay e, double[] box) {
            this.entity = e;
            this.box = box;
        }
    }

    private static final class Rig {
        String key = "";
        UUID world;
        final List<Part> parts = new ArrayList<>();
    }

    private static final Object[][] PALETTE = {
            {"WHITE_CONCRETE", 207, 213, 214}, {"ORANGE_CONCRETE", 224, 97, 1}, {"MAGENTA_CONCRETE", 169, 48, 159},
            {"LIGHT_BLUE_CONCRETE", 36, 137, 199}, {"YELLOW_CONCRETE", 241, 175, 21}, {"LIME_CONCRETE", 94, 169, 24},
            {"PINK_CONCRETE", 214, 101, 143}, {"GRAY_CONCRETE", 55, 58, 62}, {"LIGHT_GRAY_CONCRETE", 125, 125, 115},
            {"CYAN_CONCRETE", 21, 119, 136}, {"PURPLE_CONCRETE", 100, 32, 156}, {"BLUE_CONCRETE", 45, 47, 143},
            {"BROWN_CONCRETE", 96, 60, 32}, {"GREEN_CONCRETE", 73, 91, 36}, {"RED_CONCRETE", 142, 33, 33},
            {"BLACK_CONCRETE", 8, 10, 15}, {"GOLD_BLOCK", 246, 208, 61}, {"DIAMOND_BLOCK", 98, 237, 228},
            {"EMERALD_BLOCK", 42, 203, 87}, {"LAPIS_BLOCK", 31, 67, 140}, {"OAK_PLANKS", 162, 130, 78},
            {"IRON_BLOCK", 220, 220, 220}, {"STONE", 125, 125, 125}, {"SNOW_BLOCK", 249, 254, 254},
            {"MAGMA_BLOCK", 180, 80, 20}, {"AMETHYST_BLOCK", 134, 97, 191}};

    /** Teile, die Legenden Insel Plus brauchen (gleich wie im Client). */
    static final Set<String> PLUS_IDS = Set.of("wings_dragon", "wings_aurora", "wings_fairy", "crown", "pet_crystal",
            "cape_legend", "cape_gold", "cape_nebula", "cape_dragon", "cape_neon", "cape_shadow");

    private final LegendenInselPlugin plugin;
    private final Map<String, Item> items = new LinkedHashMap<>();
    private final Map<UUID, Rig> rigs = new HashMap<>();
    private final File store;
    private final YamlConfiguration saved;

    ServerCosmetics(LegendenInselPlugin plugin) {
        this.plugin = plugin;
        this.store = new File(plugin.getDataFolder(), "players.yml");
        this.saved = YamlConfiguration.loadConfiguration(store);
        load();
        Bukkit.getScheduler().runTaskTimer(plugin, this::tick, 20L, 2L);
    }

    private void load() {
        try (var in = plugin.getResource("cosmetics.yml")) {
            if (in == null) return;
            YamlConfiguration y = YamlConfiguration.loadConfiguration(new InputStreamReader(in, StandardCharsets.UTF_8));
            var sec = y.getConfigurationSection("items");
            if (sec == null) return;
            for (String id : sec.getKeys(false)) {
                var s = sec.getConfigurationSection(id);
                if (s == null) continue;
                Item it = new Item();
                it.id = id;
                it.name = s.getString("name", id);
                it.group = s.getString("group", "head");
                List<Integer> c = s.getIntegerList("color");
                it.color = c.size() == 3 ? new int[] {c.get(0), c.get(1), c.get(2)} : new int[] {200, 200, 200};
                it.block = nearest(it.color);
                for (List<?> b : s.getList("boxes", List.of()).stream().filter(o -> o instanceof List).map(o -> (List<?>) o).toList()) {
                    if (b.size() == 6) {
                        double[] d = new double[6];
                        for (int i = 0; i < 6; i++) d[i] = ((Number) b.get(i)).doubleValue();
                        it.boxes.add(d);
                    }
                }
                if (!it.boxes.isEmpty()) items.put(id, it);
            }
        } catch (Exception e) {
            plugin.getLogger().warning("cosmetics.yml konnte nicht gelesen werden: " + e);
        }
        plugin.getLogger().info(items.size() + " Kosmetik-Teile fuer Spieler ohne Client geladen.");
    }

    private static Material nearest(int[] c) {
        Material best = Material.WHITE_CONCRETE;
        long bd = Long.MAX_VALUE;
        for (Object[] p : PALETTE) {
            long dr = c[0] - (int) p[1], dg = c[1] - (int) p[2], db = c[2] - (int) p[3];
            long d = dr * dr + dg * dg + db * db;
            Material m = Material.matchMaterial((String) p[0]);
            if (m != null && d < bd) {
                bd = d;
                best = m;
            }
        }
        return best;
    }

    // ------------------------------------------------------------------ Auswahl / Speicher
    Map<String, Item> items() { return items; }

    Item item(String id) { return items.get(id); }

    /** Gespeicherte Auswahl aus dem Menue (leer, wenn keine). */
    String savedSelection(UUID id) { return saved.getString(id.toString(), ""); }

    void saveSelection(UUID id, String csv) {
        saved.set(id.toString(), csv);
        try {
            saved.save(store);
        } catch (Exception e) {
            plugin.getLogger().warning("players.yml konnte nicht gespeichert werden: " + e);
        }
    }

    /** Ein Teil an- oder ausziehen (pro Gruppe nur eins). Gibt die neue Auswahl zurueck. */
    String toggle(String current, String id) {
        Item it = items.get(id);
        if (it == null) return current;
        java.util.LinkedHashSet<String> set = new java.util.LinkedHashSet<>();
        for (String s : current.split(",")) if (!s.isBlank()) set.add(s);
        if (set.remove(id)) return String.join(",", set);
        set.removeIf(o -> items.containsKey(o) && items.get(o).group.equals(it.group));
        set.add(id);
        return String.join(",", set);
    }

    // ------------------------------------------------------------------ Anzeige
    void removeAll() {
        for (Rig r : rigs.values()) clear(r);
        rigs.clear();
    }

    private void clear(Rig r) {
        for (Part p : r.parts) if (p.entity.isValid()) p.entity.remove();
        r.parts.clear();
        r.key = "";
    }

    void forget(UUID id) {
        Rig r = rigs.remove(id);
        if (r != null) clear(r);
    }

    private void tick() {
        Set<UUID> online = new java.util.HashSet<>();
        for (Player p : Bukkit.getOnlinePlayers()) {
            online.add(p.getUniqueId());
            try {
                update(p);
            } catch (Exception e) {
                forget(p.getUniqueId());
            }
        }
        rigs.keySet().removeIf(id -> {
            if (online.contains(id)) return false;
            return true;
        });
    }

    private void update(Player p) {
        String csv = plugin.selectionOf(p.getUniqueId());
        boolean hidden = p.isDead() || p.isInvisible() || p.getGameMode() == org.bukkit.GameMode.SPECTATOR;
        List<Item> wanted = new ArrayList<>();
        if (!hidden && csv != null && !csv.isEmpty()) {
            for (String s : csv.split(",")) {
                Item it = items.get(s);
                if (it != null) wanted.add(it);
            }
        }
        Rig rig = rigs.computeIfAbsent(p.getUniqueId(), k -> new Rig());
        if (wanted.isEmpty()) {
            if (!rig.parts.isEmpty()) clear(rig);
            return;
        }
        String key = csv + "|" + (p.isSneaking() ? 1 : 0);
        World w = p.getWorld();
        if (!key.equals(rig.key) || !w.getUID().equals(rig.world)) {
            clear(rig);
            rig.key = key;
            rig.world = w.getUID();
            for (Item it : wanted) {
                for (double[] b : it.boxes) {
                    BlockDisplay d = w.spawn(p.getLocation(), BlockDisplay.class, e -> {
                        e.setBlock(it.block.createBlockData());
                        e.setPersistent(false);
                        e.setInvulnerable(true);
                        e.setGravity(false);
                        e.setTeleportDuration(2);
                        e.setInterpolationDuration(2);
                        e.setViewRange(0.7f);
                    });
                    rig.parts.add(new Part(d, b));
                }
            }
            applyVisibility(p, rig);
        }
        Location loc = p.getLocation();
        float yaw = loc.getYaw();
        double drop = p.isSneaking() ? 0.0 : 0.0;
        for (Part part : rig.parts) {
            if (!part.entity.isValid()) {
                clear(rig);
                return;
            }
            Location at = new Location(w, loc.getX(), loc.getY() - drop, loc.getZ(), 0f, 0f);
            if (part.entity.getLocation().distanceSquared(at) > 0.0004) part.entity.teleport(at);
            if (Float.isNaN(part.lastYaw) || Math.abs(part.lastYaw - yaw) > 2f) {
                part.lastYaw = yaw;
                double[] b = part.box;
                Quaternionf rot = new Quaternionf().rotationY((float) Math.toRadians(-yaw));
                Vector3f min = new Vector3f((float) (b[0] / 16.0), (float) (b[1] / 16.0), (float) (b[2] / 16.0));
                Vector3f tr = rot.transform(new Vector3f(min));
                Vector3f scale = new Vector3f((float) ((b[3] - b[0]) / 16.0), (float) ((b[4] - b[1]) / 16.0),
                        (float) ((b[5] - b[2]) / 16.0));
                part.entity.setTransformation(new Transformation(tr, rot, scale, new Quaternionf()));
            }
        }
    }

    /** Wer sieht welche Anzeige? Clients mit Mod sehen die Kosmetik von Mod-Spielern schon selbst. */
    void applyVisibility(Player owner, Rig rig) {
        boolean ownerModded = plugin.isModded(owner.getUniqueId());
        boolean showOwn = plugin.getConfig().getBoolean("show-own-cosmetics", false);
        for (Player v : Bukkit.getOnlinePlayers()) {
            boolean hide;
            if (v.getUniqueId().equals(owner.getUniqueId())) hide = !showOwn || ownerModded;
            else hide = ownerModded && plugin.isModded(v.getUniqueId());
            for (Part part : rig.parts) {
                if (hide) v.hideEntity(plugin, part.entity);
                else v.showEntity(plugin, part.entity);
            }
        }
    }

    /** Nach Aenderung der Mod-Spieler die Sichtbarkeit neu setzen. */
    void refreshVisibility() {
        for (Map.Entry<UUID, Rig> en : rigs.entrySet()) {
            Player o = Bukkit.getPlayer(en.getKey());
            if (o != null && !en.getValue().parts.isEmpty()) applyVisibility(o, en.getValue());
        }
    }

    void refreshFor(Player viewer) {
        refreshVisibility();
    }
}
