package de.legendeninsel.modules;

import de.legendeninsel.core.Category;
import de.legendeninsel.core.Module;
import de.legendeninsel.util.Theme;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.network.ClientPlayerEntity;
import net.minecraft.item.ItemStack;

/** Ruestung mit Haltbarkeit (Helm oben, Stiefel unten). */
public class ArmorStatusModule extends Module {
    private static final int ROW = 18;

    public ArmorStatusModule() {
        super("armor", "Armor-Status", "Zeigt Ruestung und Haltbarkeit.", Category.HUD, true, 6, 180);
    }

    @Override
    public int getWidth() { return 52; }

    @Override
    public int getHeight() { return 4 * ROW; }

    @Override
    public void render(DrawContext ctx) {
        ClientPlayerEntity p = mc().player;
        if (p == null) return;
        boolean any = false;
        for (int i = 0; i < 4; i++) {
            if (!p.getInventory().getArmorStack(i).isEmpty()) any = true;
        }
        if (!any && !inEditor()) return;
        Theme.panel(ctx, x, y, getWidth(), getHeight());
        if (!any) {
            ctx.drawTextWithShadow(mc().textRenderer, "Armor", x + 2, y + 4, Theme.MUTED);
            return;
        }
        for (int row = 0; row < 4; row++) {
            ItemStack s = p.getInventory().getArmorStack(3 - row);
            if (s.isEmpty()) continue;
            int yy = y + row * ROW;
            ctx.drawItem(s, x, yy);
            if (s.isDamageable()) {
                int max = s.getMaxDamage();
                int left = max - s.getDamage();
                int pct = left * 100 / Math.max(1, max);
                int col = pct > 50 ? Theme.AQUA : pct > 20 ? Theme.GOLD : Theme.CORAL;
                ctx.drawTextWithShadow(mc().textRenderer, String.valueOf(left), x + 20, yy + 4, col);
            }
        }
    }
}
