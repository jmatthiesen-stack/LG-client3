package de.legendeninsel.net;

import net.fabricmc.fabric.api.client.networking.v1.ClientPlayConnectionEvents;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;
import net.fabricmc.fabric.api.networking.v1.PayloadTypeRegistry;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.Identifier;

import java.nio.charset.StandardCharsets;
import java.util.Set;

/**
 * Legenden Insel Plus: Der Server (Plugin) meldet ueber den Kanal "legendeninsel:plus" ("1"/"0"),
 * ob der Spieler die Berechtigung legendeninsel.plus hat. Plus schaltet den eigenen Nametag-Stil,
 * einige Kosmetik und das AFK-Emote frei.
 */
public final class PlusSync {
    public static final Identifier CHANNEL = Identifier.fromNamespaceAndPath("legendeninsel", "plus");

    /** Kosmetik, die Legenden Insel Plus braucht. */
    public static final Set<String> PLUS_IDS = Set.of("wings_dragon", "wings_aurora", "wings_fairy", "crown", "pet_crystal",
            "cape_legend", "cape_gold", "cape_nebula", "cape_dragon", "cape_neon", "cape_shadow",
            "galaxy", "royal", "dragon");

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

    private static volatile boolean plus;

    private PlusSync() {}

    public static void init() {
        PayloadTypeRegistry.clientboundPlay().register(Payload.TYPE, Payload.CODEC);
        ClientPlayNetworking.registerGlobalReceiver(Payload.TYPE,
                (payload, context) -> plus = payload.text().trim().equals("1"));
        ClientPlayConnectionEvents.DISCONNECT.register((handler, client) -> plus = false);
    }

    /** Plus aktiv: vom Server gemeldet oder per Creator-Code freigeschaltet. */
    public static boolean active() { return plus || PlusRedeem.redeemed(); }

    public static boolean isPlusItem(String id) { return PLUS_IDS.contains(id); }

    public static boolean locked(String id) { return isPlusItem(id) && !active(); }
}
