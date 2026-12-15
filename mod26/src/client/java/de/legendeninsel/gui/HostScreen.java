package de.legendeninsel.gui;

import de.legendeninsel.host.HostManager;
import de.legendeninsel.util.Theme;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.input.MouseButtonEvent;
import net.minecraft.network.chat.Component;
import net.minecraft.util.Mth;
import net.minecraft.util.Util;
import net.minecraft.world.level.GameType;

/** Eigene Welt fuer Freunde oeffnen: Spielmodus, Cheats, Spielerzahl, Internet-Freigabe. Endet mit dem Verlassen der Welt. */
public class HostScreen extends Screen {
    private static final GameType[] MODES = {GameType.SURVIVAL, GameType.CREATIVE, GameType.ADVENTURE};
    private static final String[] MODE_NAMES = {"Überleben", "Kreativ", "Abenteuer"};
    private static int mode = 0;
    private static boolean cheats = false;
    private static int max = 8;
    private static boolean internet = false;

    private final Screen parent;
    private double lastMx, lastMy;
    private int px, py, pw, ph;
    private String message = "";
    private int messageColor = Theme.MUTED;
    private long messageAt, openedAt;

    public HostScreen(Screen parent) {
        super(Component.literal("Welt hosten"));
        this.parent = parent;
    }

    private void layout() {
        pw = Math.min(this.width - 20, 380);
        ph = Math.min(this.height - 20, 250);
        px = (this.width - pw) / 2;
        py = (this.height - ph) / 2;
    }

    @Override
    protected void init() {
        openedAt = Util.getMillis();
        layout();
    }

    private static boolean in(double mx, double my, int x, int y, int w, int h) {
        return mx >= x && mx < x + w && my >= y && my < y + h;
    }

    private void txt(GuiGraphicsExtractor c, String t, int x, int y, int col) {
        c.text(this.font, t, x, y, col, true);
    }

    private void say(String t, int col) {
        message = t;
        messageColor = col;
        messageAt = Util.getMillis();
    }

    private void button(GuiGraphicsExtractor c, String label, int x, int y, int w, int h, int mx, int my, int base) {
        boolean hov = in(mx, my, x, y, w, h);
        c.fill(x, y, x + w, y + h, hov ? Theme.lerp(base, 0xFFFFFFFF, 0.18f) : base);
        c.centeredText(this.font, label, x + w / 2, y + (h - 8) / 2, Theme.CREAM);
    }

    private void row(GuiGraphicsExtractor c, String label, String value, int y, int mx, int my) {
        txt(c, label, px + 16, y + 6, Theme.CREAM);
        int bx = px + pw - 16 - 130;
        button(c, value, bx, y, 130, 20, mx, my, 0xFF245A86);
    }

    private boolean inWorld() {
        return HostManager.server() != null;
    }

    @Override
    public void extractRenderState(GuiGraphicsExtractor ctx, int mx, int my, float delta) {
        lastMx = mx;
        lastMy = my;
        layout();
        float k = Mth.clamp((Util.getMillis() - openedAt) / 180f, 0f, 1f);
        ctx.fill(0, 0, this.width, this.height, Theme.withAlpha(0xFF050B14, 0.55f * k));
        ctx.fill(px - 1, py - 1, px + pw + 1, py + ph + 1, Theme.withAlpha(0xFFFACC28, 0.6f));
        ctx.fill(px, py, px + pw, py + ph, 0xF00B1A2E);
        ctx.fillGradient(px, py, px + pw, py + 40, Theme.withAlpha(0xFFFACC28, 0.16f), 0x000B1A2E);
        txt(ctx, "WELT HOSTEN", px + 14, py + 12, Theme.GOLD);

        boolean hosting = HostManager.hosting();
        if (!inWorld()) {
            txt(ctx, "Öffne zuerst eine Einzelspieler-Welt.", px + 16, py + 60, Theme.CORAL);
            txt(ctx, "Danach hier wieder auf 'Welt hosten' gehen.", px + 16, py + 76, Theme.MUTED);
        } else if (!hosting) {
            row(ctx, "Spielmodus", MODE_NAMES[mode], py + 46, mx, my);
            row(ctx, "Cheats erlauben", cheats ? "Ja" : "Nein", py + 72, mx, my);
            row(ctx, "Max. Spieler", "- " + max + " +", py + 98, mx, my);
            row(ctx, "Internet (UPnP)", internet ? "An" : "Aus", py + 124, mx, my);
            txt(ctx, internet ? "Öffnet kurz einen Port am Router (wird beim Beenden geschlossen)."
                    : "Aus: nur Freunde im selben WLAN/LAN können beitreten.", px + 16, py + 152, Theme.MUTED);
            button(ctx, "Welt öffnen", px + 16, py + ph - 56, pw - 32, 22, mx, my, 0xFF2E8A55);
        } else {
            txt(ctx, "Deine Welt ist offen!", px + 16, py + 46, 0xFF4ADE80);
            txt(ctx, "Im selben Netzwerk:", px + 16, py + 66, Theme.MUTED);
            txt(ctx, HostManager.lanAddress(), px + 16, py + 78, Theme.CREAM);
            String net = HostManager.internetAddress();
            txt(ctx, "Über das Internet:", px + 16, py + 98, Theme.MUTED);
            txt(ctx, net.isEmpty() ? "(nicht freigegeben)" : net, px + 16, py + 110, net.isEmpty() ? Theme.MUTED : Theme.CREAM);
            if (!HostManager.status().isEmpty()) txt(ctx, HostManager.status(), px + 16, py + 130, Theme.GOLD);
            int n = HostManager.server() == null ? 0 : HostManager.server().getPlayerCount();
            txt(ctx, "Spieler: " + n + " / " + (HostManager.maxPlayers > 0 ? HostManager.maxPlayers : max),
                    px + 16, py + 148, Theme.CREAM);
            button(ctx, "Adresse kopieren", px + 16, py + ph - 56, (pw - 40) / 2, 22, mx, my, 0xFF245A86);
            button(ctx, "Hosting beenden", px + 24 + (pw - 40) / 2, py + ph - 56, (pw - 40) / 2, 22, mx, my, 0xFF8A3A3A);
        }
        if (!message.isEmpty() && Util.getMillis() - messageAt < 3500) txt(ctx, message, px + 14, py + ph - 26, messageColor);
        button(ctx, "Zurück", px + pw - 74, py + ph - 24, 62, 16, mx, my, 0xFF305A86);
        super.extractRenderState(ctx, mx, my, delta);
    }

    @Override
    public boolean mouseClicked(MouseButtonEvent ev, boolean dbl) {
        double mx = lastMx, my = lastMy;
        layout();
        if (in(mx, my, px + pw - 74, py + ph - 24, 62, 16)) { this.onClose(); return true; }
        if (!inWorld()) return true;
        boolean hosting = HostManager.hosting();
        int bx = px + pw - 16 - 130;
        if (!hosting) {
            if (in(mx, my, bx, py + 46, 130, 20)) { mode = (mode + 1) % MODES.length; return true; }
            if (in(mx, my, bx, py + 72, 130, 20)) { cheats = !cheats; return true; }
            if (in(mx, my, bx, py + 98, 130, 20)) {
                if (mx < bx + 65) max = Math.max(2, max - 1); else max = Math.min(40, max + 1);
                return true;
            }
            if (in(mx, my, bx, py + 124, 130, 20)) { internet = !internet; return true; }
            if (in(mx, my, px + 16, py + ph - 56, pw - 32, 22)) {
                String err = HostManager.start(MODES[mode], cheats, max, internet);
                if (err != null) say(err, Theme.CORAL);
                else say("Welt geöffnet!", 0xFF4ADE80);
                return true;
            }
        } else {
            if (in(mx, my, px + 16, py + ph - 56, (pw - 40) / 2, 22)) {
                this.minecraft.keyboardHandler.setClipboard(HostManager.bestAddress());
                say("Adresse kopiert.", 0xFF4ADE80);
                return true;
            }
            if (in(mx, my, px + 24 + (pw - 40) / 2, py + ph - 56, (pw - 40) / 2, 22)) {
                HostManager.stop();
                say("Hosting beendet.", Theme.MUTED);
                return true;
            }
        }
        return true;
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
