package de.legendeninsel.core;

public enum Category {
    HUD("HUD"),
    INFO("Info"),
    GAMEPLAY("Gameplay"),
    VISUAL("Visuell"),
    SOCIAL("Freunde"),
    DESIGN("Design");

    public final String displayName;

    Category(String displayName) {
        this.displayName = displayName;
    }
}
