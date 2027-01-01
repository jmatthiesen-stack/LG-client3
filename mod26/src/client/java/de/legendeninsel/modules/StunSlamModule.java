package de.legendeninsel.modules;

import de.legendeninsel.core.Category;
import de.legendeninsel.core.Setting;
import net.minecraft.world.entity.LivingEntity;

/** Gegner hebt den Schild: zuerst Axt (Schild ausschalten), danach Streitkolben fuer den Schmetterschlag. */
public class StunSlamModule extends LogicModule {
    private final Setting onlyFalling = add(Setting.bool("falling", "Nur beim Fallen", true));
    private final Setting back = add(Setting.bool("back", "Danach zurueckwechseln", true));
    private int stunnedAt = -100;

    public StunSlamModule() {
        super("stunslam", "Stun-Slam", "Axt gegen den Schild, dann automatisch der Streitkolben. Nur Einzelspieler und legendeninsel.net.",
                Category.COMBAT, false);
    }

    @Override
    public void tick() {
        Assist.tick();
        if (!Assist.allowed() || mc().gui.screen() != null) { Assist.forgetSwap(); return; }
        LivingEntity t = Assist.target();
        if (t != null && Assist.attackHeld() && (!onlyFalling.asBool() || Assist.falling() || Assist.now() - stunnedAt < 12)) {
            if (t.isBlocking()) {
                int axe = Assist.findHotbar(Assist::isAxe);
                if (axe >= 0 && Assist.claim()) { Assist.select(axe); stunnedAt = Assist.now(); }
            } else if (Assist.now() - stunnedAt < 12) {
                int mace = Assist.findHotbar(s -> Assist.isMace(s) && Assist.hasBreach(s) && t.getArmorValue() > 0);
                if (mace < 0) mace = Assist.findHotbar(Assist::isMace);
                if (mace >= 0 && Assist.claim()) Assist.select(mace);
            }
        }
        if (back.asBool()) Assist.restoreIfIdle(6);
    }

    @Override
    public void onDisable() { Assist.forgetSwap(); }
}
