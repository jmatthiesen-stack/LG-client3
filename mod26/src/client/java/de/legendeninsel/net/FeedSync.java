package de.legendeninsel.net;

import com.mojang.brigadier.arguments.StringArgumentType;
import de.legendeninsel.LegendenInselClient;
import net.fabricmc.fabric.api.client.command.v2.ClientCommandRegistrationCallback;
import net.fabricmc.fabric.api.client.command.v2.ClientCommands;
import net.fabricmc.fabric.api.client.command.v2.FabricClientCommandSource;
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

import javax.imageio.ImageIO;
import java.awt.Graphics2D;
import java.awt.image.BufferedImage;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.net.URI;
import java.net.URLEncoder;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.Duration;
import java.util.Comparator;
import java.util.stream.Stream;

/**
 * Feed: mit /feedpost den letzten Screenshot in den Feed der Legenden Insel posten.
 * Der Server (Plugin) gibt dem Spieler auf Anfrage Adresse + Zugang ("legendeninsel:feed": "url;token").
 */
public final class FeedSync {
    public static final Identifier CHANNEL = Identifier.fromNamespaceAndPath("legendeninsel", "feed");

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

    private record Job(FabricClientCommandSource src, String text, long created) {}

    private static volatile String url, token;
    private static volatile Job pending;
    private static final HttpClient HTTP = HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(8)).build();

    private FeedSync() {}

    public static void init() {
        PayloadTypeRegistry.serverboundPlay().register(Payload.TYPE, Payload.CODEC);
        PayloadTypeRegistry.clientboundPlay().register(Payload.TYPE, Payload.CODEC);
        ClientPlayNetworking.registerGlobalReceiver(Payload.TYPE, (payload, context) -> {
            int i = payload.text().indexOf(';');
            if (i < 0) return;
            url = payload.text().substring(0, i);
            token = payload.text().substring(i + 1);
            Job j = pending;
            pending = null;
            if (j != null) upload(j);
        });
        ClientPlayConnectionEvents.DISCONNECT.register((handler, client) -> {
            url = null;
            token = null;
            pending = null;
        });
        ClientCommandRegistrationCallback.EVENT.register((dispatcher, registryAccess) -> {
            var run = (com.mojang.brigadier.Command<FabricClientCommandSource>) ctx -> post(ctx.getSource(), "");
            dispatcher.register(ClientCommands.literal("feedpost").executes(run)
                    .then(ClientCommands.argument("text", StringArgumentType.greedyString()).executes(
                            ctx -> post(ctx.getSource(), StringArgumentType.getString(ctx, "text")))));
        });
    }

    private static int post(FabricClientCommandSource src, String text) {
        if (!ClientPlayNetworking.canSend(Payload.TYPE)) {
            src.sendError(Component.literal("Dieser Server hat keinen Feed."));
            return 0;
        }
        Job job = new Job(src, text, System.currentTimeMillis());
        if (url != null && token != null) {
            upload(job);
        } else {
            pending = job;
            ClientPlayNetworking.send(new Payload("session"));
            src.sendFeedback(Component.literal("Verbinde mit dem Feed ..."));
            Thread t = new Thread(() -> {
                try {
                    Thread.sleep(6000);
                } catch (InterruptedException ignored) {
                    return;
                }
                Job j = pending;
                if (j == job) {
                    pending = null;
                    reply(src, "Der Feed antwortet nicht. Ist er auf dem Server eingeschaltet?", true);
                }
            }, "Legenden-Feed-Wartezeit");
            t.setDaemon(true);
            t.start();
        }
        return 1;
    }

    private static void reply(FabricClientCommandSource src, String msg, boolean error) {
        Minecraft.getInstance().execute(() -> {
            if (error) src.sendError(Component.literal(msg));
            else src.sendFeedback(Component.literal(msg));
        });
    }

    /** Neuester Screenshot, auf maximal 1600 Pixel verkleinert als JPEG. */
    static byte[] newestScreenshot() throws IOException {
        Path dir = FabricLoader.getInstance().getGameDir().resolve("screenshots");
        if (!Files.isDirectory(dir)) return null;
        Path newest;
        try (Stream<Path> s = Files.list(dir)) {
            newest = s.filter(p -> p.getFileName().toString().toLowerCase().endsWith(".png"))
                    .max(Comparator.comparingLong(p -> p.toFile().lastModified())).orElse(null);
        }
        if (newest == null) return null;
        BufferedImage src = ImageIO.read(newest.toFile());
        if (src == null) return null;
        double scale = Math.min(1.0, 1600.0 / Math.max(src.getWidth(), src.getHeight()));
        int w = Math.max(1, (int) Math.round(src.getWidth() * scale)), h = Math.max(1, (int) Math.round(src.getHeight() * scale));
        BufferedImage out = new BufferedImage(w, h, BufferedImage.TYPE_INT_RGB);
        Graphics2D g = out.createGraphics();
        g.drawImage(src, 0, 0, w, h, null);
        g.dispose();
        ByteArrayOutputStream bos = new ByteArrayOutputStream();
        ImageIO.write(out, "jpg", bos);
        return bos.toByteArray();
    }

    private static void upload(Job job) {
        String u = url, t = token;
        Thread th = new Thread(() -> {
            try {
                byte[] img = newestScreenshot();
                if (img == null) {
                    reply(job.src(), "Keine Screenshots gefunden. Mach erst einen mit F2.", true);
                    return;
                }
                HttpRequest req = HttpRequest.newBuilder(URI.create(u + "/api/post?kind=post&text="
                                + URLEncoder.encode(job.text(), StandardCharsets.UTF_8)))
                        .timeout(Duration.ofSeconds(30)).header("Authorization", "Bearer " + t)
                        .header("Content-Type", "image/jpeg").POST(HttpRequest.BodyPublishers.ofByteArray(img)).build();
                HttpResponse<String> r = HTTP.send(req, HttpResponse.BodyHandlers.ofString());
                if (r.statusCode() == 200) {
                    reply(job.src(), "Dein Screenshot ist im Feed!", false);
                } else {
                    if (r.statusCode() == 401) {   // Zugang abgelaufen: beim naechsten Mal neu holen
                        url = null;
                        token = null;
                    }
                    String m = r.body().replaceAll(".*\"error\":\"([^\"]*)\".*", "$1");
                    reply(job.src(), "Feed: " + (m.length() < 120 ? m : "Fehler " + r.statusCode()), true);
                }
            } catch (Exception e) {
                LegendenInselClient.LOGGER.debug("Feed-Upload: {}", e.toString());
                reply(job.src(), "Hochladen fehlgeschlagen: der Feed ist nicht erreichbar.", true);
            }
        }, "Legenden-Feed");
        th.setDaemon(true);
        th.start();
    }
}
