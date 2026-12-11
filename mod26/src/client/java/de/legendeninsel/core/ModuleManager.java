package de.legendeninsel.core;

import de.legendeninsel.modules.*;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;

import java.util.ArrayList;
import java.util.List;

public class ModuleManager {
    private final List<Module> modules = new ArrayList<>();

    public void registerDefaults() {
        register(new FpsModule());
        register(new CpsModule());
        register(new CoordsModule());
        register(new ClockModule());
        register(new KeystrokesModule());
        register(new ToggleSprintModule());
        register(new MemoryModule());
        register(new ZoomModule());
        register(new StyleModule());
    }

    public void register(Module module) {
        modules.add(module);
    }

    public void onTick() {
        for (Module m : modules) {
            if (m.isEnabled()) m.tick();
        }
    }

    public void onRender(GuiGraphicsExtractor context) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.options.hideGui || mc.player == null) return;
        for (Module m : modules) {
            if (m.isEnabled()) m.render(context);
        }
    }

    public void shutdown() {
        for (Module m : modules) m.onDisable();
    }

    public List<Module> getModules() {
        return modules;
    }
}
