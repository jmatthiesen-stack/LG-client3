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
        context.fill(0, 0, this.width, this.height, 0x66000000);
        for (Module m : modules()) {
            if (!m.isEnabled() || !m.isMovable()) continue;
            m.render(context);
            int col = m == dragging ? Theme.GOLD : Theme.AQUA;
            Theme.outline(context, m.getX() - 4, m.getY() - 4, m.getWidth() + 8, m.getHeight() + 8, col);
        }
        context.drawCenteredTextWithShadow(this.font,
                "HUD-Editor: Elemente ziehen | ESC = speichern & zurueck", this.width / 2, this.height - 20,
                Theme.CREAM);
        super.extractRenderState(context, mouseX, mouseY, delta);
    }

    @Override
    public boolean mouseClicked(MouseButtonEvent ev, boolean dbl) {
        double mouseX = ev.x(), mouseY = ev.y();
        List<Module> list = modules();
        for (int i = list.size() - 1; i >= 0; i--) {
            Module m = list.get(i);
            if (!m.isEnabled() || !m.isMovable()) continue;
            if (mouseX >= m.getX() - 4 && mouseX <= m.getX() + m.getWidth() + 4
                    && mouseY >= m.getY() - 4 && mouseY <= m.getY() + m.getHeight() + 4) {
                dragging = m;
                return true;
            }
        }
        return super.mouseClicked(ev, dbl);
    }

    @Override
    public boolean mouseDragged(MouseButtonEvent ev, double dx, double dy) {
        if (dragging != null) {
            int nx = (int) Math.max(4, Math.min(this.width - dragging.getWidth() - 4, dragging.getX() + dx));
            int ny = (int) Math.max(4, Math.min(this.height - dragging.getHeight() - 4, dragging.getY() + dy));
            dragging.setPos(nx, ny);
            return true;
        }
        return super.mouseDragged(ev, dx, dy);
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
        this.minecraft.gui.setScreen(parent);
    }
}
