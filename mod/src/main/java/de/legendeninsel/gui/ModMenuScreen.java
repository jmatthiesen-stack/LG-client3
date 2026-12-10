package de.legendeninsel.gui;

import de.legendeninsel.LegendenInselClient;
import de.legendeninsel.core.Category;
import de.legendeninsel.core.ModConfig;
import de.legendeninsel.core.Module;
import de.legendeninsel.core.Setting;
import de.legendeninsel.util.Theme;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.gui.screen.Screen;
import net.minecraft.client.gui.widget.TextFieldWidget;
import net.minecraft.text.Text;
import net.minecraft.util.Util;
import net.minecraft.util.math.MathHelper;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/** Das Legenden-Menue: Kategorien, Suche, Modul-Karten mit Schaltern und Einstellungsseiten. */
public class ModMenuScreen extends Screen {
    private static final int ROW_H = 30;
    private static final int SET_H = 24;
    private static final int SIDEBAR = 108;

    private final Screen parent;
    private Category selected = null;   // null = alle
    private Module open = null;         // Einstellungsseite
    private TextFieldWidget search;
    private double scroll;
    private long openedAt;
    private Setting dragging;
    private int dragX0, dragX1;
    private final Map<Object, Float> anim = new HashMap<>();
    private long lastFrame;

    // Layout (pro Frame berechnet)
    private int px, py, pw, ph, cx0, cy0, cx1, cy1;

    public ModMenuScreen(Screen parent) {
        super(Text.literal("Legenden Insel - Mod-Menue"));
        this.parent = parent;
    }

    @Override
    protected void init() {
        openedAt = Util.getMeasuringTimeMs();
        layout();
        String old = search == null ? "" : search.getText();
        search = new TextFieldWidget(this.textRenderer, cx0 + 6, py + 14, cx1 - cx0 - 12, 14, Text.literal("Suche"));
        search.setDrawsBackground(false);
        search.setMaxLength(24);
        search.setText(old);
        search.setChangedListener(s -> scroll = 0);
        this.addDrawableChild(search);
    }

    private void layout() {
        pw = Math.min(this.width - 20, 540);
        ph = Math.min(this.height - 20, 320);
        px = (this.width - pw) / 2;
        py = (this.height - ph) / 2;
        cx0 = px + SIDEBAR + 8;
        cx1 = px + pw - 10;
        cy0 = py + 40;
        cy1 = py + ph - 12;
    }

    private float anim(Object key, float target, float speed) {
        float v = anim.getOrDefault(key, target);
        v += (target - v) * Math.min(1f, speed);
        if (Math.abs(target - v) < 0.002f) v = target;
        anim.put(key, v);
        return v;
    }

    private List<Module> visible() {
        String q = search == null ? "" : search.getText().trim().toLowerCase(Locale.ROOT);
        List<Module> list = new ArrayList<>();
        for (Module m : LegendenInselClient.getModuleManager().getModules()) {
            if (selected != null && m.getCategory() != selected) continue;
            if (!q.isEmpty() && !(m.getName() + " " + m.getDescription()).toLowerCase(Locale.ROOT).contains(q)) {
                continue;
            }
            list.add(m);
        }
        return list;
    }

    private int contentHeight() {
        if (open != null) return (open.getSettings().size() + (open.isToggleable() ? 1 : 0)) * SET_H;
        return visible().size() * ROW_H;
    }

    private double maxScroll() {
        return Math.max(0, contentHeight() - (cy1 - cy0));
    }

    // ------------------------------------------------------------------ Zeichnen
    @Override
    public void render(DrawContext ctx, int mouseX, int mouseY, float delta) {
        layout();
        long now = Util.getMeasuringTimeMs();
        float k = MathHelper.clamp((now - openedAt) / 180f, 0f, 1f);
        float ease = 1f - (1f - k) * (1f - k) * (1f - k);
        float dt = Math.min(0.1f, (now - lastFrame) / 1000f);
        lastFrame = now;
        float speed = Math.min(1f, dt * 14f);

        ctx.fill(0, 0, this.width, this.height, Theme.withAlpha(0xFF050B14, 0.55f * ease));
        scroll = MathHelper.clamp(scroll, 0, maxScroll());
        search.visible = open == null;
        search.setX(cx0 + 6);
        search.setY(py + 14);

        ctx.getMatrices().push();
        ctx.getMatrices().translate(0, (1f - ease) * 14f, 0);

        // Fenster
        ctx.fill(px - 1, py - 1, px + pw + 1, py + ph + 1, Theme.withAlpha(Theme.accent, 0.55f));
        ctx.fill(px, py, px + pw, py + ph, 0xF00B1A2E);
        ctx.fillGradient(px, py, px + pw, py + 34, Theme.withAlpha(Theme.accent, 0.16f), 0x000B1A2E);
        ctx.fill(px, py, px + SIDEBAR, py + ph, 0x80070F1C);

        // Seitenleiste
        ctx.drawTextWithShadow(this.textRenderer, "LEGENDEN", px + 12, py + 10, Theme.GOLD);
        ctx.drawTextWithShadow(this.textRenderer, "INSEL", px + 12, py + 21, Theme.accent);
        drawCategory(ctx, "Alle", null, 0, mouseX, mouseY, speed);
        Category[] cats = Category.values();
        for (int i = 0; i < cats.length; i++) drawCategory(ctx, cats[i].displayName, cats[i], i + 1, mouseX, mouseY, speed);
        button(ctx, "Freunde", px + 10, py + ph - 94, SIDEBAR - 20, 18, mouseX, mouseY, speed);
        button(ctx, "Kosmetik", px + 10, py + ph - 74, SIDEBAR - 20, 18, mouseX, mouseY, speed);
        button(ctx, "HUD-Editor", px + 10, py + ph - 52, SIDEBAR - 20, 18, mouseX, mouseY, speed);
        button(ctx, "Schliessen", px + 10, py + ph - 30, SIDEBAR - 20, 18, mouseX, mouseY, speed);

        // Kopfzeile rechts
        if (open == null) {
            ctx.fill(cx0, py + 10, cx1, py + 30, 0x90070F1C);
            Theme.outline(ctx, cx0, py + 10, cx1 - cx0, 20, search.isFocused() ? Theme.accent : 0x40FFFFFF);
            if (search.getText().isEmpty() && !search.isFocused()) {
                ctx.drawTextWithShadow(this.textRenderer, "Module suchen ...", cx0 + 6, py + 16, Theme.MUTED);
            }
        } else {
            boolean hb = inRect(mouseX, mouseY, cx0, py + 10, 60, 20);
            ctx.fill(cx0, py + 10, cx0 + 60, py + 30, hb ? 0xA02A4A6E : 0x90070F1C);
            ctx.drawCenteredTextWithShadow(this.textRenderer, "< Zurueck", cx0 + 30, py + 16, Theme.CREAM);
            ctx.drawTextWithShadow(this.textRenderer, open.getName(), cx0 + 70, py + 12, Theme.GOLD);
            ctx.drawTextWithShadow(this.textRenderer, open.getDescription(), cx0 + 70, py + 22, Theme.MUTED);
        }

        // Inhalt mit Beschnitt
        ctx.enableScissor(cx0, cy0, cx1, cy1);
        if (open == null) drawModules(ctx, mouseX, mouseY, speed);
        else drawSettings(ctx, mouseX, mouseY, speed);
        ctx.disableScissor();

        // Rollbalken
        double ms = maxScroll();
        if (ms > 0) {
            int trackH = cy1 - cy0;
            int barH = Math.max(14, (int) (trackH * (trackH / (double) contentHeight())));
            int barY = cy0 + (int) ((trackH - barH) * (scroll / ms));
            ctx.fill(cx1 + 3, barY, cx1 + 5, barY + barH, Theme.withAlpha(Theme.accent, 0.7f));
        }
        if (open == null && visible().isEmpty()) {
            ctx.drawCenteredTextWithShadow(this.textRenderer, "Keine Module gefunden.", (cx0 + cx1) / 2,
                    cy0 + 30, Theme.MUTED);
        }

        super.render(ctx, mouseX, mouseY, delta);
        ctx.getMatrices().pop();
    }

    private void drawCategory(DrawContext ctx, String label, Category cat, int index, int mx, int my, float speed) {
        int y = py + 36 + index * 19;
        boolean sel = cat == selected && open == null;
        boolean hov = inRect(mx, my, px + 6, y, SIDEBAR - 12, 17);
        float a = anim("cat" + index, sel ? 1f : hov ? 0.5f : 0f, speed);
        ctx.fill(px + 6, y, px + SIDEBAR - 6, y + 17, Theme.withAlpha(Theme.accent, 0.22f * a));
        ctx.fill(px + 6, y, px + 8, y + 17, Theme.withAlpha(Theme.GOLD, a));
        int count = 0;
        for (Module m : LegendenInselClient.getModuleManager().getModules()) {
            if (cat == null || m.getCategory() == cat) count++;
        }
        ctx.drawTextWithShadow(this.textRenderer, label, px + 14, y + 5, Theme.lerp(Theme.MUTED, Theme.CREAM, a));
        String c = String.valueOf(count);
        ctx.drawTextWithShadow(this.textRenderer, c, px + SIDEBAR - 12 - this.textRenderer.getWidth(c), y + 5,
                Theme.MUTED);
    }

    private void button(DrawContext ctx, String label, int x, int y, int w, int h, int mx, int my, float speed) {
        boolean hov = inRect(mx, my, x, y, w, h);
        float a = anim("btn" + label, hov ? 1f : 0f, speed);
        ctx.fill(x, y, x + w, y + h, Theme.lerp(0xA0112A44, Theme.withAlpha(Theme.accent, 0.45f), a));
        Theme.outline(ctx, x, y, w, h, Theme.withAlpha(Theme.accent, 0.4f + 0.5f * a));
        ctx.drawCenteredTextWithShadow(this.textRenderer, label, x + w / 2, y + (h - 8) / 2, Theme.CREAM);
    }

    private void drawSwitch(DrawContext ctx, int x, int y, float on) {
        ctx.fill(x, y, x + 26, y + 12, Theme.lerp(0xFF2A3A52, Theme.accent, on));
        int kx = x + 2 + Math.round(on * 14);
        ctx.fill(kx, y + 2, kx + 8, y + 10, Theme.lerp(0xFFAEBBD0, 0xFFFFFFFF, on));
    }

    private void drawModules(DrawContext ctx, int mx, int my, float speed) {
        List<Module> list = visible();
        for (int i = 0; i < list.size(); i++) {
            Module m = list.get(i);
            int y = cy0 + i * ROW_H - (int) scroll;
            if (y + ROW_H < cy0 || y > cy1) continue;
            boolean hov = inRect(mx, my, cx0, y, cx1 - cx0, ROW_H - 4) && my >= cy0 && my < cy1;
            float h = anim("row" + m.getId(), hov ? 1f : 0f, speed);
            float on = anim("on" + m.getId(), m.isEnabled() ? 1f : 0f, speed);
            ctx.fill(cx0, y, cx1, y + ROW_H - 4, Theme.lerp(0x80102640, 0xB01C3A5C, h));
            ctx.fill(cx0, y, cx0 + 2, y + ROW_H - 4, Theme.withAlpha(Theme.accent, on));
            ctx.drawTextWithShadow(this.textRenderer, m.getName(), cx0 + 10, y + 5, Theme.CREAM);
            String desc = this.textRenderer.trimToWidth(m.getDescription(), cx1 - cx0 - 110);
            ctx.drawTextWithShadow(this.textRenderer, desc, cx0 + 10, y + 15, Theme.MUTED);
            int sx = cx1 - 36;
            if (m.isToggleable()) drawSwitch(ctx, sx, y + 7, on);
            if (!m.getSettings().isEmpty()) {
                int gx = sx - 22;
                boolean gh = inRect(mx, my, gx, y + 4, 18, 18);
                ctx.fill(gx, y + 4, gx + 18, y + 22, gh ? 0xB0305A86 : 0x60305A86);
                ctx.drawCenteredTextWithShadow(this.textRenderer, "*", gx + 9, y + 9, gh ? Theme.GOLD : Theme.CREAM);
            }
        }
    }


    private void drawSettings(DrawContext ctx, int mx, int my, float speed) {
        int row = 0;
        if (open.isToggleable()) {
            int y = cy0 + row * SET_H - (int) scroll;
            rowBg(ctx, y, mx, my);
            ctx.drawTextWithShadow(this.textRenderer, "Aktiviert", cx0 + 10, y + 6, Theme.CREAM);
            drawSwitch(ctx, cx1 - 36, y + 5, anim("on" + open.getId(), open.isEnabled() ? 1f : 0f, speed));
            row++;
        }
        for (Setting s : open.getSettings()) {
            int y = cy0 + row * SET_H - (int) scroll;
            row++;
            if (y + SET_H < cy0 || y > cy1) continue;
            rowBg(ctx, y, mx, my);
            ctx.drawTextWithShadow(this.textRenderer, s.name(), cx0 + 10, y + 6, Theme.CREAM);
            int rx = cx1 - 130;
            switch (s.kind()) {
                case BOOL:
                    drawSwitch(ctx, cx1 - 36, y + 5, anim(s, s.asBool() ? 1f : 0f, speed));
                    break;
                case INT: {
                    int tx0 = rx, tx1 = cx1 - 10;
                    ctx.fill(tx0, y + 10, tx1, y + 13, 0xFF2A3A52);
                    int fx = tx0 + Math.round((tx1 - tx0) * s.fraction());
                    ctx.fill(tx0, y + 10, fx, y + 13, Theme.accent);
                    ctx.fill(fx - 2, y + 6, fx + 2, y + 17, Theme.GOLD);
                    String v = s.display();
                    ctx.drawTextWithShadow(this.textRenderer, v, rx - 6 - this.textRenderer.getWidth(v), y + 6,
                            Theme.accent);
                    break;
                }
                default: {
                    boolean hov = inRect(mx, my, rx, y + 3, cx1 - 10 - rx, 17);
                    ctx.fill(rx, y + 3, cx1 - 10, y + 20, hov ? 0xB0305A86 : 0x80305A86);
                    ctx.drawCenteredTextWithShadow(this.textRenderer, s.display(), (rx + cx1 - 10) / 2, y + 8,
                            Theme.CREAM);
                }
            }
        }
    }

    private void rowBg(DrawContext ctx, int y, int mx, int my) {
        ctx.fill(cx0, y, cx1, y + SET_H - 3, 0x80102640);
    }

    private static boolean inRect(double mx, double my, int x, int y, int w, int h) {
        return mx >= x && mx < x + w && my >= y && my < y + h;
    }

    // ------------------------------------------------------------------ Eingaben
    @Override
    public boolean mouseClicked(double mx, double my, int button) {
        if (open == null && inRect(mx, my, cx0, py + 10, cx1 - cx0, 20)) {
            return super.mouseClicked(mx, my, button);
        }
        search.setFocused(false);
        if (button != 0 && button != 1) return super.mouseClicked(mx, my, button);

        // Seitenleiste
        Category[] cats = Category.values();
        for (int i = 0; i <= cats.length; i++) {
            if (inRect(mx, my, px + 6, py + 36 + i * 19, SIDEBAR - 12, 17)) {
                selected = i == 0 ? null : cats[i - 1];
                open = null;
                scroll = 0;
                return true;
            }
        }
        if (inRect(mx, my, px + 10, py + ph - 94, SIDEBAR - 20, 18)) {
            ModConfig.save(LegendenInselClient.getModuleManager());
            this.client.setScreen(new FriendsScreen(this));
            return true;
        }
        if (inRect(mx, my, px + 10, py + ph - 74, SIDEBAR - 20, 18)) {
            ModConfig.save(LegendenInselClient.getModuleManager());
            this.client.setScreen(new ShopScreen(this, de.legendeninsel.modules.CosmeticsModule.Type.EFFECT));
            return true;
        }
        if (inRect(mx, my, px + 10, py + ph - 52, SIDEBAR - 20, 18)) {
            ModConfig.save(LegendenInselClient.getModuleManager());
            this.client.setScreen(new HudEditorScreen(this));
            return true;
        }
        if (inRect(mx, my, px + 10, py + ph - 30, SIDEBAR - 20, 18)) {
            this.close();
            return true;
        }

        if (open != null) {
            if (inRect(mx, my, cx0, py + 10, 60, 20)) {
                open = null;
                scroll = 0;
                return true;
            }
            return clickSettings(mx, my, button);
        }
        if (my < cy0 || my >= cy1 || mx < cx0 || mx >= cx1) return super.mouseClicked(mx, my, button);
        List<Module> list = visible();
        int idx = (int) ((my - cy0 + scroll) / ROW_H);
        if (idx < 0 || idx >= list.size()) return true;
        Module m = list.get(idx);
        int sx = cx1 - 36;
        if (!m.getSettings().isEmpty() && (inRect(mx, my, sx - 22, cy0 + idx * ROW_H - (int) scroll + 4, 18, 18)
                || button == 1 || !m.isToggleable())) {
            open = m;
            scroll = 0;
        } else if (m.isToggleable()) {
            m.toggle();
        }
        return true;
    }

    private boolean clickSettings(double mx, double my, int button) {
        if (my < cy0 || my >= cy1) return true;
        int idx = (int) ((my - cy0 + scroll) / SET_H);
        int row = 0;
        if (open.isToggleable()) {
            if (idx == 0) {
                open.toggle();
                return true;
            }
            row = 1;
        }
        int si = idx - row;
        if (si < 0 || si >= open.getSettings().size()) return true;
        Setting s = open.getSettings().get(si);
        if (s.kind() == Setting.Kind.INT) {
            dragging = s;
            dragX0 = cx1 - 130;
            dragX1 = cx1 - 10;
            applyDrag(mx);
        } else {
            s.click(button == 1);
            open.onSettingChanged();
        }
        return true;
    }

    private void applyDrag(double mx) {
        float f = (float) MathHelper.clamp((mx - dragX0) / (dragX1 - dragX0), 0.0, 1.0);
        dragging.set(Math.round(dragging.min() + f * (dragging.max() - dragging.min())));
        if (open != null) open.onSettingChanged();
    }

    @Override
    public boolean mouseDragged(double mx, double my, int button, double dx, double dy) {
        if (dragging != null) {
            applyDrag(mx);
            return true;
        }
        return super.mouseDragged(mx, my, button, dx, dy);
    }

    @Override
    public boolean mouseReleased(double mx, double my, int button) {
        dragging = null;
        return super.mouseReleased(mx, my, button);
    }

    @Override
    public boolean mouseScrolled(double mx, double my, double amount) {
        scroll = MathHelper.clamp(scroll - amount * 18, 0, maxScroll());
        return true;
    }

    @Override
    public boolean keyPressed(int keyCode, int scanCode, int modifiers) {
        if (keyCode == 256 && open != null) {   // ESC: erst zurueck zur Liste
            open = null;
            scroll = 0;
            return true;
        }
        if (search != null && search.isFocused() && keyCode != 256) {
            return super.keyPressed(keyCode, scanCode, modifiers);
        }
        if (LegendenInselClient.getOpenMenuKey().matchesKey(keyCode, scanCode)) {
            this.close();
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
