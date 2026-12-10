package de.legendeninsel.core;

import de.legendeninsel.modules.ArmorStatusModule;
import de.legendeninsel.modules.ClockModule;
import de.legendeninsel.modules.CoordsModule;
import de.legendeninsel.modules.CpsModule;
import de.legendeninsel.modules.FpsModule;
import de.legendeninsel.modules.KeystrokesModule;
import de.legendeninsel.modules.PingModule;
import de.legendeninsel.modules.PotionStatusModule;
import de.legendeninsel.modules.ToggleSprintModule;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gui.DrawContext;

import java.util.ArrayList;
import java.util.List;

public class ModuleManager {
    private final List<Module> modules = new ArrayList<>();

    public void registerDefaults() {
        register(new FpsModule());
        register(new CpsModule());
        register(new PingModule());
        register(new CoordsModule());
        register(new ClockModule());
        register(new KeystrokesModule());
        register(new ArmorStatusModule());
        register(new PotionStatusModule());
        register(new ToggleSprintModule());
    }

    public void register(Module module) {
        modules.add(module);
    }

    public void onTick() {
        for (Module m : modules) {
            if (m.isEnabled()) m.tick();
        }
    }

    public void onRender(DrawContext context) {
        MinecraftClient mc = MinecraftClient.getInstance();
        if (mc.options.hudHidden || mc.player == null) return;
        for (Module m : modules) {
            if (m.isEnabled()) m.render(context);
        }
    }

    public List<Module> getModules() {
        return modules;
    }
}
