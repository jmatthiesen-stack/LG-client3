package de.legendeninsel.modules;

import de.legendeninsel.core.Category;
import de.legendeninsel.core.Module;
import de.legendeninsel.core.Setting;
import de.legendeninsel.gui.FriendsScreen;
import de.legendeninsel.util.Theme;
import net.fabricmc.fabric.api.client.keybinding.v1.KeyBindingHelper;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.network.ClientPlayNetworkHandler;
import net.minecraft.client.network.PlayerListEntry;
import net.minecraft.client.option.KeyBinding;
import net.minecraft.client.util.InputUtil;
import net.minecraft.text.Text;
import org.lwjgl.glfw.GLFW;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Set;

/** Freundesliste: online-Anzeige, Beitritts-Meldung und Hervorhebung im Nametag. Taste K oeffnet die Liste. */
public class FriendsModule extends Module {
    private static FriendsModule instance;

    private final KeyBinding key = KeyBindingHelper.registerKeyBinding(new KeyBinding(
            "key.legendeninsel.friends", InputUtil.Type.KEYSYM, GLFW.GLFW_KEY_K, "key.categories.legendeninsel"));
    private final Setting hud = add(Setting.bool("hud", "Freunde im HUD anzeigen", true));
    private final Setting notify = add(Setting.bool("notify", "Meldung bei Beitritt/Verlassen", true));
    private final Setting highlight = add(Setting.bool("highlight", "Freunde im Nametag hervorheben", true));
    private final Set<String> friends = new LinkedHashSet<>();
    private Set<String> lastOnline = new HashSet<>();
    private Object lastHandler;
    private int settle;

    public FriendsModule() {
        super("friends", "Freunde", "Freundesliste (Taste K): wer ist online, Meldungen, Hervorhebung.",
                Category.SOCIAL, true, 150, 140);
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
        ClientPlayNetworkHandler h = net.minecraft.client.MinecraftClient.getInstance().getNetworkHandler();
        if (h == null) return out;
        for (PlayerListEntry e : h.getPlayerList()) {
            String n = e.getProfile().getName();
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
        while (key.wasPressed()) {
            if (mc().currentScreen == null) mc().setScreen(new FriendsScreen(null));
        }
        Object handler = mc().getNetworkHandler();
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
        if (mc().player == null || mc().world == null || mc().player.age % 20 != 0) return;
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
        mc().inGameHud.setOverlayMessage(Text.literal("Freund: " + msg), false);
        mc().inGameHud.getChatHud().addMessage(Text.literal("[Freunde] " + msg)
                .styled(s -> s.withColor(rgb)));
    }

    // ----------------------------------------------------------------- HUD
    private List<String> lines() {
        List<String> out = new ArrayList<>();
        if (mc().getNetworkHandler() == null) return out;
        for (String n : onlineFriends()) out.add("+ " + n);
        if (out.isEmpty() && inEditor()) out.add("+ Freund");
        if (!out.isEmpty()) out.add(0, "Freunde online:");
        return out;
    }

    @Override
    public int getWidth() {
        int w = 60;
        for (String s : lines()) w = Math.max(w, mc().textRenderer.getWidth(s));
        return w;
    }

    @Override
    public int getHeight() {
        return Math.max(1, lines().size()) * 10 - 1;
    }

    @Override
    public void render(DrawContext ctx) {
        if (!hud.asBool()) return;
        List<String> l = lines();
        if (l.isEmpty()) return;
        Theme.panel(ctx, x, y, getWidth(), l.size() * 10 - 1);
        for (int i = 0; i < l.size(); i++) {
            Theme.text(ctx, mc().textRenderer, l.get(i), x, y + i * 10, i == 0 ? Theme.GOLD : 0xFF4ADE80);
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
