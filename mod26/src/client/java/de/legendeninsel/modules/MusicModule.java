package de.legendeninsel.modules;

import com.mojang.blaze3d.platform.InputConstants;
import de.legendeninsel.LegendenInselClient;
import de.legendeninsel.core.Category;
import de.legendeninsel.core.Module;
import de.legendeninsel.core.Setting;
import de.legendeninsel.net.MusicSync;
import de.legendeninsel.net.PlusSync;
import de.legendeninsel.util.NowPlaying;
import de.legendeninsel.util.Theme;
import net.fabricmc.fabric.api.client.keymapping.v1.KeyMappingHelper;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;

/**
 * Musik-Controller: erkennt, was auf dem PC laeuft (Spotify, YouTube, Musik-App ...), zeigt es im HUD,
 * steuert Pause/Weiter/Zurueck und kann den Titel mit Legenden Insel Plus am Nametag zeigen.
 */
public class MusicModule extends Module {
    private static MusicModule instance;

    private final KeyMapping keyToggle = KeyMappingHelper.registerKeyMapping(new KeyMapping(
            "key.legendeninsel.musik_pause", InputConstants.Type.KEYBOARD, InputConstants.KEY_END, LegendenInselClient.CATEGORY));
    private final KeyMapping keyNext = KeyMappingHelper.registerKeyMapping(new KeyMapping(
            "key.legendeninsel.musik_weiter", InputConstants.Type.KEYBOARD, InputConstants.KEY_PAGEDOWN, LegendenInselClient.CATEGORY));
    private final KeyMapping keyPrev = KeyMappingHelper.registerKeyMapping(new KeyMapping(
            "key.legendeninsel.musik_zurueck", InputConstants.Type.KEYBOARD, InputConstants.KEY_PAGEUP, LegendenInselClient.CATEGORY));
    private final KeyMapping keyOpen = KeyMappingHelper.registerKeyMapping(new KeyMapping(
            "key.legendeninsel.musik_menue", InputConstants.Type.KEYBOARD, InputConstants.KEY_HOME, LegendenInselClient.CATEGORY));

    private final Setting bar = add(Setting.bool("bar", "Fortschrittsbalken", true));
    private final Setting hidePaused = add(Setting.bool("hidepaused", "Bei Pause ausblenden", false));
    private final Setting visibility = add(Setting.choice("visibility", "Am Nametag zeigen (nur Plus)", 0,
            "Nur ich (im HUD)", "Alle Spieler sehen es"));
    private final Setting where = add(Setting.choice("where", "Position am Nametag", 0,
            "Unter dem Namen", "Ueber dem Namen"));
    private final Setting others = add(Setting.bool("others", "Musik anderer Spieler zeigen", true));
    private final Setting controller = add(Setting.action("controller", "Controller", "Oeffnen",
            () -> Minecraft.getInstance().setScreenAndShow(new de.legendeninsel.gui.MusicScreen(null))));

    private boolean started;
    private String lastSent;
    private Object lastConn;
    private int ticks;

    public MusicModule() {
        super("music", "Musik", "Zeigt die Musik von deinem PC (Spotify, YouTube, Musik-App ...) und steuert sie.",
                Category.INFO, false, 6, 100);
        addSize();
        instance = this;
    }

    public static MusicModule get() { return instance; }

    public static boolean showOthers() {
        return instance == null || !instance.isEnabled() || instance.others.asBool();
    }

    public boolean sharing() { return visibility.asInt() == 1; }

    public void setSharing(boolean on) {
        visibility.set(on ? 1 : 0);
        onSettingChanged();
    }

    public boolean above() { return where.asInt() == 1; }

    public void setAbove(boolean on) {
        where.set(on ? 1 : 0);
        onSettingChanged();
    }

    private NowPlaying.Track track() {
        NowPlaying.Track t = NowPlaying.get();
        if (t == null || t.line().isEmpty()) return null;
        return t;
    }

    @Override
    public void tick() {
        if (!started) {
            started = true;
            NowPlaying.start();
        }
        while (keyToggle.consumeClick()) NowPlaying.command("toggle");
        while (keyNext.consumeClick()) NowPlaying.command("next");
        while (keyPrev.consumeClick()) NowPlaying.command("prev");
        while (keyOpen.consumeClick()) {
            if (mc().gui.screen() == null) mc().setScreenAndShow(new de.legendeninsel.gui.MusicScreen(null));
        }
        Object conn = mc().getConnection();
        if (conn != lastConn) {
            lastConn = conn;
            lastSent = null;
        }
        if (++ticks % 20 == 0) sync();
    }

    /** Dem Server den Titel melden (nur mit Plus und wenn "Alle Spieler" gewaehlt ist). */
    private void sync() {
        String want = "";
        NowPlaying.Track t = track();
        if (PlusSync.active() && sharing() && MusicSync.canSend() && t != null && (t.playing() || !hidePaused.asBool())) {
            want = "set;" + (above() ? "o" : "u") + ";" + t.line();
        }
        if (want.equals(lastSent)) return;
        if (want.isEmpty() && lastSent == null) {   // es wurde noch nie etwas gemeldet
            lastSent = "";
            return;
        }
        MusicSync.send(want.isEmpty() ? "clear" : want);
        lastSent = want;
    }

    @Override
    public void onSettingChanged() {
        lastSent = null;   // beim naechsten Takt neu melden
    }

    @Override
    public void onDisable() {
        started = false;
        NowPlaying.stop();
        if (lastSent != null && !lastSent.isEmpty()) MusicSync.send("clear");
        lastSent = null;
    }

    private static String fit(net.minecraft.client.gui.Font f, String s, int max) {
        if (f.width(s) <= max) return s;
        while (s.length() > 1 && f.width(s + "...") > max) s = s.substring(0, s.length() - 1);
        return s + "...";
    }

    private static String time(double sec) {
        int s = (int) Math.max(0, sec);
        return (s / 60) + ":" + String.format("%02d", s % 60);
    }

    @Override
    public int getWidth() { return 150; }

    @Override
    public int getHeight() { return 30; }

    @Override
    public void render(GuiGraphicsExtractor c) {
        NowPlaying.Track t = track();
        boolean demo = t == null && inEditor();
        if (t == null && !demo) return;
        if (t != null && !t.playing() && hidePaused.asBool() && !inEditor()) return;
        var f = mc().font;
        int w = getWidth(), h = getHeight();
        Theme.panel(c, x, y, w, h);
        c.fill(x, y, x + 3, y + h, t != null && t.playing() ? Theme.AQUA : Theme.MUTED);
        String title = demo ? "Dein Lied laeuft hier" : t.title();
        String artist = demo ? "Spotify, YouTube ..." : t.artist();
        String app = demo ? "Musik" : t.app();
        Theme.text(c, f, "\u266a " + fit(f, title, w - 14), x + 7, y + 1, Theme.CREAM);
        Theme.text(c, f, fit(f, (artist.isEmpty() ? "" : artist + "  ") + (app.isEmpty() ? "" : "\u00b7 " + app), w - 14),
                x + 7, y + 11, Theme.MUTED);
        if (bar.asBool()) {
            double len = demo ? 100 : t.len(), pos = demo ? 35 : t.position();
            int bx = x + 7, bw = w - 14, by = y + h - 6;
            c.fill(bx, by, bx + bw, by + 2, 0x60FFFFFF);
            if (len > 0) {
                c.fill(bx, by, bx + (int) (bw * Math.min(1.0, pos / len)), by + 2, Theme.AQUA);
                String ts = time(pos) + " / " + time(len);
                Theme.text(c, f, ts, x + w - 7 - f.width(ts), y + 11, Theme.MUTED);
            }
        }
    }
}
