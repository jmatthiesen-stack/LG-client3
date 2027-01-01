package de.legendeninsel.modules;

import de.legendeninsel.core.Category;
import de.legendeninsel.core.Setting;
import net.minecraft.world.entity.LivingEntity;

/** Gegner mit Ruestung: wechselt zum Streitkolben mit Durchbruch (Breach) und haut zu. */
public class BreachSwapModule extends LogicModule {
    private final Setting minArmor = add(Setting.integer("armor", "Ab Ruestungswert", 1, 1, 20, 1, ""));
    private final Setting onlyFalling = add(Setting.bool("falling", "Nur beim Fallen", true));
    private final Setting back = add(Setting.bool("back", "Danach zurueckwechseln", true));

    public BreachSwapModule() {
        super("breachswap", "Breach-Wechsel", "Wechselt gegen geruestete Gegner zum Streitkolben mit Breach. Nur Einzelspieler und legendeninsel.net.",
                Category.COMBAT, false);
    }

    @Override
    public void tick() {
        Assist.tick();
        if (!Assist.allowed() || mc().gui.screen() != null) return;
        LivingEntity t = Assist.target();
        if (t != null && Assist.attackHeld() && t.getArmorValue() >= minArmor.asInt()
                && (!onlyFalling.asBool() || Assist.falling() || mc().player.isFallFlying())) {
            int mace = Assist.findHotbar(s -> Assist.isMace(s) && Assist.hasBreach(s));
            if (mace >= 0 && Assist.claim()) Assist.select(mace);
        }
        if (back.asBool()) Assist.restoreIfIdle(6);
    }
}
