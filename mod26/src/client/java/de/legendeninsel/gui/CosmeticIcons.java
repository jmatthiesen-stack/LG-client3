package de.legendeninsel.gui;

import net.minecraft.client.gui.GuiGraphicsExtractor;

import java.util.HashMap;
import java.util.Map;

/**
 * Kleine Pixel-Vorschau-Symbole (8x8) fuer jede Kosmetik. Zeichen: a = Farbe des Items, w = weiss,
 * y = gold, d = dunkel, r = rot, b = blau, p = rosa, g = gruen, c = tuerkis, v = violett, '.' = leer.
 */
public final class CosmeticIcons {
    private static final Map<String, String[]> ICONS = new HashMap<>();

    private static void put(String id, String... rows) {
        ICONS.put(id, rows);
    }

    static {
        put("wings_angel", "ww....ww", "www..www", "wwwwwwww", ".wwwwww.", "..wwww..", "...ww...", "........", "........");
        put("wings_dragon", "a......a", "aa....aa", "aaa..aaa", "aaaaaaaa", ".aaaaaa.", "..a..a..", "........", "........");
        put("cape", "dddddddd", "dyd..ddd", "dyd..ddd", "dyd..ddd", "dyyyyddd", "dddddddd", ".dddddd.", "..dddd..");
        put("crown", "y..yy..y", "yy.yy.yy", "yyyyyyyy", "yrybbyry", "yyyyyyyy", "........", "........", "........");
        put("ears", "d......d", "dd....dd", "dpd..dpd", "dddddddd", "dddddddd", ".dddddd.", "........", "........");
        put("glasses", "........", "........", "dddddddd", "ddd..ddd", "dcd..dcd", ".d....d.", "........", "........");
        put("flame_ring", "........", "..r..r..", ".ryryyr.", "ry....yr", "ry....yr", ".ryryyr.", "..r..r..", "........");
        put("halo", "........", "..yyyy..", ".y....y.", "..yyyy..", "........", "...dd...", "..dddd..", "..d..d..");
        put("hearts", ".pp..pp.", "pppppppp", "pppppppp", ".pppppp.", "..pppp..", "...pp...", "........", "........");
        put("helix", "c......c", ".c....c.", "..c..c..", "...cc...", "...cc...", "..c..c..", ".c....c.", "c......c");
        put("wings", "w.y..y.w", "ww.yy.ww", "wwwyywww", ".wwwwww.", "..wwww..", "...ww...", "........", "........");
        put("rain", "..gggg..", ".gggggg.", "gggggggg", "........", ".b..b..b", "b..b..b.", ".b..b..b", "........");
        put("firework", "...y....", "..yry...", ".yryry..", "...r....", "..r.r...", ".r...r.p", "r.....pp", "......p.");
        put("notes", "...ggg..", "...g.g..", "...g....", "..gg....", ".ggg.gg.", "..g.ggg.", ".....g..", "........");
        put("dragon", "..vvvv..", ".vvvvvv.", "vvvwwvvv", "vvvvvvvv", ".vvvvvv.", "..vvvv..", "...vv...", "........");
        put("snow", "...ww...", "w..ww..w", ".w.ww.w.", "..wwww..", "wwwwwwww", "..wwww..", ".w.ww.w.", "w..ww..w");
        put("galaxy", "..vvvv..", ".vwvvvv.", "vvvvvvwv", "vvvwvvvv", "vwvvvvvv", "vvvvvwvv", ".vvvvvv.", "..vvvv..");
        put("royal", "y..yy..y", "yy.yy.yy", "yyyyyyyy", "ywyyyywy", "yyyyyyyy", "........", "........", "........");
        put("lightning", "....yy..", "...yy...", "..yy....", ".yyyyyy.", "....yy..", "...yy...", "..yy....", "..y.....");
        put("sakura", "..pp.pp.", ".pppwppp", "pppwwppp", ".pppwpp.", "..pppp..", "...pp...", "........", "........");
        put("soul", "..cccc..", ".cwccwc.", ".cccccc.", ".cccccc.", ".c.cc.c.", "...cc...", "..c..c..", "........");
        put("bubbles", ".bb.....", "b..b..bb", "b..b.b..", "..bb.b..", "...b..b.", "..bb....", ".b..bb..", "b..b..b.");
        put("glow", "....y...", "..y...y.", "......w.", ".w.y....", "....w.y.", "y.......", "..w...w.", "....y...");
        put("ash", "..dd....", ".dddd.d.", "ddddddd.", ".ddddd..", "..d.d...", ".d...d..", "....d.d.", "........");
        put("magic", "...v....", "..vwv...", ".vwwwv..", "..vwv..y", "...v..yy", "....y.y.", "...y....", "........");
        put("lava", "..rrrr..", ".rrrrrr.", "rryrryrr", "rrrrrrrr", ".r.rr.r.", "r..r..r.", "...r....", "........");
        put("wave", "....ww..", "..w.ww..", "..www...", ".wwww.w.", ".wwwwww.", "..wwww..", "...ww...", "........");
        put("applause", "w.....w.", "ww...ww.", "yww.wwy.", ".yw.wy..", "..yyy...", "y..y..y.", ".y.y.y..", "........");
        put("party", "...y....", "..yyy..r", "...y..r.", "r.....pp", "..r.b...", ".r...b.y", "....g...", "g.....g.");
        put("love", ".pp..pp.", "pppppppp", "pppppppp", ".pppppp.", "..pppp..", "...pp...", "........", "........");
        put("dance", "...gg...", "...gg...", "..d.....", ".ddd..g.", "..d..ggg", ".d.d...g", "d...d...", "........");
        put("spark", "..y..y..", "...yy...", "yy.yy.yy", ".yyyyyy.", "yy.yy.yy", "...yy...", "..y..y..", "........");
        put("gg", "yyy..yyy", "y....y..", "y.yy.y.y", "y..y.y..", "yyy..yyy", "........", "........", "........");
        put("cheer", "..y..y..", ".yy..yy.", "..y..y..", ".www.ww.", "wwwwwwww", ".wwwwww.", "..wwww..", "........");
        put("sleep", "........", ".....ww.", "....w...", "...ww...", "..w.ww..", ".w.w....", "w.ww....", "........");

        // Grundformen fuer die neuen 3D-Teile (a = Farbe des Items)
        String[] cape = {".aaaaaa.", ".aaaaaa.", "aaaaaaaa", "aaaaaaaa", "aaaaaaaa", "aaaaaaaa", ".aaaaaa.", "..aaaa.."};
        String[] band = {"........", "........", "..dddd..", ".aaaaaa.", "aaaaaaaa", ".aaaaaa.", "..dddd..", "........"};
        String[] hat = {"...aa...", "..aaaa..", "..aaaa..", "..aaaa..", "aaaaaaaa", "........", "........", "........"};
        String[] wizard = {"....a...", "...aa...", "...aa...", "..aaaa..", "..aaaa..", ".aaaaaa.", "aaaaaaaa", "........"};
        String[] horns = {"a......a", "a......a", "aa....aa", ".dddddd.", ".dddddd.", "........", "........", "........"};
        String[] wingsA = {"aa....aa", "aaa..aaa", "aaaaaaaa", ".aaaaaa.", "..aaaa..", "...aa...", "........", "........"};
        String[] pack = {"..aaaa..", ".aaaaaa.", ".aaddaa.", ".aaaaaa.", ".aaddaa.", ".aaaaaa.", "..aaaa..", "........"};
        String[] pet = {"........", "........", "..aaaa..", ".aaaaaa.", ".adaada.", ".aaaaaa.", "..aaaa..", "........"};
        String[] face = {"........", "........", "........", "dddddddd", ".daddad.", "..dddd..", "........", "........"};
        for (String id : new String[] {"cape_galaxy", "cape_flame", "cape_aurora", "cape_ocean", "cape_matrix",
                "cape_rainbow", "cape_lava", "cape_sakura", "cape_ice", "cape_royal",
                "cape_sunset", "cape_neon", "cape_pirate", "cape_dragon", "cape_checker", "cape_snow", "cape_thunder", "cape_forest", "cape_candy", "cape_shadow", "cape_gold", "cape_nebula", "cape_legend", "cape_heart"}) put(id, cape);
        for (String id : new String[] {"band_red", "band_blue", "band_gold", "band_pink", "band_ninja",
                "band_rainbow", "band_flame"}) put(id, band);
        for (String id : new String[] {"hat_top", "hat_straw", "hat_viking", "hat_cowboy", "hat_pirate", "bunny_ears",
                "antlers"}) put(id, hat);
        put("hat_wizard", wizard);
        put("hat_santa", wizard);
        put("horns_devil", horns);
        for (String id : new String[] {"eyepatch", "mustache", "mask_ninja", "visor"}) put(id, face);
        for (String id : new String[] {"wings_butterfly", "wings_bat", "wings_fairy", "wings_aurora"}) put(id, wingsA);
        put("backpack", pack);
        put("jetpack", pack);
        for (String id : new String[] {"pet_slime", "pet_ghost", "pet_chick", "pet_crystal"}) put(id, pet);
    }

    private CosmeticIcons() {}

    private static int color(char c, int item) {
        switch (c) {
            case 'a': return item;
            case 'w': return 0xFFF4F1E8;
            case 'y': return 0xFFF2B84B;
            case 'd': return 0xFF1B2433;
            case 'r': return 0xFFFF5A5F;
            case 'b': return 0xFF4FA3FF;
            case 'p': return 0xFFFF8FB8;
            case 'g': return 0xFF4ADE80;
            case 'c': return 0xFF2DE2E6;
            case 'v': return 0xFFA78BFA;
            default: return 0;
        }
    }

    /** Zeichnet das Symbol in einem Feld von size x size Pixeln (size sollte ein Vielfaches von 8 sein). */
    public static void draw(GuiGraphicsExtractor g, String id, int x, int y, int size, int itemColor) {
        String[] rows = ICONS.get(id);
        if (rows == null) return;
        int cell = Math.max(1, size / 8);
        for (int r = 0; r < rows.length && r < 8; r++) {
            String row = rows[r];
            for (int c = 0; c < row.length() && c < 8; c++) {
                int col = color(row.charAt(c), itemColor);
                if (col != 0) g.fill(x + c * cell, y + r * cell, x + (c + 1) * cell, y + (r + 1) * cell, col);
            }
        }
    }

    public static boolean has(String id) {
        return ICONS.containsKey(id);
    }
}
