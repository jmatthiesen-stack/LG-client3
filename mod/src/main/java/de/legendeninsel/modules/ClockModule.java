package de.legendeninsel.modules;

import de.legendeninsel.core.Category;
import de.legendeninsel.core.HudModule;

import java.time.LocalTime;
import java.time.format.DateTimeFormatter;

public class ClockModule extends HudModule {
    private static final DateTimeFormatter FMT = DateTimeFormatter.ofPattern("HH:mm");

    public ClockModule() {
        super("clock", "Uhrzeit", "Echte Uhrzeit.", Category.INFO, false, 6, 70);
    }

    @Override
    protected String text() {
        return LocalTime.now().format(FMT);
    }
}
