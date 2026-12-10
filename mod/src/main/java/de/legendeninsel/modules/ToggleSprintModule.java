package de.legendeninsel.modules;

import de.legendeninsel.core.Category;
import de.legendeninsel.core.HudModule;
import net.minecraft.client.network.ClientPlayerEntity;

/** Sprintet automatisch, solange vorwaerts gedrueckt wird. */
public class ToggleSprintModule extends HudModule {
    public ToggleSprintModule() {
        super("togglesprint", "Toggle Sprint", "Dauerhaft sprinten, solange du vorwaerts laeufst.",
                Category.GAMEPLAY, true, 6, 86);
    }

    @Override
    public void tick() {
        ClientPlayerEntity p = mc().player;
        if (p == null || mc().currentScreen != null) return;
        if (mc().options.forwardKey.isPressed() && !p.isSneaking() && !p.horizontalCollision
                && !p.isUsingItem() && p.getHungerManager().getFoodLevel() > 6) {
            p.setSprinting(true);
        }
    }

    @Override
    protected String text() {
        ClientPlayerEntity p = mc().player;
        return "[Sprint: " + (p != null && p.isSprinting() ? "AN" : "AUS") + "]";
    }
}
