package de.legendeninsel.modules;

import de.legendeninsel.core.Category;
import de.legendeninsel.core.HudModule;

public class MemoryModule extends HudModule {
    public MemoryModule() {
        super("memory", "Speicher", "Belegter Arbeitsspeicher.", Category.INFO, false, 6, 86);
    }

    @Override
    protected String text() {
        Runtime r = Runtime.getRuntime();
        long used = (r.totalMemory() - r.freeMemory()) / 1048576L;
        return "RAM: " + used + " / " + (r.maxMemory() / 1048576L) + " MB";
    }
}
