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

import java.util.ArrayList;
import java.util.List;

/** Aktive Traenke/Effekte mit Restdauer. */
public class PotionStatusModule extends Module {
    public PotionStatusModule() {
        super("potions", "Potion-Status", "Aktive Effekte mit Restdauer.", Category.HUD, true, 90, 6);
        addSize();
    }

    private List<String> lines() {
        List<String> out = new ArrayList<>();
        if (mc().player == null) return out;
        for (MobEffectInstance e : mc().player.getActiveEffects()) {
            int d = e.getDuration();
            String time = d < 0 ? "inf" : String.format("%d:%02d", d / 1200, (d / 20) % 60);
            out.add(e.getEffect().value().getDisplayName().getString() + " " + (e.getAmplifier() + 1) + "  " + time);
        }
        return out;
    }

    @Override
    public int getWidth() {
        int w = 60;
        for (String s : lines()) w = Math.max(w, mc().font.width(s));
        return w;
    }

    @Override
    public int getHeight() {
        return Math.max(1, lines().size()) * 10 - 1;
    }

    @Override
    public void render(GuiGraphicsExtractor ctx) {
        List<String> lines = lines();
        if (lines.isEmpty()) {
            if (inEditor()) {
                Theme.panel(ctx, x, y, getWidth(), 9);
                ctx.text(mc().font, "Effekte", x, y, Theme.MUTED, true);
            }
            return;
        }
        Theme.panel(ctx, x, y, getWidth(), getHeight());
        for (int i = 0; i < lines.size(); i++) {
            ctx.text(mc().font, lines.get(i), x, y + i * 10, Theme.CREAM, true);
        }
    }
}
