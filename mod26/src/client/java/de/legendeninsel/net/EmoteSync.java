package de.legendeninsel.net;

import de.legendeninsel.modules.CosmeticsModule;
import de.legendeninsel.modules.EmoteInfo;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayConnectionEvents;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;
import net.fabricmc.fabric.api.networking.v1.PayloadTypeRegistry;
import net.minecraft.client.Minecraft;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.Identifier;

import java.nio.charset.StandardCharsets;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

/**
 * Zeigt Emotes anderer Spieler (und Doppel-Emotes) ueber das Server-Plugin.
 * Kanal "legendeninsel:emote" (UTF-8-Text):
 *   Client -> Server: "play;id;partnerUuid|-"  oder  "stop"
 *   Server -> Client: "uuid;id;partnerUuid|-"  oder  "uuid;stop"
 */
public final class EmoteSync {
    public static final Identifier CHANNEL = Identifier.fromNamespaceAndPath("legendeninsel", "emote");

    /** Ein laufendes Emote. role: 0 oder 1 (bei Doppel-Emotes, fest aus den UUIDs berechnet). */
    public static final class State {
        public final String id;
        public final long startMs;
        public final UUID partner;
        public final int role;

        State(String id, long startMs, UUID partner, int role) {
            this.id = id;
            this.startMs = startMs;
            this.partner = partner;
            this.role = role;
        }

        public double seconds() { return (System.currentTimeMillis() - startMs) / 1000.0; }
    }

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

    private static final Map<UUID, State> STATES = new ConcurrentHashMap<>();

    private EmoteSync() {}

    public static void init() {
        PayloadTypeRegistry.serverboundPlay().register(Payload.TYPE, Payload.CODEC);
        PayloadTypeRegistry.clientboundPlay().register(Payload.TYPE, Payload.CODEC);
        ClientPlayNetworking.registerGlobalReceiver(Payload.TYPE,
                (payload, context) -> context.client().execute(() -> receive(payload.text())));
        ClientPlayConnectionEvents.DISCONNECT.register((handler, client) -> STATES.clear());
    }

    /** Rolle 0/1 fuer zwei Partner - auf beiden Seiten gleich berechnet. */
    public static int roleOf(UUID me, UUID partner) {
        if (partner == null) return 0;
        return me.compareTo(partner) < 0 ? 0 : 1;
    }

    /** Aktuelles Emote eines Spielers (null = keins). Abgelaufene werden entfernt. */
    public static State stateFor(UUID who) {
        State s = STATES.get(who);
        if (s == null) return null;
        int ticks = EmoteInfo.ticks(s.id);
        if (ticks > 0 && System.currentTimeMillis() - s.startMs > ticks * 50L + 400) {
            STATES.remove(who);
            return null;
        }
        return s;
    }

    public static void setLocal(UUID me, String id, UUID partner) {
        STATES.put(me, new State(id, System.currentTimeMillis(), partner, roleOf(me, partner)));
    }

    public static void clear(UUID who) { STATES.remove(who); }

    private static void receive(String msg) {
        String[] p = msg.split(";");
        if (p.length < 2) return;
        Minecraft mc = Minecraft.getInstance();
        try {
            UUID who = UUID.fromString(p[0]);
            if (mc.player != null && who.equals(mc.player.getUUID())) return;
            if (p[1].equals("stop")) {
                STATES.remove(who);
                return;
            }
            if (!p[1].matches("[a-z0-9_]{1,24}")) return;
            UUID partner = p.length > 2 && !p[2].equals("-") ? UUID.fromString(p[2]) : null;
            STATES.put(who, new State(p[1], System.currentTimeMillis(), partner, roleOf(who, partner)));
            // Jemand moechte ein Doppel-Emote mit mir machen
            if (partner != null && mc.player != null && partner.equals(mc.player.getUUID())
                    && EmoteInfo.isDouble(p[1])) {
                CosmeticsModule c = CosmeticsModule.get();
                if (c != null) c.joinDouble(p[1], who);
            }
        } catch (IllegalArgumentException ignored) {
            // kaputte Nachricht ignorieren
        }
    }

    public static void sendPlay(String id, UUID partner) {
        if (!ClientPlayNetworking.canSend(Payload.TYPE)) return;
        ClientPlayNetworking.send(new Payload("play;" + id + ";" + (partner == null ? "-" : partner)));
    }

    public static void sendStop() {
        if (!ClientPlayNetworking.canSend(Payload.TYPE)) return;
        ClientPlayNetworking.send(new Payload("stop"));
    }
}
