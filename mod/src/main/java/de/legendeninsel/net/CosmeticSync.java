package de.legendeninsel.net;

import de.legendeninsel.LegendenInselClient;
import de.legendeninsel.modules.CosmeticsModule;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayConnectionEvents;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;
import net.fabricmc.fabric.api.networking.v1.PacketByteBufs;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.network.AbstractClientPlayerEntity;
import net.minecraft.network.PacketByteBuf;
import net.minecraft.util.Identifier;

import java.nio.charset.StandardCharsets;
import java.util.Collections;
import java.util.LinkedHashSet;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

/**
 * Tauscht die Kosmetik-Auswahl ueber das Legenden-Insel-Server-Plugin aus.
 * Kanal "legendeninsel:cosmetics". Ohne Plugin sieht nur der Spieler selbst seine Kosmetik.
 */
public final class CosmeticSync {
    public static final Identifier CHANNEL = new Identifier("legendeninsel", "cosmetics");
    private static final Map<UUID, Set<String>> REMOTE = new ConcurrentHashMap<>();

    private CosmeticSync() {}

    public static void init() {
        ClientPlayNetworking.registerGlobalReceiver(CHANNEL, (client, handler, buf, sender) -> {
            byte[] bytes = new byte[buf.readableBytes()];
            buf.readBytes(bytes);
            String msg = new String(bytes, StandardCharsets.UTF_8);
            client.execute(() -> receive(msg));
        });
        ClientPlayConnectionEvents.DISCONNECT.register((handler, client) -> REMOTE.clear());
    }

    private static void receive(String msg) {
        int i = msg.indexOf(';');
        if (i < 0) return;
        try {
            UUID id = UUID.fromString(msg.substring(0, i));
            Set<String> ids = new LinkedHashSet<>();
            for (String s : msg.substring(i + 1).split(",")) {
                if (!s.isBlank() && s.length() <= 24) ids.add(s.trim());
            }
            if (ids.isEmpty()) REMOTE.remove(id);
            else REMOTE.put(id, ids);
        } catch (IllegalArgumentException ignored) {
            // kaputte Nachricht ignorieren
        }
    }

    /** Eigene Auswahl an den Server melden (nur wenn das Plugin den Kanal kennt). */
    public static void sendMine() {
        CosmeticsModule m = CosmeticsModule.get();
        if (m == null || !ClientPlayNetworking.canSend(CHANNEL)) return;
        PacketByteBuf buf = PacketByteBufs.create();
        buf.writeBytes((m.isEnabled() ? String.join(",", m.equippedIds()) : "").getBytes(StandardCharsets.UTF_8));
        ClientPlayNetworking.send(CHANNEL, buf);
    }

    public static boolean serverSupported() {
        return ClientPlayNetworking.canSend(CHANNEL);
    }

    /** Alle Kosmetik-IDs (Effekte + Modelle), die dieser Spieler gerade traegt. */
    public static Set<String> idsFor(AbstractClientPlayerEntity player) {
        MinecraftClient mc = MinecraftClient.getInstance();
        if (mc.player != null && player.getUuid().equals(mc.player.getUuid())) {
            CosmeticsModule m = CosmeticsModule.get();
            return m == null || !m.isEnabled() ? Collections.emptySet() : m.equippedIds();
        }
        return REMOTE.getOrDefault(player.getUuid(), Collections.emptySet());
    }

    public static Set<String> modelsFor(AbstractClientPlayerEntity player) {
        Set<String> out = new LinkedHashSet<>();
        for (String id : idsFor(player)) {
            CosmeticsModule.Item it = CosmeticsModule.find(id);
            if (it != null && it.type == CosmeticsModule.Type.MODEL) out.add(id);
        }
        return out;
    }

    static {
        // LegendenInselClient wird nur fuer die Initialisierungsreihenfolge referenziert
        LegendenInselClient.LOGGER.debug("CosmeticSync geladen");
    }
}
