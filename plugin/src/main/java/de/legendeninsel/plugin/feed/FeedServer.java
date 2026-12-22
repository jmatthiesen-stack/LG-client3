package de.legendeninsel.plugin.feed;

import com.google.gson.Gson;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.InetSocketAddress;
import java.net.URLDecoder;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.SecureRandom;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.Executors;
import java.util.logging.Logger;

/** Kleiner Webserver im Plugin: Web-App (statische Dateien) und JSON-Schnittstelle unter /api. */
public final class FeedServer {
    private static final int MAX_UPLOAD = 6 * 1024 * 1024;
    private static final String CSP = "default-src 'self'; img-src 'self' https://mc-heads.net data: blob:; "
            + "style-src 'self' 'unsafe-inline'; script-src 'self'; connect-src 'self'; frame-ancestors 'none'";
    private static final String HTML = "text/html; charset=utf-8", JS = "text/javascript; charset=utf-8", CSS = "text/css; charset=utf-8";
    private static final Map<String, String[]> STATIC = Map.ofEntries(
            Map.entry("/", new String[] {"landing.html", HTML}),
            Map.entry("/landing.css", new String[] {"landing.css", CSS}),
            Map.entry("/landing.js", new String[] {"landing.js", JS}),
            Map.entry("/app", new String[] {"index.html", HTML}),
            Map.entry("/app/", new String[] {"index.html", HTML}),
            Map.entry("/app.js", new String[] {"app.js", JS}),
            Map.entry("/style.css", new String[] {"style.css", CSS}),
            Map.entry("/sw.js", new String[] {"sw.js", JS}),
            Map.entry("/manifest.webmanifest", new String[] {"manifest.webmanifest", "application/manifest+json"}),
            Map.entry("/icon-192.png", new String[] {"icon-192.png", "image/png"}),
            Map.entry("/icon-512.png", new String[] {"icon-512.png", "image/png"}));

    private final FeedStore store;
    private final Gson gson = new Gson();
    private final Logger log;
    private final java.util.function.Function<String, byte[]> resources;
    private final Map<String, long[]> loginTries = new HashMap<>();
    private HttpServer server;

    /** resources: liefert Dateien der Web-App (aus dem Plugin-Jar) oder null. */
    public FeedServer(FeedStore store, Logger log, java.util.function.Function<String, byte[]> resources) {
        this.store = store;
        this.log = log;
        this.resources = resources;
    }

    public void start(int port) throws IOException {
        server = HttpServer.create(new InetSocketAddress(port), 0);
        server.createContext("/", this::handle);
        server.setExecutor(Executors.newFixedThreadPool(4, r -> {
            Thread t = new Thread(r, "Legenden-Feed");
            t.setDaemon(true);
            return t;
        }));
        server.start();
        log.info("Feed-Webserver laeuft auf Port " + port);
    }

    public void stop() {
        if (server != null) server.stop(0);
    }

    public int port() { return server == null ? -1 : server.getAddress().getPort(); }

    // ------------------------------------------------------------------ Anfragen

    private void handle(HttpExchange ex) throws IOException {
        try {
            String path = ex.getRequestURI().getPath();
            String method = ex.getRequestMethod();
            if (path.startsWith("/api/")) {
                api(ex, method, path.substring(5));
            } else if (path.startsWith("/img/") && method.equals("GET")) {
                image(ex, path.substring(5));
            } else if (method.equals("GET") && STATIC.containsKey(path)) {
                String[] f = STATIC.get(path);
                byte[] b = resources.apply(f[0]);
                if (b == null || b.length == 0) {
                    send(ex, 404, "text/plain", "Nicht gefunden".getBytes(StandardCharsets.UTF_8), null);
                } else {
                    send(ex, 200, f[1], b, path.equals("/sw.js") ? "no-cache" : "public, max-age=300");
                }
            } else {
                send(ex, 404, "text/plain; charset=utf-8", "Nicht gefunden".getBytes(StandardCharsets.UTF_8), null);
            }
        } catch (FeedException e) {
            json(ex, e.status, Map.of("error", e.getMessage()));
        } catch (RuntimeException e) {
            log.warning("Feed-Fehler: " + e);
            json(ex, 500, Map.of("error", "Interner Fehler."));
        } finally {
            ex.close();
        }
    }

    private void image(HttpExchange ex, String name) throws IOException {
        if (!name.endsWith(".jpg")) throw new FeedException(404, "Nicht gefunden.");
        Path f = store.imageFile(name.substring(0, name.length() - 4));
        if (f == null || !Files.isRegularFile(f)) throw new FeedException(404, "Bild nicht gefunden.");
        send(ex, 200, "image/jpeg", Files.readAllBytes(f), "public, max-age=31536000, immutable");
    }

    private static Map<String, String> query(HttpExchange ex) {
        Map<String, String> m = new HashMap<>();
        String q = ex.getRequestURI().getRawQuery();
        if (q == null) return m;
        for (String part : q.split("&")) {
            int i = part.indexOf('=');
            String k = i < 0 ? part : part.substring(0, i), v = i < 0 ? "" : part.substring(i + 1);
            m.put(URLDecoder.decode(k, StandardCharsets.UTF_8), URLDecoder.decode(v, StandardCharsets.UTF_8));
        }
        return m;
    }

    private static byte[] body(HttpExchange ex, int max) throws IOException {
        try (InputStream in = ex.getRequestBody()) {
            ByteArrayOutputStream bos = new ByteArrayOutputStream();
            byte[] buf = new byte[16384];
            int n;
            while ((n = in.read(buf)) > 0) {
                bos.write(buf, 0, n);
                if (bos.size() > max) throw new FeedException(413, "Das Bild ist zu gross (max. 6 MB).");
            }
            return bos.toByteArray();
        }
    }

    private JsonObject jsonBody(HttpExchange ex) throws IOException {
        try {
            return JsonParser.parseString(new String(body(ex, 8192), StandardCharsets.UTF_8)).getAsJsonObject();
        } catch (RuntimeException e) {
            throw new FeedException(400, "Ungueltige Anfrage.");
        }
    }

    private static String opt(JsonObject o, String k) {
        return o.has(k) && !o.get(k).isJsonNull() ? o.get(k).getAsString() : null;
    }

    private static String str(JsonObject o, String k) {
        return o.has(k) && o.get(k).isJsonPrimitive() ? o.get(k).getAsString() : "";
    }

    private String token(HttpExchange ex) {
        String h = ex.getRequestHeaders().getFirst("Authorization");
        return h != null && h.startsWith("Bearer ") ? h.substring(7).trim() : null;
    }

    private void api(HttpExchange ex, String method, String route) throws IOException {
        String[] p = route.split("/");
        String r0 = p.length > 0 ? p[0] : "";
        // --- ohne Anmeldung
        if (method.equals("POST") && route.equals("login")) {
            throttleLogin(ex);
            JsonObject o = jsonBody(ex);
            json(ex, 200, store.redeem(str(o, "code")));
            return;
        }
        FeedStore.User me = store.auth(token(ex));
        boolean admin = false;   // Admin-Funktionen laufen nur ueber Befehle im Spiel
        switch (method + " " + r0) {
            case "GET me" -> json(ex, 200, profile(me, me));
            case "POST logout" -> {
                store.logout(token(ex));
                json(ex, 200, Map.of("ok", true));
            }
            case "GET feed" -> {
                Map<String, String> q = query(ex);
                long before = parseLong(q.get("before"));
                String scope = q.getOrDefault("scope", "all");
                if (!List.of("all", "following", "moments").contains(scope)) scope = "all";
                List<Object> out = new ArrayList<>();
                for (FeedStore.Post post : store.feed(me, scope, before, 12)) out.add(postJson(post, me));
                json(ex, 200, Map.of("posts", out));
            }
            case "GET user" -> {
                if (p.length < 2) throw new FeedException(404, "Spieler nicht gefunden.");
                FeedStore.User u = store.findUser(URLDecoder.decode(p[1], StandardCharsets.UTF_8));
                Map<String, Object> m = profile(u, me);
                List<Object> posts = new ArrayList<>();
                for (FeedStore.Post post : store.postsOf(me, u.uuid, 60)) posts.add(postJson(post, me));
                m.put("posts", posts);
                json(ex, 200, m);
            }
            case "GET moment" -> {
                long now = store.currentTime();
                FeedStore.Moment m = store.moment(now);
                Map<String, Object> o = new LinkedHashMap<>();
                o.put("day", m.day());
                o.put("start", m.start());
                o.put("end", m.end());
                o.put("now", now);
                o.put("active", now >= m.start() && now < m.end());
                o.put("started", now >= m.start());
                o.put("posted", store.feedHasMoment(me));
                json(ex, 200, o);
            }
            case "POST post" -> {
                Map<String, String> q = query(ex);
                byte[] jpg = FeedImages.clean(body(ex, MAX_UPLOAD));
                String id = newImageId();
                Files.write(store.imageFile(id), jpg);
                try {
                    FeedStore.Post post = store.addPost(me, q.getOrDefault("text", ""), id, q.getOrDefault("kind", "post"));
                    json(ex, 200, postJson(post, me));
                } catch (FeedException e) {
                    Files.deleteIfExists(store.imageFile(id));
                    throw e;
                }
            }
            case "POST like" -> json(ex, 200, Map.of("liked", store.toggleLike(me, need(p, 1))));
            case "POST comment" -> {
                JsonObject o = jsonBody(ex);
                FeedStore.Comment c = store.addComment(me, need(p, 1), str(o, "text"));
                json(ex, 200, commentJson(c));
            }
            case "DELETE comment" -> {
                store.deleteComment(me, need(p, 1), need(p, 2), admin);
                json(ex, 200, Map.of("ok", true));
            }
            case "POST profile" -> {
                JsonObject o = jsonBody(ex);
                store.setProfile(me, opt(o, "bio"), opt(o, "accent"), opt(o, "banner"), opt(o, "avatar"), opt(o, "pinned"));
                json(ex, 200, profile(me, me));
            }
            case "POST follow" -> json(ex, 200, Map.of("following", store.toggleFollow(me, need(p, 1))));
            case "POST report" -> {
                store.report(me, need(p, 1));
                json(ex, 200, Map.of("ok", true));
            }
            case "DELETE post" -> {
                store.delete(me, need(p, 1), admin);
                json(ex, 200, Map.of("ok", true));
            }
            default -> throw new FeedException(404, "Unbekannte Anfrage.");
        }
    }

    private static String need(String[] p, int i) {
        if (p.length <= i || p[i].isEmpty()) throw new FeedException(400, "Ungueltige Anfrage.");
        return p[i];
    }

    private static long parseLong(String s) {
        try {
            return s == null ? 0 : Long.parseLong(s);
        } catch (NumberFormatException e) {
            return 0;
        }
    }

    private final SecureRandom rnd = new SecureRandom();

    private String newImageId() {
        byte[] b = new byte[8];
        rnd.nextBytes(b);
        StringBuilder sb = new StringBuilder();
        for (byte x : b) sb.append(String.format("%02x", x));
        return sb.toString();
    }

    /** Hoechstens 8 Anmeldeversuche pro Minute und Adresse. */
    private void throttleLogin(HttpExchange ex) {
        String ip = ex.getRemoteAddress().getAddress().getHostAddress();
        long now = System.currentTimeMillis();
        synchronized (loginTries) {
            loginTries.values().removeIf(t -> now - t[0] > 60_000);
            long[] t = loginTries.computeIfAbsent(ip, k -> new long[] {now, 0});
            if (++t[1] > 8) throw new FeedException(429, "Zu viele Versuche - warte eine Minute.");
        }
    }

    // ------------------------------------------------------------------ JSON-Aufbereitung

    private Map<String, Object> profile(FeedStore.User u, FeedStore.User viewer) {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("uuid", u.uuid);
        m.put("name", u.name);
        m.put("followers", store.followers(u.uuid));
        m.put("following", u.following.size());
        m.put("isMe", u.uuid.equals(viewer.uuid));
        m.put("iFollow", viewer.following.contains(u.uuid));
        m.put("bio", u.bio == null ? "" : u.bio);
        m.put("accent", u.accent == null ? "aqua" : u.accent);
        m.put("banner", u.banner == null ? "insel" : u.banner);
        m.put("avatar", u.avatar == null ? "kopf" : u.avatar);
        m.put("pinned", u.pinned == null ? "" : u.pinned);
        return m;
    }

    private Map<String, Object> commentJson(FeedStore.Comment c) {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("id", c.id);
        m.put("uuid", c.uuid);
        m.put("name", c.name);
        m.put("text", c.text);
        m.put("time", c.time);
        return m;
    }

    private Map<String, Object> postJson(FeedStore.Post p, FeedStore.User viewer) {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("id", p.id);
        m.put("uuid", p.uuid);
        m.put("name", p.name);
        m.put("text", p.text);
        m.put("kind", p.kind);
        m.put("time", p.time);
        m.put("lateMin", p.lateMin);
        m.put("img", "/img/" + p.id + ".jpg");
        m.put("likes", p.likes.size());
        m.put("liked", p.likes.contains(viewer.uuid));
        m.put("mine", p.uuid.equals(viewer.uuid));
        m.put("following", viewer.following.contains(p.uuid));
        String ac = "aqua", av = "kopf";
        try {
            FeedStore.User au = store.findUser(p.uuid);
            if (au.accent != null) ac = au.accent;
            if (au.avatar != null) av = au.avatar;
        } catch (FeedException ignored) { }
        m.put("accent", ac);
        m.put("avatar", av);
        List<Object> cs = new ArrayList<>();
        for (FeedStore.Comment c : p.comments) cs.add(commentJson(c));
        m.put("comments", cs);
        return m;
    }

    // ------------------------------------------------------------------ Antworten

    private void json(HttpExchange ex, int status, Object o) throws IOException {
        send(ex, status, "application/json; charset=utf-8", gson.toJson(o).getBytes(StandardCharsets.UTF_8), "no-store");
    }

    private void send(HttpExchange ex, int status, String type, byte[] b, String cache) throws IOException {
        ex.getResponseHeaders().set("Content-Type", type);
        ex.getResponseHeaders().set("X-Content-Type-Options", "nosniff");
        ex.getResponseHeaders().set("Referrer-Policy", "no-referrer");
        if (type.startsWith("text/html")) ex.getResponseHeaders().set("Content-Security-Policy", CSP);
        if (cache != null) ex.getResponseHeaders().set("Cache-Control", cache);
        ex.sendResponseHeaders(status, b.length == 0 ? -1 : b.length);
        if (b.length > 0) {
            try (OutputStream os = ex.getResponseBody()) {
                os.write(b);
            }
        }
    }
}
