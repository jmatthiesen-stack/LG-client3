package de.legendeninsel.modules;

import com.mojang.blaze3d.platform.InputConstants;
import de.legendeninsel.LegendenInselClient;
import de.legendeninsel.core.Category;
import de.legendeninsel.core.Setting;
import net.fabricmc.fabric.api.client.keymapping.v1.KeyMappingHelper;
import net.minecraft.client.KeyMapping;
import org.lwjgl.glfw.GLFW;

/** Taste halten = heranzoomen (Standard: C). */
public class ZoomModule extends LogicModule {
    private final KeyMapping key = KeyMappingHelper.registerKeyMapping(new KeyMapping(
            "key.legendeninsel.zoom", InputConstants.Type.KEYSYM, GLFW.GLFW_KEY_C, LegendenInselClient.CATEGORY));
    private final Setting fov = add(Setting.integer("fov", "Zoom-Sichtfeld", 30, 30, 70, 5, ""));
    private final Setting smooth = add(Setting.bool("smooth", "Sanfte Kamera beim Zoomen", true));
    private boolean zooming;
    private int originalFov;
    private boolean originalSmooth;

    public ZoomModule() {
        super("zoom", "Zoom", "Taste C halten zum Heranzoomen.", Category.VISUAL, true);
    }

    @Override
    public void tick() {
        boolean want = key.isDown() && mc().screen == null;
        if (want) {
            if (!zooming) {
                zooming = true;
                originalFov = mc().options.fov().get();
                originalSmooth = mc().options.smoothCamera;
            }
            mc().options.fov().set(fov.asInt());
            if (smooth.asBool()) mc().options.smoothCamera = true;
        } else if (zooming) {
            restore();
        }
    }

    @Override
    public void onDisable() {
        if (zooming) restore();
    }

    private void restore() {
        zooming = false;
        mc().options.fov().set(originalFov);
        mc().options.smoothCamera = originalSmooth;
    }
}
