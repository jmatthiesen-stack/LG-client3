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

public class PingModule extends HudModule {
    public PingModule() {
        super("ping", "Ping-Anzeige", "Latenz zum Server.", Category.INFO, true, 6, 38);
    }

    @Override
    protected String text() {
        var handler = mc().getConnection();
        if (handler == null || mc().player == null) return "Ping: -";
        PlayerInfo entry = handler.getPlayerInfo(mc().player.getUUID());
        int ms = entry == null ? 0 : entry.getLatency();
        return ms > 0 ? "Ping: " + ms + " ms" : "Ping: -";
    }
}
