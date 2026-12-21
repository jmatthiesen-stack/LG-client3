package de.legendeninsel.plugin;

import de.legendeninsel.plugin.feed.FeedException;
import de.legendeninsel.plugin.feed.FeedServer;
import de.legendeninsel.plugin.feed.FeedStore;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.event.ClickEvent;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.text.format.TextDecoration;
import org.bukkit.Bukkit;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.entity.Player;
import org.bukkit.plugin.java.JavaPlugin;

import java.io.IOException;
import java.io.InputStream;
import java.time.LocalTime;
import java.time.ZoneId;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/** Verbindet den Feed (Webserver + Daten) mit Minecraft: Befehle, Moment-Ansage, Sitzung fuer den Client. */
public final class FeedService {
    private final JavaPlugin plugin;
    private FeedStore store;
    private FeedServer server;
    private String url;
    private final Map<String, byte[]> files = new HashMap<>();

    public FeedService(JavaPlugin plugin) {
        this.plugin = plugin;
    }

    public boolean running() { return server != null; }

    public void start() {
        var cfg = plugin.getConfig();
        if (!cfg.getBoolean("feed.enabled", false)) {
            plugin.getLogger().info("Feed ist aus (feed.enabled: false in der config.yml).");
            return;
        }
        try {
            ZoneId zone = ZoneId.of(cfg.getString("feed.timezone", "Europe/Berlin"));
            store = new FeedStore(plugin.getDataFolder().toPath().resolve("feed"), System::currentTimeMillis, zone);
            store.configureMoment(LocalTime.parse(cfg.getString("feed.moment-from", "10:00")),
                    LocalTime.parse(cfg.getString("feed.moment-to", "21:00")), cfg.getInt("feed.moment-minutes", 10));
            url = cfg.getString("feed.public-url", "http://localhost:8085").replaceAll("/+$", "");
            server = new FeedServer(store, plugin.getLogger(), this::resource);
            server.start(cfg.getInt("feed.port", 8085));
        } catch (IOException | RuntimeException e) {
            plugin.getLogger().warning("Feed konnte nicht starten: " + e);
            server = null;
            store = null;
            return;
        }
        Bukkit.getScheduler().runTaskTimer(plugin, this::tick, 600L, 400L);
        plugin.getLogger().info("Feed erreichbar unter " + url);
    }

    public void stop() {
        if (server != null) server.stop();
        server = null;
    }

    private byte[] resource(String name) {
        return files.computeIfAbsent(name, n -> {
            try (InputStream in = plugin.getResource("feed/" + n)) {
                return in == null ? new byte[0] : in.readAllBytes();
            } catch (IOException e) {
                return new byte[0];
            }
        }).clone();
    }

    private void tick() {
        try {
            if (store != null && store.shouldAnnounce()) {
                Component msg = Component.text("[Moment] ", NamedTextColor.GOLD, TextDecoration.BOLD)
                        .append(Component.text("Es ist Moment-Zeit! Mach jetzt ein Foto: ", NamedTextColor.WHITE))
                        .append(Component.text(url, NamedTextColor.AQUA, TextDecoration.UNDERLINED)
                                .clickEvent(ClickEvent.openUrl(url)));
                Bukkit.broadcast(msg);
            }
        } catch (RuntimeException e) {
            plugin.getLogger().warning("Feed-Moment: " + e);
        }
    }

    /** Fuer den Client (Screenshot posten): Adresse und Sitzungs-Token des Spielers. */
    public String sessionFor(Player p) {
        if (store == null) return null;
        try {
            return url + ";" + store.session(p.getUniqueId().toString(), p.getName()).get("token");
        } catch (FeedException e) {
            return null;
        }
    }

    public boolean command(CommandSender sender, Command cmd, String[] args) {
        if (cmd.getName().equalsIgnoreCase("feedadmin")) return admin(sender, args);
        if (!(sender instanceof Player p)) {
            sender.sendMessage("Nur im Spiel.");
            return true;
        }
        if (store == null) {
            p.sendMessage(Component.text("Der Feed ist auf diesem Server nicht eingeschaltet.", NamedTextColor.RED));
            return true;
        }
        try {
            String code = store.newLoginCode(p.getUniqueId().toString(), p.getName());
            p.sendMessage(Component.text("Dein Feed-Code: ", NamedTextColor.GOLD)
                    .append(Component.text(code, NamedTextColor.AQUA, TextDecoration.BOLD)
                            .clickEvent(ClickEvent.copyToClipboard(code)))
                    .append(Component.text("  (10 Minuten gueltig, Klick = kopieren)", NamedTextColor.GRAY)));
            p.sendMessage(Component.text("Oeffne auf dem Handy: ", NamedTextColor.GOLD)
                    .append(Component.text(url, NamedTextColor.AQUA, TextDecoration.UNDERLINED)
                            .clickEvent(ClickEvent.openUrl(url))));
        } catch (RuntimeException e) {
            p.sendMessage(Component.text("Fehler: " + e.getMessage(), NamedTextColor.RED));
        }
        return true;
    }

    private boolean admin(CommandSender s, String[] a) {
        if (!s.hasPermission("legendeninsel.feedadmin")) {
            s.sendMessage(Component.text("Dafuer fehlt dir die Berechtigung.", NamedTextColor.RED));
            return true;
        }
        if (store == null) {
            s.sendMessage("Der Feed ist nicht eingeschaltet.");
            return true;
        }
        try {
            if (a.length == 1 && a[0].equalsIgnoreCase("list")) {
                List<FeedStore.Post> hidden = store.hiddenPosts();
                s.sendMessage("Versteckte (gemeldete) Beitraege: " + hidden.size());
                for (FeedStore.Post p : hidden) {
                    s.sendMessage(" " + p.id + " von " + p.name + ": " + p.text + "  [" + url + "/img/" + p.id + ".jpg]");
                }
            } else if (a.length == 2 && a[0].equalsIgnoreCase("delete")) {
                store.delete(null, a[1], true);
                s.sendMessage("Geloescht.");
            } else if (a.length == 2 && a[0].equalsIgnoreCase("unhide")) {
                store.unhide(a[1]);
                s.sendMessage("Wieder sichtbar.");
            } else if (a.length == 2 && (a[0].equalsIgnoreCase("ban") || a[0].equalsIgnoreCase("unban"))) {
                store.setBanned(a[1], a[0].equalsIgnoreCase("ban"));
                s.sendMessage(a[1] + (a[0].equalsIgnoreCase("ban") ? " ist vom Feed gesperrt." : " darf wieder posten."));
            } else {
                s.sendMessage("/feedadmin list | delete <id> | unhide <id> | ban <Spieler> | unban <Spieler>");
            }
        } catch (FeedException e) {
            s.sendMessage(e.getMessage());
        }
        return true;
    }
}
