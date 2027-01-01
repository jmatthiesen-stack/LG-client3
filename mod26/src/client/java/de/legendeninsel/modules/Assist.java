package de.legendeninsel.modules;

import net.minecraft.client.Minecraft;
import net.minecraft.core.Holder;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.tags.ItemTags;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.enchantment.Enchantment;
import net.minecraft.world.item.enchantment.Enchantments;
import net.minecraft.world.phys.EntityHitResult;

import java.util.function.Predicate;

/** Gemeinsame Hilfen fuer die Kampf-Helfer: Erlaubnis, Hotbar-Suche und Slot-Wechsel mit Zurueckwechseln. */
public final class Assist {
    private Assist() {}

    private static int previousSlot = -1;
    private static int lastSwapTick = -100;
    private static int tickCounter;
    private static int claimedTick = -1;

    /** Nur im Einzelspieler und auf legendeninsel.net. Auf fremden Servern sind die Helfer aus. */
    public static boolean allowed() {
        Minecraft mc = Minecraft.getInstance();
        if (mc.player == null) return false;
        if (mc.getSingleplayerServer() != null) return true;
        var s = mc.getCurrentServer();
        if (s == null || s.ip == null) return false;
        String ip = s.ip.trim().toLowerCase();
        int colon = ip.indexOf(':');
        if (colon > 0) ip = ip.substring(0, colon);
        return ip.equals("legendeninsel.net") || ip.endsWith(".legendeninsel.net");
    }

    /** Zaehlt mit der Spielzeit der Welt; jeder Helfer ruft das zu Beginn seines Ticks auf. */
    public static void tick() {
        var lvl = Minecraft.getInstance().level;
        if (lvl != null) tickCounter = (int) lvl.getGameTime();
    }

    public static int now() { return tickCounter; }

    /** Ein Helfer pro Tick darf den Slot waehlen (der zuerst registrierte gewinnt). */
    public static boolean claim() {
        if (claimedTick == tickCounter) return false;
        claimedTick = tickCounter;
        return true;
    }

    public static String itemId(ItemStack s) {
        if (s == null || s.isEmpty()) return "";
        return BuiltInRegistries.ITEM.getKey(s.getItem()).getPath();
    }

    public static boolean isMace(ItemStack s) { return itemId(s).equals("mace"); }

    public static boolean isAxe(ItemStack s) { return !s.isEmpty() && s.is(ItemTags.AXES); }

    public static boolean isChestArmor(ItemStack s) { return !s.isEmpty() && s.is(ItemTags.CHEST_ARMOR); }

    public static boolean hasBreach(ItemStack s) {
        if (s.isEmpty()) return false;
        for (Holder<Enchantment> h : s.getEnchantments().keySet()) {
            if (h.is(Enchantments.BREACH)) return true;
        }
        return false;
    }

    /** Erster Hotbar-Slot (0-8), der zum Test passt, sonst -1. */
    public static int findHotbar(Predicate<ItemStack> test) {
        var inv = Minecraft.getInstance().player.getInventory();
        for (int i = 0; i < 9; i++) if (test.test(inv.getItem(i))) return i;
        return -1;
    }

    /** Erster Slot im Inventar (0-35, 0-8 ist die Hotbar), sonst -1. */
    public static int findInventory(Predicate<ItemStack> test) {
        var inv = Minecraft.getInstance().player.getInventory();
        for (int i = 0; i < 36; i++) if (test.test(inv.getItem(i))) return i;
        return -1;
    }

    /** Menue-Slot im Spieler-Inventar fuer einen Inventar-Index (Hotbar 36-44, Rest 9-35). */
    public static int menuSlot(int inventoryIndex) { return inventoryIndex < 9 ? 36 + inventoryIndex : inventoryIndex; }

    public static void select(int slot) {
        var inv = Minecraft.getInstance().player.getInventory();
        if (inv.getSelectedSlot() == slot) return;
        if (previousSlot < 0) previousSlot = inv.getSelectedSlot();
        inv.setSelectedSlot(slot);
        lastSwapTick = tickCounter;
    }

    public static void restoreIfIdle(int idleTicks) {
        if (previousSlot < 0) return;
        if (tickCounter - lastSwapTick < idleTicks) return;
        var inv = Minecraft.getInstance().player.getInventory();
        inv.setSelectedSlot(previousSlot);
        previousSlot = -1;
    }

    public static void forgetSwap() { previousSlot = -1; }

    public static LivingEntity target() {
        Minecraft mc = Minecraft.getInstance();
        if (mc.hitResult instanceof EntityHitResult e && e.getEntity() instanceof LivingEntity l && l != mc.player) return l;
        return null;
    }

    public static boolean attackHeld() { return Minecraft.getInstance().options.keyAttack.isDown(); }

    public static boolean falling() {
        Player p = Minecraft.getInstance().player;
        return !p.onGround() && p.getDeltaMovement().y < -0.35;
    }
}
