package de.legendeninsel.modules;

import de.legendeninsel.core.Category;
import de.legendeninsel.core.HudModule;
import net.minecraft.client.player.LocalPlayer;

/** Sprintet automatisch, solange vorwaerts gedrueckt wird. */
public class ToggleSprintModule extends HudModule {
    public ToggleSprintModule() {
        super("togglesprint", "Toggle Sprint", "Dauerhaft sprinten, solange du vorwaerts laeufst.",
                Category.GAMEPLAY, true, 6, 70);
    }

    @Override
    public void tick() {
        LocalPlayer p = mc().player;
        if (p == null || mc().gui.screen() != null) return;
        if (mc().options.keyUp.isDown() && !p.isShiftKeyDown() && !p.horizontalCollision
                && !p.isUsingItem() && p.getFoodData().getFoodLevel() > 6) {
            p.setSprinting(true);
        }
    }

    @Override
    protected String text() {
        LocalPlayer p = mc().player;
        return "[Sprint: " + (p != null && p.isSprinting() ? "AN" : "AUS") + "]";
    }
}
