package de.legendeninsel.gui;

import de.legendeninsel.LegendenInselClient;
import de.legendeninsel.core.ModConfig;
import de.legendeninsel.core.Setting;
import de.legendeninsel.modules.NametagModule;
import de.legendeninsel.util.Theme;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.input.MouseButtonEvent;
import net.minecraft.network.chat.Component;

/** Editor fuer den eigenen Nametag-Stil: Effekte, Farbverlauf (2-3 Farben), Tempo. */
public class NametagEditorScreen extends Screen {
    private final Screen parent;
    private boolean wasDown, clickPending;
    private double lastMx, lastMy;
    private int slot;   // welche Verlaufsfarbe gerade gewaehlt ist (0-2)

    private static final String[] FX = {"Wackeln", "Wellen", "Hin & her", "Blinken", "Pulsieren", "Schimmern",
            "Nacheinander", "Feuer", "Leuchten", "Verlauf wandert"};

    public NametagEditorScreen(Screen parent) {
        super(Component.literal("Nametag-Editor"));
        this.parent = parent;
    }

    private double mx() {
        try {
            return this.minecraft.mouseHandler.getScaledXPos(this.minecraft.getWindow());
        } catch (Throwable t) {
            return lastMx;
        }
    }

    private double my() {
        try {
            return this.minecraft.mouseHandler.getScaledYPos(this.minecraft.getWindow());
        } catch (Throwable t) {
            return lastMy;
        }
    }

    private static boolean in(double x, double y, int bx, int by, int bw, int bh) {
        return x >= bx && x < bx + bw && y >= by && y < by + bh;
    }

    private int left() { return Math.max(10, this.width / 2 - 230); }

    private void close() {
        ModConfig.save(LegendenInselClient.getModuleManager());
        this.minecraft.setScreenAndShow(parent);
    }

    @Override
    public boolean mouseClicked(MouseButtonEvent ev, boolean dbl) {
        clickPending = true;
        return true;
    }

    @Override
    public void onClose() {
        close();
    }

    private void click(double x, double y) {
        NametagModule m = NametagModule.get();
        if (m == null) return;
        int L = left();
        if (in(x, y, L, 10, 70, 18)) {
            close();
            return;
        }
        if (!de.legendeninsel.net.PlusSync.active()) return;   // ohne Plus nur ansehen
        if (in(x, y, L + 380, 10, 80, 18)) {
            m.reset();
            return;
        }
        // Farbmodus
        for (int i = 0; i < 3; i++) if (in(x, y, L + i * 100, 82, 94, 20)) m.modeSetting().set(i);
        // Effekte
        Setting[] fx = m.effectSettings();
        for (int i = 0; i < fx.length; i++) {
            if (in(x, y, L + (i % 4) * 116, 138 + (i / 4) * 26, 110, 22)) fx[i].click(false);
        }
        // Verlauf: Anzahl + Farbfelder
        if (in(x, y, L, 238, 100, 20)) m.countSetting().set(0);
        if (in(x, y, L + 104, 238, 100, 20)) m.countSetting().set(1);
        int n = m.countSetting().asInt() == 1 ? 3 : 2;
        Setting[] cs = m.colorSettings();
        for (int i = 0; i < n; i++) if (in(x, y, L + 230 + i * 70, 238, 64, 20)) slot = i;
        for (int i = 0; i < NametagModule.COLORS.length; i++) {
            if (in(x, y, L + (i % 8) * 28, 268 + (i / 8) * 28, 24, 24)) cs[Math.min(slot, n - 1)].set(i);
        }
        // Tempo und Schrift
        if (in(x, y, L, 336, 24, 20)) m.speedSetting().set(m.speedSetting().asInt() - 1);
        if (in(x, y, L + 112, 336, 24, 20)) m.speedSetting().set(m.speedSetting().asInt() + 1);
        if (in(x, y, L + 160, 336, 100, 20)) m.boldSetting().click(false);
        if (in(x, y, L + 266, 336, 120, 20)) m.badgeSetting().click(false);
    }

    private void btn(GuiGraphicsExtractor c, int x, int y, int w, int h, String label, boolean on, boolean hot) {
        c.fill(x - 1, y - 1, x + w + 1, y + h + 1, on ? Theme.GOLD : (hot ? Theme.AQUA : 0xFF2A3347));
        c.fill(x, y, x + w, y + h, on ? 0xFF1B2A44 : 0xFF111C2E);
        c.centeredText(this.font, label, x + w / 2, y + (h - 8) / 2, on ? Theme.GOLD : Theme.CREAM);
    }

    @Override
    public void extractRenderState(GuiGraphicsExtractor c, int mouseX, int mouseY, float delta) {
        lastMx = mouseX;
        lastMy = mouseY;
        double x = mx(), y = my();
        boolean down = this.minecraft.mouseHandler.isLeftPressed();
        if (down && !wasDown) clickPending = true;
        wasDown = down;
        if (clickPending) {
            clickPending = false;
            click(x, y);
        }
        NametagModule m = NametagModule.get();
        c.fill(0, 0, this.width, this.height, 0xCC000000);
        if (m == null) return;
        int L = left();
        btn(c, L, 10, 70, 18, "< Zurueck", false, in(x, y, L, 10, 70, 18));
        btn(c, L + 380, 10, 80, 18, "Zuruecksetzen", false, in(x, y, L + 380, 10, 80, 18));
        c.text(this.font, "NAMETAG STIL", L + 90, 15, Theme.MUTED, false);
        // Vorschau (grosser Name)
        String name = this.minecraft.player != null ? this.minecraft.player.getName().getString() : "Spielername";
        c.fill(L, 36, L + 460, 72, 0x66000000);
        c.centeredText(this.font, m.preview(name), L + 230, 50, 0xFFFFFFFF);
        // Farbmodus
        c.text(this.font, "FARBE", L, 70, Theme.MUTED, false);
        String[] modes = {"Verlauf", "Regenbogen", "Einfarbig"};
        for (int i = 0; i < 3; i++) {
            btn(c, L + i * 100, 82, 94, 20, modes[i], m.modeSetting().asInt() == i, in(x, y, L + i * 100, 82, 94, 20));
        }
        // Effekte
        c.text(this.font, "EFFEKTE", L, 124, Theme.MUTED, false);
        Setting[] fx = m.effectSettings();
        for (int i = 0; i < fx.length; i++) {
            int bx = L + (i % 4) * 116, by = 138 + (i / 4) * 26;
            btn(c, bx, by, 110, 22, FX[i], fx[i].asBool(), in(x, y, bx, by, 110, 22));
        }
        // Verlauf
        c.text(this.font, "VERLAUF", L, 226, Theme.MUTED, false);
        int n = m.countSetting().asInt() == 1 ? 3 : 2;
        btn(c, L, 238, 100, 20, "2 Farben", n == 2, in(x, y, L, 238, 100, 20));
        btn(c, L + 104, 238, 100, 20, "3 Farben", n == 3, in(x, y, L + 104, 238, 100, 20));
        Setting[] cs = m.colorSettings();
        slot = Math.min(slot, n - 1);
        for (int i = 0; i < n; i++) {
            int col = 0xFF000000 | NametagModule.COLORS[cs[i].asInt()];
            int bx = L + 230 + i * 70;
            c.fill(bx - 2, 236, bx + 66, 260, i == slot ? Theme.GOLD : 0xFF2A3347);
            c.fill(bx, 238, bx + 64, 258, col);
        }
        for (int i = 0; i < NametagModule.COLORS.length; i++) {
            int bx = L + (i % 8) * 28, by = 268 + (i / 8) * 28;
            boolean cur = cs[slot].asInt() == i;
            c.fill(bx - 2, by - 2, bx + 26, by + 26, cur ? Theme.GOLD : (in(x, y, bx, by, 24, 24) ? Theme.AQUA : 0xFF2A3347));
            c.fill(bx, by, bx + 24, by + 24, 0xFF000000 | NametagModule.COLORS[i]);
        }
        c.text(this.font, "Farbe " + (slot + 1) + ": " + NametagModule.COLOR_NAMES[cs[slot].asInt()], L + 240, 270, Theme.CREAM, false);
        c.text(this.font, "Erst ein Feld oben waehlen,", L + 240, 286, Theme.MUTED, false);
        c.text(this.font, "dann eine Farbe anklicken.", L + 240, 298, Theme.MUTED, false);
        // Tempo / Schrift
        c.text(this.font, "TEMPO", L, 324, Theme.MUTED, false);
        btn(c, L, 336, 24, 20, "-", false, in(x, y, L, 336, 24, 20));
        c.centeredText(this.font, String.valueOf(m.speedSetting().asInt()), L + 68, 342, Theme.CREAM);
        btn(c, L + 112, 336, 24, 20, "+", false, in(x, y, L + 112, 336, 24, 20));
        btn(c, L + 160, 336, 100, 20, "Fettschrift", m.boldSetting().asBool(), in(x, y, L + 160, 336, 100, 20));
        btn(c, L + 266, 336, 120, 20, "Abzeichen »", m.badgeSetting().asBool(), in(x, y, L + 266, 336, 120, 20));
        if (!de.legendeninsel.net.PlusSync.active()) {
            c.fill(L - 6, 30, L + 466, 376, 0xB0000000);
            c.centeredText(this.font, "* LEGENDEN INSEL PLUS *", this.width / 2, 150, Theme.GOLD);
            c.centeredText(this.font, "Den eigenen Nametag (Effekte, Verlauf, Wackeln ...) gibt es mit Plus.",
                    this.width / 2, 170, Theme.CREAM);
            c.centeredText(this.font, "Plus bekommst du auf dem Legenden-Insel-Server.", this.width / 2, 186, Theme.MUTED);
        }
        c.centeredText(this.font, "Gilt fuer alle Spielernamen auf deinem Bildschirm. Wackeln/Wellen bewegen das Namensschild.",
                this.width / 2, 366, Theme.MUTED);
        super.extractRenderState(c, mouseX, mouseY, delta);
    }

    @Override
    public boolean isPauseScreen() {
        return false;
    }
}
