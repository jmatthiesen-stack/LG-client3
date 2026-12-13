package de.legendeninsel.gui;

import de.legendeninsel.LegendenInselClient;
import de.legendeninsel.core.ModConfig;
import de.legendeninsel.core.Module;
import de.legendeninsel.util.Theme;
import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.input.KeyEvent;
import net.minecraft.client.input.MouseButtonEvent;
import net.minecraft.network.chat.Component;

import java.util.List;

/** HUD-Editor: Module per Maus an die gewuenschte Stelle ziehen. ESC speichert. */
public class HudEditorScreen extends Screen {
    /** Mausposition aus dem letzten Zeichnen (GUI-Koordinaten) - zuverlaessiger als die Klick-Koordinaten. */
    private double lastMx, lastMy;
    private final Screen parent;
    private Module dragging;

    public HudEditorScreen(Screen parent) {
        super(Component.literal("HUD-Editor"));
        this.parent = parent;
    }

    private List<Module> modules() {
        return LegendenInselClient.getModuleManager().getModules();
    }

    private boolean polledDown, eventHeld;
    private Module selected;
    private double grabDx, grabDy;

    /** Genaue Mausposition in GUI-Koordinaten (Kommazahl) direkt vom Spiel. */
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

    /** Das kleinste Modul unter der Maus (damit sich uebereinanderliegende Module einzeln greifen lassen). */
    private Module pick(double mx, double my) {
        Module best = null;
        double bestArea = Double.MAX_VALUE;
        for (Module m : modules()) {
            if (!m.isEnabled() || !m.isMovable()) continue;
            if (mx >= m.getX() - 4 && mx <= m.getX() + m.getScaledWidth() + 4
                    && my >= m.getY() - 4 && my <= m.getY() + m.getScaledHeight() + 4) {
                double area = (double) (m.getScaledWidth() + 8) * (m.getScaledHeight() + 8);
                if (area <= bestArea) {
                    best = m;
                    bestArea = area;
                }
            }
        }
        return best;
    }

    private void nudge(Module m, int dx, int dy) {
        m.setPos((int) Math.max(0, Math.min(this.width - m.getScaledWidth(), m.getX() + dx)),
                (int) Math.max(0, Math.min(this.height - m.getScaledHeight(), m.getY() + dy)));
    }

    private void grab(Module m, double mx, double my) {
        dragging = m;
        selected = m;
        grabDx = mx - m.getX();
        grabDy = my - m.getY();
    }

    /** Linke Maustaste halten = Modul greifen und mitziehen; loslassen = ablegen. */
    private void pollMouse() {
        polledDown = this.minecraft.mouseHandler.isLeftPressed();
        boolean down = polledDown || eventHeld;
        double mx = mouseGuiX(), my = mouseGuiY();
        if (down && dragging == null) {
            Module m = pick(mx, my);
            if (m != null) grab(m, mx, my);
        } else if (down) {
            int nx = (int) Math.round(Math.max(0, Math.min(this.width - dragging.getScaledWidth(), mx - grabDx)));
            int ny = (int) Math.round(Math.max(0, Math.min(this.height - dragging.getScaledHeight(), my - grabDy)));
            dragging.setPos(nx, ny);
        } else {
            dragging = null;
        }
    }

    @Override
    public boolean mouseClicked(MouseButtonEvent ev, boolean dbl) {
        eventHeld = true;
        return true;
    }

    @Override
    public boolean mouseReleased(MouseButtonEvent ev) {
        eventHeld = false;
        return true;
    }

    @Override
    public boolean keyPressed(KeyEvent ev) {
        int step = 2;
        if (selected != null) {
            switch (ev.key()) {
                case 263: nudge(selected, -step, 0); return true;  // links
                case 262: nudge(selected, step, 0); return true;   // rechts
                case 265: nudge(selected, 0, -step); return true;  // hoch
                case 264: nudge(selected, 0, step); return true;   // runter
                default: break;
            }
        }
        return super.keyPressed(ev);
    }
    @Override
    public void extractRenderState(GuiGraphicsExtractor context, int mouseX, int mouseY, float delta) {
        lastMx = mouseX;
        lastMy = mouseY;
        pollMouse();
        context.fill(0, 0, this.width, this.height, 0x66000000);
        for (Module m : modules()) {
            if (!m.isEnabled() || !m.isMovable()) continue;
            m.renderScaled(context);
            int col = m == dragging ? Theme.GOLD : m == selected ? Theme.CREAM : Theme.AQUA;
            Theme.outline(context, m.getX() - 4, m.getY() - 4, m.getScaledWidth() + 8, m.getScaledHeight() + 8, col);
        }
        context.centeredText(this.font,
                "Mausrad = Groesse | ESC = fertig", this.width / 2, this.height - 20,
                Theme.CREAM);
        context.centeredText(this.font, "Linke Maustaste auf ein Modul halten und ziehen | oder anklicken + Pfeiltasten", this.width / 2,
                this.height - 34, Theme.CREAM);
        context.text(this.font, "Maus " + mouseX + "," + mouseY + (polledDown ? " gedrueckt" : "")
                + (selected != null ? " | " + selected.getName() : ""), 6, 6, Theme.CREAM, true);
        super.extractRenderState(context, mouseX, mouseY, delta);
    }

    @Override
    public boolean mouseScrolled(double mx, double my, double sx, double sy) {
        List<Module> list = modules();
        for (int i = list.size() - 1; i >= 0; i--) {
            Module m = list.get(i);
            if (!m.isEnabled() || !m.isMovable() || m.getSettings().isEmpty()) continue;
            if (mx >= m.getX() - 4 && mx <= m.getX() + m.getScaledWidth() + 4
                    && my >= m.getY() - 4 && my <= m.getY() + m.getScaledHeight() + 4) {
                for (de.legendeninsel.core.Setting st : m.getSettings()) {
                    if (st.id().equals("size")) {
                        st.set(st.asInt() + (sy > 0 ? 10 : -10));
                        return true;
                    }
                }
            }
        }
        return super.mouseScrolled(mx, my, sx, sy);
    }

    @Override
    public void removed() {
        ModConfig.save(LegendenInselClient.getModuleManager());
    }

    @Override
    public void onClose() {
        ModConfig.save(LegendenInselClient.getModuleManager());
        this.minecraft.setScreenAndShow((Screen) null);
    }
}
