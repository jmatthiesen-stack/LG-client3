package de.legendeninsel.modules;

import de.legendeninsel.core.Category;
import com.mojang.blaze3d.platform.InputConstants;
import net.fabricmc.fabric.api.client.keymapping.v1.KeyMappingHelper;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.multiplayer.PlayerInfo;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.item.ItemStack;
import de.legendeninsel.core.Module;
import de.legendeninsel.util.Theme;
import net.minecraft.client.gui.GuiGraphicsExtractor;

/** Ruestung mit Haltbarkeit (Helm oben, Stiefel unten). */
public class ArmorStatusModule extends Module {
    private static final EquipmentSlot[] SLOTS = {EquipmentSlot.FEET, EquipmentSlot.LEGS, EquipmentSlot.CHEST, EquipmentSlot.HEAD};
    private static final int ROW = 18;

    public ArmorStatusModule() {
        super("armor", "Armor-Status", "Zeigt Ruestung und Haltbarkeit.", Category.HUD, true, 6, 180);
        addSize();
    }

    @Override
    public int getWidth() { return 52; }

    @Override
    public int getHeight() { return 4 * ROW; }

    @Override
    public void render(GuiGraphicsExtractor ctx) {
        LocalPlayer p = mc().player;
        if (p == null) return;
        boolean any = false;
        for (int i = 0; i < 4; i++) {
            if (!p.getItemBySlot(SLOTS[i]).isEmpty()) any = true;
        }
        if (!any && !inEditor()) return;
        Theme.panel(ctx, x, y, getWidth(), getHeight());
        if (!any) {
            ctx.text(mc().font, "Armor", x + 2, y + 4, Theme.MUTED, true);
            return;
        }
        for (int row = 0; row < 4; row++) {
            ItemStack s = p.getItemBySlot(SLOTS[3 - row]);
            if (s.isEmpty()) continue;
            int yy = y + row * ROW;
            ctx.item(s, x, yy);
            if (s.isDamageableItem()) {
                int max = s.getMaxDamage();
                int left = max - s.getDamageValue();
                int pct = left * 100 / Math.max(1, max);
                int col = pct > 50 ? Theme.AQUA : pct > 20 ? Theme.GOLD : Theme.CORAL;
                ctx.text(mc().font, String.valueOf(left), x + 20, yy + 4, col, true);
            }
        }
    }
}
