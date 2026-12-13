package de.legendeninsel.modules;

import de.legendeninsel.core.Category;
import de.legendeninsel.core.HudModule;

/** Zeigt Hunger- und Saettigungswert. */
public class HungerModule extends HudModule {
    public HungerModule() {
        super("hunger", "Hunger", "Zeigt Hunger und Saettigung.", Category.INFO, false, 6, 102);
    }

    @Override
    protected String text() {
        if (mc().player == null) return "Hunger: -";
        var food = mc().player.getFoodData();
        return "Hunger: " + food.getFoodLevel() + "  Saettigung: " + String.format("%.1f", food.getSaturationLevel());
    }
}
