package de.legendeninsel.util;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import de.legendeninsel.LegendenInselClient;

import java.io.BufferedReader;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Base64;
import java.util.Locale;

/**
 * Liest die laufende Musik des PCs (Spotify, YouTube im Browser, Musik-App, ...).
 * Windows: ueber die Medien-Steuerung von Windows (PowerShell, nichts muss installiert werden).
 * Linux: ueber "playerctl", falls vorhanden. Alles laeuft im Hintergrund; Fehler schalten die Anzeige nur ab.
 */
public final class NowPlaying {
    public record Track(String title, String artist, String app, boolean playing, double pos, double len, long stamp) {
        public String line() {
            String t = title == null ? "" : title.trim();
            String a = artist == null ? "" : artist.trim();
            if (t.isEmpty()) return "";
            return a.isEmpty() ? t : t + " - " + a;
        }

        /** Aktuelle Position in Sekunden (zwischen zwei Messungen weitergezaehlt). */
        public double position() {
            double p = pos + (playing ? (System.currentTimeMillis() - stamp) / 1000.0 : 0);
            return len > 0 ? Math.min(p, len) : p;
        }
    }

    private static volatile Track current;
    private static volatile boolean running;
    private static volatile Process proc;
    private static Thread thread;
    private static Path cmdFile;

    private NowPlaying() {}

    public static boolean supported() {
        String os = System.getProperty("os.name", "").toLowerCase(Locale.ROOT);
        return os.contains("win") || os.contains("linux");
    }

    public static Track get() { return running ? current : null; }

    public static synchronized void start() {
        if (running || !supported()) return;
        running = true;
        thread = new Thread(NowPlaying::loop, "Legenden-Musik");
        thread.setDaemon(true);
        thread.start();
    }

    public static synchronized void stop() {
        running = false;
        current = null;
        Process p = proc;
        if (p != null) p.destroy();
    }

    /** toggle, next oder prev. */
    public static void command(String cmd) {
        if (!running || !(cmd.equals("toggle") || cmd.equals("next") || cmd.equals("prev"))) return;
        try {
            if (isWindows()) {
                if (cmdFile != null) Files.writeString(cmdFile, cmd, StandardCharsets.UTF_8);
            } else {
                String c = cmd.equals("toggle") ? "play-pause" : cmd.equals("next") ? "next" : "previous";
                new ProcessBuilder("playerctl", c).redirectErrorStream(true).start();
            }
        } catch (Exception e) {
            LegendenInselClient.LOGGER.debug("Musik-Befehl fehlgeschlagen: {}", e.toString());
        }
    }

    private static boolean isWindows() {
        return System.getProperty("os.name", "").toLowerCase(Locale.ROOT).contains("win");
    }

    private static void loop() {
        int failures = 0;
        while (running && failures < 3) {
            long t0 = System.currentTimeMillis();
            try {
                if (isWindows()) runWindows();
                else runLinux();
            } catch (Exception e) {
                LegendenInselClient.LOGGER.debug("Musik-Erkennung: {}", e.toString());
            }
            if (!running) break;
            failures = System.currentTimeMillis() - t0 < 5000 ? failures + 1 : 0;
            sleep(failures == 0 ? 500 : 4000);
        }
        running = false;
        current = null;
    }

    private static void sleep(long ms) {
        try {
            Thread.sleep(ms);
        } catch (InterruptedException ignored) {
            Thread.currentThread().interrupt();
        }
    }

    private static void runWindows() throws Exception {
        String script;
        try (InputStream in = NowPlaying.class.getResourceAsStream("/assets/legendeninsel/music/nowplaying.ps1")) {
            if (in == null) return;
            script = new String(in.readAllBytes(), StandardCharsets.UTF_8);
        }
        cmdFile = Files.createTempFile("legendeninsel-music", ".cmd");
        Files.deleteIfExists(cmdFile);
        String enc = Base64.getEncoder().encodeToString(script.getBytes(StandardCharsets.UTF_16LE));
        ProcessBuilder pb = new ProcessBuilder("powershell.exe", "-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden",
                "-ExecutionPolicy", "Bypass", "-EncodedCommand", enc);
        pb.environment().put("LI_MUSIC_CMD", cmdFile.toString());
        pb.redirectErrorStream(true);
        Process p = pb.start();
        proc = p;
        try (BufferedReader r = new BufferedReader(new InputStreamReader(p.getInputStream(), StandardCharsets.UTF_8))) {
            String line;
            while (running && (line = r.readLine()) != null) {
                line = line.trim();
                if (line.startsWith("{")) current = parse(line);
            }
        } finally {
            p.destroy();
            try {
                Files.deleteIfExists(cmdFile);
            } catch (Exception ignored) {
                // egal
            }
        }
    }

    static Track parse(String json) {
        try {
            JsonObject o = JsonParser.parseString(json).getAsJsonObject();
            String title = str(o, "t");
            if (title.isBlank()) return null;
            return new Track(clean(title), clean(str(o, "a")), niceApp(str(o, "app")),
                    o.has("playing") && o.get("playing").getAsBoolean(), num(o, "pos"), num(o, "len"),
                    System.currentTimeMillis());
        } catch (RuntimeException e) {
            return null;
        }
    }

    private static String str(JsonObject o, String k) {
        return o.has(k) && !o.get(k).isJsonNull() ? o.get(k).getAsString() : "";
    }

    private static double num(JsonObject o, String k) {
        try {
            return o.has(k) ? o.get(k).getAsDouble() : 0;
        } catch (RuntimeException e) {
            return 0;
        }
    }

    /** Steuerzeichen entfernen, Laenge begrenzen. */
    static String clean(String s) {
        s = s.replaceAll("\\p{Cntrl}", " ").replaceAll("\\s+", " ").trim();
        return s.length() > 70 ? s.substring(0, 69) + "..." : s;
    }

    static String niceApp(String id) {
        String l = id.toLowerCase(Locale.ROOT);
        if (l.contains("spotify")) return "Spotify";
        if (l.contains("chrome") || l.contains("msedge") || l.contains("firefox") || l.contains("opera")
                || l.contains("brave")) return "Browser";
        if (l.contains("zunemusic") || l.contains("music.ui")) return "Musik";
        if (l.contains("vlc")) return "VLC";
        if (l.contains("apple")) return "Apple Music";
        if (l.contains("youtube")) return "YouTube";
        int i = l.indexOf('.');
        return id.isEmpty() ? "" : (i > 0 ? id.substring(0, i) : id);
    }

    private static void runLinux() throws Exception {
        while (running) {   // fehlt playerctl, wirft start() sofort -> loop() gibt auf
            Process p = new ProcessBuilder("playerctl", "metadata", "--format",
                    "{{status}}\t{{title}}\t{{artist}}\t{{playerName}}\t{{position}}\t{{mpris:length}}")
                    .redirectErrorStream(false).start();
            proc = p;
            String line;
            try (BufferedReader r = new BufferedReader(new InputStreamReader(p.getInputStream(), StandardCharsets.UTF_8))) {
                line = r.readLine();
            }
            p.waitFor();
            current = null;
            if (line != null) {
                String[] f = line.split("\t", -1);
                if (f.length >= 6 && !f[1].isBlank()) {
                    current = new Track(clean(f[1]), clean(f[2]), niceApp(f[3]), f[0].equalsIgnoreCase("Playing"),
                            micro(f[4]), micro(f[5]), System.currentTimeMillis());
                }
            }
            sleep(1500);
        }
    }

    private static double micro(String s) {
        try {
            return Double.parseDouble(s.trim()) / 1_000_000.0;
        } catch (NumberFormatException e) {
            return 0;
        }
    }
}
