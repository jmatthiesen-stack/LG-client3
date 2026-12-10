package de.legendeninsel.modules;

import de.legendeninsel.core.Category;
import de.legendeninsel.core.Module;
import de.legendeninsel.core.Setting;
import de.legendeninsel.util.Theme;
import net.fabricmc.fabric.api.client.keybinding.v1.KeyBindingHelper;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.option.KeyBinding;
import net.minecraft.client.util.InputUtil;
import net.minecraft.util.math.MathHelper;
import org.lwjgl.glfw.GLFW;

import java.util.ArrayList;
import java.util.List;

/** Persoenliche Wegpunkte: Taste B setzt einen Punkt, das HUD zeigt Entfernung und Richtung. */
public class WaypointModule extends Module {
    private static final class Point {
        final String name, dim;
        final int px, py, pz;

        Point(String name, String dim, int px, int py, int pz) {
            this.name = name;
            this.dim = dim;
            this.px = px;
            this.py = py;
            this.pz = pz;
        }
    }

    private static final String[] DIRECTIONS = {"voraus", "vorn rechts", "rechts", "hinten rechts",
            "hinten", "hinten links", "links", "vorn links"};

    private final KeyBinding key = KeyBindingHelper.registerKeyBinding(new KeyBinding(
            "key.legendeninsel.waypoint", InputUtil.Type.KEYSYM, GLFW.GLFW_KEY_B, "key.categories.legendeninsel"));
    private final Setting max = add(Setting.integer("max", "Max. Wegpunkte", 3, 1, 5, 1, ""));
    private final Setting clear = add(Setting.action("clear", "Alle Wegpunkte", "Loeschen", this::clearAll));
    private final List<Point> points = new ArrayList<>();
    private int counter = 1;

    public WaypointModule() {
        super("waypoints", "Wegpunkte", "Taste B setzt einen Wegpunkt; Entfernung und Richtung im HUD.",
                Category.GAMEPLAY, true, 150, 114);
    }

    private void clearAll() {
        points.clear();
    }

    private String dimension() {
        return mc().world == null ? "" : mc().world.getRegistryKey().getValue().toString();
    }

    @Override
    public void tick() {
        while (key.wasPressed()) {
            if (mc().player == null || mc().currentScreen != null) continue;
            points.add(new Point("Punkt " + counter++, dimension(), mc().player.getBlockX(),
                    mc().player.getBlockY(), mc().player.getBlockZ()));
            while (points.size() > max.asInt()) points.remove(0);
        }
    }

    private List<String> lines() {
        List<String> out = new ArrayList<>();
        if (mc().player == null) return out;
        String dim = dimension();
        float yaw = mc().player.getYaw();
        for (Point p : points) {
            if (!p.dim.equals(dim)) continue;
            double dx = p.px + 0.5 - mc().player.getX();
            double dz = p.pz + 0.5 - mc().player.getZ();
            int dist = (int) Math.round(Math.hypot(dx, dz));
            float target = (float) Math.toDegrees(Math.atan2(-dx, dz));
            float rel = MathHelper.wrapDegrees(target - yaw);
            int idx = Math.floorMod(Math.round(rel / 45f), 8);
            out.add(p.name + ": " + dist + " m, " + DIRECTIONS[idx]);
        }
        if (out.isEmpty() && inEditor()) out.add("Punkt 1: 42 m, voraus");
        return out;
    }

    @Override
    public int getWidth() {
        int w = 40;
        for (String s : lines()) w = Math.max(w, mc().textRenderer.getWidth(s));
        return w;
    }

    @Override
    public int getHeight() {
        return Math.max(1, lines().size()) * 10 - 1;
    }

    @Override
    public void render(DrawContext ctx) {
        List<String> l = lines();
        if (l.isEmpty()) return;
        Theme.panel(ctx, x, y, getWidth(), l.size() * 10 - 1);
        for (int i = 0; i < l.size(); i++) {
            Theme.text(ctx, mc().textRenderer, l.get(i), x, y + i * 10, Theme.CREAM);
        }
    }

    @Override
    public String saveData() {
        StringBuilder sb = new StringBuilder();
        for (Point p : points) {
            sb.append(p.name.replace(';', ' ').replace('|', ' ')).append('|').append(p.dim).append('|')
                    .append(p.px).append('|').append(p.py).append('|').append(p.pz).append(';');
        }
        return sb.toString();
    }

    @Override
    public void loadData(String data) {
        points.clear();
        for (String part : data.split(";")) {
            String[] f = part.split("\\|");
            if (f.length != 5) continue;
            try {
                points.add(new Point(f[0], f[1], Integer.parseInt(f[2]), Integer.parseInt(f[3]),
                        Integer.parseInt(f[4])));
            } catch (NumberFormatException ignored) {
                // kaputter Eintrag wird uebersprungen
            }
        }
        counter = points.size() + 1;
    }
}
