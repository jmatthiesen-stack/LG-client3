package de.legendeninsel.modules;

import de.legendeninsel.core.Category;
import de.legendeninsel.core.Setting;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.network.PlayerListEntry;
import net.minecraft.text.MutableText;
import net.minecraft.text.Style;
import net.minecraft.text.Text;
import net.minecraft.text.TextColor;
import net.minecraft.util.math.MathHelper;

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
    public static Text apply(Text original) {
        try {
            if (original == null) return original;
            MinecraftClient mc = MinecraftClient.getInstance();
            if (mc.getNetworkHandler() == null) return original;
            String s = original.getString();
            PlayerListEntry found = null;
            for (PlayerListEntry e : mc.getNetworkHandler().getPlayerList()) {
                String n = e.getProfile().getName();
                if (n != null && !n.isEmpty() && s.contains(n)) {
                    found = e;
                    break;
                }
            }
            if (found == null) return original;
            boolean afk = AfkModule.isAfk(found.getProfile().getId());
            if (instance == null || !instance.isEnabled()) {
                return afk ? Text.literal("[AFK] Zzz ").formatted(net.minecraft.util.Formatting.GRAY).append(original)
                        : original;
            }
            String name = found.getProfile().getName();
            Text styled = instance.build(s, FriendsModule.isFriend(name) && FriendsModule.highlight());
            return afk ? Text.literal("[AFK] Zzz ").formatted(net.minecraft.util.Formatting.GRAY).append(styled)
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
        if (style.asInt() == 2) return MathHelper.hsvToRgb(t, 0.75f, 1f);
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

    private Text build(String s, boolean friend) {
        MutableText root = Text.literal("");
        if (badge.asBool()) {
            root.append(Text.literal("» ").setStyle(Style.EMPTY.withColor(TextColor.fromRgb(0xF2B84B))
                    .withBold(true)));
        }
        int n = s.length();
        for (int i = 0; i < n; i++) {
            float t = n <= 1 ? 0f : i / (float) (n - 1);
            root.append(Text.literal(String.valueOf(s.charAt(i))).setStyle(
                    Style.EMPTY.withColor(TextColor.fromRgb(color(t, friend))).withBold(bold.asBool())));
        }
        return root;
    }
}
