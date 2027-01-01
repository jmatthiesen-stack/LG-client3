package de.legendeninsel.modules;

import de.legendeninsel.core.Category;
import de.legendeninsel.core.Setting;
import net.minecraft.world.inventory.ContainerInput;

/** Haelt einen Totem der Unsterblichkeit in der Zweithand. */
public class AutoTotemModule extends LogicModule {
    private final Setting delay = add(Setting.integer("delay", "Verzoegerung", 3, 1, 20, 1, " Ticks"));
    private int wait;

    public AutoTotemModule() {
        super("autototem", "Auto-Totem", "Legt automatisch einen Totem in die Zweithand. Nur Einzelspieler und legendeninsel.net.",
                Category.COMBAT, false);
    }

    @Override
    public void tick() {
        Assist.tick();
        var p = mc().player;
        if (p == null || mc().gameMode == null) return;
        if (!Assist.allowed() || mc().gui.screen() != null) { wait = 0; return; }
        if (Assist.itemId(p.getOffhandItem()).equals("totem_of_undying")) { wait = 0; return; }
        if (++wait < delay.asInt()) return;
        int src = Assist.findInventory(s -> Assist.itemId(s).equals("totem_of_undying"));
        if (src < 0) return;
        wait = 0;
        mc().gameMode.handleContainerInput(p.inventoryMenu.containerId, Assist.menuSlot(src), 40, ContainerInput.SWAP, p);
    }
}
