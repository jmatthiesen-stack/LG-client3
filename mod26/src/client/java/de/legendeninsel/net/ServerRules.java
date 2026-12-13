package de.legendeninsel.net;

import com.google.gson.Gson;
import com.google.gson.reflect.TypeToken;
import de.legendeninsel.LegendenInselClient;
import de.legendeninsel.core.Module;
import io.netty.buffer.ByteBuf;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayConnectionEvents;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;
import net.fabricmc.fabric.api.networking.v1.PayloadTypeRegistry;
import net.fabricmc.loader.api.FabricLoader;
import net.minecraft.client.Minecraft;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.chat.Component;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.Identifier;

import java.io.Reader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;

/**
 * Server-Regeln: Ein Server kann Module sperren (z. B. wenn sie dort verboten sind). Gesperrte Module werden
 * ausgeschaltet, solange du auf dem Server bist, und danach automatisch wieder so gesetzt, wie du sie hattest.
 *
 * Quellen: (1) das Legenden-Insel-Plugin (Kanal "legendeninsel:rules", Text "id1,id2"),
 * (2) die eigene Datei config/legendeninsel_serverrules.json  ({"server.adresse": ["combat", "cps"]}).
 */
public final class ServerRules {
    public static final Identifier CHANNEL = Identifier.fromNamespaceAndPath("legendeninsel", "rules");

    public record Payload(String text) implements CustomPacketPayload {
        public static final CustomPacketPayload.Type<Payload> TYPE = new CustomPacketPayload.Type<>(CHANNEL);
        public static final StreamCodec<RegistryFriendlyByteBuf, Payload> CODEC = new StreamCodec<>() {
            @Override
            public Payload decode(RegistryFriendlyByteBuf buf) {
                byte[] bytes = new byte[Math.min(buf.readableBytes(), 2048)];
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

    private ServerRules() {}

    public static void init() {
        PayloadTypeRegistry.clientboundPlay().register(Payload.TYPE, Payload.CODEC);
        ClientPlayNetworking.registerGlobalReceiver(Payload.TYPE,
                (payload, context) -> context.client().execute(() -> apply(parse(payload.text()), "Server")));
        ClientPlayConnectionEvents.JOIN.register((handler, sender, client) -> {
            unlockAll();
            apply(fileRules(client), "Regeln-Datei");
        });
        ClientPlayConnectionEvents.DISCONNECT.register((handler, client) -> unlockAll());
    }

    static List<String> parse(String csv) {
        List<String> out = new ArrayList<>();
        for (String s : csv.split(",")) {
            s = s.trim();
            if (s.matches("[a-z0-9_]{1,24}")) out.add(s);
        }
        return out;
    }

    private static List<String> fileRules(Minecraft client) {
        var server = client.getCurrentServer();
        if (server == null) return List.of();
        String host = server.ip.toLowerCase();
        Path f = FabricLoader.getInstance().getConfigDir().resolve("legendeninsel_serverrules.json");
        try {
            if (!Files.exists(f)) {
                Files.writeString(f, "{\n}\n");
                return List.of();
            }
            try (Reader r = Files.newBufferedReader(f)) {
                Map<String, List<String>> map = new Gson().fromJson(r, new TypeToken<Map<String, List<String>>>() {}.getType());
                if (map == null) return List.of();
                List<String> out = new ArrayList<>();
                for (var e : map.entrySet()) {
                    String key = e.getKey().toLowerCase();
                    if (host.equals(key) || host.endsWith("." + key) || host.startsWith(key + ":")) out.addAll(e.getValue());
                }
                return out;
            }
        } catch (Exception ex) {
            LegendenInselClient.LOGGER.warn("Server-Regeln konnten nicht gelesen werden", ex);
            return List.of();
        }
    }

    private static void unlockAll() {
        for (Module m : LegendenInselClient.getModuleManager().getModules()) {
            if (m.isLocked()) m.setLocked(false);
        }
    }

    private static void apply(List<String> ids, String source) {
        if (ids.isEmpty()) return;
        List<String> names = new ArrayList<>();
        for (Module m : LegendenInselClient.getModuleManager().getModules()) {
            if (ids.contains(m.getId()) && m.isToggleable() && !m.isLocked()) {
                boolean wasOn = m.isEnabled();
                m.setLocked(true);
                if (wasOn) names.add(m.getName());
            }
        }
        var player = Minecraft.getInstance().player;
        if (player != null && !names.isEmpty()) {
            player.sendOverlayMessage(Component.literal("Legenden Insel: Vom " + source + " deaktiviert: "
                    + String.join(", ", names)));
        }
    }
}
