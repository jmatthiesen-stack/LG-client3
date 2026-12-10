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

    private Theme() {}

    /** Halbtransparentes Panel mit tuerkisem Akzentstreifen links. */
    public static void panel(DrawContext c, int x, int y, int w, int h) {
        c.fill(x - 3, y - 3, x + w + 3, y + h + 3, PANEL);
        c.fill(x - 3, y - 3, x - 1, y + h + 3, AQUA);
    }

    public static void outline(DrawContext c, int x, int y, int w, int h, int color) {
        c.fill(x, y, x + w, y + 1, color);
        c.fill(x, y + h - 1, x + w, y + h, color);
        c.fill(x, y, x + 1, y + h, color);
        c.fill(x + w - 1, y, x + w, y + h, color);
    }
}
