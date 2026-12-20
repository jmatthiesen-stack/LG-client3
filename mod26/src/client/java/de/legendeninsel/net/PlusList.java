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
 * Wer auf dem Server den Legenden-Client benutzt und wer davon Legenden Insel Plus hat.
 * Kanal "legendeninsel:pluslist", Server -> Client: "uuid:1,uuid:0,..." (1 = Plus, 0 = ohne Plus).
 * Daran haengt das Icon neben dem Nametag (gelbes L / gelb-blaues L).
 */
public final class PlusList {
    public static final Identifier CHANNEL = Identifier.fromNamespaceAndPath("legendeninsel", "pluslist");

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

    private static final Map<UUID, Boolean> USERS = new ConcurrentHashMap<>();

    private PlusList() {}

    public static void init() {
        PayloadTypeRegistry.clientboundPlay().register(Payload.TYPE, Payload.CODEC);
        ClientPlayNetworking.registerGlobalReceiver(Payload.TYPE,
                (payload, context) -> parse(payload.text()));
        ClientPlayConnectionEvents.DISCONNECT.register((handler, client) -> USERS.clear());
    }

    static void parse(String text) {
        Map<UUID, Boolean> fresh = new ConcurrentHashMap<>();
        for (String part : text.split(",")) {
            int i = part.indexOf(':');
            if (i < 0) continue;
            try {
                fresh.put(UUID.fromString(part.substring(0, i).trim()), part.substring(i + 1).trim().equals("1"));
            } catch (IllegalArgumentException ignored) {
                // kaputten Eintrag ueberspringen
            }
        }
        USERS.clear();
        USERS.putAll(fresh);
    }

    /** Spielt dieser Spieler mit dem Legenden-Client? Man selbst: immer ja. */
    public static boolean isUser(UUID id) {
        return isSelf(id) || USERS.containsKey(id);
    }

    /** Hat dieser Spieler Legenden Insel Plus? (Man selbst: auch per Creator-Code.) */
    public static boolean hasPlus(UUID id) {
        if (isSelf(id)) return PlusSync.active();
        return Boolean.TRUE.equals(USERS.get(id));
    }

    private static boolean isSelf(UUID id) {
        Minecraft mc = Minecraft.getInstance();
        return mc.player != null && mc.player.getUUID().equals(id);
    }
}
