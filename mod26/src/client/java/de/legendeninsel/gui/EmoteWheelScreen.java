package de.legendeninsel.gui;

import de.legendeninsel.modules.CosmeticsModule;
import de.legendeninsel.modules.EmoteInfo;
import de.legendeninsel.util.Theme;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.input.KeyEvent;
import net.minecraft.client.input.MouseButtonEvent;
import net.minecraft.network.chat.Component;

import java.util.List;

/**
 * Emote-Rad: Taste druecken, Emote anklicken (oder Zahl 1-8 / Enter). "E" = Bearbeiten:
 * links ein Emote waehlen, dann einen Platz im Rad anklicken.
 */
public class EmoteWheelScreen extends Screen {
    private static final int TW = 84, TH = 26, RADIUS = 78;

    private boolean edit;
    private String armed = "";
    private boolean wasDown, clickPending;
    private double lastMx, lastMy;
    private int listScroll;

    private final EmoteWheel wheel;

    public EmoteWheelScreen() {
        this(EmoteWheel.EMOTES);
    }

    /** Taste, die das Rad geoeffnet hat (-1 = keine). Gehalten + losgelassen waehlt den Platz unter der Maus. */
    private int holdKey = -1;
    private final long openedAt = net.minecraft.util.Util.getMillis();
    private boolean heldLong;

    public EmoteWheelScreen(EmoteWheel wheel) {
        this(wheel, -1);
    }

    public EmoteWheelScreen(EmoteWheel wheel, int holdKey) {
        super(Component.literal(wheel.title + "-Rad"));
        this.wheel = wheel;
        this.holdKey = holdKey;
    }

    private boolean keyStillDown() {
        try {
            return com.mojang.blaze3d.platform.InputConstants.isKeyDown(this.minecraft.getWindow(), holdKey);
        } catch (Throwable t) {
            return true;   // nicht pruefbar: Rad bleibt offen (Klick-Modus)
        }
    }

    /** Halten-und-loslassen: Taste gedrueckt halten, mit der Maus zielen, loslassen = ausfuehren. */
    private void holdLogic(double mx, double my) {
        if (holdKey < 0 || edit) return;
        long age = net.minecraft.util.Util.getMillis() - openedAt;
        if (keyStillDown()) {
            if (age > 220) heldLong = true;
            return;
        }
        if (!heldLong) {          // nur kurz getippt: Rad bleibt offen, man klickt wie bisher
            holdKey = -1;
            return;
        }
        holdKey = -1;
        int s = hoverSlot(mx, my);
        if (s >= 0) play(wheel.get(s));
        else this.onClose();
    }

    private double mouseGuiX() {
        try {
            return this.minecraft.mouseHandler.getScaledXPos(this.minecraft.getWindow());
        } catch (Throwable t) {
            return lastMx;
        }
    }

    private double mouseGuiY() {
        try {
            return this.minecraft.mouseHandler.getScaledYPos(this.minecraft.getWindow());
        } catch (Throwable t) {
            return lastMy;
        }
    }

    private int cx() { return this.width / 2 - (edit ? 70 : 0); }

    private int cy() { return this.height / 2; }

    private int tileX(int i) { return cx() + (int) Math.round(Math.sin(i * Math.PI / 4) * (RADIUS + 14)) - TW / 2; }

    private int tileY(int i) { return cy() - (int) Math.round(Math.cos(i * Math.PI / 4) * RADIUS) - TH / 2; }

    /** Platz unter der Maus (-1 = keiner): nach Winkel, solange die Maus nicht in der Mitte ist. */
    private int hoverSlot(double mx, double my) {
        double dx = mx - cx(), dy = my - cy();
        if (dx * dx + dy * dy < 26 * 26) return -1;
        double ang = Math.atan2(dx, -dy);   // 0 = oben, im Uhrzeigersinn
        int i = (int) Math.round(ang / (Math.PI / 4));
        return Math.floorMod(i, EmoteWheel.SLOTS);
    }

    private int listX() { return this.width - 190; }

    private List<CosmeticsModule.Item> all() {
        List<CosmeticsModule.Item> out = new java.util.ArrayList<>();
        for (CosmeticsModule.Item i : CosmeticsModule.CATALOG) if (wheel.filter.test(i)) out.add(i);
        return out;
    }

    private int listRows() { return Math.max(4, (this.height - 80) / 16); }

    private String listHit(double mx, double my) {
        if (!edit || mx < listX() || mx > listX() + 180) return null;
        int row = (int) ((my - 40) / 16);
        if (my < 40 || row < 0 || row >= listRows()) return null;
        List<CosmeticsModule.Item> l = all();
        int idx = row + listScroll;
        return idx >= 0 && idx < l.size() ? l.get(idx).id : null;
    }

    private void play(String id) {
        if (id == null || id.isEmpty()) return;
        this.minecraft.setScreenAndShow((Screen) null);
        CosmeticsModule c = CosmeticsModule.get();
        if (c == null) return;
        if (wheel.cosmetic) {
            c.equip(id);
            CosmeticsModule.Item it = CosmeticsModule.find(id);
            if (it != null && this.minecraft.player != null) {
                this.minecraft.player.sendOverlayMessage(Component.literal(it.name + (c.isEquipped(id) ? ": an" : ": aus")));
            }
        } else {
            c.playEmote(id);
        }
    }

    private void handleClick(double mx, double my) {
        String li = listHit(mx, my);
        if (li != null) {
            armed = li;
            return;
        }
        if (mx >= this.width - 80 && mx <= this.width - 8 && my >= this.height - 28 && my <= this.height - 8) {
            edit = !edit;
            armed = "";
            return;
        }
        int s = hoverSlot(mx, my);
        if (s >= 0) {
            if (edit) {
                if (!armed.isEmpty()) wheel.set(s, armed);
            } else {
                play(wheel.get(s));
            }
        } else if (!edit) {
            this.onClose();
        }
    }

    @Override
    public boolean mouseClicked(MouseButtonEvent ev, boolean dbl) {
        clickPending = true;
        return true;
    }

    @Override
    public boolean mouseScrolled(double mx, double my, double sx, double sy) {
        if (edit) listScroll = Math.max(0, Math.min(Math.max(0, all().size() - listRows()), listScroll - (int) Math.signum(sy)));
        return true;
    }

    @Override
    public boolean keyPressed(KeyEvent ev) {
        int k = ev.key();
        if (k >= 49 && k <= 56 && !edit) {   // Zahlen 1-8
            play(wheel.get(k - 49));
            return true;
        }
        if (k == 69) {   // E
            edit = !edit;
            armed = "";
            return true;
        }
        if (k == 257 || k == 32) {   // Enter / Leertaste
            int s = hoverSlot(lastMx, lastMy);
            if (s >= 0 && !edit) play(wheel.get(s));
            return true;
        }
        return super.keyPressed(ev);
    }

    @Override
    public void extractRenderState(GuiGraphicsExtractor ctx, int mouseX, int mouseY, float delta) {
        lastMx = mouseX;
        lastMy = mouseY;
        double mx = mouseGuiX(), my = mouseGuiY();
        boolean down = this.minecraft.mouseHandler.isLeftPressed();
        if (down && !wasDown) clickPending = true;
        wasDown = down;
        if (clickPending) {
            clickPending = false;
            holdKey = -1;       // wer klickt, nutzt das Rad im Klick-Modus
            handleClick(mx, my);
        }
        holdLogic(mx, my);
        ctx.fill(0, 0, this.width, this.height, 0x99000000);
        int hover = hoverSlot(mx, my);
        for (int i = 0; i < EmoteWheel.SLOTS; i++) {
            int x = tileX(i), y = tileY(i);
            String id = wheel.get(i);
            CosmeticsModule.Item it = CosmeticsModule.find(id);
            boolean hot = i == hover;
            int col = it == null ? 0xFF3A4458 : it.color;
            ctx.fill(x - 1, y - 1, x + TW + 1, y + TH + 1, hot ? Theme.GOLD : 0xFF2A3347);
            ctx.fill(x, y, x + TW, y + TH, hot ? 0xFF1B2A44 : 0xFF111C2E);
            ctx.fill(x, y, x + 4, y + TH, col);
            String name = it == null ? "(leer)" : it.name.replace(" (Doppel)", "").replace(" (animiert)", "").replace(" (3D)", "");
            if (name.length() > 12) name = name.substring(0, 12);
            ctx.text(this.font, (i + 1) + " " + name, x + 8, y + 4, hot ? Theme.GOLD : Theme.CREAM, true);
            if (wheel.cosmetic && it != null) {
                CosmeticsModule cm = CosmeticsModule.get();
                boolean on = cm != null && cm.isEquipped(it.id);
                ctx.text(this.font, on ? "an" : "aus", x + 8, y + 15, on ? Theme.AQUA : Theme.MUTED, false);
            }
            if (it != null && EmoteInfo.isDouble(it.id)) ctx.text(this.font, "Doppel", x + 8, y + 15, Theme.AQUA, false);
        }
        // Mitte
        ctx.fill(cx() - 24, cy() - 24, cx() + 24, cy() + 24, 0xCC0B1A2E);
        Theme.outline(ctx, cx() - 24, cy() - 24, 48, 48, Theme.accent);
        ctx.centeredText(this.font, wheel.title, cx(), cy() - 4, Theme.CREAM);
        CosmeticsModule.Item hi = hover >= 0 ? CosmeticsModule.find(wheel.get(hover)) : null;
        if (hi != null) ctx.centeredText(this.font, hi.desc, cx(), cy() + RADIUS + 44, Theme.MUTED);
        if (edit) {
            ctx.centeredText(this.font, armed.isEmpty() ? "Rechts etwas waehlen, dann einen Platz anklicken"
                    : "Jetzt einen Platz im Rad anklicken", cx(), cy() - RADIUS - 52, Theme.GOLD);
            int lx = listX();
            Theme.panel(ctx, lx, 40, 180, listRows() * 16);
            List<CosmeticsModule.Item> l = all();
            for (int r = 0; r < listRows(); r++) {
                int idx = r + listScroll;
                if (idx >= l.size()) break;
                CosmeticsModule.Item it = l.get(idx);
                int y = 40 + r * 16;
                boolean sel = it.id.equals(armed);
                if (sel) ctx.fill(lx, y, lx + 180, y + 15, 0x66F2B84B);
                ctx.fill(lx + 3, y + 3, lx + 9, y + 12, it.color);
                ctx.text(this.font, it.name, lx + 14, y + 3, sel ? Theme.GOLD : Theme.CREAM, true);
            }
        } else {
            ctx.centeredText(this.font, (holdKey >= 0 ? "Taste halten, Maus zum Emote bewegen, loslassen"
                    : wheel.cosmetic ? "Klick / Zahl 1-8 = an/aus" : "Klick / Zahl 1-8 = abspielen")
                    + "   |   E = Bearbeiten   |   ESC = zu",
                    this.width / 2, this.height - 18, Theme.MUTED);
        }
        // Knopf
        ctx.fill(this.width - 80, this.height - 28, this.width - 8, this.height - 8, edit ? Theme.GOLD : 0xFF2A3347);
        ctx.centeredText(this.font, edit ? "Fertig" : "Bearbeiten", this.width - 44, this.height - 22,
                edit ? 0xFF0B1A2E : Theme.CREAM);
        super.extractRenderState(ctx, mouseX, mouseY, delta);
    }

    @Override
    public boolean isPauseScreen() {
        return false;
    }
}
