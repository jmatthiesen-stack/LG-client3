package de.legendeninsel.core;

import de.legendeninsel.modules.AfkModule;
import de.legendeninsel.modules.ArmorStatusModule;
import de.legendeninsel.modules.BiomeModule;
import de.legendeninsel.modules.CompassModule;
import de.legendeninsel.modules.CosmeticsModule;
import de.legendeninsel.modules.DurabilityModule;
import de.legendeninsel.modules.MemoryModule;
import de.legendeninsel.modules.NametagModule;
import de.legendeninsel.modules.SpeedModule;
import de.legendeninsel.modules.StyleModule;
import de.legendeninsel.modules.WaypointModule;
import de.legendeninsel.modules.WorldTimeModule;
import de.legendeninsel.modules.ZoomModule;
import de.legendeninsel.modules.ClockModule;
import de.legendeninsel.modules.CoordsModule;
import de.legendeninsel.modules.CpsModule;
import de.legendeninsel.modules.FpsModule;
import de.legendeninsel.modules.FriendsModule;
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
        register(new SpeedModule());
        register(new BiomeModule());
        register(new WorldTimeModule());
        register(new MemoryModule());
        register(new DurabilityModule());
        register(new CompassModule());
        register(new WaypointModule());
        register(new ZoomModule());
        register(new CosmeticsModule());
        register(new NametagModule());
        register(new FriendsModule());
        register(new AfkModule());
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

    public void onRender(DrawContext context) {
        MinecraftClient mc = MinecraftClient.getInstance();
        if (mc.options.hudHidden || mc.player == null) return;
        for (Module m : modules) {
            if (m.isEnabled()) m.render(context);
        }
    }

    /** Beim Beenden: laufende Effekte (z.B. Zoom) sauber zuruecksetzen. */
    public void shutdown() {
        for (Module m : modules) m.onDisable();
    }

    public List<Module> getModules() {
        return modules;
    }
}
