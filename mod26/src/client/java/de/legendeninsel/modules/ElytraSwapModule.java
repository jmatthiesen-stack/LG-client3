package de.legendeninsel.modules;

import com.mojang.blaze3d.platform.InputConstants;
import de.legendeninsel.LegendenInselClient;
import de.legendeninsel.core.Category;
import de.legendeninsel.core.Setting;
import net.fabricmc.fabric.api.client.keymapping.v1.KeyMappingHelper;
import net.minecraft.client.KeyMapping;
import net.minecraft.network.chat.Component;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.inventory.ContainerInput;
import net.minecraft.world.item.ItemStack;

/** Taste R: Brustplatte und Elytra tauschen, optional danach gleich eine Feuerwerksrakete zuenden. */
public class ElytraSwapModule extends LogicModule {
    private final KeyMapping key = KeyMappingHelper.registerKeyMapping(new KeyMapping(
            "key.legendeninsel.elytra_wechsel", InputConstants.Type.KEYBOARD, InputConstants.KEY_R, LegendenInselClient.CATEGORY));
    private final Setting rocket = add(Setting.bool("rocket", "Rakete nach dem Wechsel zuenden", true));
    private int rocketAt = -1;

    public ElytraSwapModule() {
        super("elytraswap", "Elytra-Wechsel", "Taste R tauscht Brustplatte und Elytra, auf Wunsch mit Rakete. Nur Einzelspieler und legendeninsel.net.",
                Category.COMBAT, false);
    }

    private static boolean isElytra(ItemStack s) { return Assist.itemId(s).equals("elytra"); }
    private static boolean isRocket(ItemStack s) { return Assist.itemId(s).equals("firework_rocket"); }

    @Override
    public void tick() {
        Assist.tick();
        var p = mc().player;
        if (p == null) return;
        if (rocketAt >= 0 && Assist.now() >= rocketAt) {
            rocketAt = -1;
            int r = Assist.findHotbar(ElytraSwapModule::isRocket);
            if (r >= 0 && Assist.allowed()) {
                Assist.select(r);
                mc().gameMode.useItem(p, InteractionHand.MAIN_HAND);
                Assist.restoreIfIdle(0);
            }
        }
        while (key.consumeClick()) {
            if (!Assist.allowed()) { p.sendOverlayMessage(Component.literal("Elytra-Wechsel: auf diesem Server nicht erlaubt.")); continue; }
            if (mc().gui.screen() != null) continue;
            boolean wearingElytra = isElytra(p.getItemBySlot(EquipmentSlot.CHEST));
            int src = Assist.findInventory(wearingElytra ? Assist::isChestArmor : ElytraSwapModule::isElytra);
            if (src < 0) {
                p.sendOverlayMessage(Component.literal(wearingElytra ? "Keine Brustplatte im Inventar." : "Keine Elytra im Inventar."));
                continue;
            }
            int from = Assist.menuSlot(src);
            int id = p.inventoryMenu.containerId;
            mc().gameMode.handleContainerInput(id, from, 0, ContainerInput.PICKUP, p);
            mc().gameMode.handleContainerInput(id, 6, 0, ContainerInput.PICKUP, p);
            mc().gameMode.handleContainerInput(id, from, 0, ContainerInput.PICKUP, p);
            p.sendOverlayMessage(Component.literal(wearingElytra ? "Brustplatte angelegt." : "Elytra angelegt."));
            if (!wearingElytra && rocket.asBool()) rocketAt = Assist.now() + 3;
        }
    }
}
