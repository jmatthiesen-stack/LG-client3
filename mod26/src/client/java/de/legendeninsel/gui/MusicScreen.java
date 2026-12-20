package de.legendeninsel.gui;

import de.legendeninsel.modules.MusicModule;
import de.legendeninsel.net.PlusSync;
import de.legendeninsel.util.NowPlaying;
import de.legendeninsel.util.Theme;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.input.MouseButtonEvent;
import net.minecraft.network.chat.Component;

/** Musik-Controller: Titel, Fortschritt, Pause/Weiter/Zurueck und die Nametag-Einstellungen (Plus). */
public class MusicScreen extends Screen {
    private final Screen parent;
    private boolean wasDown;
    private long lastClickMs;

    public MusicScreen(Screen parent) {
        super(Component.literal("Musik"));
        this.parent = parent;
    }

    private int pw() { return Math.min(this.width - 20, 360); }

    private int px() { return (this.width - pw()) / 2; }

    private int py() { return Math.max(6, (this.height - 200) / 2); }

    private static boolean in(double x, double y, int bx, int by, int bw, int bh) {
        return x >= bx && x < bx + bw && y >= by && y < by + bh;
    }

    private boolean handle(double mx, double my) {
        int x = px(), y = py(), w = pw();
        MusicModule m = MusicModule.get();
        if (in(mx, my, x + w - 74, y + 8, 66, 18)) {
            this.onClose();
            return true;
        }
        int cx = x + w / 2;
        if (in(mx, my, cx - 74, y + 92, 44, 24)) { NowPlaying.command("prev"); return true; }
        if (in(mx, my, cx - 22, y + 92, 44, 24)) { NowPlaying.command("toggle"); return true; }
        if (in(mx, my, cx + 30, y + 92, 44, 24)) { NowPlaying.command("next"); return true; }
        if (m == null) return false;
        if (!m.isEnabledRaw() && in(mx, my, x + 16, y + 126, w - 32, 22)) {
            m.setEnabled(true);
            return true;
        }
        if (in(mx, my, x + 16, y + 158, (w - 40) / 2, 24)) {
            if (!PlusSync.active()) this.minecraft.setScreenAndShow(new PlusScreen(this));
            else m.setSharing(!m.sharing());
            return true;
        }
        if (in(mx, my, x + 24 + (w - 40) / 2, y + 158, (w - 40) / 2, 24)) {
            if (!PlusSync.active()) this.minecraft.setScreenAndShow(new PlusScreen(this));
            else m.setAbove(!m.above());
            return true;
        }
        return false;
    }

    @Override
    public boolean mouseClicked(MouseButtonEvent ev, boolean dbl) {
        lastClickMs = System.currentTimeMillis();
        try {
            double x = this.minecraft.mouseHandler.getScaledXPos(this.minecraft.getWindow());
            double y = this.minecraft.mouseHandler.getScaledYPos(this.minecraft.getWindow());
            if (handle(x, y)) return true;
        } catch (Throwable ignored) {
            // weiter mit dem normalen Verhalten
        }
        return super.mouseClicked(ev, dbl);
    }

    private void button(GuiGraphicsExtractor c, String label, int bx, int by, int bw, int bh, boolean hover, int accent) {
        c.fill(bx, by, bx + bw, by + bh, hover ? Theme.withAlpha(accent, 0.55f) : 0xA0102640);
        Theme.outline(c, bx, by, bw, bh, hover ? accent : 0x40FFFFFF);
        c.centeredText(this.font, label, bx + bw / 2, by + (bh - 8) / 2, Theme.CREAM);
    }

    private String clip(String s, int max) {
        if (this.font.width(s) <= max) return s;
        while (s.length() > 1 && this.font.width(s + "...") > max) s = s.substring(0, s.length() - 1);
        return s + "...";
    }

    @Override
    public void extractRenderState(GuiGraphicsExtractor c, int mouseX, int mouseY, float delta) {
        double mx = mouseX, my = mouseY;
        try {
            mx = this.minecraft.mouseHandler.getScaledXPos(this.minecraft.getWindow());
            my = this.minecraft.mouseHandler.getScaledYPos(this.minecraft.getWindow());
            boolean down = this.minecraft.mouseHandler.isLeftPressed();
            if (down && !wasDown && System.currentTimeMillis() - lastClickMs > 150) handle(mx, my);
            wasDown = down;
        } catch (Throwable ignored) {
            // nur normale Klicks
        }
        MusicModule m = MusicModule.get();
        NowPlaying.Track t = NowPlaying.get();
        if (m != null && m.isEnabled() && !NowPlaying.supported()) t = null;
        int x = px(), y = py(), w = pw();
        c.fill(0, 0, this.width, this.height, 0xCC050B14);
        c.fill(x - 1, y - 1, x + w + 1, y + 201, Theme.withAlpha(Theme.AQUA, 0.6f));
        c.fill(x, y, x + w, y + 200, 0xF20B1A2E);
        c.fillGradient(x, y, x + w, y + 46, Theme.withAlpha(Theme.AQUA, 0.22f), 0x000B1A2E);
        c.text(this.font, "MUSIK", x + 16, y + 12, Theme.CREAM, true);
        c.text(this.font, "CONTROLLER", x + 16 + this.font.width("MUSIK "), y + 12, Theme.AQUA, true);
        button(c, "Schliessen", x + w - 74, y + 8, 66, 18, in(mx, my, x + w - 74, y + 8, 66, 18), Theme.AQUA);

        String title, sub;
        if (t == null) {
            title = "Keine Musik erkannt";
            sub = NowPlaying.supported() ? "Starte Spotify, YouTube oder deine Musik-App." : "Dieses System wird (noch) nicht unterstuetzt.";
        } else {
            title = t.title();
            sub = (t.artist().isEmpty() ? "" : t.artist() + "  ") + (t.app().isEmpty() ? "" : "\u00b7 " + t.app());
        }
        c.text(this.font, "\u266a " + clip(title, w - 44), x + 16, y + 36, Theme.CREAM, true);
        c.text(this.font, clip(sub, w - 32), x + 16, y + 50, Theme.MUTED, true);
        int bx = x + 16, bw = w - 32, by = y + 70;
        c.fill(bx, by, bx + bw, by + 4, 0x50FFFFFF);
        if (t != null && t.len() > 0) {
            c.fill(bx, by, bx + (int) (bw * Math.min(1.0, t.position() / t.len())), by + 4, Theme.AQUA);
        }
        int cx = x + w / 2;
        boolean playing = t != null && t.playing();
        button(c, "<<", cx - 74, y + 92, 44, 24, in(mx, my, cx - 74, y + 92, 44, 24), Theme.AQUA);
        button(c, playing ? "Pause" : "Play", cx - 22, y + 92, 44, 24, in(mx, my, cx - 22, y + 92, 44, 24), Theme.GOLD);
        button(c, ">>", cx + 30, y + 92, 44, 24, in(mx, my, cx + 30, y + 92, 44, 24), Theme.AQUA);

        if (m != null && !m.isEnabledRaw()) {
            boolean h = in(mx, my, x + 16, y + 126, w - 32, 22);
            button(c, "Musik-Modul ist aus - hier einschalten", x + 16, y + 126, w - 32, 22, h, Theme.GOLD);
        } else {
            c.text(this.font, "Tasten fuer Pause/Weiter/Zurueck stellst du unter Steuerung ein.", x + 16, y + 132, Theme.MUTED, false);
        }
        boolean plus = PlusSync.active();
        c.text(this.font, "AM NAMETAG" + (plus ? "" : "  (nur mit Legenden Insel Plus)"), x + 16, y + 146, plus ? Theme.GOLD : Theme.MUTED, false);
        int half = (w - 40) / 2;
        String a = m != null && m.sharing() && plus ? "Alle Spieler sehen es" : "Nur ich (im HUD)";
        String b = m != null && m.above() ? "Ueber dem Namen" : "Unter dem Namen";
        button(c, plus ? a : "\u2022 " + a, x + 16, y + 158, half, 24, in(mx, my, x + 16, y + 158, half, 24), plus ? Theme.GOLD : Theme.MUTED);
        button(c, plus ? b : "\u2022 " + b, x + 24 + half, y + 158, half, 24, in(mx, my, x + 24 + half, y + 158, half, 24), plus ? Theme.GOLD : Theme.MUTED);
        super.extractRenderState(c, mouseX, mouseY, delta);
    }

    @Override
    public boolean isPauseScreen() {
        return false;
    }

    @Override
    public void onClose() {
        this.minecraft.setScreenAndShow(parent);
    }
}
