package de.legendeninsel.modules;

import de.legendeninsel.core.Category;
import de.legendeninsel.core.HudModule;
import net.fabricmc.fabric.api.event.player.AttackEntityCallback;
import net.minecraft.world.InteractionResult;

/** Combo-Zaehler und Reichweite des letzten Treffers (nur Anzeige, kein Vorteil). */
public class CombatModule extends HudModule {
    private static int combo;
    private static double reach;
    private static long lastHit;

    static {
        AttackEntityCallback.EVENT.register((player, world, hand, entity, hit) -> {
            if (world.isClientSide() && player == net.minecraft.client.Minecraft.getInstance().player) {
                combo++;
                lastHit = System.currentTimeMillis();
                reach = player.distanceTo(entity);
            }
            return InteractionResult.PASS;
        });
    }

    public CombatModule() {
        super("combat", "Combo & Reichweite", "Combo-Zaehler und Reichweite deines letzten Treffers.",
                Category.HUD, false, 6, 134);
    }

    @Override
    protected String text() {
        if (mc().player == null) return "";
        if (mc().player.hurtTime > 0 || System.currentTimeMillis() - lastHit > 3000) combo = 0;
        return "Combo: " + combo + "  Reichweite: " + String.format("%.2f", reach);
    }
}
