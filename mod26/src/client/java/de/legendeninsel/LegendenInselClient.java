package de.legendeninsel;

import com.mojang.blaze3d.platform.InputConstants;
import de.legendeninsel.core.ModConfig;
import de.legendeninsel.core.ModuleManager;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientLifecycleEvents;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.keymapping.v1.KeyMappingHelper;
import net.fabricmc.fabric.api.client.rendering.v1.hud.HudElementRegistry;
import net.minecraft.client.KeyMapping;
import net.minecraft.resources.Identifier;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public class LegendenInselClient implements ClientModInitializer {
    public static final String MOD_ID = "legendeninsel";
    public static final Logger LOGGER = LoggerFactory.getLogger("Legenden Insel");
    public static final KeyMapping.Category CATEGORY =
            KeyMapping.Category.register(Identifier.fromNamespaceAndPath(MOD_ID, "main"));

    private static ModuleManager moduleManager;
    private static KeyMapping openMenuKey;

    @Override
    public void onInitializeClient() {
        LOGGER.info("Legenden Insel wird geladen ...");

        moduleManager = new ModuleManager();
        moduleManager.registerDefaults();
        ModConfig.load(moduleManager);

        openMenuKey = KeyMappingHelper.registerKeyMapping(new KeyMapping(
                "key.legendeninsel.open_menu", InputConstants.Type.KEYBOARD, InputConstants.KEY_RSHIFT, CATEGORY));

        ClientTickEvents.END_CLIENT_TICK.register(client -> {
            while (openMenuKey.consumeClick()) {
                if (client.gui.screen() == null) {
                    client.setScreenAndShow(new de.legendeninsel.gui.ModMenuScreen(null));
                }
            }
            if (client.player != null) {
                moduleManager.onTick();
            }
        });

        de.legendeninsel.net.CosmeticSync.init();
        de.legendeninsel.net.EmoteSync.init();
        de.legendeninsel.net.PlusSync.init();
        de.legendeninsel.net.PlusList.init();
        de.legendeninsel.net.MusicSync.init();
        de.legendeninsel.net.ServerRules.init();
        de.legendeninsel.net.TestCommands.init();
        de.legendeninsel.net.FeedSync.init();
        net.fabricmc.fabric.api.client.rendering.v1.LivingEntityRenderLayerRegistrationCallback.EVENT.register(
                (type, renderer, helper, context) -> {
                    if (renderer instanceof net.minecraft.client.renderer.entity.player.AvatarRenderer<?> ar) {
                        @SuppressWarnings("unchecked")
                        var parent = (net.minecraft.client.renderer.entity.RenderLayerParent<
                                net.minecraft.client.renderer.entity.state.AvatarRenderState,
                                net.minecraft.client.model.player.PlayerModel>) ar;
                        helper.register(new de.legendeninsel.render.CosmeticLayer(parent));
                    }
                });
        HudElementRegistry.addLast(Identifier.fromNamespaceAndPath(MOD_ID, "hud"),
                (graphics, delta) -> moduleManager.onRender(graphics));
        ClientLifecycleEvents.CLIENT_STOPPING.register(client -> {
            moduleManager.shutdown();
            ModConfig.save(moduleManager);
        });

        LOGGER.info("Legenden Insel geladen: {} Module.", moduleManager.getModules().size());
    }

    public static KeyMapping getOpenMenuKey() { return openMenuKey; }

    public static ModuleManager getModuleManager() { return moduleManager; }
}
