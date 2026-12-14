package de.legendeninsel.modules;

import de.legendeninsel.core.Category;
import net.minecraft.ChatFormatting;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.PlayerInfo;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.network.chat.Style;
import net.minecraft.network.chat.TextColor;
import net.minecraft.util.Mth;
import de.legendeninsel.core.Setting;

/** Coole Spieler-Nametags: Farbverlauf, Fettschrift, Abzeichen. Gilt fuer alle Spieler auf deinem Bildschirm. */
public class NametagModule extends LogicModule {
    private static NametagModule instance;

    /** Farben zum Auswaehlen (Name, RGB). */
    public static final String[] COLOR_NAMES = {"Cyan", "Gold", "Weiss", "Rot", "Orange", "Gelb", "Limette", "Gruen", "Tuerkis",
            "Blau", "Violett", "Pink", "Magenta", "Rosa", "Silber", "Schwarz"};
    public static final int[] COLORS = {0x2DE2E6, 0xF2B84B, 0xF4F1E8, 0xFF3B3B, 0xFF8C28, 0xFFE24A, 0x9BE63A, 0x2EC95A,
            0x1FBFA0, 0x3B7BFF, 0x8B5CF6, 0xFF4FB8, 0xD42BD6, 0xFFA8C8, 0xC0C8D4, 0x2A2A32};

    private final Setting mode = add(Setting.choice("mode", "Farbe", 0, "Verlauf", "Regenbogen", "Einfarbig"));
    private final Setting count = add(Setting.choice("count", "Farben im Verlauf", 0, "2 Farben", "3 Farben"));
    private final Setting c1 = add(Setting.choice("c1", "Farbe 1", 0, COLOR_NAMES));
    private final Setting c2 = add(Setting.choice("c2", "Farbe 2", 1, COLOR_NAMES));
    private final Setting c3 = add(Setting.choice("c3", "Farbe 3", 11, COLOR_NAMES));
    private final Setting speed = add(Setting.integer("speed", "Tempo", 5, 1, 10, 1, ""));
    private final Setting flow = add(Setting.bool("flow", "Verlauf wandert", false));
    private final Setting shimmer = add(Setting.bool("shimmer", "Schimmern", false));
    private final Setting iterating = add(Setting.bool("iterating", "Buchstaben nacheinander", false));
    private final Setting blink = add(Setting.bool("blink", "Blinken", false));
    private final Setting pulse = add(Setting.bool("pulse", "Pulsieren", false));
    private final Setting fire = add(Setting.bool("fire", "Feuer", false));
    private final Setting glow = add(Setting.bool("glow", "Leuchten", false));
    private final Setting shake = add(Setting.bool("shake", "Wackeln", false));
    private final Setting wave = add(Setting.bool("wave", "Wellen (hoch/runter)", false));
    private final Setting sway = add(Setting.bool("sway", "Hin und her", false));
    private final Setting bold = add(Setting.bool("bold", "Fettschrift", true));
    private final Setting badge = add(Setting.bool("badge", "Abzeichen davor", true));
    private final Setting editor = add(Setting.action("editor", "Nametag-Editor", "Oeffnen",
            () -> Minecraft.getInstance().setScreenAndShow(new de.legendeninsel.gui.NametagEditorScreen(null))));

    /** Fuer den Editor: Einstellungen in der Reihenfolge der Effekt-Knoepfe. */
    public Setting[] effectSettings() {
        return new Setting[] {shake, wave, sway, blink, pulse, shimmer, iterating, fire, glow, flow};
    }

    public Setting modeSetting() { return mode; }
    public Setting countSetting() { return count; }
    public Setting[] colorSettings() { return new Setting[] {c1, c2, c3}; }
    public Setting speedSetting() { return speed; }
    public Setting boldSetting() { return bold; }
    public Setting badgeSetting() { return badge; }

    public static NametagModule get() { return instance; }

    private boolean plus() { return de.legendeninsel.net.PlusSync.active(); }

    public void reset() {
        mode.set(0); count.set(0); c1.set(0); c2.set(1); c3.set(11); speed.set(5);
        for (Setting e : effectSettings()) e.set(0);
        bold.set(1); badge.set(1);
    }

    /** Verschiebung des Namensschilds (shake/wave/sway) in Bloecken. */
    public static double[] offset() {
        NametagModule m = instance;
        if (m == null || !m.isEnabled() || !de.legendeninsel.net.PlusSync.active()) return null;
        double t = System.currentTimeMillis() / 1000.0 * (0.6 + m.speed.asInt() * 0.25);
        double dx = 0, dy = 0;
        if (m.shake.asBool()) {
            dx += Math.sin(t * 38) * 0.035;
            dy += Math.cos(t * 43) * 0.02;
        }
        if (m.wave.asBool()) dy += Math.sin(t * 4) * 0.08;
        if (m.sway.asBool()) dx += Math.sin(t * 3) * 0.12;
        return dx == 0 && dy == 0 ? null : new double[] {dx, dy};
    }

    public NametagModule() {
        super("nametag", "Nametag-Stil (Plus)", "Eigener Namensstil mit Effekten und Farbverlauf - mit Legenden Insel Plus.", Category.VISUAL, true);
        instance = this;
    }

    /** Wird vom Mixin aufgerufen; darf nie eine Ausnahme werfen. */
    public static Component apply(Component original) {
        try {
            if (original == null) return original;
            Minecraft mc = Minecraft.getInstance();
            if (mc.getConnection() == null) return original;
            String s = original.getString();
            PlayerInfo found = null;
            for (PlayerInfo e : mc.getConnection().getOnlinePlayers()) {
                String n = e.getProfile().name();
                if (n != null && !n.isEmpty() && s.contains(n)) {
                    found = e;
                    break;
                }
            }
            if (found == null) return original;
            boolean afk = AfkModule.isAfk(found.getProfile().id());
            if (instance == null || !instance.isEnabled()) {
                return afk ? Component.literal("[AFK] Zzz ").withStyle(ChatFormatting.GRAY).append(original)
                        : original;
            }
            String name = found.getProfile().name();
            Component styled = instance.build(s, FriendsModule.isFriend(name) && FriendsModule.highlight());
            return afk ? Component.literal("[AFK] Zzz ").withStyle(ChatFormatting.GRAY).append(styled)
                    : styled;
        } catch (RuntimeException ex) {
            return original;
        }
    }

    private static int mix(int a, int b, float f) {
        f = Math.max(0f, Math.min(1f, f));
        return lerpRgb(a, b, f);
    }

    private static int lerpRgb(int a, int b, float f) {
        int r = Math.round(((a >> 16) & 255) * (1 - f) + ((b >> 16) & 255) * f);
        int g = Math.round(((a >> 8) & 255) * (1 - f) + ((b >> 8) & 255) * f);
        int bl = Math.round((a & 255) * (1 - f) + (b & 255) * f);
        return (r << 16) | (g << 8) | bl;
    }

    /** Basisfarbe an Stelle pos (0..1) des Namens zur Zeit tm. */
    public int baseColor(float pos, double tm) {
        float shift = flow.asBool() ? (float) (tm * 0.15) : 0f;
        switch (mode.asInt()) {
            case 1:
                return Mth.hsvToRgb(((pos + shift) % 1f + 1f) % 1f, 0.75f, 1f) & 0xFFFFFF;
            case 2:
                return COLORS[c1.asInt()];
            default: {
                int a = COLORS[c1.asInt()], b = COLORS[c2.asInt()], c = COLORS[c3.asInt()];
                boolean three = count.asInt() == 1;
                float p = pos + shift;
                if (flow.asBool()) {   // hin und her laufen (ohne Sprung)
                    p = Math.abs(((p % 2f) + 2f) % 2f - 1f);
                } else {
                    p = Math.max(0f, Math.min(1f, p));
                }
                if (!three) return mix(a, b, p);
                return p < 0.5f ? mix(a, b, p * 2f) : mix(b, c, (p - 0.5f) * 2f);
            }
        }
    }

    private int color(int i, int n, double tm, boolean friend) {
        float pos = n <= 1 ? 0f : i / (float) (n - 1);
        if (friend) return mix(0x4ADE80, 0x2DE2E6, pos);
        int col = baseColor(pos, tm);
        if (shimmer.asBool()) {
            float band = (float) ((tm * 0.5) % 1.6 - 0.3);
            float d = Math.abs(pos - band);
            col = mix(col, 0xFFFFFF, Math.max(0f, 1f - d * 5f) * 0.85f);
        }
        if (iterating.asBool()) {
            int on = (int) ((tm * 5) % Math.max(1, n));
            if (i == on) col = mix(col, 0xFFFFFF, 0.9f);
            else if (Math.abs(i - on) == 1) col = mix(col, 0xFFFFFF, 0.35f);
        }
        if (fire.asBool()) {
            int h = (i * 7919 + (int) (tm * 9) * 104729) & 0x7fffffff;
            float f = (h % 100) / 100f;
            col = f < 0.4f ? mix(0xFF3B1F, 0xFF8C28, f / 0.4f) : mix(0xFF8C28, 0xFFE24A, (f - 0.4f) / 0.6f);
        }
        if (pulse.asBool()) col = mix(col, 0x101820, (float) (0.5 + 0.5 * Math.sin(tm * 3)) * 0.65f);
        if (glow.asBool()) col = mix(col, 0xFFFFFF, (float) (0.25 + 0.25 * Math.sin(tm * 4 + pos * 3)));
        return col;
    }

    private Component build(String s, boolean friend) {
        if (!plus()) return basic(s, friend);
        double tm = System.currentTimeMillis() / 1000.0 * (0.6 + speed.asInt() * 0.25);
        if (blink.asBool() && !friend && (tm * 0.9) % 1.0 > 0.6) {
            return Component.literal("");
        }
        return buildStyled(s, friend, tm);
    }

    /** Ohne Plus: der feste Insel-Verlauf (Cyan - Gold), keine Effekte. */
    private Component basic(String s, boolean friend) {
        MutableComponent root = Component.literal("");
        if (badge.asBool()) {
            root.append(Component.literal("» ").setStyle(Style.EMPTY.withColor(TextColor.fromRgb(0xF2B84B)).withBold(true)));
        }
        int n = s.length();
        for (int i = 0; i < n; i++) {
            float pos = n <= 1 ? 0f : i / (float) (n - 1);
            int col = friend ? mix(0x4ADE80, 0x2DE2E6, pos) : mix(0x2DE2E6, 0xF2B84B, pos);
            root.append(Component.literal(String.valueOf(s.charAt(i))).setStyle(
                    Style.EMPTY.withColor(TextColor.fromRgb(col)).withBold(true)));
        }
        return root;
    }

    /** Auch fuer die Vorschau im Editor (ohne Blinken). */
    public Component preview(String s) {
        if (!plus()) return basic(s, false);
        return buildStyled(s, false, System.currentTimeMillis() / 1000.0 * (0.6 + speed.asInt() * 0.25));
    }

    private Component buildStyled(String s, boolean friend, double tm) {
        MutableComponent root = Component.literal("");
        if (badge.asBool()) {
            root.append(Component.literal("» ").setStyle(Style.EMPTY.withColor(TextColor.fromRgb(0xF2B84B))
                    .withBold(true)));
        }
        int n = s.length();
        for (int i = 0; i < n; i++) {
            root.append(Component.literal(String.valueOf(s.charAt(i))).setStyle(
                    Style.EMPTY.withColor(TextColor.fromRgb(color(i, n, tm, friend))).withBold(bold.asBool())));
        }
        return root;
    }
}
