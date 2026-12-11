package de.legendeninsel.modules;

import de.legendeninsel.core.Category;
import de.legendeninsel.core.Setting;
import de.legendeninsel.util.Theme;

/** Farben und Stil aller HUD-Elemente und des Menues. */
public class StyleModule extends LogicModule {
    private static final int[] COLORS = {0xFF2DE2E6, 0xFFF2B84B, 0xFFFF5A5F, 0xFF4ADE80, 0xFFA78BFA, 0xFFF4F1E8};

    private final Setting accent = add(Setting.choice("accent", "Akzentfarbe", 0,
            "Tuerkis", "Gold", "Koralle", "Smaragd", "Violett", "Weiss"));
    private final Setting style = add(Setting.choice("style", "Panel-Stil", 0, "Glas", "Schlicht", "Rahmen"));
    private final Setting opacity = add(Setting.integer("opacity", "Panel-Deckkraft", 70, 10, 100, 5, "%"));
    private final Setting shadow = add(Setting.bool("shadow", "Textschatten", true));

    public StyleModule() {
        super("style", "Design", "Farben und Stil aller HUD-Elemente.", Category.DESIGN, true);
    }

    @Override public boolean isToggleable() { return false; }

    @Override
    public void onSettingChanged() {
        Theme.accent = COLORS[Math.max(0, Math.min(COLORS.length - 1, accent.asInt()))];
        Theme.panelStyle = style.asInt();
        Theme.panelAlpha = Math.round(255 * opacity.asInt() / 100f);
        Theme.textShadow = shadow.asBool();
    }
}
