package de.legendeninsel.core;

import de.legendeninsel.gui.HudEditorScreen;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gui.DrawContext;

/** Basisklasse aller Client-Module. */
public abstract class Module {
    private final String id;
    private final String name;
    private final String description;
    private final Category category;
    private boolean enabled;
    protected int x;
    protected int y;

    protected Module(String id, String name, String description, Category category,
                     boolean enabledByDefault, int x, int y) {
        this.id = id;
        this.name = name;
        this.description = description;
        this.category = category;
        this.enabled = enabledByDefault;
        this.x = x;
        this.y = y;
    }

    /** Erst zur Laufzeit abfragen: waehrend des Mod-Starts existiert die Instanz evtl. noch nicht. */
    protected MinecraftClient mc() {
        return MinecraftClient.getInstance();
    }

    protected boolean inEditor() {
        return mc().currentScreen instanceof HudEditorScreen;
    }

    public void tick() {}

    public abstract void render(DrawContext context);

    public abstract int getWidth();

    public abstract int getHeight();

    public void toggle() { enabled = !enabled; }

    public String getId() { return id; }
    public String getName() { return name; }
    public String getDescription() { return description; }
    public Category getCategory() { return category; }
    public boolean isEnabled() { return enabled; }
    public void setEnabled(boolean enabled) { this.enabled = enabled; }
    public int getX() { return x; }
    public int getY() { return y; }

    public void setPos(int x, int y) {
        this.x = x;
        this.y = y;
    }
}
