package de.legendeninsel.gui;

import de.legendeninsel.LegendenInselClient;
import de.legendeninsel.core.Category;
import de.legendeninsel.core.ModConfig;
import de.legendeninsel.core.Module;
import de.legendeninsel.util.Theme;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.gui.screen.Screen;
import net.minecraft.client.gui.widget.ButtonWidget;
import net.minecraft.text.Text;

import java.util.ArrayList;
import java.util.List;

/** Mod-Menue: Kategorien links, Modul-Schalter rechts, HUD-Editor unten. */
public class ModMenuScreen extends Screen {
    private final Screen parent;
    private Category selected = null; // null = alle

    public ModMenuScreen(Screen parent) {
        super(Text.literal("Legenden Insel - Mod-Menue"));
        this.parent = parent;
    }

    @Override
    protected void init() {
        final int left = this.width / 2 - 230;
        final int top = 50;

        this.addDrawableChild(ButtonWidget.builder(Text.literal(selected == null ? "> Alle" : "Alle"), b -> {
            selected = null;
            refresh();
        }).dimensions(left, top, 90, 20).build());

        int i = 1;
        for (final Category c : Category.values()) {
            final String label = (c == selected ? "> " : "") + c.displayName;
            this.addDrawableChild(ButtonWidget.builder(Text.literal(label), b -> {
                selected = c;
                refresh();
            }).dimensions(left, top + i * 24, 90, 20).build());
            i++;
        }

        List<Module> list = new ArrayList<>();
        for (Module m : LegendenInselClient.getModuleManager().getModules()) {
            if (selected == null || m.getCategory() == selected) list.add(m);
        }
        final int cols = 2, w = 170, h = 20, gap = 6;
        final int gx = left + 100;
        for (int k = 0; k < list.size(); k++) {
            final Module m = list.get(k);
            int cx = gx + (k % cols) * (w + gap);
            int cy = top + (k / cols) * (h + gap);
            this.addDrawableChild(ButtonWidget.builder(label(m), b -> {
                m.toggle();
                b.setMessage(label(m));
            }).dimensions(cx, cy, w, h).build());
        }

        this.addDrawableChild(ButtonWidget.builder(Text.literal("HUD-Editor"),
                b -> this.client.setScreen(new HudEditorScreen(this)))
                .dimensions(this.width / 2 - 105, this.height - 34, 100, 20).build());
        this.addDrawableChild(ButtonWidget.builder(Text.literal("Schliessen"), b -> this.close())
                .dimensions(this.width / 2 + 5, this.height - 34, 100, 20).build());
    }

    private void refresh() {
        this.clearChildren();
        this.init();
    }

    private Text label(Module m) {
        return Text.literal(m.getName() + ": " + (m.isEnabled() ? "§aAN" : "§cAUS"));
    }

    @Override
    public void render(DrawContext context, int mouseX, int mouseY, float delta) {
        this.renderBackground(context);
        int left = this.width / 2 - 230;
        context.fill(left - 14, 28, left + 100 + 2 * 176 + 8, this.height - 42, 0xC00B1A2E);
        Theme.outline(context, left - 14, 28, 2 * 176 + 122, this.height - 70, Theme.AQUA);
        context.drawCenteredTextWithShadow(this.textRenderer, "LEGENDEN INSEL", this.width / 2, 14, Theme.GOLD);
        super.render(context, mouseX, mouseY, delta);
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
