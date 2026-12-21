package de.legendeninsel.plugin;

import org.bukkit.Bukkit;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.event.player.PlayerRegisterChannelEvent;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.plugin.messaging.PluginMessageListener;

import java.nio.charset.StandardCharsets;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashSet;
import java.util.Map;
import java.util.Set;
import java.util.UUID;

/**
 * Legenden-Insel-Plugin: leitet die Kosmetik-Auswahl der Clients an alle anderen Clients weiter.
 * Protokoll (Kanal "legendeninsel:cosmetics", reiner UTF-8-Text):
 *   Client -> Server: "id1,id2,id3"          (eigene Auswahl, leer = nichts)
 *   Server -> Client: "<uuid>;id1,id2,id3"   (Auswahl eines Spielers; leer = abgelegt)
 */
public class LegendenInselPlugin extends JavaPlugin implements Listener, PluginMessageListener {
    public static final String CHANNEL = "legendeninsel:cosmetics";
    /** Server -> Client: "id1,id2" = Module, die auf diesem Server gesperrt sind (config.yml: disabled-modules). */
    public static final String RULES = "legendeninsel:rules";
    /**
     * Emotes (auch Doppel-Emotes). Client -> Server: "play;id;partnerUuid|-" oder "stop";
     * Server -> Client: "uuid;id;partnerUuid|-" oder "uuid;stop" (nur an Spieler in der Naehe).
     */
    public static final String EMOTE = "legendeninsel:emote";
    /** Legenden Insel Plus: Server -> Client "1" oder "0" (Berechtigung legendeninsel.plus). */
    public static final String PLUS = "legendeninsel:plus";
    /** Server -> Client: "uuid:1,uuid:0" = Spieler mit Legenden-Client (1 = mit Plus). */
    public static final String PLUSLIST = "legendeninsel:pluslist";
    /**
     * Musik am Nametag (nur Plus). Client -> Server: "set;u|o;Text" oder "clear";
     * Server -> Client: "uuid;u|o;Text" oder "uuid;clear".
     */
    /** Client -> Server: "session" holt Adresse und Zugang zum Feed; Server -> Client: "url;token". */
    public static final String FEED = "legendeninsel:feed";
    public static final String MUSIC = "legendeninsel:music";
    private static final double EMOTE_RANGE = 64.0;
    private static final int MAX_IDS = 64;
    private static final int MAX_LEN = 24;

    private final Map<UUID, String> selections = new HashMap<>();
    private final Set<UUID> modded = new HashSet<>();
    private final Set<UUID> emoters = new HashSet<>();
    private final Map<UUID, Long> lastEmote = new HashMap<>();
    private final Set<UUID> plusAware = new HashSet<>();
    private final Set<UUID> plusListAware = new HashSet<>();
    private final Set<UUID> musicAware = new HashSet<>();
    private final Map<UUID, String> musicLines = new HashMap<>();   // "u|o;Text"
    private final Map<UUID, Long> lastMusic = new HashMap<>();
    private ServerCosmetics serverCosmetics;
    private FeedService feed;

    private void sendPlus(Player p) {
        p.sendPluginMessage(this, PLUS, (p.hasPermission("legendeninsel.plus") ? "1" : "0").getBytes(StandardCharsets.UTF_8));
    }
    private CosmeticMenu menu;

    /** Liste aller Spieler mit Legenden-Client und ihrem Plus-Status an einen Client schicken. */
    private void sendPlusList(Player to) {
        StringBuilder sb = new StringBuilder();
        for (Player p : Bukkit.getOnlinePlayers()) {
            if (!plusAware.contains(p.getUniqueId())) continue;
            if (sb.length() > 0) sb.append(',');
            sb.append(p.getUniqueId()).append(':').append(p.hasPermission("legendeninsel.plus") ? '1' : '0');
        }
        to.sendPluginMessage(this, PLUSLIST, sb.toString().getBytes(StandardCharsets.UTF_8));
    }

    private void sendMusic(Player to, UUID who, String line) {
        to.sendPluginMessage(this, MUSIC, (who + ";" + (line == null ? "clear" : line)).getBytes(StandardCharsets.UTF_8));
    }

    private void broadcastMusic(UUID who, String line) {
        for (Player p : Bukkit.getOnlinePlayers()) {
            if (musicAware.contains(p.getUniqueId()) && !p.getUniqueId().equals(who)) sendMusic(p, who, line);
        }
    }

    /** Client meldet seinen Titel: nur mit Plus, begrenzt in Laenge und Haeufigkeit. */
    private void handleMusic(Player player, byte[] message) {
        if (message.length > 200) return;
        UUID id = player.getUniqueId();
        String msg = new String(message, StandardCharsets.UTF_8);
        if (msg.equals("clear")) {
            if (musicLines.remove(id) != null) broadcastMusic(id, null);
            return;
        }
        String[] parts = msg.split(";", 3);
        if (parts.length < 3 || !parts[0].equals("set") || !(parts[1].equals("u") || parts[1].equals("o"))) return;
        if (!player.hasPermission("legendeninsel.plus")) return;
        long now = System.currentTimeMillis();
        if (now - lastMusic.getOrDefault(id, 0L) < 1500) return;
        lastMusic.put(id, now);
        String text = parts[2].replaceAll("[\\p{Cntrl}\u00a7]", "").trim();
        if (text.length() > 80) text = text.substring(0, 80);
        if (text.isEmpty()) return;
        String line = parts[1] + ";" + text;
        musicLines.put(id, line);
        broadcastMusic(id, line);
    }

    boolean isModded(UUID id) { return modded.contains(id); }

    String selectionOf(UUID id) { return selections.getOrDefault(id, ""); }

    /** Auswahl setzen (Menue oder Client) und den Clients mitteilen; Menue-Auswahl wird gespeichert. */
    void setSelection(UUID id, String csv, boolean fromMenu) {
        selections.put(id, csv);
        if (fromMenu) serverCosmetics.saveSelection(id, csv);
        broadcast(id, csv);
    }

    @Override
    public void onEnable() {
        Bukkit.getMessenger().registerIncomingPluginChannel(this, CHANNEL, this);
        Bukkit.getMessenger().registerOutgoingPluginChannel(this, CHANNEL);
        Bukkit.getMessenger().registerOutgoingPluginChannel(this, RULES);
        Bukkit.getMessenger().registerIncomingPluginChannel(this, EMOTE, this);
        Bukkit.getMessenger().registerOutgoingPluginChannel(this, EMOTE);
        Bukkit.getMessenger().registerOutgoingPluginChannel(this, PLUS);
        Bukkit.getMessenger().registerOutgoingPluginChannel(this, PLUSLIST);
        Bukkit.getMessenger().registerOutgoingPluginChannel(this, MUSIC);
        Bukkit.getMessenger().registerIncomingPluginChannel(this, MUSIC, this);
        Bukkit.getScheduler().runTaskTimer(this, () -> {
            for (Player p : Bukkit.getOnlinePlayers()) {
                if (plusAware.contains(p.getUniqueId())) sendPlus(p);
                if (plusListAware.contains(p.getUniqueId())) sendPlusList(p);
            }
        }, 100L, 200L);
        saveDefaultConfig();
        Bukkit.getMessenger().registerOutgoingPluginChannel(this, FEED);
        Bukkit.getMessenger().registerIncomingPluginChannel(this, FEED, this);
        feed = new FeedService(this);
        feed.start();
        serverCosmetics = new ServerCosmetics(this);
        menu = new CosmeticMenu(this, serverCosmetics);
        getServer().getPluginManager().registerEvents(menu, this);
        Bukkit.getPluginManager().registerEvents(this, this);
        getLogger().info("Legenden Insel: Kosmetik-Synchronisierung aktiv.");
    }

    @Override
    public void onDisable() {
        if (feed != null) feed.stop();
        if (serverCosmetics != null) serverCosmetics.removeAll();
        Bukkit.getMessenger().unregisterIncomingPluginChannel(this);
        Bukkit.getMessenger().unregisterOutgoingPluginChannel(this);
    }

    /** Nur harmlose Kennungen (a-z, 0-9, _) durchlassen. */
    static String sanitize(String raw) {
        Set<String> out = new LinkedHashSet<>();
        for (String id : raw.split(",")) {
            id = id.trim();
            if (!id.isEmpty() && id.length() <= MAX_LEN && id.matches("[a-z0-9_]+")) out.add(id);
            if (out.size() >= MAX_IDS) break;
        }
        return String.join(",", out);
    }

    @Override
    public void onPluginMessageReceived(String channel, Player player, byte[] message) {
        if (EMOTE.equals(channel)) {
            handleEmote(player, message);
            return;
        }
        if (MUSIC.equals(channel)) {
            handleMusic(player, message);
            return;
        }
        if (FEED.equals(channel)) {
            if (feed != null && message.length < 32 && new String(message, StandardCharsets.UTF_8).equals("session")) {
                String s = feed.sessionFor(player);
                if (s != null) player.sendPluginMessage(this, FEED, s.getBytes(StandardCharsets.UTF_8));
            }
            return;
        }
        if (!CHANNEL.equals(channel) || message.length > 512) return;
        String csv = sanitize(new String(message, StandardCharsets.UTF_8));
        modded.add(player.getUniqueId());
        selections.put(player.getUniqueId(), csv);
        broadcast(player.getUniqueId(), csv);
        serverCosmetics.refreshVisibility();
    }

    /** Ein Client meldet den Kanal an: ihm alle bisherigen Auswahlen schicken. */
    @EventHandler
    public void onRegister(PlayerRegisterChannelEvent e) {
        if (RULES.equals(e.getChannel())) {
            String rules = sanitize(String.join(",", getConfig().getStringList("disabled-modules")));
            if (!rules.isEmpty()) e.getPlayer().sendPluginMessage(this, RULES, rules.getBytes(StandardCharsets.UTF_8));
            return;
        }
        if (EMOTE.equals(e.getChannel())) {
            emoters.add(e.getPlayer().getUniqueId());
            return;
        }
        if (PLUS.equals(e.getChannel())) {
            plusAware.add(e.getPlayer().getUniqueId());
            sendPlus(e.getPlayer());
            return;
        }
        if (PLUSLIST.equals(e.getChannel())) {
            plusListAware.add(e.getPlayer().getUniqueId());
            sendPlusList(e.getPlayer());
            return;
        }
        if (MUSIC.equals(e.getChannel())) {
            musicAware.add(e.getPlayer().getUniqueId());
            for (Map.Entry<UUID, String> en : musicLines.entrySet()) {
                if (!en.getKey().equals(e.getPlayer().getUniqueId())) sendMusic(e.getPlayer(), en.getKey(), en.getValue());
            }
            return;
        }
        if (!CHANNEL.equals(e.getChannel())) return;
        Player joiner = e.getPlayer();
        modded.add(joiner.getUniqueId());
        serverCosmetics.refreshVisibility();
        for (Map.Entry<UUID, String> en : selections.entrySet()) {
            if (!en.getValue().isEmpty() && !en.getKey().equals(joiner.getUniqueId())) {
                send(joiner, en.getKey(), en.getValue());
            }
        }
    }

    @EventHandler
    public void onJoin(org.bukkit.event.player.PlayerJoinEvent e) {
        UUID id = e.getPlayer().getUniqueId();
        Bukkit.getScheduler().runTaskLater(this, () -> {
            String saved = serverCosmetics.savedSelection(id);
            if (!saved.isEmpty() && !selections.containsKey(id)) {
                selections.put(id, saved);
                broadcast(id, saved);
            }
        }, 40L);   // erst abwarten, ob ein Client seine eigene Auswahl meldet
    }

    @Override
    public boolean onCommand(org.bukkit.command.CommandSender sender, org.bukkit.command.Command cmd, String label,
                             String[] args) {
        if (cmd.getName().equalsIgnoreCase("feed") || cmd.getName().equalsIgnoreCase("feedadmin")) {
            return feed.command(sender, cmd, args);
        }
        if (!(sender instanceof Player p)) {
            sender.sendMessage("Nur im Spiel.");
            return true;
        }
        menu.open(p, 0);
        return true;
    }

    @EventHandler
    public void onQuit(PlayerQuitEvent e) {
        UUID id = e.getPlayer().getUniqueId();
        modded.remove(id);
        serverCosmetics.forget(id);
        plusAware.remove(id);
        plusListAware.remove(id);
        musicAware.remove(id);
        lastMusic.remove(id);
        if (musicLines.remove(id) != null) broadcastMusic(id, null);
        if (emoters.remove(id)) emoteBroadcast(e.getPlayer(), id + ";stop");
        lastEmote.remove(id);
        if (selections.remove(id) != null) broadcast(id, "");
    }

    private void broadcast(UUID who, String csv) {
        for (Player p : Bukkit.getOnlinePlayers()) {
            if (modded.contains(p.getUniqueId()) && !p.getUniqueId().equals(who)) send(p, who, csv);
        }
    }

    private void send(Player to, UUID who, String csv) {
        to.sendPluginMessage(this, CHANNEL, (who + ";" + csv).getBytes(StandardCharsets.UTF_8));
    }

    /** Emote eines Spielers an alle Spieler in der Naehe (gleiche Welt) weitergeben. */
    private void handleEmote(Player player, byte[] message) {
        if (message.length > 128) return;
        long now = System.currentTimeMillis();
        Long last = lastEmote.get(player.getUniqueId());
        if (last != null && now - last < 250) return;   // nicht zuspammen
        lastEmote.put(player.getUniqueId(), now);
        String text = new String(message, StandardCharsets.UTF_8);
        UUID me = player.getUniqueId();
        emoters.add(me);
        if (text.equals("stop")) {
            emoteBroadcast(player, me + ";stop");
            return;
        }
        String[] p = text.split(";");
        if (p.length < 2 || !p[0].equals("play") || !p[1].matches("[a-z0-9_]{1,24}")) return;
        String partner = "-";
        if (p.length > 2 && !p[2].equals("-")) {
            try {
                partner = UUID.fromString(p[2]).toString();
            } catch (IllegalArgumentException ex) {
                partner = "-";
            }
        }
        emoteBroadcast(player, me + ";" + p[1] + ";" + partner);
    }

    private void emoteBroadcast(Player from, String payload) {
        byte[] data = payload.getBytes(StandardCharsets.UTF_8);
        for (Player p : Bukkit.getOnlinePlayers()) {
            if (p.equals(from) || !emoters.contains(p.getUniqueId())) continue;
            if (!p.getWorld().equals(from.getWorld())) continue;
            if (p.getLocation().distanceSquared(from.getLocation()) > EMOTE_RANGE * EMOTE_RANGE) continue;
            p.sendPluginMessage(this, EMOTE, data);
        }
    }
}
