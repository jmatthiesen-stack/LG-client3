package de.legendeninsel.modules;

import de.legendeninsel.core.Category;
import com.mojang.blaze3d.platform.InputConstants;
import net.fabricmc.fabric.api.client.keymapping.v1.KeyMappingHelper;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.multiplayer.PlayerInfo;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.item.ItemStack;
import de.legendeninsel.core.Module;
import de.legendeninsel.core.Setting;
import de.legendeninsel.util.Theme;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.util.Mth;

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

    private final KeyMapping key = KeyMappingHelper.registerKeyMapping(new KeyMapping(
            "key.legendeninsel.waypoint", InputConstants.Type.KEYBOARD, InputConstants.KEY_B, de.legendeninsel.LegendenInselClient.CATEGORY));
    private final Setting max = add(Setting.integer("max", "Max. Wegpunkte", 3, 1, 5, 1, ""));
    private final Setting clear = add(Setting.action("clear", "Alle Wegpunkte", "Loeschen", this::clearAll));
    private final List<Point> points = new ArrayList<>();
    private int counter = 1;

    public WaypointModule() {
        super("waypoints", "Wegpunkte", "Taste B setzt einen Wegpunkt; Entfernung und Richtung im HUD.",
                Category.GAMEPLAY, true, 150, 114);
        addSize();
    }

    private void clearAll() {
        points.clear();
    }

    private String dimension() {
        return mc().level == null ? "" : mc().level.dimension().identifier().toString();
    }

    @Override
    public void tick() {
        while (key.consumeClick()) {
            if (mc().player == null || mc().gui.screen() != null) continue;
            points.add(new Point("Punkt " + counter++, dimension(), mc().player.getBlockX(),
                    mc().player.getBlockY(), mc().player.getBlockZ()));
            while (points.size() > max.asInt()) points.remove(0);
        }
    }

    private List<String> lines() {
        List<String> out = new ArrayList<>();
        if (mc().player == null) return out;
        String dim = dimension();
        float yaw = mc().player.getYRot();
        for (Point p : points) {
            if (!p.dim.equals(dim)) continue;
            double dx = p.px + 0.5 - mc().player.getX();
            double dz = p.pz + 0.5 - mc().player.getZ();
            int dist = (int) Math.round(Math.hypot(dx, dz));
            float target = (float) Math.toDegrees(Math.atan2(-dx, dz));
            float rel = Mth.wrapDegrees(target - yaw);
            int idx = Math.floorMod(Math.round(rel / 45f), 8);
            out.add(p.name + ": " + dist + " m, " + DIRECTIONS[idx]);
        }
        if (out.isEmpty() && inEditor()) out.add("Punkt 1: 42 m, voraus");
        return out;
    }

    @Override
    public int getWidth() {
        int w = 40;
        for (String s : lines()) w = Math.max(w, mc().font.width(s));
        return w;
    }

    @Override
    public int getHeight() {
        return Math.max(1, lines().size()) * 10 - 1;
    }

    @Override
    public void render(GuiGraphicsExtractor ctx) {
        List<String> l = lines();
        if (l.isEmpty()) return;
        Theme.panel(ctx, x, y, getWidth(), l.size() * 10 - 1);
        for (int i = 0; i < l.size(); i++) {
            Theme.text(ctx, mc().font, l.get(i), x, y + i * 10, Theme.CREAM);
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
