package de.legendeninsel.core;

import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;

import java.util.ArrayList;
import java.util.List;

/** Basisklasse aller Client-Module. */
public abstract class Module {
    private final String id;
    private final String name;
    private final String description;
    private final Category category;
    private boolean enabled;
    private boolean locked;   // vom Server gesperrt (zaehlt nur zur Laufzeit, wird nicht gespeichert)
    protected int x;
    protected int y;
    private final List<Setting> settings = new ArrayList<>();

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
    protected Minecraft mc() {
        return Minecraft.getInstance();
    }

    protected boolean inEditor() {
        return mc().gui.screen() instanceof de.legendeninsel.gui.HudEditorScreen;
    }

    /** Groesse in Prozent (nur fuer HUD-Module mit Anzeige). */
    protected Setting size;

    protected final void addSize() {
        size = add(Setting.integer("size", "Groesse", 100, 50, 200, 10, "%"));
    }

    public float getScale() {
        return size == null ? 1f : size.asInt() / 100f;
    }

    public int getScaledWidth() { return Math.round(getWidth() * getScale()); }

    public int getScaledHeight() { return Math.round(getHeight() * getScale()); }

    /** Zeichnet das Modul mit seiner eingestellten Groesse. */
    public final void renderScaled(GuiGraphicsExtractor c) {
        float s = getScale();
        if (s == 1f) {
            render(c);
            return;
        }
        c.pose().pushMatrix();
        c.pose().translate(x, y);
        c.pose().scale(s, s);
        c.pose().translate(-x, -y);
        render(c);
        c.pose().popMatrix();
    }

    public void tick() {}

    public abstract void render(GuiGraphicsExtractor context);

    public abstract int getWidth();

    public abstract int getHeight();

    public void toggle() {
        if (locked) return;
        setEnabled(!enabled);
    }

    /** Fuer Module ohne HUD-Anzeige (kein Platz im HUD-Editor). */
    public boolean isMovable() { return true; }

    /** Module wie das Design lassen sich nicht ausschalten. */
    public boolean isToggleable() { return true; }

    protected <T extends Setting> T add(T s) {
        settings.add(s);
        return s;
    }

    public List<Setting> getSettings() { return settings; }

    /** Wird nach dem Ausschalten, bei Einstellungsaenderungen bzw. beim Beenden aufgerufen. */
    public void onDisable() {}

    public void onSettingChanged() {}

    public String saveData() { return null; }

    public void loadData(String data) {}

    public String getId() { return id; }
    public String getName() { return name; }
    public String getDescription() { return description; }
    public Category getCategory() { return category; }
    /** Wirklich aktiv: eingeschaltet und nicht vom Server gesperrt. */
    public boolean isEnabled() { return enabled && !locked; }

    /** Die Einstellung des Spielers (auch waehrend einer Server-Sperre). */
    public boolean isEnabledRaw() { return enabled; }

    public boolean isLocked() { return locked; }

    public void setLocked(boolean locked) {
        boolean wasActive = isEnabled();
        this.locked = locked;
        if (wasActive && !isEnabled()) onDisable();
    }
    public void setEnabled(boolean enabled) {
        if (!isToggleable()) enabled = true;
        boolean was = isEnabled();
        this.enabled = enabled;
        if (was && !isEnabled()) onDisable();
    }
    public int getX() { return x; }
    public int getY() { return y; }

    public void setPos(int x, int y) {
        this.x = x;
        this.y = y;
    }
}
