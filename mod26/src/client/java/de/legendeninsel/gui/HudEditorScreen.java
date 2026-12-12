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

    @Override
    public void extractRenderState(GuiGraphicsExtractor context, int mouseX, int mouseY, float delta) {
        lastMx = mouseX;
        lastMy = mouseY;
        context.fill(0, 0, this.width, this.height, 0x66000000);
        for (Module m : modules()) {
            if (!m.isEnabled() || !m.isMovable()) continue;
            m.renderScaled(context);
            int col = m == dragging ? Theme.GOLD : Theme.AQUA;
            Theme.outline(context, m.getX() - 4, m.getY() - 4, m.getScaledWidth() + 8, m.getScaledHeight() + 8, col);
        }
        context.centeredText(this.font,
                "HUD-Editor: Ziehen = verschieben | Mausrad = Groesse | ESC = speichern", this.width / 2, this.height - 20,
                Theme.CREAM);
        super.extractRenderState(context, mouseX, mouseY, delta);
    }

    @Override
    public boolean mouseClicked(MouseButtonEvent ev, boolean dbl) {
        double mouseX = lastMx, mouseY = lastMy;
        List<Module> list = modules();
        for (int i = list.size() - 1; i >= 0; i--) {
            Module m = list.get(i);
            if (!m.isEnabled() || !m.isMovable()) continue;
            if (mouseX >= m.getX() - 4 && mouseX <= m.getX() + m.getScaledWidth() + 4
                    && mouseY >= m.getY() - 4 && mouseY <= m.getY() + m.getScaledHeight() + 4) {
                dragging = m;
                return true;
            }
        }
        return super.mouseClicked(ev, dbl);
    }

    @Override
    public boolean mouseDragged(MouseButtonEvent ev, double dx, double dy) {
        if (dragging != null) {
            int nx = (int) Math.max(4, Math.min(this.width - dragging.getScaledWidth() - 4, dragging.getX() + dx));
            int ny = (int) Math.max(4, Math.min(this.height - dragging.getScaledHeight() - 4, dragging.getY() + dy));
            dragging.setPos(nx, ny);
            return true;
        }
        return super.mouseDragged(ev, dx, dy);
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
    public boolean mouseReleased(MouseButtonEvent ev) {
        dragging = null;
        return super.mouseReleased(ev);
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
