package de.legendeninsel.modules;

import de.legendeninsel.core.Category;
import de.legendeninsel.core.HudModule;
import de.legendeninsel.util.ClickTracker;

public class CpsModule extends HudModule {
    public CpsModule() {
        super("cps", "CPS-Anzeige", "Klicks pro Sekunde (links | rechts).", Category.HUD, true, 6, 22);
    }

    @Override
    protected String text() {
        return "CPS: " + ClickTracker.leftCps() + " | " + ClickTracker.rightCps();
    }
}
