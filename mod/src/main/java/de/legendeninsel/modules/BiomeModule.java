package de.legendeninsel.modules;

import de.legendeninsel.core.Category;
import de.legendeninsel.core.HudModule;

public class BiomeModule extends HudModule {
    public BiomeModule() {
        super("biome", "Biom", "Zeigt das aktuelle Biom.", Category.INFO, false, 150, 46);
    }

    @Override
    protected String text() {
        if (mc().world == null || mc().player == null) return "Biom: -";
        String name = mc().world.getBiome(mc().player.getBlockPos()).getKey()
                .map(k -> k.getValue().getPath()).orElse("?");
        return "Biom: " + name.replace('_', ' ');
    }
}
