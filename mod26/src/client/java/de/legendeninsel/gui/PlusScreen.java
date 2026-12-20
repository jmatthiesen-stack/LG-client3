package de.legendeninsel.gui;

import de.legendeninsel.net.PlusRedeem;
import de.legendeninsel.net.PlusSync;
import de.legendeninsel.util.Badge;
import de.legendeninsel.util.Theme;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.components.EditBox;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.input.KeyEvent;
import net.minecraft.client.input.MouseButtonEvent;
import net.minecraft.network.chat.Component;

/** Legenden Insel Plus: Vorteile, Vorschau, Schnellzugriff und Creator-Code. */
public class PlusScreen extends Screen {
    /** Titel, zwei Textzeilen, Akzentfarbe. */
    private static final String[][] PERKS = {
            {"Eigener Nametag", "Farben, Verlauf, Effekte, Wackeln", "F2B84B"},
            {"Plus-Icon", "Gelb-blaues L neben deinem Namen", "2DA8FF"},
            {"Musik am Nametag", "Zeig allen, was du gerade hoerst", "2DE2E6"},
            {"Exklusive Kosmetik", "Fluegel, Krone, Kristall-Begleiter", "FF4FB8"},
            {"Capes und Effekte", "Legende, Drache, Nebel, Galaxie", "8B5CF6"},
            {"Eigenes AFK-Emote", "Setzen, Meditieren, Schlafen", "4ADE80"}};

    private final Screen parent;
    private EditBox box;
    private String msg = "";
    private int msgColor = Theme.MUTED;
    private boolean wasDown;
    private long lastClickMs;

    public PlusScreen(Screen parent) {
        super(Component.literal("Legenden Insel Plus"));
        this.parent = parent;
    }

    private int pw() { return Math.min(this.width - 16, 460); }

    private int px() { return (this.width - pw()) / 2; }

    private int ph() { return 296; }

    private int py() { return Math.max(4, (this.height - ph()) / 2); }

    @Override
    protected void init() {
        String old = box == null ? "" : box.getValue();
        box = new EditBox(this.font, px() + 16, py() + 262, pw() - 150, 16, Component.literal("Code"));
        box.setMaxLength(32);
        box.setValue(old);
        box.setBordered(false);
        this.addRenderableWidget(box);
    }

    private void redeem() {
        if (PlusSync.active() && PlusRedeem.redeemed()) {
            msg = "Plus ist schon freigeschaltet.";
            msgColor = Theme.AQUA;
        } else if (PlusRedeem.redeem(box.getValue())) {
            msg = "Code angenommen - Legenden Insel Plus ist jetzt dauerhaft aktiv!";
            msgColor = Theme.GOLD;
            box.setValue("");
        } else {
            msg = "Dieser Code ist ungueltig.";
            msgColor = Theme.CORAL;
        }
    }

    private static boolean in(double x, double y, int bx, int by, int bw, int bh) {
        return x >= bx && x < bx + bw && y >= by && y < by + bh;
    }

    private boolean handle(double x, double y) {
        int px = px(), py = py(), w = pw();
        if (in(x, y, px + w - 120, py + 256, 104, 24)) {
            redeem();
            return true;
        }
        if (in(x, y, px + 16, py + 256, w - 150, 24)) {
            box.setFocused(true);
            this.setFocused(box);
            return true;
        }
        if (in(x, y, px + w - 74, py + 8, 66, 18)) {
            this.onClose();
            return true;
        }
        int half = (w - 40) / 2;
        if (in(x, y, px + 16, py + 226, half, 22)) {
            this.minecraft.setScreenAndShow(new NametagEditorScreen(this));
            return true;
        }
        if (in(x, y, px + 24 + half, py + 226, half, 22)) {
            this.minecraft.setScreenAndShow(new MusicScreen(this));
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

    @Override
    public boolean keyPressed(KeyEvent ev) {
        if (ev.key() == 257 || ev.key() == 335) {   // Enter
            redeem();
            return true;
        }
        return super.keyPressed(ev);
    }

    private static int rgb(String hex) { return 0xFF000000 | Integer.parseInt(hex, 16); }

    private void button(GuiGraphicsExtractor c, String label, int bx, int by, int bw, int bh, boolean hover, int accent) {
        c.fill(bx, by, bx + bw, by + bh, hover ? Theme.withAlpha(accent, 0.55f) : 0xA0102640);
        Theme.outline(c, bx, by, bw, bh, hover ? accent : 0x40FFFFFF);
        c.centeredText(this.font, label, bx + bw / 2, by + (bh - 8) / 2, Theme.CREAM);
    }

    /** Name mit wanderndem Farbverlauf (Plus) oder dem festen Insel-Verlauf (Standard). */
    private void gradientName(GuiGraphicsExtractor c, String name, int x, int y, boolean plus, double t) {
        int cx = x;
        for (int i = 0; i < name.length(); i++) {
            float p = name.length() <= 1 ? 0f : i / (float) (name.length() - 1);
            int col;
            if (plus) {
                float q = (float) (0.5 + 0.5 * Math.sin(t * 1.6 + p * 3.0));
                col = Theme.lerp(0xFFFFD23F, 0xFF2DA8FF, q);
            } else {
                col = Theme.lerp(Theme.AQUA, Theme.GOLD, p);
            }
            String ch = String.valueOf(name.charAt(i));
            c.text(this.font, ch, cx, y, col, true);
            cx += this.font.width(ch);
        }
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
        double t = System.currentTimeMillis() / 1000.0;
        int x = px(), y = py(), w = pw(), h = ph();
        boolean on = PlusSync.active();
        c.fill(0, 0, this.width, this.height, 0xD0050B14);
        // Rahmen: gelb -> blau
        c.fillGradient(x - 1, y - 1, x + w + 1, y + h + 1, 0xFFFFD23F, 0xFF2DA8FF);
        c.fill(x, y, x + w, y + h, 0xF20B1A2E);

        // Kopf mit Verlauf und grossem Icon
        c.fillGradient(x, y, x + w, y + 54, Theme.withAlpha(0xFFFFD23F, 0.28f), Theme.withAlpha(0xFF2DA8FF, 0.0f));
        for (int i = 0; i < 6; i++) {   // leichte Lichtstreifen
            int sx = x + (int) (((t * 26 + i * 80) % (w + 60)) - 30);
            c.fill(Math.max(x, sx), y + 1, Math.min(x + w, sx + 4), y + 3, 0x30FFFFFF);
        }
        Badge.draw(c, x + 14, y + 10, 30, true);
        c.text(this.font, "LEGENDEN INSEL", x + 52, y + 13, Theme.CREAM, true);
        gradientName(c, "PLUS", x + 52 + this.font.width("LEGENDEN INSEL "), y + 13, true, t);
        c.text(this.font, "Mehr Style fuer deinen Namen, deine Musik und dein Emote", x + 52, y + 27, Theme.MUTED, true);
        boolean hb = in(mx, my, x + w - 74, y + 8, 66, 18);
        button(c, "Schliessen", x + w - 74, y + 8, 66, 18, hb, Theme.GOLD);
        int pillW = 112;
        c.fill(x + 52, y + 40, x + 52 + pillW, y + 52, on ? 0xFFFFD23F : 0xFF2A3347);
        c.centeredText(this.font, on ? "PLUS AKTIV" : "Plus: nicht aktiv", x + 52 + pillW / 2, y + 42, on ? 0xFF1A1204 : Theme.MUTED);

        // Vorschau: Standard und Plus
        int vy = y + 62;
        c.fill(x + 16, vy, x + w - 16, vy + 38, 0x80102640);
        c.text(this.font, "SO SIEHT MAN DICH", x + 22, vy + 4, Theme.MUTED, false);
        int half = (w - 32) / 2;
        Badge.draw(c, x + 22, vy + 17, 14, false);
        gradientName(c, "NormalGlue", x + 40, vy + 21, false, t);
        c.text(this.font, "ohne Plus", x + 22 + half - 52, vy + 4, Theme.MUTED, false);
        Badge.draw(c, x + 22 + half, vy + 17, 14, true);
        gradientName(c, "NormalGlue", x + 40 + half, vy + 21, true, t);
        c.text(this.font, "mit Plus", x + 22 + half * 2 - 52, vy + 4, Theme.GOLD, false);

        // Vorteile als Karten
        int cw = (w - 40) / 2;
        for (int i = 0; i < PERKS.length; i++) {
            int cx = x + 16 + (i % 2) * (cw + 8), cy = y + 108 + (i / 2) * 38;
            int col = rgb(PERKS[i][2]);
            c.fill(cx, cy, cx + cw, cy + 34, 0x90102640);
            c.fill(cx, cy, cx + 3, cy + 34, col);
            c.fillGradient(cx + 3, cy, cx + cw, cy + 34, Theme.withAlpha(col, 0.14f), 0x00000000);
            c.text(this.font, PERKS[i][0], cx + 10, cy + 6, Theme.CREAM, true);
            String d = PERKS[i][1];
            while (d.length() > 1 && this.font.width(d) > cw - 16) d = d.substring(0, d.length() - 1);
            c.text(this.font, d, cx + 10, cy + 19, Theme.MUTED, true);
        }

        // Schnellzugriff
        int bh = 22, by = y + 226;
        int bw = (w - 40) / 2;
        button(c, "Nametag-Editor", x + 16, by, bw, bh, in(mx, my, x + 16, by, bw, bh), 0xFFF2B84B);
        button(c, "Musik-Controller", x + 24 + bw, by, bw, bh, in(mx, my, x + 24 + bw, by, bw, bh), 0xFF2DE2E6);

        // Creator-Code
        c.text(this.font, "CREATOR-CODE", x + 16, y + 246, Theme.MUTED, false);
        c.fill(x + 16, y + 256, x + w - 134, y + 280, 0x90070F1C);
        Theme.outline(c, x + 16, y + 256, w - 150, 24, box.isFocused() ? Theme.GOLD : 0x40FFFFFF);
        box.setX(x + 24);
        box.setY(y + 261);
        box.setWidth(w - 166);
        boolean hr = in(mx, my, x + w - 120, y + 256, 104, 24);
        c.fill(x + w - 120, y + 256, x + w - 16, y + 280, hr ? 0xFFFFD27A : Theme.GOLD);
        c.centeredText(this.font, "Einloesen", x + w - 68, y + 264, 0xFF1A1204);
        if (!msg.isEmpty()) c.text(this.font, msg, x + 16, y + 284, msgColor, true);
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
