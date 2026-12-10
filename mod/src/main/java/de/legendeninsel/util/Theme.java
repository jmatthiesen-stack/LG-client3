package de.legendeninsel.util;

import net.minecraft.client.gui.DrawContext;

/** Farben (ARGB) und Zeichenhelfer im Legenden-Insel-Look. */
public final class Theme {
    public static final int BG = 0xFF0B1A2E;
    public static final int PANEL = 0xB00B1A2E;
    public static final int AQUA = 0xFF2DE2E6;
    public static final int GOLD = 0xFFF2B84B;
    public static final int CREAM = 0xFFF4F1E8;
    public static final int CORAL = 0xFFFF5A5F;
    public static final int MUTED = 0xFF8FA3BF;

    // Vom Design-Modul gesetzt
    public static int accent = AQUA;
    public static int panelAlpha = 0xB0;
    public static int panelStyle = 0;      // 0 Glas, 1 Schlicht, 2 Rahmen
    public static boolean textShadow = true;

    private Theme() {}

    public static int withAlpha(int color, float alpha) {
        int a = Math.max(0, Math.min(255, Math.round(((color >>> 24) & 0xFF) * alpha)));
        return (a << 24) | (color & 0xFFFFFF);
    }

    public static int lerp(int a, int b, float t) {
        t = Math.max(0f, Math.min(1f, t));
        int out = 0;
        for (int shift = 24; shift >= 0; shift -= 8) {
            int ca = (a >>> shift) & 0xFF, cb = (b >>> shift) & 0xFF;
            out |= (Math.round(ca + (cb - ca) * t) & 0xFF) << shift;
        }
        return out;
    }

    /** Panel im gewaehlten Design (Glas / Schlicht / Rahmen). */
    public static void panel(DrawContext c, int x, int y, int w, int h) {
        c.fill(x - 3, y - 3, x + w + 3, y + h + 3, (panelAlpha << 24) | 0x0B1A2E);
        if (panelStyle == 0) c.fill(x - 3, y - 3, x - 1, y + h + 3, accent);
        else if (panelStyle == 2) outline(c, x - 3, y - 3, w + 6, h + 6, accent);
    }

    public static void text(DrawContext c, net.minecraft.client.font.TextRenderer tr, String s, int x, int y,
                            int color) {
        if (textShadow) c.drawTextWithShadow(tr, s, x, y, color);
        else c.drawText(tr, s, x, y, color, false);
    }

    public static void outline(DrawContext c, int x, int y, int w, int h, int color) {
        c.fill(x, y, x + w, y + 1, color);
        c.fill(x, y + h - 1, x + w, y + h, color);
        c.fill(x, y, x + 1, y + h, color);
        c.fill(x + w - 1, y, x + w, y + h, color);
    }
}
