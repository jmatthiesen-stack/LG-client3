package de.legendeninsel.modules;

import de.legendeninsel.core.Category;
import de.legendeninsel.core.HudModule;
import net.minecraft.item.ItemStack;

/** Haltbarkeit des Gegenstands in der Hand. */
public class DurabilityModule extends HudModule {
    public DurabilityModule() {
        super("durability", "Haltbarkeit", "Zeigt die Haltbarkeit des Items in deiner Hand.",
                Category.INFO, false, 150, 94);
    }

    @Override
    protected String text() {
        if (mc().player == null) return "";
        ItemStack s = mc().player.getMainHandStack();
        if (s.isEmpty() || !s.isDamageable()) return inEditor() ? "Haltbarkeit: -" : "";
        int left = s.getMaxDamage() - s.getDamage();
        return "Haltbarkeit: " + left + "/" + s.getMaxDamage();
    }
}
