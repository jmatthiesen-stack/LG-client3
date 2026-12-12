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
import de.legendeninsel.core.HudModule;

/** Haltbarkeit des Gegenstands in der Hand. */
public class DurabilityModule extends HudModule {
    public DurabilityModule() {
        super("durability", "Haltbarkeit", "Zeigt die Haltbarkeit des Items in deiner Hand.",
                Category.INFO, false, 150, 94);
    }

    @Override
    protected String text() {
        if (mc().player == null) return "";
        ItemStack s = mc().player.getMainHandItem();
        if (s.isEmpty() || !s.isDamageableItem()) return inEditor() ? "Haltbarkeit: -" : "";
        int left = s.getMaxDamage() - s.getDamageValue();
        return "Haltbarkeit: " + left + "/" + s.getMaxDamage();
    }
}
