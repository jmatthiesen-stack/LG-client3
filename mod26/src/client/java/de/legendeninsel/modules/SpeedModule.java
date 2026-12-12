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

/** Laufgeschwindigkeit in Bloecken pro Sekunde. */
public class SpeedModule extends HudModule {
    private double lastX, lastZ, speed;
    private boolean have;

    public SpeedModule() {
        super("speed", "Tempo", "Deine Geschwindigkeit in Bloecken pro Sekunde.", Category.INFO, false, 150, 30);
    }

    @Override
    public void tick() {
        if (mc().player == null) { have = false; return; }
        double x = mc().player.getX(), z = mc().player.getZ();
        if (have) {
            double now = Math.hypot(x - lastX, z - lastZ) * 20.0;
            speed = speed * 0.7 + now * 0.3;
        }
        lastX = x;
        lastZ = z;
        have = true;
    }

    @Override
    protected String text() {
        return String.format("Tempo: %.1f m/s", speed);
    }
}
