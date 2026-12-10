package de.legendeninsel.modules;

import de.legendeninsel.core.Category;
import de.legendeninsel.core.Setting;
import net.fabricmc.fabric.api.client.keybinding.v1.KeyBindingHelper;
import net.minecraft.client.option.KeyBinding;
import net.minecraft.client.util.InputUtil;
import org.lwjgl.glfw.GLFW;

/** Taste halten = heranzoomen (Standard: C). */
public class ZoomModule extends LogicModule {
    private final KeyBinding key = KeyBindingHelper.registerKeyBinding(new KeyBinding(
            "key.legendeninsel.zoom", InputUtil.Type.KEYSYM, GLFW.GLFW_KEY_C, "key.categories.legendeninsel"));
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
        boolean want = key.isPressed() && mc().currentScreen == null;
        if (want) {
            if (!zooming) {
                zooming = true;
                originalFov = mc().options.getFov().getValue();
                originalSmooth = mc().options.smoothCameraEnabled;
            }
            mc().options.getFov().setValue(fov.asInt());
            if (smooth.asBool()) mc().options.smoothCameraEnabled = true;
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
        mc().options.getFov().setValue(originalFov);
        mc().options.smoothCameraEnabled = originalSmooth;
    }
}
