package de.legendeninsel.modules;

import java.util.Map;
import java.util.Set;

/** Eigenschaften der Emotes: Doppel-Emotes, Dauer, Haltungen die bleiben bis man sich bewegt. */
public final class EmoteInfo {
    private EmoteInfo() {}

    /** Emotes, die zwei Spieler zusammen machen. */
    public static final Set<String> DOUBLE = Set.of("highfive", "fistbump", "hug", "duodance");

    /** Dauer in Ticks (20 = 1 Sekunde); 0 = bleibt bis man sich bewegt. */
    private static final Map<String, Integer> TICKS = Map.ofEntries(
            Map.entry("wave", 60), Map.entry("applause", 40), Map.entry("party", 20), Map.entry("love", 50),
            Map.entry("dance", 70), Map.entry("spark", 20), Map.entry("gg", 30), Map.entry("cheer", 24),
            Map.entry("sleep", 60), Map.entry("sit", 0), Map.entry("meditate", 0), Map.entry("island", 0),
            Map.entry("flex", 60), Map.entry("salute", 50), Map.entry("bow", 50), Map.entry("shrug", 40),
            Map.entry("thumbs", 40), Map.entry("highfive", 52), Map.entry("fistbump", 40),
            Map.entry("hug", 80), Map.entry("duodance", 100),
            Map.entry("floss", 100), Map.entry("robot", 100), Map.entry("lpose", 60), Map.entry("windmill", 80),
            Map.entry("hype", 80));

    public static boolean isDouble(String id) { return DOUBLE.contains(id); }

    public static int ticks(String id) { return TICKS.getOrDefault(id, 40); }

    public static boolean persists(String id) { return ticks(id) == 0; }
}
