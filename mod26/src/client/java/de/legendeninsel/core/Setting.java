package de.legendeninsel.core;

/** Eine Einstellung eines Moduls: Schalter, Zahl (Regler), Auswahl oder Knopf. */
public final class Setting {
    public enum Kind { BOOL, INT, CHOICE, ACTION }

    private final Kind kind;
    private final String id;
    private final String name;
    private final int min;
    private final int max;
    private final int step;
    private final String unit;
    private final String[] options;
    private final Runnable action;
    private int value;

    private Setting(Kind kind, String id, String name, int def, int min, int max, int step, String unit,
                    String[] options, Runnable action) {
        this.kind = kind;
        this.id = id;
        this.name = name;
        this.value = def;
        this.min = min;
        this.max = max;
        this.step = Math.max(1, step);
        this.unit = unit;
        this.options = options;
        this.action = action;
    }

    public static Setting bool(String id, String name, boolean def) {
        return new Setting(Kind.BOOL, id, name, def ? 1 : 0, 0, 1, 1, "", null, null);
    }

    public static Setting integer(String id, String name, int def, int min, int max, int step, String unit) {
        return new Setting(Kind.INT, id, name, def, min, max, step, unit, null, null);
    }

    public static Setting choice(String id, String name, int def, String... options) {
        return new Setting(Kind.CHOICE, id, name, def, 0, options.length - 1, 1, "", options, null);
    }

    public static Setting action(String id, String name, String label, Runnable run) {
        return new Setting(Kind.ACTION, id, name, 0, 0, 0, 1, "", new String[] {label}, run);
    }

    public Kind kind() { return kind; }
    public String id() { return id; }
    public String name() { return name; }
    public int min() { return min; }
    public int max() { return max; }
    public boolean asBool() { return value != 0; }
    public int asInt() { return value; }

    public void set(int v) {
        if (kind == Kind.ACTION) return;
        int snapped = min + Math.round((float) (v - min) / step) * step;
        value = Math.max(min, Math.min(max, snapped));
    }

    /** Klick: Schalter umlegen, Auswahl weiterschalten, Knopf ausloesen. */
    public void click(boolean backwards) {
        switch (kind) {
            case BOOL: value = value == 0 ? 1 : 0; break;
            case CHOICE:
                int n = options.length;
                value = (value + (backwards ? n - 1 : 1)) % n;
                break;
            case ACTION: if (action != null) action.run(); break;
            default: break;
        }
    }

    /** Anteil 0..1 fuer den Regler. */
    public float fraction() {
        return max == min ? 0f : (value - min) / (float) (max - min);
    }

    public String display() {
        switch (kind) {
            case BOOL: return value != 0 ? "AN" : "AUS";
            case INT: return value + unit;
            case CHOICE: return options[Math.max(0, Math.min(options.length - 1, value))];
            default: return options[0];
        }
    }
}
