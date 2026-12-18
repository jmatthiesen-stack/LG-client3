package de.legendeninsel.modules;

import java.util.List;

/** Bundles (Sets aus mehreren Kosmetik-Teilen) - automatisch erzeugt von tools/gen_bundles.py, nicht von Hand aendern. */
public final class Bundles {
    private Bundles() {}

    public static final class Bundle {
        public final String name, creator, desc;
        public final int color;
        public final String[] items;

        Bundle(String name, String creator, String desc, int color, String... items) {
            this.name = name;
            this.creator = creator;
            this.desc = desc;
            this.color = color;
            this.items = items;
        }
    }

    public static final List<Bundle> ALL = List.of(
        new Bundle("Piraten-Bundle", "", "Ahoi! Fuer alle Seeraeuber der Insel.", 0xFF965A28, "hat_pirate", "cape_pirate", "eyepatch", "pet_chick"),
        new Bundle("Drachen-Bundle", "", "Feuer und Fluegel - nur fuer Plus.", 0xFFC83228, "wings_dragon", "cape_dragon", "horns_devil", "dragon"),
        new Bundle("Koenigs-Bundle", "", "Wie es sich fuer Hoheit gehoert.", 0xFFDCAA28, "crown", "cape_royal", "royal", "mustache"),
        new Bundle("Himmels-Bundle", "", "Engel, Wolken und Heiligenschein.", 0xFF5AAAE6, "wings_angel", "halo", "cape_snow", "pet_ghost"),
        new Bundle("Ninja-Bundle", "", "Leise, schnell, unsichtbar.", 0xFF3C3C50, "mask_ninja", "band_ninja", "cape_shadow", "ash"),
        new Bundle("Cyber-Bundle", "", "Matrix, Neon und Jetpack.", 0xFF28C88C, "visor", "cape_matrix", "jetpack", "lightning"),
        new Bundle("Winter-Bundle", "", "Schnee, Muetze und Zuckerstange.", 0xFFAADCF5, "hat_santa", "cape_candy", "glasses", "snow"),
        new Bundle("Magier-Bundle", "", "Zauberhut und Funken.", 0xFF8250C8, "hat_wizard", "cape_galaxy", "magic", "pet_crystal"),
        new Bundle("NormalGlue Edition", "NormalGlue48817", "Das Original-Set vom Legenden-Insel-Gruender.", 0xFFFACC28, "cape_legend", "crown", "royal", "band_gold"),
        new Bundle("Insel-Vibes", "NormalGlue48817", "Ozean, Palmen-Feeling und gute Laune.", 0xFF28BEBE, "cape_ocean", "glasses", "hat_straw", "bubbles"),
        new Bundle("Nachtschicht", "Legenden Insel Team", "Fuer lange Naechte auf dem Server.", 0xFF5A3CAA, "cape_nebula", "galaxy", "visor", "glow"),
        new Bundle("Blumen-Power", "Legenden Insel Team", "Kirschblueten und Herzen.", 0xFFF082AA, "cape_sakura", "sakura", "bunny_ears", "hearts")
    );
}
