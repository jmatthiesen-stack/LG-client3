package de.legendeninsel.modules;

import de.legendeninsel.core.Category;
import de.legendeninsel.core.Module;
import de.legendeninsel.util.Theme;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.util.math.MathHelper;

/** Kompassleiste mit Himmelsrichtungen. */
public class CompassModule extends Module {
    private static final int WIDTH = 180;
    private static final String[] NAMES = {"N", "NO", "O", "SO", "S", "SW", "W", "NW"};
    private static final float[] HEADINGS = {180f, -135f, -90f, -45f, 0f, 45f, 90f, 135f};
    private boolean placed;

    public CompassModule() {
        super("compass", "Kompass", "Leiste mit Himmelsrichtungen am oberen Rand.", Category.HUD, true, 0, 6);
    }

    @Override
    public void setPos(int x, int y) {
        super.setPos(x, y);
        placed = true;
    }

    @Override public int getWidth() { return WIDTH; }
    @Override public int getHeight() { return 9; }

    @Override
    public void render(DrawContext ctx) {
        if (mc().player == null) return;
        if (!placed) {
            x = mc().getWindow().getScaledWidth() / 2 - WIDTH / 2;
            placed = true;
        }
        Theme.panel(ctx, x, y, WIDTH, 9);
        float yaw = mc().player.getYaw();
        for (int i = 0; i < NAMES.length; i++) {
            float rel = MathHelper.wrapDegrees(HEADINGS[i] - yaw);
            if (Math.abs(rel) > 88f) continue;
            int cx = x + WIDTH / 2 + Math.round(rel * (WIDTH / 180f));
            int w = mc().textRenderer.getWidth(NAMES[i]);
            int col = NAMES[i].length() == 1 ? Theme.CREAM : Theme.MUTED;
            if (NAMES[i].equals("N")) col = Theme.CORAL;
            Theme.text(ctx, mc().textRenderer, NAMES[i], cx - w / 2, y, col);
        }
        ctx.fill(x + WIDTH / 2, y - 3, x + WIDTH / 2 + 1, y - 1, Theme.accent);
    }
}
