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

    private final Setting style = add(Setting.choice("style", "Stil", 0,
            "Insel-Verlauf", "Gold", "Regenbogen", "Neon", "Feuer"));
    private final Setting bold = add(Setting.bool("bold", "Fettschrift", true));
    private final Setting badge = add(Setting.bool("badge", "Abzeichen davor", true));

    public NametagModule() {
        super("nametag", "Nametag-Stil", "Farbverlauf und Fettschrift fuer Spielernamen.", Category.VISUAL, true);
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

    private int[] palette() {
        switch (style.asInt()) {
            case 1: return new int[] {0xF2B84B, 0xFFE9A8, 0xF2B84B};
            case 3: return new int[] {0x2DE2E6, 0xA78BFA, 0xFF6BD6};
            case 4: return new int[] {0xFF5A5F, 0xFF9F43, 0xFFE066};
            default: return new int[] {0x2DE2E6, 0xF4F1E8, 0xF2B84B};
        }
    }

    private int color(float t, boolean friend) {
        if (friend) return lerpRgb(0x4ADE80, 0x2DE2E6, t);
        if (style.asInt() == 2) return Mth.hsvToRgb(t, 0.75f, 1f);
        int[] p = palette();
        float pos = t * (p.length - 1);
        int i = Math.min(p.length - 2, (int) pos);
        float f = pos - i;
        int a = p[i], b = p[i + 1];
        int r = Math.round(((a >> 16) & 255) * (1 - f) + ((b >> 16) & 255) * f);
        int g = Math.round(((a >> 8) & 255) * (1 - f) + ((b >> 8) & 255) * f);
        int bl = Math.round((a & 255) * (1 - f) + (b & 255) * f);
        return (r << 16) | (g << 8) | bl;
    }

    private static int lerpRgb(int a, int b, float f) {
        int r = Math.round(((a >> 16) & 255) * (1 - f) + ((b >> 16) & 255) * f);
        int g = Math.round(((a >> 8) & 255) * (1 - f) + ((b >> 8) & 255) * f);
        int bl = Math.round((a & 255) * (1 - f) + (b & 255) * f);
        return (r << 16) | (g << 8) | bl;
    }

    private Component build(String s, boolean friend) {
        MutableComponent root = Component.literal("");
        if (badge.asBool()) {
            root.append(Component.literal("» ").setStyle(Style.EMPTY.withColor(TextColor.fromRgb(0xF2B84B))
                    .withBold(true)));
        }
        int n = s.length();
        for (int i = 0; i < n; i++) {
            float t = n <= 1 ? 0f : i / (float) (n - 1);
            root.append(Component.literal(String.valueOf(s.charAt(i))).setStyle(
                    Style.EMPTY.withColor(TextColor.fromRgb(color(t, friend))).withBold(bold.asBool())));
        }
        return root;
    }
}
