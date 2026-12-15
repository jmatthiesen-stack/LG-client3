package de.legendeninsel.gui;

import de.legendeninsel.LegendenInselClient;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.components.EditBox;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.input.KeyEvent;
import net.minecraft.client.input.MouseButtonEvent;
import net.minecraft.network.chat.Component;
import net.minecraft.util.Mth;
import net.minecraft.util.Util;
import java.util.ArrayList;
import java.util.List;
import java.util.Set;
import de.legendeninsel.core.ModConfig;
import de.legendeninsel.host.HostManager;
import de.legendeninsel.modules.FriendsModule;
import de.legendeninsel.util.Theme;


/** Freundesliste: Namen hinzufuegen, entfernen, sehen wer gerade auf deinem Server ist. */
public class FriendsScreen extends Screen {
    /** Mausposition aus dem letzten Zeichnen (GUI-Koordinaten) - zuverlaessiger als die Klick-Koordinaten. */
    private double lastMx, lastMy;
    private static final int ROW = 20;

    private final Screen parent;
    private EditBox input;
    private double scrollL, scrollR;
    private String message = "";
    private int messageColor = Theme.MUTED;
    private long messageAt;
    private long openedAt;
    private int px, py, pw, ph, lx0, lx1, rx0, rx1, ly0, ly1;

    public FriendsScreen(Screen parent) {
        super(Component.literal("Freunde"));
        this.parent = parent;
    }

    private void layout() {
        pw = Math.min(this.width - 20, 500);
        ph = Math.min(this.height - 20, 300);
        px = (this.width - pw) / 2;
        py = (this.height - ph) / 2;
        int colW = (pw - 36) / 2;
        lx0 = px + 12;
        lx1 = lx0 + colW;
        rx0 = lx1 + 12;
        rx1 = rx0 + colW;
        ly0 = py + 72;
        ly1 = py + ph - 30;
    }

    @Override
    protected void init() {
        openedAt = Util.getMillis();
        layout();
        String old = input == null ? "" : input.getValue();
        input = new EditBox(this.font, lx0 + 6, py + 45, lx1 - lx0 - 90, 14, Component.literal("Name"));
        input.setBordered(false);
        input.setMaxLength(16);
        input.setValue(old);
        this.addRenderableWidget(input);
    }

    private void txt(GuiGraphicsExtractor c, String t, int x, int y, int col) {
        c.text(this.font, t, x, y, col, true);
    }

    private FriendsModule mod() {
        return FriendsModule.get();
    }

    private void say(String text, int color) {
        message = text;
        messageColor = color;
        messageAt = Util.getMillis();
    }

    private static boolean in(double mx, double my, int x, int y, int w, int h) {
        return mx >= x && mx < x + w && my >= y && my < y + h;
    }

    private List<String> others() {
        List<String> out = new ArrayList<>();
        FriendsModule m = mod();
        String self = this.minecraft != null ? this.minecraft.getUser().getName() : "";
        for (String n : FriendsModule.onlinePlayers()) {
            if (!n.equalsIgnoreCase(self) && (m == null || !m.isFriendName(n))) out.add(n);
        }
        return out;
    }

    private double maxScroll(int rows) {
        return Math.max(0, rows * ROW - (ly1 - ly0));
    }

    @Override
    public void extractRenderState(GuiGraphicsExtractor ctx, int mx, int my, float delta) {
        lastMx = mx;
        lastMy = my;
        layout();
        FriendsModule m = mod();
        float k = Mth.clamp((Util.getMillis() - openedAt) / 180f, 0f, 1f);
        ctx.fill(0, 0, this.width, this.height, Theme.withAlpha(0xFF050B14, 0.55f * k));
        List<String> friends = m == null ? new ArrayList<>() : m.names();
        List<String> others = others();
        scrollL = Mth.clamp(scrollL, 0, maxScroll(friends.size()));
        scrollR = Mth.clamp(scrollR, 0, maxScroll(others.size()));

        ctx.fill(px - 1, py - 1, px + pw + 1, py + ph + 1, Theme.withAlpha(0xFF4ADE80, 0.6f));
        ctx.fill(px, py, px + pw, py + ph, 0xF00B1A2E);
        ctx.fillGradient(px, py, px + pw, py + 40, Theme.withAlpha(0xFF4ADE80, 0.16f), 0x000B1A2E);
        txt(ctx, "FREUNDE", px + 14, py + 12, 0xFF4ADE80);
        String cnt = FriendsModule.onlinePlayers().isEmpty() ? "Nicht auf einem Server" : "Auf diesem Server";
        txt(ctx, cnt, px + pw - 118 - this.font.width(cnt), py + 12, Theme.MUTED);
        boolean hh = in(mx, my, px + pw - 106, py + 8, 94, 18);
        ctx.fill(px + pw - 106, py + 8, px + pw - 12, py + 26, hh ? 0xFFE0B020 : 0xFFB8901A);
        ctx.centeredText(this.font, HostManager.hosting() ? "Host: AN" : "Welt hosten", px + pw - 59, py + 13, 0xFF1A1204);

        // Eingabe
        ctx.fill(lx0, py + 42, lx1 - 80, py + 62, 0x90070F1C);
        Theme.outline(ctx, lx0, py + 42, lx1 - lx0 - 80, 20, input.isFocused() ? 0xFF4ADE80 : 0x40FFFFFF);
        if (input.getValue().isEmpty() && !input.isFocused()) {
            txt(ctx, "Spielername ...", lx0 + 6, py + 48, Theme.MUTED);
        }
        boolean ah = in(mx, my, lx1 - 74, py + 42, 74, 20);
        ctx.fill(lx1 - 74, py + 42, lx1, py + 62, ah ? 0xFF3FAE6A : 0xFF2E8A55);
        ctx.centeredText(this.font, "Hinzufuegen", lx1 - 37, py + 48, Theme.CREAM);

        // Spalten
        txt(ctx, "Meine Freunde (" + friends.size() + ")", lx0, py + 66 - 3, Theme.GOLD);
        txt(ctx, "Auf dem Server (" + others.size() + ")", rx0, py + 66 - 3,
                Theme.GOLD);
        Set<String> online = new java.util.HashSet<>();
        for (String n : FriendsModule.onlinePlayers()) online.add(n.toLowerCase(java.util.Locale.ROOT));

        ctx.enableScissor(lx0, ly0 + 6, lx1, ly1);
        for (int i = 0; i < friends.size(); i++) {
            int y = ly0 + 6 + i * ROW - (int) scrollL;
            if (y + ROW < ly0 || y > ly1) continue;
            boolean on = online.contains(friends.get(i).toLowerCase(java.util.Locale.ROOT));
            ctx.fill(lx0, y, lx1, y + ROW - 2, 0x80102640);
            ctx.fill(lx0 + 6, y + 6, lx0 + 12, y + 12, on ? 0xFF4ADE80 : 0xFF4A5568);
            txt(ctx, friends.get(i) + (on ? "  (online)" : ""), lx0 + 18, y + 5, on ? Theme.CREAM : Theme.MUTED);
            if (HostManager.hosting() && !on) {
                boolean ih = in(mx, my, lx1 - 66, y + 2, 44, 14);
                ctx.fill(lx1 - 66, y + 2, lx1 - 22, y + 16, ih ? 0xFFE0B020 : 0xFFB8901A);
                ctx.centeredText(this.font, "Einladen", lx1 - 44, y + 5, 0xFF1A1204);
            }
            boolean xh = in(mx, my, lx1 - 18, y + 2, 14, 14);
            ctx.fill(lx1 - 18, y + 2, lx1 - 4, y + 16, xh ? 0xFFCC4444 : 0x80803A3A);
            ctx.centeredText(this.font, "x", lx1 - 11, y + 5, Theme.CREAM);
        }
        ctx.disableScissor();
        if (friends.isEmpty()) {
            txt(ctx, "Noch keine Freunde.", lx0 + 4, ly0 + 12, Theme.MUTED);
        }

        ctx.enableScissor(rx0, ly0 + 6, rx1, ly1);
        for (int i = 0; i < others.size(); i++) {
            int y = ly0 + 6 + i * ROW - (int) scrollR;
            if (y + ROW < ly0 || y > ly1) continue;
            ctx.fill(rx0, y, rx1, y + ROW - 2, 0x80102640);
            txt(ctx, others.get(i), rx0 + 6, y + 5, Theme.CREAM);
            boolean ph2 = in(mx, my, rx1 - 18, y + 2, 14, 14);
            ctx.fill(rx1 - 18, y + 2, rx1 - 4, y + 16, ph2 ? 0xFF3FAE6A : 0xFF2E8A55);
            ctx.centeredText(this.font, "+", rx1 - 11, y + 5, Theme.CREAM);
        }
        ctx.disableScissor();
        if (others.isEmpty()) {
            txt(ctx, FriendsModule.onlinePlayers().isEmpty()
                    ? "Tritt einem Server bei." : "Sonst ist niemand da.", rx0 + 4, ly0 + 12, Theme.MUTED);
        }

        long age = Util.getMillis() - messageAt;
        if (!message.isEmpty() && age < 3500) {
            txt(ctx, message, px + 14, py + ph - 20, messageColor);
        }
        boolean back = in(mx, my, px + pw - 74, py + ph - 24, 62, 16);
        ctx.fill(px + pw - 74, py + ph - 24, px + pw - 12, py + ph - 8, back ? 0xB0305A86 : 0x80305A86);
        ctx.centeredText(this.font, "Zurueck", px + pw - 43, py + ph - 20, Theme.CREAM);
        super.extractRenderState(ctx, mx, my, delta);
    }

    private void addTyped() {
        FriendsModule m = mod();
        if (m == null) return;
        String n = input.getValue().trim();
        if (m.isFriendName(n)) say(n + " ist schon dein Freund.", Theme.GOLD);
        else if (m.addFriend(n)) {
            say(n + " hinzugefuegt.", 0xFF4ADE80);
            input.setValue("");
        } else say("Ungueltiger Name (1-16 Zeichen: Buchstaben, Zahlen, _).", Theme.CORAL);
    }

    @Override
    public boolean mouseClicked(MouseButtonEvent ev, boolean dbl) {
        double mx = lastMx, my = lastMy;
        layout();
        FriendsModule m = mod();
        if (in(mx, my, px + pw - 74, py + ph - 24, 62, 16)) { this.onClose(); return true; }
        if (in(mx, my, lx1 - 74, py + 42, 74, 20)) { addTyped(); return true; }
        if (in(mx, my, px + pw - 106, py + 8, 94, 18)) {
            this.minecraft.setScreenAndShow(new HostScreen(this));
            return true;
        }
        if (m != null && my >= ly0 + 6 && my < ly1) {
            List<String> friends = m.names();
            int i = (int) ((my - ly0 - 6 + scrollL) / ROW);
            if (HostManager.hosting() && mx >= lx1 - 66 && mx < lx1 - 22 && i >= 0 && i < friends.size()
                    && mx >= lx0 && my - (ly0 + 6 + i * ROW - scrollL) >= 2 && my - (ly0 + 6 + i * ROW - scrollL) < 16) {
                this.minecraft.keyboardHandler.setClipboard("Komm auf meine Minecraft-Welt! Direkt verbinden mit: "
                        + HostManager.bestAddress() + " (Minecraft Java 26.3)");
                say("Einladung für " + friends.get(i) + " kopiert - schick sie ihm (z. B. per Discord).", 0xFF4ADE80);
                return true;
            }
            if (mx >= lx0 && mx < lx1 && i >= 0 && i < friends.size() && mx >= lx1 - 18 && mx < lx1 - 4) {
                String n = friends.get(i);
                m.remove(n);
                say(n + " entfernt.", Theme.MUTED);
                return true;
            }
            List<String> others = others();
            int j = (int) ((my - ly0 - 6 + scrollR) / ROW);
            if (mx >= rx0 && mx < rx1 && j >= 0 && j < others.size() && mx >= rx1 - 18 && mx < rx1 - 4) {
                String n = others.get(j);
                if (m.addFriend(n)) say(n + " hinzugefuegt.", 0xFF4ADE80);
                return true;
            }
        }
        return super.mouseClicked(ev, dbl);
    }

    @Override
    public boolean mouseScrolled(double mx, double my, double sx, double amount) {
        if (mx < rx0 - 6) scrollL = Mth.clamp(scrollL - amount * 18, 0, maxScroll(mod().names().size()));
        else scrollR = Mth.clamp(scrollR - amount * 18, 0, maxScroll(others().size()));
        return true;
    }

    @Override
    public boolean keyPressed(KeyEvent ev) {
        int keyCode = ev.key();
        if (input.isFocused() && (keyCode == 257 || keyCode == 335)) {   // Enter
            addTyped();
            return true;
        }
        return super.keyPressed(ev);
    }

    @Override
    public boolean isPauseScreen() {
        return false;
    }

    @Override
    public void removed() {
        ModConfig.save(LegendenInselClient.getModuleManager());
    }

    @Override
    public void onClose() {
        this.minecraft.setScreenAndShow(parent);
    }
}
