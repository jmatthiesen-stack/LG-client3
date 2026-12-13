package de.legendeninsel.modules;

import de.legendeninsel.core.Category;
import de.legendeninsel.core.HudModule;
import net.minecraft.world.item.ItemStack;

/** Zaehlt, wie viele Stuecke des Items in deiner Hand du insgesamt im Inventar hast (z. B. Perlen, Traenke). */
public class ItemCountModule extends HudModule {
    public ItemCountModule() {
        super("itemcount", "Item-Zaehler", "Zeigt, wie viele Stuecke des Items in der Hand du insgesamt hast.",
                Category.HUD, false, 6, 118);
    }

    @Override
    protected String text() {
        if (mc().player == null) return "";
        ItemStack held = mc().player.getMainHandItem();
        if (held.isEmpty()) return "";
        int total = 0;
        var inv = mc().player.getInventory();
        for (int i = 0; i < inv.getContainerSize(); i++) {
            ItemStack s = inv.getItem(i);
            if (!s.isEmpty() && ItemStack.isSameItem(s, held)) total += s.getCount();
        }
        return held.getHoverName().getString() + ": " + total;
    }
}
