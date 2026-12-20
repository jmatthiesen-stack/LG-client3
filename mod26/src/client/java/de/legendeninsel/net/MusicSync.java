package de.legendeninsel.net;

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
 * Musik am Nametag (nur mit Legenden Insel Plus). Kanal "legendeninsel:music" (UTF-8-Text):
 *   Client -> Server: "set;u|o;Titel - Kuenstler"  (u = unter, o = ueber dem Namen)  oder  "clear"
 *   Server -> Client: "uuid;u|o;Text"  oder  "uuid;clear"
 */
public final class MusicSync {
    public static final Identifier CHANNEL = Identifier.fromNamespaceAndPath("legendeninsel", "music");

    public record Line(String text, boolean above) {}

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

    private static final Map<UUID, Line> LINES = new ConcurrentHashMap<>();

    private MusicSync() {}

    public static void init() {
        PayloadTypeRegistry.serverboundPlay().register(Payload.TYPE, Payload.CODEC);
        PayloadTypeRegistry.clientboundPlay().register(Payload.TYPE, Payload.CODEC);
        ClientPlayNetworking.registerGlobalReceiver(Payload.TYPE,
                (payload, context) -> context.client().execute(() -> receive(payload.text())));
        ClientPlayConnectionEvents.DISCONNECT.register((handler, client) -> LINES.clear());
    }

    static void receive(String msg) {
        String[] p = msg.split(";", 3);
        if (p.length < 2) return;
        try {
            UUID who = UUID.fromString(p[0]);
            Minecraft mc = Minecraft.getInstance();
            if (mc.player != null && who.equals(mc.player.getUUID())) return;
            if (p[1].equals("clear") || p.length < 3 || p[2].isBlank()) {
                LINES.remove(who);
                return;
            }
            String text = p[2].replaceAll("\\p{Cntrl}", "");
            LINES.put(who, new Line(text.length() > 80 ? text.substring(0, 80) : text, p[1].equals("o")));
        } catch (IllegalArgumentException ignored) {
            // kaputte Nachricht ignorieren
        }
    }

    /** Musikzeile eines anderen Spielers (null = keine). */
    public static Line lineOf(UUID who) { return LINES.get(who); }

    public static boolean canSend() { return ClientPlayNetworking.canSend(Payload.TYPE); }

    public static void send(String text) {
        if (canSend()) ClientPlayNetworking.send(new Payload(text));
    }
}
