package de.legendeninsel.modules;

import de.legendeninsel.core.Category;
import de.legendeninsel.core.Module;
import de.legendeninsel.util.ClickTracker;
import de.legendeninsel.util.Theme;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.option.GameOptions;

/** WASD + Maustasten mit CPS. */
public class KeystrokesModule extends Module {
    private static final int SIZE = 20;
    private static final int GAP = 2;

    public KeystrokesModule() {
        super("keystrokes", "Keystrokes", "Zeigt gedrueckte Tasten (WASD, Maus) samt CPS.",
                Category.HUD, true, 6, 110);
    }

    @Override
    public int getWidth() { return 3 * SIZE + 2 * GAP; }

    @Override
    public int getHeight() { return 3 * SIZE + 2 * GAP; }

    @Override
    public void render(DrawContext ctx) {
        GameOptions o = mc().options;
        int step = SIZE + GAP;
        key(ctx, "W", x + step, y, SIZE, o.forwardKey.isPressed());
        key(ctx, "A", x, y + step, SIZE, o.leftKey.isPressed());
        key(ctx, "S", x + step, y + step, SIZE, o.backKey.isPressed());
        key(ctx, "D", x + 2 * step, y + step, SIZE, o.rightKey.isPressed());
        int mw = (getWidth() - GAP) / 2;
        int my = y + 2 * step;
        wide(ctx, "L " + ClickTracker.leftCps(), x, my, mw, SIZE, o.attackKey.isPressed());
        wide(ctx, "R " + ClickTracker.rightCps(), x + mw + GAP, my, mw, SIZE, o.useKey.isPressed());
    }

    private void key(DrawContext ctx, String label, int kx, int ky, int size, boolean down) {
        wide(ctx, label, kx, ky, size, size, down);
    }

    private void wide(DrawContext ctx, String label, int kx, int ky, int w, int h, boolean down) {
        ctx.fill(kx, ky, kx + w, ky + h, down ? 0xCC2DE2E6 : 0x900B1A2E);
        Theme.outline(ctx, kx, ky, w, h, down ? Theme.AQUA : 0x802DE2E6);
        ctx.drawCenteredTextWithShadow(mc().textRenderer, label, kx + w / 2, ky + (h - 8) / 2,
                down ? Theme.BG : Theme.CREAM);
    }
}
