package de.legendeninsel.modules;

import de.legendeninsel.core.Category;
import de.legendeninsel.core.Module;
import de.legendeninsel.util.ClickTracker;
import de.legendeninsel.util.Theme;
import net.minecraft.client.Options;
import net.minecraft.client.gui.GuiGraphicsExtractor;

/** WASD + Maustasten mit CPS. */
public class KeystrokesModule extends Module {
    private static final int SIZE = 20;
    private static final int GAP = 2;
    private boolean lastAttack;
    private boolean lastUse;

    public KeystrokesModule() {
        super("keystrokes", "Keystrokes", "Zeigt gedrueckte Tasten (WASD, Maus) samt CPS.",
                Category.HUD, true, 6, 110);
        addSize();
    }

    @Override
    public void tick() {
        Options o = mc().options;
        boolean a = o.keyAttack.isDown();
        boolean u = o.keyUse.isDown();
        if (a && !lastAttack) ClickTracker.left();
        if (u && !lastUse) ClickTracker.right();
        lastAttack = a;
        lastUse = u;
    }

    @Override
    public int getWidth() { return 3 * SIZE + 2 * GAP; }

    @Override
    public int getHeight() { return 3 * SIZE + 2 * GAP; }

    @Override
    public void render(GuiGraphicsExtractor ctx) {
        Options o = mc().options;
        int step = SIZE + GAP;
        key(ctx, "W", x + step, y, SIZE, o.keyUp.isDown());
        key(ctx, "A", x, y + step, SIZE, o.keyLeft.isDown());
        key(ctx, "S", x + step, y + step, SIZE, o.keyDown.isDown());
        key(ctx, "D", x + 2 * step, y + step, SIZE, o.keyRight.isDown());
        int mw = (getWidth() - GAP) / 2;
        int my = y + 2 * step;
        wide(ctx, "L " + ClickTracker.leftCps(), x, my, mw, SIZE, o.keyAttack.isDown());
        wide(ctx, "R " + ClickTracker.rightCps(), x + mw + GAP, my, mw, SIZE, o.keyUse.isDown());
    }

    private void key(GuiGraphicsExtractor ctx, String label, int kx, int ky, int size, boolean down) {
        wide(ctx, label, kx, ky, size, size, down);
    }

    private void wide(GuiGraphicsExtractor ctx, String label, int kx, int ky, int w, int h, boolean down) {
        ctx.fill(kx, ky, kx + w, ky + h, down ? 0xCC2DE2E6 : 0x900B1A2E);
        Theme.outline(ctx, kx, ky, w, h, down ? Theme.AQUA : 0x802DE2E6);
        ctx.centeredText(mc().font, label, kx + w / 2, ky + (h - 8) / 2, down ? Theme.BG : Theme.CREAM);
    }
}
