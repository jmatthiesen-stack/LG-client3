package de.legendeninsel.plugin;

import org.bukkit.Bukkit;
import org.bukkit.Material;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.inventory.InventoryClickEvent;
import org.bukkit.inventory.Inventory;
import org.bukkit.inventory.InventoryHolder;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.inventory.meta.LeatherArmorMeta;
import org.bukkit.Color;
import org.bukkit.ChatColor;

import java.util.ArrayList;
import java.util.List;
import java.util.Set;

/** Kosmetik-Menue (/kosmetik) fuer Spieler ohne Client - und auch fuer alle anderen. */
public final class CosmeticMenu implements Listener {
    private static final int PER_PAGE = 45;

    private static final class Holder implements InventoryHolder {
        int page;
        Inventory inv;

        @Override
        public Inventory getInventory() { return inv; }
    }

    private final LegendenInselPlugin plugin;
    private final ServerCosmetics cosmetics;

    CosmeticMenu(LegendenInselPlugin plugin, ServerCosmetics cosmetics) {
        this.plugin = plugin;
        this.cosmetics = cosmetics;
    }

    void open(Player p, int page) {
        List<ServerCosmetics.Item> all = new ArrayList<>(cosmetics.items().values());
        int pages = Math.max(1, (all.size() + PER_PAGE - 1) / PER_PAGE);
        page = Math.max(0, Math.min(pages - 1, page));
        Holder h = new Holder();
        h.page = page;
        Inventory inv = Bukkit.createInventory(h, 54, ChatColor.GOLD + "Kosmetik " + ChatColor.GRAY + "(" + (page + 1) + "/" + pages + ")");
        h.inv = inv;
        String cur = plugin.selectionOf(p.getUniqueId());
        Set<String> on = new java.util.HashSet<>(List.of(cur.split(",")));
        for (int i = 0; i < PER_PAGE; i++) {
            int idx = page * PER_PAGE + i;
            if (idx >= all.size()) break;
            ServerCosmetics.Item it = all.get(idx);
            boolean worn = on.contains(it.id);
            ItemStack st = new ItemStack(it.group.equals("pet") ? Material.BONE : Material.LEATHER_HELMET);
            ItemMeta m = st.getItemMeta();
            if (m instanceof LeatherArmorMeta lm) lm.setColor(Color.fromRGB(it.color[0], it.color[1], it.color[2]));
            m.setDisplayName((worn ? ChatColor.GREEN : ChatColor.WHITE) + it.name);
            boolean locked = ServerCosmetics.PLUS_IDS.contains(it.id) && !p.hasPermission("legendeninsel.plus");
            m.setLore(List.of(ChatColor.GRAY + groupName(it.group), locked ? ChatColor.GOLD + "Nur mit Legenden Insel Plus" : worn ? ChatColor.GREEN + "Angelegt - klicken zum Ablegen"
                    : ChatColor.YELLOW + "Klicken zum Anlegen"));
            m.setEnchantmentGlintOverride(worn);
            m.addItemFlags(org.bukkit.inventory.ItemFlag.values());
            st.setItemMeta(m);
            inv.setItem(i, st);
        }
        inv.setItem(45, named(Material.ARROW, ChatColor.YELLOW + "Zurueck"));
        inv.setItem(49, named(Material.BARRIER, ChatColor.RED + "Alles ablegen"));
        inv.setItem(53, named(Material.ARROW, ChatColor.YELLOW + "Weiter"));
        p.openInventory(inv);
    }

    private static ItemStack named(Material m, String name) {
        ItemStack s = new ItemStack(m);
        ItemMeta meta = s.getItemMeta();
        meta.setDisplayName(name);
        s.setItemMeta(meta);
        return s;
    }

    static String groupName(String g) {
        return switch (g) {
            case "head" -> "Hut / Kopf";
            case "cape" -> "Cape";
            case "back" -> "Fluegel";
            case "pet" -> "Begleiter";
            case "band" -> "Stirnband";
            case "face" -> "Gesicht";
            case "pack" -> "Rucksack";
            default -> g;
        };
    }

    @EventHandler
    public void onClick(InventoryClickEvent e) {
        if (!(e.getInventory().getHolder() instanceof Holder h) || !(e.getWhoClicked() instanceof Player p)) return;
        e.setCancelled(true);
        if (e.getClickedInventory() != e.getInventory()) return;
        int slot = e.getSlot();
        if (slot == 45) {
            open(p, h.page - 1);
        } else if (slot == 53) {
            open(p, h.page + 1);
        } else if (slot == 49) {
            plugin.setSelection(p.getUniqueId(), "", true);
            open(p, h.page);
        } else if (slot < PER_PAGE) {
            int idx = h.page * PER_PAGE + slot;
            List<ServerCosmetics.Item> all = new ArrayList<>(cosmetics.items().values());
            if (idx < all.size() && ServerCosmetics.PLUS_IDS.contains(all.get(idx).id) && !p.hasPermission("legendeninsel.plus")
                    && !plugin.selectionOf(p.getUniqueId()).contains(all.get(idx).id)) {
                p.sendMessage(ChatColor.GOLD + "Das gibt es nur mit Legenden Insel Plus.");
            } else if (idx < all.size()) {
                plugin.setSelection(p.getUniqueId(), cosmetics.toggle(plugin.selectionOf(p.getUniqueId()), all.get(idx).id), true);
                open(p, h.page);
            }
        }
    }
}
