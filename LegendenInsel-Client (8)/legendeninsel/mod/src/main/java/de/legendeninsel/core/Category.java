package de.legendeninsel.core;

public enum Category {
    HUD("HUD"),
    GAMEPLAY("Gameplay"),
    INFO("Info");

    public final String displayName;

    Category(String displayName) {
        this.displayName = displayName;
    }
}
