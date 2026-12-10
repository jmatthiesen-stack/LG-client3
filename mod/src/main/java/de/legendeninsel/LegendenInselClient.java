package de.legendeninsel;

import de.legendeninsel.core.ModConfig;
import de.legendeninsel.core.ModuleManager;
import de.legendeninsel.gui.LegendenTitleScreen;
import de.legendeninsel.gui.ModMenuScreen;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientLifecycleEvents;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.keybinding.v1.KeyBindingHelper;
import net.fabricmc.fabric.api.client.rendering.v1.HudRenderCallback;
import net.minecraft.client.gui.screen.TitleScreen;
import net.minecraft.client.option.KeyBinding;
import net.minecraft.client.util.InputUtil;
import org.lwjgl.glfw.GLFW;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public class LegendenInselClient implements ClientModInitializer {
    public static final String MOD_ID = "legendeninsel";
    public static final Logger LOGGER = LoggerFactory.getLogger("Legenden Insel");

    private static ModuleManager moduleManager;
    private static KeyBinding openMenuKey;

    @Override
    public void onInitializeClient() {
        LOGGER.info("Legenden Insel wird geladen ...");

        moduleManager = new ModuleManager();
        moduleManager.registerDefaults();
        ModConfig.load(moduleManager);

        // Mod-Menue: Standardtaste Rechte Shift (unter Steuerung aenderbar)
        openMenuKey = KeyBindingHelper.registerKeyBinding(new KeyBinding(
                "key.legendeninsel.open_menu",
                InputUtil.Type.KEYSYM,
                GLFW.GLFW_KEY_RIGHT_SHIFT,
                "key.categories.legendeninsel"));

        ClientTickEvents.END_CLIENT_TICK.register(client -> {
            // Eigenes Hauptmenue statt des Standard-Titelbildschirms
            if (client.currentScreen instanceof TitleScreen) {
                client.setScreen(new LegendenTitleScreen());
            }
            while (openMenuKey.wasPressed()) {
                if (client.currentScreen == null) {
                    client.setScreen(new ModMenuScreen(null));
                }
            }
            if (client.player != null) {
                moduleManager.onTick();
            }
        });

        de.legendeninsel.net.CosmeticSync.init();
        net.fabricmc.fabric.api.client.rendering.v1.LivingEntityFeatureRendererRegistrationCallback.EVENT.register(
                (entityType, entityRenderer, registrationHelper, context) -> {
                    if (entityRenderer instanceof net.minecraft.client.render.entity.PlayerEntityRenderer) {
                        registrationHelper.register(new de.legendeninsel.render.CosmeticFeature(
                                (net.minecraft.client.render.entity.PlayerEntityRenderer) entityRenderer));
                    }
                });

        HudRenderCallback.EVENT.register((drawContext, tickDelta) -> moduleManager.onRender(drawContext));
        ClientLifecycleEvents.CLIENT_STOPPING.register(client -> {
            moduleManager.shutdown();
            ModConfig.save(moduleManager);
        });

        LOGGER.info("Legenden Insel geladen: {} Module.", moduleManager.getModules().size());
    }

    public static KeyBinding getOpenMenuKey() {
        return openMenuKey;
    }

    public static ModuleManager getModuleManager() {
        return moduleManager;
    }
}
