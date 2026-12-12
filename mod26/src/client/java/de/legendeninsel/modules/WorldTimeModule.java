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

/** Minecraft-Tageszeit und Tageszaehler. */
public class WorldTimeModule extends HudModule {
    public WorldTimeModule() {
        super("worldtime", "Weltzeit", "Tag und Uhrzeit in der Minecraft-Welt.", Category.INFO, false, 150, 62);
    }

    @Override
    protected String text() {
        if (mc().level == null) return "Tag - | --:--";
        long t = mc().level.getGameTime();
        long day = t / 24000L + 1;
        long ticks = t % 24000L;
        long hour = (ticks / 1000L + 6L) % 24L;
        long min = (ticks % 1000L) * 60L / 1000L;
        return String.format("Tag %d | %02d:%02d", day, hour, min);
    }
}
