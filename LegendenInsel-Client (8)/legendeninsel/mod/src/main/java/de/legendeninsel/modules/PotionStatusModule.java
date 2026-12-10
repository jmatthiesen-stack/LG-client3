package de.legendeninsel.modules;

import de.legendeninsel.core.Category;
import de.legendeninsel.core.Module;
import de.legendeninsel.util.Theme;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.entity.effect.StatusEffectInstance;

import java.util.ArrayList;
import java.util.List;

/** Aktive Traenke/Effekte mit Restdauer. */
public class PotionStatusModule extends Module {
    public PotionStatusModule() {
        super("potions", "Potion-Status", "Aktive Effekte mit Restdauer.", Category.HUD, true, 90, 6);
    }

    private List<String> lines() {
        List<String> out = new ArrayList<>();
        if (mc().player == null) return out;
        for (StatusEffectInstance e : mc().player.getStatusEffects()) {
            int d = e.getDuration();
            String time = d < 0 ? "inf" : String.format("%d:%02d", d / 1200, (d / 20) % 60);
            out.add(e.getEffectType().getName().getString() + " " + (e.getAmplifier() + 1) + "  " + time);
        }
        return out;
    }

    @Override
    public int getWidth() {
        int w = 60;
        for (String s : lines()) w = Math.max(w, mc().textRenderer.getWidth(s));
        return w;
    }

    @Override
    public int getHeight() {
        return Math.max(1, lines().size()) * 10 - 1;
    }

    @Override
    public void render(DrawContext ctx) {
        List<String> lines = lines();
        if (lines.isEmpty()) {
            if (inEditor()) {
                Theme.panel(ctx, x, y, getWidth(), 9);
                ctx.drawTextWithShadow(mc().textRenderer, "Effekte", x, y, Theme.MUTED);
            }
            return;
        }
        Theme.panel(ctx, x, y, getWidth(), getHeight());
        for (int i = 0; i < lines.size(); i++) {
            ctx.drawTextWithShadow(mc().textRenderer, lines.get(i), x, y + i * 10, Theme.CREAM);
        }
    }
}
