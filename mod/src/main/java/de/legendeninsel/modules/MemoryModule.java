package de.legendeninsel.modules;

import de.legendeninsel.core.Category;
import de.legendeninsel.core.HudModule;

public class MemoryModule extends HudModule {
    public MemoryModule() {
        super("memory", "Arbeitsspeicher", "Speicherverbrauch von Minecraft.", Category.INFO, false, 6, 118);
    }

    @Override
    protected String text() {
        Runtime r = Runtime.getRuntime();
        long used = (r.totalMemory() - r.freeMemory()) / (1024 * 1024);
        long max = r.maxMemory() / (1024 * 1024);
        return "RAM: " + used + " / " + max + " MB";
    }
}
