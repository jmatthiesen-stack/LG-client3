package de.legendeninsel.gui;

import de.legendeninsel.LegendenInselClient;
import de.legendeninsel.core.ModConfig;
import de.legendeninsel.modules.FriendsModule;
import de.legendeninsel.util.Theme;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.gui.screen.Screen;
import net.minecraft.client.gui.widget.TextFieldWidget;
import net.minecraft.text.Text;
import net.minecraft.util.Util;
import net.minecraft.util.math.MathHelper;

import java.util.ArrayList;
import java.util.List;
import java.util.Set;

/** Freundesliste: Namen hinzufuegen, entfernen, sehen wer gerade auf deinem Server ist. */
public class FriendsScreen extends Screen {
    private static final int ROW = 20;

    private final Screen parent;
    private TextFieldWidget input;
    private double scrollL, scrollR;
    private String message = "";
    private int messageColor = Theme.MUTED;
    private long messageAt;
    private long openedAt;
    private int px, py, pw, ph, lx0, lx1, rx0, rx1, ly0, ly1;

    public FriendsScreen(Screen parent) {
        super(Text.literal("Freunde"));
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
        openedAt = Util.getMeasuringTimeMs();
        layout();
        String old = input == null ? "" : input.getText();
        input = new TextFieldWidget(this.textRenderer, lx0 + 6, py + 45, lx1 - lx0 - 90, 14, Text.literal("Name"));
        input.setDrawsBackground(false);
        input.setMaxLength(16);
        input.setText(old);
        this.addDrawableChild(input);
    }

    private FriendsModule mod() {
        return FriendsModule.get();
    }

    private void say(String text, int color) {
        message = text;
        messageColor = color;
        messageAt = Util.getMeasuringTimeMs();
    }

    private static boolean in(double mx, double my, int x, int y, int w, int h) {
        return mx >= x && mx < x + w && my >= y && my < y + h;
    }

    private List<String> others() {
        List<String> out = new ArrayList<>();
        FriendsModule m = mod();
        String self = this.client != null && this.client.getSession() != null
                ? this.client.getSession().getUsername() : "";
        for (String n : FriendsModule.onlinePlayers()) {
            if (!n.equalsIgnoreCase(self) && (m == null || !m.isFriendName(n))) out.add(n);
        }
        return out;
    }

    private double maxScroll(int rows) {
        return Math.max(0, rows * ROW - (ly1 - ly0));
    }

    @Override
    public void render(DrawContext ctx, int mx, int my, float delta) {
        layout();
        FriendsModule m = mod();
        float k = MathHelper.clamp((Util.getMeasuringTimeMs() - openedAt) / 180f, 0f, 1f);
        ctx.fill(0, 0, this.width, this.height, Theme.withAlpha(0xFF050B14, 0.55f * k));
        List<String> friends = m == null ? new ArrayList<>() : m.names();
        List<String> others = others();
        scrollL = MathHelper.clamp(scrollL, 0, maxScroll(friends.size()));
        scrollR = MathHelper.clamp(scrollR, 0, maxScroll(others.size()));

        ctx.fill(px - 1, py - 1, px + pw + 1, py + ph + 1, Theme.withAlpha(0xFF4ADE80, 0.6f));
        ctx.fill(px, py, px + pw, py + ph, 0xF00B1A2E);
        ctx.fillGradient(px, py, px + pw, py + 40, Theme.withAlpha(0xFF4ADE80, 0.16f), 0x000B1A2E);
        ctx.drawTextWithShadow(this.textRenderer, "FREUNDE", px + 14, py + 12, 0xFF4ADE80);
        String cnt = FriendsModule.onlinePlayers().isEmpty() ? "Nicht auf einem Server" : "Auf diesem Server";
        ctx.drawTextWithShadow(this.textRenderer, cnt, px + pw - 14 - this.textRenderer.getWidth(cnt), py + 12,
                Theme.MUTED);

        // Eingabe
        ctx.fill(lx0, py + 42, lx1 - 80, py + 62, 0x90070F1C);
        Theme.outline(ctx, lx0, py + 42, lx1 - lx0 - 80, 20, input.isFocused() ? 0xFF4ADE80 : 0x40FFFFFF);
        if (input.getText().isEmpty() && !input.isFocused()) {
            ctx.drawTextWithShadow(this.textRenderer, "Spielername ...", lx0 + 6, py + 48, Theme.MUTED);
        }
        boolean ah = in(mx, my, lx1 - 74, py + 42, 74, 20);
        ctx.fill(lx1 - 74, py + 42, lx1, py + 62, ah ? 0xFF3FAE6A : 0xFF2E8A55);
        ctx.drawCenteredTextWithShadow(this.textRenderer, "Hinzufuegen", lx1 - 37, py + 48, Theme.CREAM);

        // Spalten
        ctx.drawTextWithShadow(this.textRenderer, "Meine Freunde (" + friends.size() + ")", lx0, py + 66 - 3, Theme.GOLD);
        ctx.drawTextWithShadow(this.textRenderer, "Auf dem Server (" + others.size() + ")", rx0, py + 66 - 3,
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
            ctx.drawTextWithShadow(this.textRenderer, friends.get(i), lx0 + 18, y + 5, on ? Theme.CREAM : Theme.MUTED);
            boolean xh = in(mx, my, lx1 - 18, y + 2, 14, 14);
            ctx.fill(lx1 - 18, y + 2, lx1 - 4, y + 16, xh ? 0xFFCC4444 : 0x80803A3A);
            ctx.drawCenteredTextWithShadow(this.textRenderer, "x", lx1 - 11, y + 5, Theme.CREAM);
        }
        ctx.disableScissor();
        if (friends.isEmpty()) {
            ctx.drawTextWithShadow(this.textRenderer, "Noch keine Freunde.", lx0 + 4, ly0 + 12, Theme.MUTED);
        }

        ctx.enableScissor(rx0, ly0 + 6, rx1, ly1);
        for (int i = 0; i < others.size(); i++) {
            int y = ly0 + 6 + i * ROW - (int) scrollR;
            if (y + ROW < ly0 || y > ly1) continue;
            ctx.fill(rx0, y, rx1, y + ROW - 2, 0x80102640);
            ctx.drawTextWithShadow(this.textRenderer, others.get(i), rx0 + 6, y + 5, Theme.CREAM);
            boolean ph2 = in(mx, my, rx1 - 18, y + 2, 14, 14);
            ctx.fill(rx1 - 18, y + 2, rx1 - 4, y + 16, ph2 ? 0xFF3FAE6A : 0xFF2E8A55);
            ctx.drawCenteredTextWithShadow(this.textRenderer, "+", rx1 - 11, y + 5, Theme.CREAM);
        }
        ctx.disableScissor();
        if (others.isEmpty()) {
            ctx.drawTextWithShadow(this.textRenderer, FriendsModule.onlinePlayers().isEmpty()
                    ? "Tritt einem Server bei." : "Sonst ist niemand da.", rx0 + 4, ly0 + 12, Theme.MUTED);
        }

        long age = Util.getMeasuringTimeMs() - messageAt;
        if (!message.isEmpty() && age < 3500) {
            ctx.drawTextWithShadow(this.textRenderer, message, px + 14, py + ph - 20, messageColor);
        }
        boolean back = in(mx, my, px + pw - 74, py + ph - 24, 62, 16);
        ctx.fill(px + pw - 74, py + ph - 24, px + pw - 12, py + ph - 8, back ? 0xB0305A86 : 0x80305A86);
        ctx.drawCenteredTextWithShadow(this.textRenderer, "Zurueck", px + pw - 43, py + ph - 20, Theme.CREAM);
        super.render(ctx, mx, my, delta);
    }

    private void addTyped() {
        FriendsModule m = mod();
        if (m == null) return;
        String n = input.getText().trim();
        if (m.isFriendName(n)) say(n + " ist schon dein Freund.", Theme.GOLD);
        else if (m.addFriend(n)) {
            say(n + " hinzugefuegt.", 0xFF4ADE80);
            input.setText("");
        } else say("Ungueltiger Name (1-16 Zeichen: Buchstaben, Zahlen, _).", Theme.CORAL);
    }

    @Override
    public boolean mouseClicked(double mx, double my, int button) {
        layout();
        FriendsModule m = mod();
        if (in(mx, my, px + pw - 74, py + ph - 24, 62, 16)) { this.close(); return true; }
        if (in(mx, my, lx1 - 74, py + 42, 74, 20)) { addTyped(); return true; }
        if (m != null && my >= ly0 + 6 && my < ly1) {
            List<String> friends = m.names();
            int i = (int) ((my - ly0 - 6 + scrollL) / ROW);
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
        return super.mouseClicked(mx, my, button);
    }

    @Override
    public boolean mouseScrolled(double mx, double my, double amount) {
        if (mx < rx0 - 6) scrollL = MathHelper.clamp(scrollL - amount * 18, 0, maxScroll(mod().names().size()));
        else scrollR = MathHelper.clamp(scrollR - amount * 18, 0, maxScroll(others().size()));
        return true;
    }

    @Override
    public boolean keyPressed(int keyCode, int scanCode, int modifiers) {
        if (input.isFocused() && (keyCode == 257 || keyCode == 335)) {   // Enter
            addTyped();
            return true;
        }
        return super.keyPressed(keyCode, scanCode, modifiers);
    }

    @Override
    public boolean shouldPause() {
        return false;
    }

    @Override
    public void removed() {
        ModConfig.save(LegendenInselClient.getModuleManager());
    }

    @Override
    public void close() {
        this.client.setScreen(parent);
    }
}
