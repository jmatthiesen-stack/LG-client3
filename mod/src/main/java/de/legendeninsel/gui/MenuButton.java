package de.legendeninsel.gui;

import de.legendeninsel.util.Theme;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.gui.widget.ButtonWidget;
import net.minecraft.text.Text;

/** Flacher Menueknopf im Insel-Look mit weicher Hover-Animation und goldenem Akzent. */
public class MenuButton extends ButtonWidget {
    private float hover;

    public MenuButton(int x, int y, int w, int h, Text label, PressAction onPress) {
        super(x, y, w, h, label, onPress, DEFAULT_NARRATION_SUPPLIER);
    }

    @Override
    public void renderButton(DrawContext ctx, int mouseX, int mouseY, float delta) {
        float target = (this.isHovered() || this.isFocused()) && this.active ? 1f : 0f;
        hover += (target - hover) * 0.28f;
        int x = getX(), y = getY(), w = getWidth(), h = getHeight();

        int bgAlpha = 0x88 + (int) (0x44 * hover);
        ctx.fill(x, y, x + w, y + h, (bgAlpha << 24) | 0x0B1A2E);
        // Hover-Glanz: goldener Verlauf von links
        int glow = (int) (0x55 * hover);
        if (glow > 0) {
            ctx.fillGradient(x, y, x + w, y + h, (glow << 24) | 0xF2B84B, 0x00F2B84B);
        }
        // Akzentbalken links waechst beim Hover
        int bar = 2 + (int) (3 * hover);
        ctx.fill(x, y, x + bar, y + h, this.active ? Theme.GOLD : Theme.MUTED);
        // duenne untere Linie
        ctx.fill(x, y + h - 1, x + w, y + h, 0x33F4F1E8);

        MinecraftClient mc = MinecraftClient.getInstance();
        int color = !this.active ? Theme.MUTED : (hover > 0.5f ? Theme.GOLD : Theme.CREAM);
        int tx = x + 12 + (int) (4 * hover);
        ctx.drawTextWithShadow(mc.textRenderer, this.getMessage(), tx, y + (h - 8) / 2, color);
    }
}
