package de.legendeninsel.modules;

import de.legendeninsel.core.Category;
import com.mojang.blaze3d.platform.InputConstants;
import de.legendeninsel.LegendenInselClient;
import net.fabricmc.fabric.api.client.keymapping.v1.KeyMappingHelper;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.multiplayer.PlayerInfo;
import net.minecraft.client.player.AbstractClientPlayer;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;

import de.legendeninsel.core.Module;
import de.legendeninsel.core.Setting;
import de.legendeninsel.util.Theme;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Set;

/** Freundesliste: online-Anzeige, Beitritts-Meldung und Hervorhebung im Nametag. Taste K oeffnet die Liste. */
public class FriendsModule extends Module {
    private static FriendsModule instance;

    private final KeyMapping key = KeyMappingHelper.registerKeyMapping(new KeyMapping(
            "key.legendeninsel.friends", InputConstants.Type.KEYBOARD, InputConstants.KEY_K, LegendenInselClient.CATEGORY));
    private final Setting hud = add(Setting.bool("hud", "Freunde im HUD anzeigen", true));
    private final Setting notify = add(Setting.bool("notify", "Meldung bei Beitritt/Verlassen", true));
    private final Setting highlight = add(Setting.bool("highlight", "Freunde im Nametag hervorheben", true));
    private final Set<String> friends = new LinkedHashSet<>();
    private Set<String> lastOnline = new HashSet<>();
    private Object lastHandler;
    private int settle;
    private boolean launcherImported;

    public FriendsModule() {
        super("friends", "Freunde", "Freundesliste (Taste K): wer ist online, Meldungen, Hervorhebung.",
                Category.SOCIAL, true, 150, 140);
        addSize();
        instance = this;
    }

    // ----------------------------------------------------------------- Zugriff
    public static FriendsModule get() { return instance; }

    public static boolean isFriend(String name) {
        return instance != null && instance.isFriendName(name);
    }

    public static boolean highlight() {
        return instance != null && instance.highlight.asBool();
    }

    /** Gespeicherte Schreibweise der Freunde. */
    public List<String> names() {
        return new ArrayList<>(friends);
    }

    public boolean addFriend(String name) {
        name = name.trim();
        if (!name.matches("[A-Za-z0-9_]{1,16}")) return false;
        return friends.add(name);
    }

    public void remove(String name) {
        friends.removeIf(f -> f.equalsIgnoreCase(name));
    }

    public boolean isFriendName(String name) {
        for (String f : friends) if (f.equalsIgnoreCase(name)) return true;
        return false;
    }

    /** Alle Spieler auf dem aktuellen Server (Namen). */
    public static List<String> onlinePlayers() {
        List<String> out = new ArrayList<>();
        var h = net.minecraft.client.Minecraft.getInstance().getConnection();
        if (h == null) return out;
        for (PlayerInfo e : h.getOnlinePlayers()) {
            String n = e.getProfile().name();
            if (n != null) out.add(n);
        }
        return out;
    }

    private Set<String> onlineFriends() {
        Set<String> out = new LinkedHashSet<>();
        for (String n : onlinePlayers()) if (isFriendName(n)) out.add(n);
        return out;
    }

    // ----------------------------------------------------------------- Takt
    @Override
    public void tick() {
        if (mc().level == null && (de.legendeninsel.host.HostManager.maxPlayers > 0 || !de.legendeninsel.host.HostManager.status().isEmpty())) {
            de.legendeninsel.host.HostManager.cleanup();   // Welt verlassen -> Hosting ist vorbei
        }
        if (!launcherImported) {
            launcherImported = true;
            importLauncherFriends();
        }
        while (key.consumeClick()) {
            if (mc().gui.screen() == null) mc().setScreenAndShow(new de.legendeninsel.gui.FriendsScreen(null));
        }
        Object handler = mc().getConnection();
        if (handler != lastHandler) {   // neuer Server: erst kurz warten, dann Zustand merken
            lastHandler = handler;
            lastOnline = new HashSet<>();
            settle = 60;
            return;
        }
        if (settle > 0) {
            if (--settle == 0) lastOnline = new HashSet<>(onlineFriends());
            return;
        }
        if (mc().player == null || mc().level == null || mc().player.tickCount % 20 != 0) return;
        Set<String> now = onlineFriends();
        if (notify.asBool()) {
            for (String n : now) {
                if (!lastOnline.contains(n)) announce(n + " ist beigetreten.", 0x4ADE80);
            }
            for (String n : lastOnline) {
                if (!now.contains(n)) announce(n + " hat das Spiel verlassen.", 0x8FA3BF);
            }
        }
        lastOnline = new HashSet<>(now);
    }

    private void announce(String msg, int rgb) {
        mc().player.sendOverlayMessage(Component.literal("Freund: " + msg));
    }

    /** Freunde aus dem Launcher (legendeninsel/friends.txt, eine Zeile pro Name) in die Mod-Liste uebernehmen. */
    private void importLauncherFriends() {
        try {
            java.nio.file.Path p = net.fabricmc.loader.api.FabricLoader.getInstance().getGameDir()
                    .resolve("legendeninsel").resolve("friends.txt");
            if (!java.nio.file.Files.isRegularFile(p)) return;
            for (String line : java.nio.file.Files.readAllLines(p)) addFriend(line);
        } catch (Exception ignored) {
        }
    }

    // ----------------------------------------------------------------- HUD
    private List<String> lines() {
        List<String> out = new ArrayList<>();
        if (mc().getConnection() == null) return out;
        for (String n : onlineFriends()) out.add("+ " + n);
        if (out.isEmpty() && inEditor()) out.add("+ Freund");
        if (!out.isEmpty()) out.add(0, "Freunde online:");
        return out;
    }

    @Override
    public int getWidth() {
        int w = 60;
        for (String s : lines()) w = Math.max(w, mc().font.width(s));
        return w;
    }

    @Override
    public int getHeight() {
        return Math.max(1, lines().size()) * 10 - 1;
    }

    @Override
    public void render(GuiGraphicsExtractor ctx) {
        if (!hud.asBool()) return;
        List<String> l = lines();
        if (l.isEmpty()) return;
        Theme.panel(ctx, x, y, getWidth(), l.size() * 10 - 1);
        for (int i = 0; i < l.size(); i++) {
            Theme.text(ctx, mc().font, l.get(i), x, y + i * 10, i == 0 ? Theme.GOLD : 0xFF4ADE80);
        }
    }

    // ----------------------------------------------------------------- Speichern
    @Override
    public String saveData() {
        return String.join(",", friends);
    }

    @Override
    public void loadData(String data) {
        friends.clear();
        for (String n : data.split(",")) addFriend(n);
    }
}
