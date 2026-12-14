package de.legendeninsel.gui;

import de.legendeninsel.net.PlusRedeem;
import de.legendeninsel.net.PlusSync;
import de.legendeninsel.util.Theme;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.components.EditBox;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.input.KeyEvent;
import net.minecraft.client.input.MouseButtonEvent;
import net.minecraft.network.chat.Component;

/** Legenden Insel Plus: Vorteile und Creator-Code einloesen. */
public class PlusScreen extends Screen {
    private static final String[] PERKS = {
            "Eigener Nametag: Regenbogen, Farbverlauf mit 2-3 Farben, Blinken, Schimmern, Feuer, Wackeln ...",
            "Exklusive Kosmetik: Drachen-, Feen- und Polarlicht-Fluegel, Goldkrone, Kristall-Begleiter",
            "Exklusive Capes: Legenden-Insel, Gold, Nebel, Drache, Neon, Schatten",
            "Exklusive Effekte: Galaxie-Aura, Funkelkrone, Drachenatem",
            "Eigenes AFK-Emote: Du setzt dich, meditierst oder schwebst auf der Insel, wenn du AFK bist"};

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

    private int pw() { return Math.min(this.width - 20, 440); }

    private int px() { return (this.width - pw()) / 2; }

    private int py() { return Math.max(10, (this.height - 270) / 2); }

    @Override
    protected void init() {
        String old = box == null ? "" : box.getValue();
        box = new EditBox(this.font, px() + 16, py() + 214, pw() - 150, 16, Component.literal("Code"));
        box.setMaxLength(32);
        box.setValue(old);
        box.setBordered(false);
        this.addRenderableWidget(box);
        this.setFocused(box);
        box.setFocused(true);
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
        if (in(x, y, px() + pw() - 120, py() + 208, 104, 24)) {
            redeem();
            return true;
        }
        if (in(x, y, px() + 16, py() + 208, pw() - 150, 24)) {
            box.setFocused(true);
            this.setFocused(box);
            return true;
        }
        if (in(x, y, px() + pw() - 74, py() + 8, 66, 18)) {
            this.onClose();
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
        int x = px(), y = py(), w = pw();
        c.fill(0, 0, this.width, this.height, 0xCC050B14);
        c.fill(x - 1, y - 1, x + w + 1, y + 261, Theme.withAlpha(Theme.GOLD, 0.7f));
        c.fill(x, y, x + w, y + 260, 0xF20B1A2E);
        c.fillGradient(x, y, x + w, y + 44, Theme.withAlpha(Theme.GOLD, 0.22f), 0x000B1A2E);
        c.text(this.font, "LEGENDEN INSEL", x + 16, y + 12, Theme.CREAM, true);
        c.text(this.font, "PLUS", x + 16 + this.font.width("LEGENDEN INSEL "), y + 12, Theme.GOLD, true);
        boolean hb = in(mx, my, x + w - 74, y + 8, 66, 18);
        c.fill(x + w - 74, y + 8, x + w - 8, y + 26, hb ? 0xA02A4A6E : 0x90070F1C);
        c.centeredText(this.font, "Schliessen", x + w - 41, y + 13, Theme.CREAM);
        boolean on = PlusSync.active();
        c.fill(x + 16, y + 30, x + 16 + 120, y + 44, on ? Theme.GOLD : 0xFF2A3347);
        c.centeredText(this.font, on ? "* PLUS AKTIV" : "Plus: nicht aktiv", x + 76, y + 33, on ? 0xFF1A1204 : Theme.MUTED);
        c.text(this.font, "VORTEILE", x + 16, y + 56, Theme.MUTED, false);
        for (int i = 0; i < PERKS.length; i++) {
            int ry = y + 70 + i * 26;
            c.fill(x + 16, ry, x + w - 16, ry + 22, 0x80102640);
            c.fill(x + 16, ry, x + 19, ry + 22, Theme.GOLD);
            String t = PERKS[i];
            int max = w - 56;
            if (this.font.width(t) > max) {
                while (t.length() > 1 && this.font.width(t + "...") > max) t = t.substring(0, t.length() - 1);
                t += "...";
            }
            c.text(this.font, t, x + 26, ry + 7, Theme.CREAM, true);
        }
        c.text(this.font, "CREATOR-CODE", x + 16, y + 200, Theme.MUTED, false);
        c.fill(x + 16, y + 208, x + w - 134, y + 232, 0x90070F1C);
        Theme.outline(c, x + 16, y + 208, w - 150, 24, box.isFocused() ? Theme.GOLD : 0x40FFFFFF);
        box.setX(x + 24);
        box.setY(y + 213);
        box.setWidth(w - 166);
        boolean hr = in(mx, my, x + w - 120, y + 208, 104, 24);
        c.fill(x + w - 120, y + 208, x + w - 16, y + 232, hr ? 0xFFFFD27A : Theme.GOLD);
        c.centeredText(this.font, "Einloesen", x + w - 68, y + 216, 0xFF1A1204);
        if (!msg.isEmpty()) c.text(this.font, msg, x + 16, y + 240, msgColor, true);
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
