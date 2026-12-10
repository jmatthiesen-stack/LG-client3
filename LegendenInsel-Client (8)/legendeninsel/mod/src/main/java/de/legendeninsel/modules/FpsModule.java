package de.legendeninsel.modules;

import de.legendeninsel.core.Category;
import de.legendeninsel.core.HudModule;

public class FpsModule extends HudModule {
    public FpsModule() {
        super("fps", "FPS-Anzeige", "Zeigt die aktuellen Frames pro Sekunde.", Category.HUD, true, 6, 6);
    }

    @Override
    protected String text() {
        return "FPS: " + mc().getCurrentFps();
    }
}
