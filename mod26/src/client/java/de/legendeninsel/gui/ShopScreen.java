package de.legendeninsel.gui;

import de.legendeninsel.LegendenInselClient;
import de.legendeninsel.core.ModConfig;
import de.legendeninsel.modules.Bundles;
import de.legendeninsel.modules.CosmeticsModule;
import de.legendeninsel.modules.CosmeticsModule.Item;
import de.legendeninsel.modules.CosmeticsModule.Type;
import de.legendeninsel.util.MenuStyle;
import de.legendeninsel.util.Theme;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.gui.screens.inventory.InventoryScreen;
import net.minecraft.client.input.MouseButtonEvent;
import net.minecraft.network.chat.Component;
import net.minecraft.util.Mth;
import net.minecraft.util.Util;

import java.util.List;

/** Kosmetik-Menue: Effekte anlegen, Emotes abspielen, 3D-Teile tragen - alles kostenlos, mit Vorschau-Symbolen. */
public class ShopScreen extends Screen {
    /** Mausposition aus dem letzten Zeichnen (GUI-Koordinaten) - zuverlaessiger als die Klick-Koordinaten. */
    private double lastMx, lastMy;
    private static final int CARD_H = 54;
    private static final int GAP = 10;
    private static final int PV = 124;   // Breite der Spieler-Vorschau

    private final Screen parent;
    private Type tab;
    private boolean bundles;
    private double scroll;
    private String message = "";
    private int messageColor = Theme.MUTED;
    private long messageAt;
    private long openedAt;
    private int px, py, pw, ph, gx0, gy0, gx1, gy1;

    public ShopScreen(Screen parent, Type tab) {
        super(Component.literal("Legenden-Kosmetik"));
        this.parent = parent;
        this.tab = tab;
    }

    @Override
    protected void init() {
        openedAt = Util.getMillis();
    }

    private void layout() {
        pw = Math.min(this.width - 20, 640);
        ph = Math.min(this.height - 20, 340);
        px = (this.width - pw) / 2;
        py = (this.height - ph) / 2;
        gx0 = px + 12;
        gx1 = px + pw - 12 - (preview() ? PV + 10 : 0);
        gy0 = py + 52;
        gy1 = py + ph - 56;
    }

    private CosmeticsModule shop() {
        return CosmeticsModule.get();
    }

    private boolean preview() {
        return pw >= 520;
    }

    private int cols() {
        return gx1 - gx0 >= 400 ? 2 : 1;
    }

    private int cardW() {
        return (gx1 - gx0 - (cols() - 1) * GAP) / cols();
    }

    private double maxScroll() {
        int rows = ((bundles ? Bundles.ALL.size() : CosmeticsModule.of(tab).size()) + cols() - 1) / cols();
        return Math.max(0, rows * (CARD_H + GAP) - (gy1 - gy0));
    }

    private void say(String text, int color) {
        message = text;
        messageColor = color;
        messageAt = Util.getMillis();
    }

    private static boolean in(double mx, double my, int x, int y, int w, int h) {
        return mx >= x && mx < x + w && my >= y && my < y + h;
    }

    private String trim(String t, int w) {
        if (this.font.width(t) <= w) return t;
        while (t.length() > 1 && this.font.width(t + "...") > w) t = t.substring(0, t.length() - 1);
        return t + "...";
    }

    private void txt(GuiGraphicsExtractor c, String t, int x, int y, int col) {
        c.text(this.font, t, x, y, col, true);
    }

    @Override
    public void extractRenderState(GuiGraphicsExtractor ctx, int mx, int my, float delta) {
        lastMx = mx;
        lastMy = my;
        layout();
        CosmeticsModule s = shop();
        float k = Mth.clamp((Util.getMillis() - openedAt) / 180f, 0f, 1f);
        ctx.fill(0, 0, this.width, this.height, Theme.withAlpha(0xFF050B14, 0.55f * k * MenuStyle.a()));
        scroll = Mth.clamp(scroll, 0, maxScroll());

        ctx.fill(px - 1, py - 1, px + pw + 1, py + ph + 1, Theme.withAlpha(Theme.GOLD, 0.6f));
        ctx.fill(px, py, px + pw, py + ph, MenuStyle.f(0xF00B1A2E));
        ctx.fillGradient(px, py, px + pw, py + 40, Theme.withAlpha(Theme.GOLD, 0.16f), 0x000B1A2E);
        txt(ctx, "LEGENDEN-KOSMETIK", px + 14, py + 12, Theme.GOLD);
        drawGlass(ctx, mx, my);

        tabButton(ctx, "Effekte", Type.EFFECT, px + 14, mx, my);
        tabButton(ctx, "Emotes", Type.EMOTE, px + 84, mx, my);
        tabButton(ctx, "3D", Type.MODEL, px + 154, mx, my);
        bundleTabButton(ctx, px + 224, mx, my);

        if (s == null) {
            ctx.centeredText(this.font, "Kosmetik-Modul nicht geladen.", this.width / 2, py + 90, Theme.CORAL);
        } else {
            ctx.enableScissor(gx0, gy0, gx1, gy1);
            int cw = cardW();
            if (bundles) {
                for (int i = 0; i < Bundles.ALL.size(); i++) {
                    int x = gx0 + (i % cols()) * (cw + GAP);
                    int y = gy0 + (i / cols()) * (CARD_H + GAP) - (int) scroll;
                    if (y + CARD_H < gy0 || y > gy1) continue;
                    bundleCard(ctx, s, Bundles.ALL.get(i), x, y, cw, mx, my, i);
                }
            } else {
                List<Item> items = CosmeticsModule.of(tab);
                for (int i = 0; i < items.size(); i++) {
                    int x = gx0 + (i % cols()) * (cw + GAP);
                    int y = gy0 + (i / cols()) * (CARD_H + GAP) - (int) scroll;
                    if (y + CARD_H < gy0 || y > gy1) continue;
                    card(ctx, s, items.get(i), x, y, cw, mx, my, i);
                }
            }
            ctx.disableScissor();
        }

        if (preview()) drawPreview(ctx, mx, my);

        if (s != null) {
            drawSlider(ctx, s.heightSetting(), "Hoehe", 0, mx, my);
            drawSlider(ctx, s.scaleSetting(), "Groesse (3D)", 1, mx, my);
        }

        long age = Util.getMillis() - messageAt;
        String foot;
        int footCol;
        if (!message.isEmpty() && age < 3500) {
            foot = message;
            footCol = messageColor;
        } else {
            foot = de.legendeninsel.net.CosmeticSync.serverSupported()
                    ? "Der Server verteilt deine Auswahl: alle Spieler mit dem Client sehen sie."
                    : "Dieser Server hat das Legenden-Plugin nicht: nur du siehst deine Kosmetik.";
            footCol = Theme.MUTED;
        }
        ctx.centeredText(this.font, trim(foot, pw - 100), px + (pw - 70) / 2, py + ph - 22, footCol);
        boolean back = in(mx, my, px + pw - 74, py + ph - 24, 62, 16);
        ctx.fill(px + pw - 74, py + ph - 24, px + pw - 12, py + ph - 8, back ? 0xB0305A86 : 0x80305A86);
        ctx.centeredText(this.font, "Zurueck", px + pw - 43, py + ph - 20, Theme.CREAM);
        super.extractRenderState(ctx, mx, my, delta);
    }

    /** Live-Vorschau: dein Spieler mit allem, was du gerade traegst - dreht sich zur Maus. */
    private void drawPreview(GuiGraphicsExtractor ctx, int mx, int my) {
        int x0 = px + pw - 12 - PV, x1 = px + pw - 12;
        ctx.fill(x0, gy0, x1, gy1, MenuStyle.f(0x80102640));
        Theme.outline(ctx, x0, gy0, PV, gy1 - gy0, Theme.withAlpha(Theme.GOLD, 0.35f));
        txt(ctx, "Vorschau", x0 + 6, gy0 + 5, Theme.MUTED);
        var pl = this.minecraft == null ? null : this.minecraft.player;
        if (pl == null) {
            ctx.centeredText(this.font, "Nur im Spiel", (x0 + x1) / 2, (gy0 + gy1) / 2, Theme.MUTED);
            return;
        }
        int scale = (int) Math.min((gy1 - gy0 - 20) / 2.6, PV / 2.0);
        try {
            InventoryScreen.extractEntityInInventoryFollowsMouse(ctx, x0 + 2, gy0 + 16, x1 - 2, gy1 - 2,
                    scale, 0.0625f, (float) mx, (float) my, pl);
        } catch (Throwable ignored) {
            // Vorschau ist nur Zugabe
        }
    }

    private boolean glass;

    private int glassX() { return px + pw - 14 - 88; }

    private void drawGlass(GuiGraphicsExtractor ctx, int mx, int my) {
        int x = glassX(), w = 88, ty = py + 23;
        txt(ctx, "Glas " + MenuStyle.percent() + " %", x, py + 10, Theme.CREAM);
        ctx.fill(x, ty, x + w, ty + 4, 0x80305A86);
        float f = (MenuStyle.percent() - MenuStyle.MIN) / (float) (MenuStyle.MAX - MenuStyle.MIN);
        int kx = x + Math.round(f * w);
        ctx.fill(x, ty, kx, ty + 4, Theme.GOLD);
        boolean hov = glass || in(mx, my, x - 4, ty - 5, w + 8, 14);
        ctx.fill(kx - 3, ty - 3, kx + 3, ty + 7, hov ? Theme.CREAM : Theme.GOLD);
    }

    private void setGlass(double mx) {
        double f = Mth.clamp((mx - glassX()) / 88.0, 0, 1);
        MenuStyle.set((int) Math.round(MenuStyle.MIN + f * (MenuStyle.MAX - MenuStyle.MIN)));
    }

    private int sliderX(int idx) { int w = (pw - 28 - 16) / 2; return px + 14 + idx * (w + 16); }
    private int sliderW() { return (pw - 28 - 16) / 2; }
    private int sliderY() { return py + ph - 50; }

    private void drawSlider(GuiGraphicsExtractor ctx, de.legendeninsel.core.Setting st, String label, int idx, int mx, int my) {
        int x = sliderX(idx), w = sliderW(), y = sliderY();
        int v = st.asInt();
        String val = (st.min() < 0 && v > 0 ? "+" : "") + v + (idx == 0 ? " cm" : " %");
        txt(ctx, label + ": " + val, x, y, Theme.CREAM);
        int ty = y + 13;
        ctx.fill(x, ty, x + w, ty + 4, 0x80305A86);
        float f = (v - st.min()) / (float) (st.max() - st.min());
        int kx = x + Math.round(f * w);
        ctx.fill(x, ty, kx, ty + 4, Theme.GOLD);
        boolean hov = in(mx, my, x - 4, ty - 5, w + 8, 14) || slider == idx;
        ctx.fill(kx - 3, ty - 3, kx + 3, ty + 7, hov ? Theme.CREAM : Theme.GOLD);
    }

    private void setSlider(int idx, double mx) {
        var s = shop();
        if (s == null) return;
        var st = idx == 0 ? s.heightSetting() : s.scaleSetting();
        double f = Mth.clamp((mx - sliderX(idx)) / sliderW(), 0, 1);
        st.set((int) Math.round(st.min() + f * (st.max() - st.min())));
    }

    private int slider = -1;

    @Override
    public boolean mouseDragged(MouseButtonEvent ev, double dx, double dy) {
        if (glass) { setGlass(lastMx); return true; }
        if (slider >= 0) { setSlider(slider, lastMx); return true; }
        return super.mouseDragged(ev, dx, dy);
    }

    @Override
    public boolean mouseReleased(MouseButtonEvent ev) {
        if (glass) { glass = false; MenuStyle.save(); return true; }
        if (slider >= 0) { slider = -1; var s = shop(); if (s != null) de.legendeninsel.core.ModConfig.save(de.legendeninsel.LegendenInselClient.getModuleManager()); return true; }
        return super.mouseReleased(ev);
    }

    private void tabButton(GuiGraphicsExtractor ctx, String label, Type t, int x, int mx, int my) {
        boolean sel = tab == t && !bundles;
        boolean hov = in(mx, my, x, py + 30, 64, 16);
        ctx.fill(x, py + 30, x + 64, py + 46, sel ? Theme.withAlpha(Theme.GOLD, 0.35f) : hov ? 0x80305A86 : 0x60305A86);
        if (sel) ctx.fill(x, py + 45, x + 64, py + 47, Theme.GOLD);
        ctx.centeredText(this.font, label, x + 32, py + 34, sel ? Theme.GOLD : Theme.CREAM);
    }

    private void bundleTabButton(GuiGraphicsExtractor ctx, int x, int mx, int my) {
        boolean hov = in(mx, my, x, py + 30, 64, 16);
        ctx.fill(x, py + 30, x + 64, py + 46, bundles ? Theme.withAlpha(Theme.GOLD, 0.35f) : hov ? 0x80305A86 : 0x60305A86);
        if (bundles) ctx.fill(x, py + 45, x + 64, py + 47, Theme.GOLD);
        ctx.centeredText(this.font, "Bundles", x + 32, py + 34, bundles ? Theme.GOLD : Theme.CREAM);
    }

    private static boolean wearsAll(CosmeticsModule s, Bundles.Bundle b) {
        for (String id : b.items) if (CosmeticsModule.find(id) != null && !s.isEquipped(id)) return false;
        return true;
    }

    private static String itemNames(Bundles.Bundle b) {
        StringBuilder sb = new StringBuilder();
        for (String id : b.items) {
            Item it = CosmeticsModule.find(id);
            if (it == null) continue;
            if (sb.length() > 0) sb.append(", ");
            sb.append(it.name.replace(" [Plus]", "").replace(" (animiert)", "").replace(" (3D)", ""));
        }
        return sb.toString();
    }

    private void bundleCard(GuiGraphicsExtractor ctx, CosmeticsModule s, Bundles.Bundle b, int x, int y, int w,
                            int mx, int my, int index) {
        boolean on = wearsAll(s, b);
        boolean hov = in(mx, my, x, y, w, CARD_H) && my >= gy0 && my < gy1;
        ctx.fill(x, y, x + w, y + CARD_H, MenuStyle.f(hov ? 0xB01C3A5C : 0x80102640));
        if (on) Theme.outline(ctx, x, y, w, CARD_H, Theme.GOLD);
        ctx.fillGradient(x + 5, y + 5, x + 45, y + 45, Theme.withAlpha(b.color, 0.7f), 0xFF0B1A2E);
        Theme.outline(ctx, x + 5, y + 5, 40, 40, Theme.withAlpha(b.color, 0.95f));
        ctx.centeredText(this.font, String.valueOf(b.items.length), x + 25, y + 21, Theme.CREAM);
        txt(ctx, trim(b.name + (b.creator.isEmpty() ? "" : "  von " + b.creator), w - 62), x + 52, y + 7, Theme.CREAM);
        txt(ctx, trim(itemNames(b), w - 62), x + 52, y + 18, Theme.MUTED);
        String label = on ? "Ablegen" : "Alle anlegen";
        int bw = Math.max(70, this.font.width(label) + 14);
        int bx = x + w - bw - 6, by = y + CARD_H - 19;
        boolean bh = in(mx, my, bx, by, bw, 14);
        int bg = on ? 0xFF5A7A2E : 0xFF2E6A8A;
        ctx.fill(bx, by, bx + bw, by + 14, bh ? Theme.lerp(bg, 0xFFFFFFFF, 0.2f) : bg);
        ctx.centeredText(this.font, label, bx + bw / 2, by + 3, Theme.CREAM);
    }

    private void card(GuiGraphicsExtractor ctx, CosmeticsModule s, Item it, int x, int y, int w, int mx, int my,
                      int index) {
        boolean on = s.isEquipped(it.id);
        boolean hov = in(mx, my, x, y, w, CARD_H) && my >= gy0 && my < gy1;
        ctx.fill(x, y, x + w, y + CARD_H, MenuStyle.f(hov ? 0xB01C3A5C : 0x80102640));
        if (on) Theme.outline(ctx, x, y, w, CARD_H, Theme.GOLD);
        // Vorschau-Kachel: Farbverlauf, Symbol, das sanft schwebt, und ein Glanz
        long now = Util.getMillis();
        int bob = Math.round((float) Math.sin(now / 350.0 + index) * (hov ? 2.5f : 1f));
        ctx.fillGradient(x + 5, y + 5, x + 45, y + 45, Theme.withAlpha(it.color, 0.55f), 0xFF0B1A2E);
        Theme.outline(ctx, x + 5, y + 5, 40, 40, Theme.withAlpha(it.color, 0.9f));
        if (CosmeticIcons.has(it.id)) {
            CosmeticIcons.draw(ctx, it.id, x + 9, y + 9 + bob, 32, it.color);
        } else {
            ctx.centeredText(this.font, it.name.substring(0, 1), x + 25, y + 21, Theme.CREAM);
        }
        float tw = 0.5f + 0.5f * (float) Math.sin(now / 300.0 + index * 1.7);
        int sx = x + 8 + (int) ((now / 60 + index * 7) % 34);
        ctx.fill(sx, y + 7, sx + 1, y + 9, Theme.withAlpha(0xFFFFFFFF, 0.5f * tw));
        txt(ctx, it.name, x + 52, y + 7, Theme.CREAM);
        txt(ctx, trim(it.desc, w - 62), x + 52, y + 18, Theme.MUTED);
        String label = it.type == Type.EMOTE ? "Abspielen" : on ? "Angelegt" : "Anlegen";
        int bw = Math.max(70, this.font.width(label) + 14);
        int bx = x + w - bw - 6, by = y + CARD_H - 19;
        boolean bh = in(mx, my, bx, by, bw, 14);
        int bg = on ? 0xFF5A7A2E : 0xFF2E6A8A;
        ctx.fill(bx, by, bx + bw, by + 14, bh ? Theme.lerp(bg, 0xFFFFFFFF, 0.2f) : bg);
        ctx.centeredText(this.font, label, bx + bw / 2, by + 3, Theme.CREAM);
    }

    @Override
    public boolean mouseClicked(MouseButtonEvent ev, boolean dbl) {
        layout();
        double mx = lastMx, my = lastMy;
        if (in(mx, my, px + pw - 74, py + ph - 24, 62, 16)) {
            this.onClose();
            return true;
        }
        if (in(mx, my, px + 14, py + 30, 64, 16)) { tab = Type.EFFECT; bundles = false; scroll = 0; return true; }
        if (in(mx, my, px + 84, py + 30, 64, 16)) { tab = Type.EMOTE; bundles = false; scroll = 0; return true; }
        if (in(mx, my, px + 154, py + 30, 64, 16)) { tab = Type.MODEL; bundles = false; scroll = 0; return true; }
        if (in(mx, my, px + 224, py + 30, 64, 16)) { bundles = true; scroll = 0; return true; }
        if (in(mx, my, glassX() - 4, py + 18, 96, 14)) { glass = true; setGlass(mx); return true; }
        for (int i = 0; i < 2; i++) {
            if (in(mx, my, sliderX(i) - 4, sliderY() + 8, sliderW() + 8, 14)) { slider = i; setSlider(i, mx); return true; }
        }
        CosmeticsModule s = shop();
        if (s == null || my < gy0 || my >= gy1) return super.mouseClicked(ev, dbl);
        if (bundles) {
            int bcw = cardW();
            for (int i = 0; i < Bundles.ALL.size(); i++) {
                int x = gx0 + (i % cols()) * (bcw + GAP);
                int y = gy0 + (i / cols()) * (CARD_H + GAP) - (int) scroll;
                if (!in(mx, my, x, y, bcw, CARD_H)) continue;
                Bundles.Bundle b = Bundles.ALL.get(i);
                boolean off = wearsAll(s, b);
                int changed = 0;
                for (String id : b.items) {
                    if (CosmeticsModule.find(id) == null) continue;
                    if (off == s.isEquipped(id)) { s.equip(id); changed++; }   // ablegen: nur Getragenes, anlegen: nur Fehlendes
                }
                say(off ? b.name + " abgelegt." : b.name + " angelegt (" + changed + " Teile).", Theme.CREAM);
                return true;
            }
            return super.mouseClicked(ev, dbl);
        }
        List<Item> items = CosmeticsModule.of(tab);
        int cw = cardW();
        for (int i = 0; i < items.size(); i++) {
            int x = gx0 + (i % cols()) * (cw + GAP);
            int y = gy0 + (i / cols()) * (CARD_H + GAP) - (int) scroll;
            if (!in(mx, my, x, y, cw, CARD_H)) continue;
            Item it = items.get(i);
            if (it.type == Type.EMOTE) {
                s.playEmote(it.id);
                this.onClose();
            } else {
                s.equip(it.id);
                say(s.isEquipped(it.id) ? it.name + " angelegt." : it.name + " abgelegt.", Theme.CREAM);
            }
            return true;
        }
        return super.mouseClicked(ev, dbl);
    }

    @Override
    public boolean mouseScrolled(double mx, double my, double sx, double sy) {
        scroll = Mth.clamp(scroll - sy * 18, 0, maxScroll());
        return true;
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
