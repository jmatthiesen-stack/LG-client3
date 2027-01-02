package de.legendeninsel.gui;

import de.legendeninsel.LegendenInselClient;
import de.legendeninsel.core.Category;
import de.legendeninsel.core.ModConfig;
import de.legendeninsel.core.Module;
import de.legendeninsel.core.Setting;
import de.legendeninsel.util.MenuStyle;
import de.legendeninsel.util.Theme;
import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.input.KeyEvent;
import net.minecraft.client.input.MouseButtonEvent;
import net.minecraft.client.gui.components.EditBox;
import net.minecraft.network.chat.Component;
import net.minecraft.util.Util;
import net.minecraft.util.Mth;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/** Das Legenden-Menue: Kategorien, Suche, Modul-Karten mit Schaltern und Einstellungsseiten. */
public class ModMenuScreen extends Screen {
    /** Mausposition aus dem letzten Zeichnen (GUI-Koordinaten) - zuverlaessiger als die Klick-Koordinaten. */
    private double lastMx, lastMy;
    private static final int ROW_H = 34;
    private static final int SET_H = 28;
    private static final int SIDEBAR = 108;

    private final Screen parent;
    private Category selected = null;   // null = alle
    private Module open = null;         // Einstellungsseite
    private EditBox search;
    private double scroll;
    private long openedAt;
    private Setting dragging;
    private int dragX0, dragX1;
    private final Map<Object, Float> anim = new HashMap<>();
    private long lastFrame;

    // Layout (pro Frame berechnet)
    private int px, py, pw, ph, cx0, cy0, cx1, cy1;

    public ModMenuScreen(Screen parent) {
        super(Component.literal("Legenden Insel - Mod-Menue"));
        this.parent = parent;
    }

    @Override
    protected void init() {
        openedAt = Util.getMillis();
        layout();
        String old = search == null ? "" : search.getValue();
        search = new EditBox(this.font, cx0 + 6, py + 14, cx1 - cx0 - 112, 14, Component.literal("Suche"));
        search.setBordered(false);
        search.setMaxLength(24);
        search.setValue(old);
        search.setResponder(s -> scroll = 0);
        this.addRenderableWidget(search);
    }

    private void layout() {
        pw = Math.min(this.width - 20, 540);
        ph = Math.min(this.height - 20, 340);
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
        String q = search == null ? "" : search.getValue().trim().toLowerCase(Locale.ROOT);
        List<Module> list = new ArrayList<>();
        for (Module m : LegendenInselClient.getModuleManager().getModules()) {
            if (selected != null && m.getCategory() != selected) continue;
            if (!q.isEmpty() && !(m.getName() + " " + m.getDescription() + " " + m.getId() + " "
                    + m.getCategory().displayName).toLowerCase(Locale.ROOT).contains(q)) {
                continue;
            }
            list.add(m);
        }
        final String fq = q;
        if (q.isEmpty()) {
            list.sort((a, b) -> a.getCategory() != b.getCategory()
                    ? Integer.compare(a.getCategory().ordinal(), b.getCategory().ordinal())
                    : a.getName().compareToIgnoreCase(b.getName()));
        } else {   // Treffer im Namen zuerst, Namen die mit der Suche beginnen ganz oben
            list.sort((a, b) -> {
                int ra = rank(a, fq), rb = rank(b, fq);
                return ra != rb ? Integer.compare(ra, rb) : a.getName().compareToIgnoreCase(b.getName());
            });
        }
        return list;
    }

    private static int rank(Module m, String q) {
        String n = m.getName().toLowerCase(Locale.ROOT);
        return n.startsWith(q) ? 0 : n.contains(q) ? 1 : 2;
    }

    /** Zeilen der Liste: Module, in "Alle" ohne Suche mit Kategorie-Ueberschriften. */
    private List<Object> rows() {
        List<Module> mods = visible();
        List<Object> out = new ArrayList<>();
        boolean headers = selected == null && (search == null || search.getValue().trim().isEmpty());
        Category last = null;
        for (Module m : mods) {
            if (headers && m.getCategory() != last) {
                last = m.getCategory();
                out.add(last);
            }
            out.add(m);
        }
        return out;
    }

    private int contentHeight() {
        if (open != null) return (open.getSettings().size() + (open.isToggleable() ? 1 : 0)) * SET_H;
        return rows().size() * ROW_H;
    }

    private double maxScroll() {
        return Math.max(0, contentHeight() - (cy1 - cy0));
    }

    // ------------------------------------------------------------------ Zeichnen
    @Override
    public void extractRenderState(GuiGraphicsExtractor ctx, int mouseX, int mouseY, float delta) {
        lastMx = mouseX;
        lastMy = mouseY;
        layout();
        try {
            pollClick(this.minecraft.mouseHandler.getScaledXPos(this.minecraft.getWindow()),
                    this.minecraft.mouseHandler.getScaledYPos(this.minecraft.getWindow()));
        } catch (Throwable ignored) {
            // dann gilt nur das normale Klick-Ereignis
        }
        long now = Util.getMillis();
        float k = Mth.clamp((now - openedAt) / 180f, 0f, 1f);
        float ease = 1f - (1f - k) * (1f - k) * (1f - k);
        float dt = Math.min(0.1f, (now - lastFrame) / 1000f);
        lastFrame = now;
        float speed = Math.min(1f, dt * 14f);

        ctx.fill(0, 0, this.width, this.height, Theme.withAlpha(0xFF050B14, 0.55f * ease * MenuStyle.a()));
        scroll = Mth.clamp(scroll, 0, maxScroll());
        search.setVisible(open == null);
        search.setX(cx0 + 6);
        search.setY(py + 14);

        ctx.pose().pushMatrix();
        ctx.pose().translate(0f, (1f - ease) * 14f);

        // Fenster
        ctx.fill(px - 1, py - 1, px + pw + 1, py + ph + 1, Theme.withAlpha(Theme.accent, 0.55f));
        ctx.fill(px, py, px + pw, py + ph, MenuStyle.f(0xF00B1A2E));
        ctx.fillGradient(px, py, px + pw, py + 34, Theme.withAlpha(Theme.accent, 0.16f), 0x000B1A2E);
        ctx.fill(px, py, px + SIDEBAR, py + ph, MenuStyle.f(0x80070F1C));

        // Seitenleiste
        txt(ctx, "LEGENDEN", px + 12, py + 10, Theme.GOLD);
        txt(ctx, "INSEL", px + 12, py + 21, Theme.accent);
        drawCategory(ctx, "Alle", null, 0, mouseX, mouseY, speed);
        Category[] cats = Category.values();
        for (int i = 0; i < cats.length; i++) drawCategory(ctx, cats[i].displayName, cats[i], i + 1, mouseX, mouseY, speed);
        button(ctx, de.legendeninsel.net.PlusSync.active() ? "* Plus aktiv" : "Legenden Plus", px + 10, py + ph - 116,
                SIDEBAR - 20, 18, mouseX, mouseY, speed);
        button(ctx, "Freunde", px + 10, py + ph - 94, SIDEBAR - 20, 18, mouseX, mouseY, speed);
        button(ctx, "Kosmetik", px + 10, py + ph - 74, SIDEBAR - 20, 18, mouseX, mouseY, speed);
        button(ctx, "Module verschieben", px + 10, py + ph - 52, SIDEBAR - 20, 18, mouseX, mouseY, speed);
        button(ctx, "Schliessen", px + 10, py + ph - 30, SIDEBAR - 20, 18, mouseX, mouseY, speed);

        // Kopfzeile rechts
        if (open == null) {
            ctx.fill(cx0, py + 10, cx1 - 100, py + 30, MenuStyle.f(0x90070F1C));
            Theme.outline(ctx, cx0, py + 10, cx1 - cx0 - 100, 20, search.isFocused() ? Theme.accent : 0x40FFFFFF);
            if (search.getValue().isEmpty() && !search.isFocused()) {
                txt(ctx, "Module suchen ...", cx0 + 6, py + 16, Theme.MUTED);
            }
        } else {
            boolean hb = inRect(mouseX, mouseY, cx0, py + 10, 60, 20);
            ctx.fill(cx0, py + 10, cx0 + 60, py + 30, hb ? 0xA02A4A6E : 0x90070F1C);
            ctx.centeredText(this.font, "< Zurueck", cx0 + 30, py + 16, Theme.CREAM);
            txt(ctx, open.getName(), cx0 + 70, py + 12, Theme.GOLD);
            txt(ctx, trim(open.getDescription(), cx1 - cx0 - 176), cx0 + 70, py + 22, Theme.MUTED);
        }

        drawGlass(ctx, mouseX, mouseY);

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
        if (open == null && rows().isEmpty()) {
            ctx.centeredText(this.font, "Keine Module gefunden.", (cx0 + cx1) / 2,
                    cy0 + 30, Theme.MUTED);
        }

        super.extractRenderState(ctx, mouseX, mouseY, delta);
        ctx.pose().popMatrix();
    }

    private boolean glass;

    private int glassX() { return cx1 - 92; }
    private int glassW() { return 88; }

    /** Regler "Glas": wie durchsichtig die Menues sind. */
    private void drawGlass(GuiGraphicsExtractor ctx, int mx, int my) {
        int x = glassX(), w = glassW(), ty = py + 25;
        txt(ctx, "Glas " + MenuStyle.percent() + " %", x, py + 11, Theme.CREAM);
        ctx.fill(x, ty, x + w, ty + 4, 0x80305A86);
        float f = (MenuStyle.percent() - MenuStyle.MIN) / (float) (MenuStyle.MAX - MenuStyle.MIN);
        int kx = x + Math.round(f * w);
        ctx.fill(x, ty, kx, ty + 4, Theme.accent);
        boolean hov = glass || inRect(mx, my, x - 4, ty - 5, w + 8, 14);
        ctx.fill(kx - 3, ty - 3, kx + 3, ty + 7, hov ? Theme.CREAM : Theme.GOLD);
    }

    private void setGlass(double mx) {
        double f = Mth.clamp((mx - glassX()) / glassW(), 0, 1);
        MenuStyle.set((int) Math.round(MenuStyle.MIN + f * (MenuStyle.MAX - MenuStyle.MIN)));
    }

    private void drawCategory(GuiGraphicsExtractor ctx, String label, Category cat, int index, int mx, int my, float speed) {
        int y = py + 38 + index * 21;
        boolean sel = cat == selected && open == null;
        boolean hov = inRect(mx, my, px + 6, y, SIDEBAR - 12, 17);
        float a = anim("cat" + index, sel ? 1f : hov ? 0.5f : 0f, speed);
        ctx.fill(px + 6, y, px + SIDEBAR - 6, y + 17, Theme.withAlpha(Theme.accent, 0.22f * a));
        ctx.fill(px + 6, y, px + 8, y + 17, Theme.withAlpha(Theme.GOLD, a));
        int count = 0;
        for (Module m : LegendenInselClient.getModuleManager().getModules()) {
            if (cat == null || m.getCategory() == cat) count++;
        }
        txt(ctx, label, px + 14, y + 5, Theme.lerp(Theme.MUTED, Theme.CREAM, a));
        String c = String.valueOf(count);
        txt(ctx, c, px + SIDEBAR - 12 - this.font.width(c), y + 5,
                Theme.MUTED);
    }

    private void button(GuiGraphicsExtractor ctx, String label, int x, int y, int w, int h, int mx, int my, float speed) {
        boolean hov = inRect(mx, my, x, y, w, h);
        float a = anim("btn" + label, hov ? 1f : 0f, speed);
        ctx.fill(x, y, x + w, y + h, MenuStyle.f(Theme.lerp(0xA0112A44, Theme.withAlpha(Theme.accent, 0.45f), a)));
        Theme.outline(ctx, x, y, w, h, Theme.withAlpha(Theme.accent, 0.4f + 0.5f * a));
        ctx.centeredText(this.font, label, x + w / 2, y + (h - 8) / 2, Theme.CREAM);
    }

    private void drawSwitch(GuiGraphicsExtractor ctx, int x, int y, float on) {
        ctx.fill(x, y, x + 26, y + 12, Theme.lerp(0xFF2A3A52, Theme.accent, on));
        int kx = x + 2 + Math.round(on * 14);
        ctx.fill(kx, y + 2, kx + 8, y + 10, Theme.lerp(0xFFAEBBD0, 0xFFFFFFFF, on));
    }

    private void drawModules(GuiGraphicsExtractor ctx, int mx, int my, float speed) {
        List<Object> list = rows();
        for (int i = 0; i < list.size(); i++) {
            int y = cy0 + i * ROW_H - (int) scroll;
            if (y + ROW_H < cy0 || y > cy1) continue;
            if (list.get(i) instanceof Category cat) {
                int n = 0;
                for (Module mm : LegendenInselClient.getModuleManager().getModules()) if (mm.getCategory() == cat) n++;
                txt(ctx, cat.displayName.toUpperCase(Locale.ROOT) + "  (" + n + ")", cx0 + 4, y + 18, Theme.GOLD);
                ctx.fill(cx0 + 4, y + 29, cx1, y + 30, Theme.withAlpha(Theme.accent, 0.35f));
                continue;
            }
            Module m = (Module) list.get(i);
            boolean hov = inRect(mx, my, cx0, y, cx1 - cx0, ROW_H - 6) && my >= cy0 && my < cy1;
            float h = anim("row" + m.getId(), hov ? 1f : 0f, speed);
            float on = anim("on" + m.getId(), m.isEnabled() ? 1f : 0f, speed);
            ctx.fill(cx0, y, cx1, y + ROW_H - 6, MenuStyle.f(Theme.lerp(0x80102640, 0xB01C3A5C, h)));
            ctx.fill(cx0, y, cx0 + 2, y + ROW_H - 6, Theme.withAlpha(Theme.accent, on));
            txt(ctx, m.getName() + (m.isLocked() ? "  [vom Server gesperrt]" : ""), cx0 + 10, y + 6,
                    m.isLocked() ? Theme.CORAL : Theme.CREAM);
            String desc = trim(m.getDescription(), cx1 - cx0 - 110);
            txt(ctx, desc, cx0 + 10, y + 17, Theme.MUTED);
            int sx = cx1 - 36;
            if (m.isToggleable()) drawSwitch(ctx, sx, y + 8, on);
            if (!m.getSettings().isEmpty()) {
                int gx = sx - 22;
                boolean gh = inRect(mx, my, gx, y + 5, 18, 18);
                ctx.fill(gx, y + 5, gx + 18, y + 23, gh ? 0xB0305A86 : 0x60305A86);
                ctx.centeredText(this.font, "*", gx + 9, y + 10, gh ? Theme.GOLD : Theme.CREAM);
            }
        }
    }


    private void drawSettings(GuiGraphicsExtractor ctx, int mx, int my, float speed) {
        int row = 0;
        if (open.isToggleable()) {
            int y = cy0 + row * SET_H - (int) scroll;
            rowBg(ctx, y, mx, my);
            txt(ctx, "Aktiviert", cx0 + 10, y + 6, Theme.CREAM);
            drawSwitch(ctx, cx1 - 36, y + 5, anim("on" + open.getId(), open.isEnabled() ? 1f : 0f, speed));
            row++;
        }
        for (Setting s : open.getSettings()) {
            int y = cy0 + row * SET_H - (int) scroll;
            row++;
            if (y + SET_H < cy0 || y > cy1) continue;
            rowBg(ctx, y, mx, my);
            txt(ctx, s.name(), cx0 + 10, y + 6, Theme.CREAM);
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
                    txt(ctx, v, rx - 6 - this.font.width(v), y + 6,
                            Theme.accent);
                    break;
                }
                default: {
                    boolean hov = inRect(mx, my, rx, y + 3, cx1 - 10 - rx, 17);
                    ctx.fill(rx, y + 3, cx1 - 10, y + 20, hov ? 0xB0305A86 : 0x80305A86);
                    ctx.centeredText(this.font, s.display(), (rx + cx1 - 10) / 2, y + 8,
                            Theme.CREAM);
                }
            }
        }
    }

    private void rowBg(GuiGraphicsExtractor ctx, int y, int mx, int my) {
        ctx.fill(cx0, y, cx1, y + SET_H - 4, MenuStyle.f(0x80102640));
    }

    private static boolean inRect(double mx, double my, int x, int y, int w, int h) {
        return mx >= x && mx < x + w && my >= y && my < y + h;
    }

    // ------------------------------------------------------------------ Eingaben
    @Override
    public boolean mouseClicked(MouseButtonEvent ev, boolean dbl) {
        lastClickMs = Util.getMillis();
        double mx = lastMx, my = lastMy;
        int button = ev.button();
        if (open == null && inRect(mx, my, cx0, py + 10, cx1 - cx0 - 100, 20)) {
            return super.mouseClicked(ev, dbl);
        }
        search.setFocused(false);
        if (button != 0 && button != 1) return super.mouseClicked(ev, dbl);
        return handleClick(mx, my, button);
    }

    private long lastClickMs;
    private boolean wasDown;

    /** Notausgang: Wenn das Spiel keine Klick-Ereignisse liefert, den Mausknopf selbst abfragen. */
    private void pollClick(double mx, double my) {
        boolean down = this.minecraft.mouseHandler.isLeftPressed();
        if (down && !wasDown && Util.getMillis() - lastClickMs > 150) {
            if (open == null && inRect(mx, my, cx0, py + 10, cx1 - cx0 - 100, 20)) {
                search.setFocused(true);
                this.setFocused(search);
            } else {
                search.setFocused(false);
                handleClick(mx, my, 0);
            }
        }
        wasDown = down;
    }

    private boolean handleClick(double mx, double my, int button) {
        if (inRect(mx, my, glassX() - 4, py + 20, glassW() + 8, 14)) {
            glass = true;
            setGlass(mx);
            return true;
        }

        // Seitenleiste
        Category[] cats = Category.values();
        for (int i = 0; i <= cats.length; i++) {
            if (inRect(mx, my, px + 6, py + 38 + i * 21, SIDEBAR - 12, 17)) {
                selected = i == 0 ? null : cats[i - 1];
                open = null;
                scroll = 0;
                return true;
            }
        }
        if (inRect(mx, my, px + 10, py + ph - 116, SIDEBAR - 20, 18)) {
            ModConfig.save(LegendenInselClient.getModuleManager());
            this.minecraft.setScreenAndShow(new PlusScreen(this));
            return true;
        }
        if (inRect(mx, my, px + 10, py + ph - 94, SIDEBAR - 20, 18)) {
            ModConfig.save(LegendenInselClient.getModuleManager());
            this.minecraft.setScreenAndShow(new FriendsScreen(this));
            return true;
        }
        if (inRect(mx, my, px + 10, py + ph - 74, SIDEBAR - 20, 18)) {
            ModConfig.save(LegendenInselClient.getModuleManager());
            this.minecraft.setScreenAndShow(new ShopScreen(this, de.legendeninsel.modules.CosmeticsModule.Type.EFFECT));
            return true;
        }
        if (inRect(mx, my, px + 10, py + ph - 52, SIDEBAR - 20, 18)) {
            ModConfig.save(LegendenInselClient.getModuleManager());
            this.minecraft.setScreenAndShow(new HudEditorScreen(this));
            return true;
        }
        if (inRect(mx, my, px + 10, py + ph - 30, SIDEBAR - 20, 18)) {
            this.onClose();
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
        if (my < cy0 || my >= cy1 || mx < cx0 || mx >= cx1) return false;
        List<Object> list = rows();
        int idx = (int) ((my - cy0 + scroll) / ROW_H);
        if (idx < 0 || idx >= list.size() || !(list.get(idx) instanceof Module)) return true;
        Module m = (Module) list.get(idx);
        int sx = cx1 - 36;
        if (!m.getSettings().isEmpty() && (inRect(mx, my, sx - 22, cy0 + idx * ROW_H - (int) scroll + 5, 18, 18)
                || button == 1 || !m.isToggleable())) {
            open = m;
            scroll = 0;
        } else if (m.isToggleable()) {
            m.toggle();
        }
        return true;
    }

    private void txt(GuiGraphicsExtractor c, String t, int x, int y, int col) {
        c.text(this.font, t, x, y, col, true);
    }

    private String trim(String t, int w) {
        if (this.font.width(t) <= w) return t;
        while (t.length() > 1 && this.font.width(t + "...") > w) t = t.substring(0, t.length() - 1);
        return t + "...";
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
        float f = (float) Mth.clamp((mx - dragX0) / (dragX1 - dragX0), 0.0, 1.0);
        dragging.set(Math.round(dragging.min() + f * (dragging.max() - dragging.min())));
        if (open != null) open.onSettingChanged();
    }

    @Override
    public boolean mouseDragged(MouseButtonEvent ev, double dx, double dy) {
        if (glass) {
            setGlass(lastMx);
            return true;
        }
        if (dragging != null) {
            applyDrag(lastMx);
            return true;
        }
        return super.mouseDragged(ev, dx, dy);
    }

    @Override
    public boolean mouseReleased(MouseButtonEvent ev) {
        if (glass) MenuStyle.save();
        glass = false;
        dragging = null;
        return super.mouseReleased(ev);
    }

    @Override
    public boolean mouseScrolled(double mx, double my, double sx, double sy) {
        scroll = Mth.clamp(scroll - sy * 18, 0, maxScroll());
        return true;
    }

    @Override
    public boolean keyPressed(KeyEvent ev) {
        int keyCode = ev.key();
        if (keyCode == 256 && open != null) {   // ESC: erst zurueck zur Liste
            open = null;
            scroll = 0;
            return true;
        }
        if (search != null && search.isFocused() && keyCode != 256) {
            return super.keyPressed(ev);
        }
        if (LegendenInselClient.getOpenMenuKey().matches(ev)) {
            this.onClose();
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
