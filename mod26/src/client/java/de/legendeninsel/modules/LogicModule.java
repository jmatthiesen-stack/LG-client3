package de.legendeninsel.modules;

import de.legendeninsel.core.Category;
import de.legendeninsel.core.Module;
import net.minecraft.client.gui.GuiGraphicsExtractor;

/** Modul ohne eigene HUD-Anzeige. */
public abstract class LogicModule extends Module {
    protected LogicModule(String id, String name, String description, Category category, boolean def) {
        super(id, name, description, category, def, 0, 0);
    }

    @Override public void render(GuiGraphicsExtractor context) {}
    @Override public int getWidth() { return 0; }
    @Override public int getHeight() { return 0; }
    @Override public boolean isMovable() { return false; }
}
