package de.legendeninsel.net;

import de.legendeninsel.modules.CosmeticsModule;
import io.netty.buffer.ByteBuf;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayConnectionEvents;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;
import net.fabricmc.fabric.api.networking.v1.PayloadTypeRegistry;
import net.minecraft.client.Minecraft;
import net.minecraft.client.player.AbstractClientPlayer;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.Identifier;

import java.nio.charset.StandardCharsets;
import java.util.Collections;
import java.util.LinkedHashSet;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

/**
 * Tauscht die Kosmetik-Auswahl ueber das Legenden-Insel-Server-Plugin aus.
 * Kanal "legendeninsel:cosmetics" (reiner UTF-8-Text ohne Laengenpraefix).
 */
public final class CosmeticSync {
    public static final Identifier CHANNEL = Identifier.fromNamespaceAndPath("legendeninsel", "cosmetics");
    private static final Map<UUID, Set<String>> REMOTE = new ConcurrentHashMap<>();

    public record Payload(String text) implements CustomPacketPayload {
        public static final CustomPacketPayload.Type<Payload> TYPE = new CustomPacketPayload.Type<>(CHANNEL);
        public static final StreamCodec<RegistryFriendlyByteBuf, Payload> CODEC = new StreamCodec<>() {
            @Override
            public Payload decode(RegistryFriendlyByteBuf buf) {
                byte[] bytes = new byte[buf.readableBytes()];
                buf.readBytes(bytes);
                return new Payload(new String(bytes, StandardCharsets.UTF_8));
            }

            @Override
            public void encode(RegistryFriendlyByteBuf buf, Payload p) {
                buf.writeBytes(p.text().getBytes(StandardCharsets.UTF_8));
            }
        };

        @Override
        public CustomPacketPayload.Type<? extends CustomPacketPayload> type() {
            return TYPE;
        }
    }

    private CosmeticSync() {}

    public static void init() {
        PayloadTypeRegistry.serverboundPlay().register(Payload.TYPE, Payload.CODEC);
        PayloadTypeRegistry.clientboundPlay().register(Payload.TYPE, Payload.CODEC);
        ClientPlayNetworking.registerGlobalReceiver(Payload.TYPE,
                (payload, context) -> context.client().execute(() -> receive(payload.text())));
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

    public static void sendMine() {
        CosmeticsModule m = CosmeticsModule.get();
        if (m == null || !ClientPlayNetworking.canSend(Payload.TYPE)) return;
        ClientPlayNetworking.send(new Payload(m.isEnabled() ? String.join(",", m.equippedIds()) : ""));
    }

    public static boolean serverSupported() {
        return ClientPlayNetworking.canSend(Payload.TYPE);
    }

    public static Set<String> idsFor(AbstractClientPlayer player) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.player != null && player.getUUID().equals(mc.player.getUUID())) {
            CosmeticsModule m = CosmeticsModule.get();
            return m == null || !m.isEnabled() ? Collections.emptySet() : m.equippedIds();
        }
        return REMOTE.getOrDefault(player.getUUID(), Collections.emptySet());
    }

    public static Set<String> modelsFor(AbstractClientPlayer player) {
        Set<String> out = new LinkedHashSet<>();
        for (String id : idsFor(player)) {
            CosmeticsModule.Item it = CosmeticsModule.find(id);
            if (it != null && it.type == CosmeticsModule.Type.MODEL) out.add(id);
        }
        return out;
    }
}
