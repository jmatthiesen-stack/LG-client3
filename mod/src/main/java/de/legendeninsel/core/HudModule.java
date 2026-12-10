package de.legendeninsel.core;

import de.legendeninsel.util.Theme;
import net.minecraft.client.gui.DrawContext;

/** Einzeiliges Text-Modul mit Panel. */
public abstract class HudModule extends Module {
    protected HudModule(String id, String name, String description, Category category,
                        boolean enabledByDefault, int x, int y) {
        super(id, name, description, category, enabledByDefault, x, y);
    }

    protected abstract String text();

    @Override
    public int getWidth() {
        return mc().textRenderer.getWidth(text());
    }

    @Override
    public int getHeight() {
        return 9;
    }

    @Override
    public void render(DrawContext ctx) {
        String t = text();
        if (t.isEmpty()) return;
        Theme.panel(ctx, x, y, mc().textRenderer.getWidth(t), 9);
        Theme.text(ctx, mc().textRenderer, t, x, y, Theme.CREAM);
    }
}
