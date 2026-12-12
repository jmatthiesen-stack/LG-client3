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

public class BiomeModule extends HudModule {
    public BiomeModule() {
        super("biome", "Biom", "Zeigt das aktuelle Biom.", Category.INFO, false, 150, 46);
    }

    @Override
    protected String text() {
        if (mc().level == null || mc().player == null) return "Biom: -";
        String name = mc().level.getBiome(mc().player.blockPosition()).unwrapKey()
                .map(k -> k.identifier().getPath()).orElse("?");
        return "Biom: " + name.replace('_', ' ');
    }
}
