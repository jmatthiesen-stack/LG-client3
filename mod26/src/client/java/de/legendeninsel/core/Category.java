package de.legendeninsel.core;

public enum Category {
    HUD("HUD"),
    INFO("Info"),
    GAMEPLAY("Gameplay"),
    VISUAL("Visuell"),
    COMBAT("Kampf"),
    SOCIAL("Freunde"),
    DESIGN("Design");

    public final String displayName;

    Category(String displayName) {
        this.displayName = displayName;
    }
}
