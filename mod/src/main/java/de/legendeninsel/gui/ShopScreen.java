package de.legendeninsel.gui;

import de.legendeninsel.LegendenInselClient;
import de.legendeninsel.core.ModConfig;
import de.legendeninsel.modules.CosmeticsModule;
import de.legendeninsel.modules.CosmeticsModule.Item;
import de.legendeninsel.modules.CosmeticsModule.Type;
import de.legendeninsel.util.Theme;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.gui.screen.Screen;
import net.minecraft.text.Text;
import net.minecraft.util.Util;
import net.minecraft.util.math.MathHelper;

import java.util.List;

/** Legenden-Shop: Effekte und Emotes mit Muenzen kaufen, anlegen und abspielen. */
public class ShopScreen extends Screen {
    private static final int CARD_H = 46;

    private final Screen parent;
    private Type tab;
    private double scroll;
    private String message = "";
    private int messageColor = Theme.MUTED;
    private long messageAt;
    private long openedAt;
    private int px, py, pw, ph, gx0, gy0, gx1, gy1;

    public ShopScreen(Screen parent, Type tab) {
        super(Text.literal("Legenden-Shop"));
        this.parent = parent;
        this.tab = tab;
    }

    @Override
    protected void init() {
        openedAt = Util.getMeasuringTimeMs();
    }

    private void layout() {
        pw = Math.min(this.width - 20, 480);
        ph = Math.min(this.height - 20, 300);
        px = (this.width - pw) / 2;
        py = (this.height - ph) / 2;
        gx0 = px + 12;
        gx1 = px + pw - 12;
        gy0 = py + 52;
        gy1 = py + ph - 30;
    }

    private CosmeticsModule shop() {
        return CosmeticsModule.get();
    }

    private int cols() {
        return pw >= 400 ? 2 : 1;
    }

    private int cardW() {
        return (gx1 - gx0 - (cols() - 1) * 8) / cols();
    }

    private double maxScroll() {
        int rows = (CosmeticsModule.of(tab).size() + cols() - 1) / cols();
        return Math.max(0, rows * (CARD_H + 6) - (gy1 - gy0));
    }

    private void say(String text, int color) {
        message = text;
        messageColor = color;
        messageAt = Util.getMeasuringTimeMs();
    }

    private static boolean in(double mx, double my, int x, int y, int w, int h) {
        return mx >= x && mx < x + w && my >= y && my < y + h;
    }

    private String buttonLabel(Item it) {
        CosmeticsModule s = shop();
        if (!s.owns(it.id)) return it.price + " Muenzen";
        if (it.type == Type.EMOTE) return "Abspielen";
        return s.equipped().equals(it.id) ? "Angelegt" : "Anlegen";
    }

    @Override
    public void render(DrawContext ctx, int mx, int my, float delta) {
        layout();
        CosmeticsModule s = shop();
        float k = MathHelper.clamp((Util.getMeasuringTimeMs() - openedAt) / 180f, 0f, 1f);
        ctx.fill(0, 0, this.width, this.height, Theme.withAlpha(0xFF050B14, 0.55f * k));
        scroll = MathHelper.clamp(scroll, 0, maxScroll());

        ctx.fill(px - 1, py - 1, px + pw + 1, py + ph + 1, Theme.withAlpha(Theme.GOLD, 0.6f));
        ctx.fill(px, py, px + pw, py + ph, 0xF00B1A2E);
        ctx.fillGradient(px, py, px + pw, py + 40, Theme.withAlpha(Theme.GOLD, 0.16f), 0x000B1A2E);
        ctx.drawTextWithShadow(this.textRenderer, "LEGENDEN-SHOP", px + 14, py + 12, Theme.GOLD);
        String coins = (s == null ? 0 : s.coins()) + " Muenzen";
        ctx.drawTextWithShadow(this.textRenderer, coins, px + pw - 14 - this.textRenderer.getWidth(coins), py + 12,
                Theme.GOLD);

        tabButton(ctx, "Effekte", Type.EFFECT, px + 14, mx, my);
        tabButton(ctx, "Emotes", Type.EMOTE, px + 84, mx, my);

        if (s == null) {
            ctx.drawCenteredTextWithShadow(this.textRenderer, "Kosmetik-Modul nicht geladen.", this.width / 2,
                    py + 90, Theme.CORAL);
        } else {
            ctx.enableScissor(gx0, gy0, gx1, gy1);
            List<Item> items = CosmeticsModule.of(tab);
            int cw = cardW();
            for (int i = 0; i < items.size(); i++) {
                int x = gx0 + (i % cols()) * (cw + 8);
                int y = gy0 + (i / cols()) * (CARD_H + 6) - (int) scroll;
                if (y + CARD_H < gy0 || y > gy1) continue;
                card(ctx, s, items.get(i), x, y, cw, mx, my);
            }
            ctx.disableScissor();
        }

        // Fusszeile
        long age = Util.getMeasuringTimeMs() - messageAt;
        if (!message.isEmpty() && age < 3500) {
            ctx.drawCenteredTextWithShadow(this.textRenderer, message, this.width / 2, py + ph - 22, messageColor);
        } else {
            ctx.drawCenteredTextWithShadow(this.textRenderer, "Muenzen verdienst du beim Spielen (5 pro Minute). "
                    + "Effekte sieht nur dein Bildschirm.", this.width / 2, py + ph - 22, Theme.MUTED);
        }
        boolean back = in(mx, my, px + pw - 74, py + ph - 24, 62, 16);
        ctx.fill(px + pw - 74, py + ph - 24, px + pw - 12, py + ph - 8, back ? 0xB0305A86 : 0x80305A86);
        ctx.drawCenteredTextWithShadow(this.textRenderer, "Zurueck", px + pw - 43, py + ph - 20, Theme.CREAM);
        super.render(ctx, mx, my, delta);
    }

    private void tabButton(DrawContext ctx, String label, Type t, int x, int mx, int my) {
        boolean sel = tab == t;
        boolean hov = in(mx, my, x, py + 30, 64, 16);
        ctx.fill(x, py + 30, x + 64, py + 46, sel ? Theme.withAlpha(Theme.GOLD, 0.35f) : hov ? 0x80305A86 : 0x60305A86);
        if (sel) ctx.fill(x, py + 45, x + 64, py + 47, Theme.GOLD);
        ctx.drawCenteredTextWithShadow(this.textRenderer, label, x + 32, py + 34, sel ? Theme.GOLD : Theme.CREAM);
    }

    private void card(DrawContext ctx, CosmeticsModule s, Item it, int x, int y, int w, int mx, int my) {
        boolean owned = s.owns(it.id);
        boolean on = s.equipped().equals(it.id);
        boolean hov = in(mx, my, x, y, w, CARD_H) && my >= gy0 && my < gy1;
        ctx.fill(x, y, x + w, y + CARD_H, hov ? 0xB01C3A5C : 0x80102640);
        if (on) Theme.outline(ctx, x, y, w, CARD_H, Theme.GOLD);
        // Farb-Kachel mit pulsierendem Glanz
        float pulse = 0.6f + 0.4f * (float) Math.sin(Util.getMeasuringTimeMs() / 400.0 + x);
        ctx.fill(x + 6, y + 6, x + 40, y + 40, Theme.withAlpha(it.color, owned ? 1f : 0.35f));
        ctx.fill(x + 6, y + 6, x + 40, y + 12, Theme.withAlpha(0xFFFFFFFF, 0.25f * pulse));
        ctx.drawCenteredTextWithShadow(this.textRenderer, it.name.substring(0, 1), x + 23, y + 19, 0xFF0B1A2E);
        ctx.drawTextWithShadow(this.textRenderer, it.name, x + 48, y + 7, Theme.CREAM);
        ctx.drawTextWithShadow(this.textRenderer, this.textRenderer.trimToWidth(it.desc, w - 58), x + 48, y + 18,
                Theme.MUTED);
        // Knopf
        String label = buttonLabel(it);
        boolean afford = owned || s.coins() >= it.price;
        int bw = Math.max(70, this.textRenderer.getWidth(label) + 14);
        int bx = x + w - bw - 6, by = y + CARD_H - 19;
        boolean bh = in(mx, my, bx, by, bw, 14);
        int bg = on ? 0xFF5A7A2E : owned ? 0xFF2E6A8A : afford ? 0xFF8A6A1E : 0xFF4A3A3A;
        ctx.fill(bx, by, bx + bw, by + 14, bh ? Theme.lerp(bg, 0xFFFFFFFF, 0.2f) : bg);
        ctx.drawCenteredTextWithShadow(this.textRenderer, label, bx + bw / 2, by + 3, Theme.CREAM);
    }

    @Override
    public boolean mouseClicked(double mx, double my, int button) {
        layout();
        if (in(mx, my, px + pw - 74, py + ph - 24, 62, 16)) {
            this.close();
            return true;
        }
        if (in(mx, my, px + 14, py + 30, 64, 16)) { tab = Type.EFFECT; scroll = 0; return true; }
        if (in(mx, my, px + 84, py + 30, 64, 16)) { tab = Type.EMOTE; scroll = 0; return true; }
        CosmeticsModule s = shop();
        if (s == null || my < gy0 || my >= gy1) return super.mouseClicked(mx, my, button);
        List<Item> items = CosmeticsModule.of(tab);
        int cw = cardW();
        for (int i = 0; i < items.size(); i++) {
            int x = gx0 + (i % cols()) * (cw + 8);
            int y = gy0 + (i / cols()) * (CARD_H + 6) - (int) scroll;
            if (!in(mx, my, x, y, cw, CARD_H)) continue;
            Item it = items.get(i);
            if (!s.owns(it.id)) {
                if (s.buy(it)) say(it.name + " gekauft!", 0xFF4ADE80);
                else say("Zu wenig Muenzen (" + (it.price - s.coins()) + " fehlen).", Theme.CORAL);
            } else if (it.type == Type.EMOTE) {
                s.playEmote(it.id);
                this.close();
            } else {
                s.equip(it.id);
                say(s.equipped().equals(it.id) ? it.name + " angelegt." : it.name + " abgelegt.", Theme.CREAM);
            }
            return true;
        }
        return super.mouseClicked(mx, my, button);
    }

    @Override
    public boolean mouseScrolled(double mx, double my, double amount) {
        scroll = MathHelper.clamp(scroll - amount * 18, 0, maxScroll());
        return true;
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
