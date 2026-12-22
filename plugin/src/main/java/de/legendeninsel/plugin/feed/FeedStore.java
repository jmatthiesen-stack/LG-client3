package de.legendeninsel.plugin.feed;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;

import java.io.IOException;
import java.io.Reader;
import java.io.Writer;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.security.SecureRandom;
import java.time.Instant;
import java.time.LocalDate;
import java.time.LocalTime;
import java.time.ZoneId;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Random;
import java.util.Set;
import java.util.function.LongSupplier;

/**
 * Feed der Legenden Insel (wie BeReal/Instagram): Beitraege, Likes, Kommentare, Folgen, taeglicher Moment.
 * Reine Java-Logik ohne Minecraft/Bukkit, damit sie sich testen laesst. Alle Methoden sind synchronisiert.
 */
public final class FeedStore {
    public static final int MAX_TEXT = 200;
    public static final int MAX_COMMENT = 140;
    public static final int REPORTS_TO_HIDE = 3;
    private static final String CODE_CHARS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";
    private static final long CODE_TTL = 10 * 60_000L;

    public static final class Comment {
        public String id, uuid, name, text;
        public long time;
    }

    public static final class Post {
        public String id, uuid, name, text, kind;   // kind: "post" oder "moment"
        public long time;
        public int lateMin;                         // Moment: so viele Minuten nach dem Start (0 = rechtzeitig)
        public String day;                          // Moment: Datum
        public boolean hidden;                      // durch Meldungen oder Admin versteckt
        public Set<String> likes = new LinkedHashSet<>();
        public Set<String> reports = new LinkedHashSet<>();
        public List<Comment> comments = new ArrayList<>();
    }

    public static final class User {
        public String uuid, name;
        public boolean banned;
        public long lastPost, lastComment;
        public Set<String> following = new LinkedHashSet<>();
        public String bio, accent, banner, avatar, pinned;   // Profil-Anpassung (null = Standard)
    }

    public static final java.util.List<String> ACCENTS = java.util.List.of("aqua", "gold", "coral", "violet", "lime", "rose");
    public static final java.util.List<String> BANNERS = java.util.List.of("insel", "nacht", "vulkan", "wald", "eis", "sonne");
    public static final java.util.List<String> AVATARS = java.util.List.of("kopf", "figur");

    private static final class Data {
        Map<String, User> users = new LinkedHashMap<>();
        List<Post> posts = new ArrayList<>();
        Map<String, String> tokens = new HashMap<>();   // SHA-256(Token) -> uuid
        long seed = new SecureRandom().nextLong();
        String announced = "";
    }

    private record Code(String uuid, String name, long expires) {}

    /** Der Moment eines Tages. */
    public record Moment(String day, long start, long end) {}

    private final Path dir;
    private final Gson gson = new GsonBuilder().create();
    private final SecureRandom rnd = new SecureRandom();
    private final LongSupplier clock;
    private final ZoneId zone;
    private final Map<String, Code> codes = new HashMap<>();
    private final Map<String, int[]> perDay = new HashMap<>();
    private Data data = new Data();
    private LocalTime momentFrom = LocalTime.of(10, 0), momentTo = LocalTime.of(21, 0);
    private int momentMinutes = 10;

    public FeedStore(Path dir, LongSupplier clock, ZoneId zone) {
        this.dir = dir;
        this.clock = clock;
        this.zone = zone;
        try {
            Files.createDirectories(dir.resolve("img"));
        } catch (IOException e) {
            throw new IllegalStateException("Feed-Ordner nicht anlegbar: " + e);
        }
        Path f = dir.resolve("data.json");
        if (Files.exists(f)) {
            try (Reader r = Files.newBufferedReader(f, StandardCharsets.UTF_8)) {
                Data d = gson.fromJson(r, Data.class);
                if (d != null) data = d;
            } catch (IOException | RuntimeException e) {
                throw new IllegalStateException("Feed-Daten kaputt (data.json): " + e);
            }
        }
    }

    public Path imageFile(String id) {
        if (!id.matches("[a-f0-9]{16}")) return null;
        return dir.resolve("img").resolve(id + ".jpg");
    }

    public synchronized void configureMoment(LocalTime from, LocalTime to, int minutes) {
        this.momentFrom = from;
        this.momentTo = to;
        this.momentMinutes = Math.max(1, minutes);
    }

    // ------------------------------------------------------------------ Hilfen

    private long now() { return clock.getAsLong(); }

    public long currentTime() { return clock.getAsLong(); }

    private String randomHex(int bytes) {
        byte[] b = new byte[bytes];
        rnd.nextBytes(b);
        StringBuilder sb = new StringBuilder();
        for (byte x : b) sb.append(String.format("%02x", x));
        return sb.toString();
    }

    private static String sha(String s) {
        try {
            byte[] h = MessageDigest.getInstance("SHA-256").digest(s.getBytes(StandardCharsets.UTF_8));
            StringBuilder sb = new StringBuilder();
            for (byte x : h) sb.append(String.format("%02x", x));
            return sb.toString();
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);
        }
    }

    /** Steuerzeichen und Minecraft-Farbcodes entfernen, trimmen, kuerzen. */
    public static String cleanText(String s, int max) {
        if (s == null) return "";
        s = s.replaceAll("[\\p{Cntrl}\\u00a7\\u202e\\u200f\\u200e]", " ").replaceAll("\\s+", " ").trim();
        return s.length() > max ? s.substring(0, max) : s;
    }

    private void save() {
        Path tmp = dir.resolve("data.json.tmp");
        try (Writer w = Files.newBufferedWriter(tmp, StandardCharsets.UTF_8)) {
            gson.toJson(data, w);
        } catch (IOException e) {
            throw new FeedException(500, "Speichern fehlgeschlagen.");
        }
        try {
            Files.move(tmp, dir.resolve("data.json"), StandardCopyOption.REPLACE_EXISTING);
        } catch (IOException e) {
            throw new FeedException(500, "Speichern fehlgeschlagen.");
        }
    }

    private User userOf(String uuid, String name) {
        User u = data.users.computeIfAbsent(uuid, k -> {
            User n = new User();
            n.uuid = uuid;
            return n;
        });
        u.name = name;
        return u;
    }

    private Post post(String id) {
        for (Post p : data.posts) if (p.id.equals(id)) return p;
        throw new FeedException(404, "Beitrag nicht gefunden.");
    }

    // ------------------------------------------------------------------ Anmeldung

    /** Einmal-Code fuer die Web-App (im Spiel mit /feed geholt), 10 Minuten gueltig. */
    public synchronized String newLoginCode(String uuid, String name) {
        codes.values().removeIf(c -> c.expires < now());
        codes.values().removeIf(c -> c.uuid.equals(uuid));
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < 8; i++) sb.append(CODE_CHARS.charAt(rnd.nextInt(CODE_CHARS.length())));
        codes.put(sb.toString(), new Code(uuid, name, now() + CODE_TTL));
        return sb.toString();
    }

    /** Code einloesen: gibt {token, uuid, name} zurueck. */
    public synchronized Map<String, String> redeem(String code) {
        code = code == null ? "" : code.trim().toUpperCase(Locale.ROOT).replace("-", "").replace(" ", "");
        Code c = codes.remove(code);
        if (c == null || c.expires < now()) throw new FeedException(401, "Code falsch oder abgelaufen. Hol dir im Spiel mit /feed einen neuen.");
        return session(c.uuid, c.name);
    }

    /** Sitzung fuer einen Spieler (z. B. direkt aus dem Spiel). */
    public synchronized Map<String, String> session(String uuid, String name) {
        User u = userOf(uuid, name);
        if (u.banned) throw new FeedException(403, "Du bist vom Feed gesperrt.");
        String token = randomHex(24);
        data.tokens.put(sha(token), uuid);
        save();
        Map<String, String> m = new LinkedHashMap<>();
        m.put("token", token);
        m.put("uuid", uuid);
        m.put("name", u.name);
        return m;
    }

    public synchronized User auth(String token) {
        if (token == null || token.length() < 16) throw new FeedException(401, "Bitte anmelden.");
        String uuid = data.tokens.get(sha(token));
        User u = uuid == null ? null : data.users.get(uuid);
        if (u == null) throw new FeedException(401, "Bitte neu anmelden.");
        if (u.banned) throw new FeedException(403, "Du bist vom Feed gesperrt.");
        return u;
    }

    public synchronized void logout(String token) {
        if (token != null && data.tokens.remove(sha(token)) != null) save();
    }

    // ------------------------------------------------------------------ Moment

    public synchronized Moment moment(long at) {
        LocalDate day = Instant.ofEpochMilli(at).atZone(zone).toLocalDate();
        int from = momentFrom.getHour() * 60 + momentFrom.getMinute();
        int to = momentTo.getHour() * 60 + momentTo.getMinute();
        int span = Math.max(1, to - from - momentMinutes + 1);
        int startMin = from + new Random(day.toEpochDay() * 7919L + data.seed).nextInt(span);
        long start = day.atStartOfDay(zone).plusMinutes(startMin).toInstant().toEpochMilli();
        return new Moment(day.toString(), start, start + momentMinutes * 60_000L);
    }

    /** Einmal pro Tag true, sobald der Moment beginnt (fuer die Ansage im Spiel). */
    public synchronized boolean shouldAnnounce() {
        Moment m = moment(now());
        if (now() >= m.start && now() < m.end && !data.announced.equals(m.day)) {
            data.announced = m.day;
            save();
            return true;
        }
        return false;
    }

    public synchronized boolean feedHasMoment(User u) { return postedMomentToday(u.uuid); }

    private boolean postedMomentToday(String uuid) {
        String day = moment(now()).day;
        for (Post p : data.posts) {
            if ("moment".equals(p.kind) && day.equals(p.day) && p.uuid.equals(uuid) && !p.hidden) return true;
        }
        return false;
    }

    // ------------------------------------------------------------------ Beitraege

    public synchronized Post addPost(User u, String text, String imageId, String kind) {
        long t = now();
        if (t - u.lastPost < 8_000) throw new FeedException(429, "Nicht so schnell - warte kurz.");
        String day = Instant.ofEpochMilli(t).atZone(zone).toLocalDate().toString();
        int[] c = perDay.computeIfAbsent(u.uuid + day, k -> new int[1]);
        perDay.keySet().removeIf(k -> !k.endsWith(day));
        if (c[0] >= 20) throw new FeedException(429, "Heute reicht es - du hast schon 20 Beitraege gepostet.");
        Post p = new Post();
        p.id = imageId;
        p.uuid = u.uuid;
        p.name = u.name;
        p.text = cleanText(text, MAX_TEXT);
        p.time = t;
        p.kind = "moment".equals(kind) ? "moment" : "post";
        if (p.kind.equals("moment")) {
            Moment m = moment(t);
            if (t < m.start) throw new FeedException(400, "Der Moment hat heute noch nicht begonnen.");
            if (postedMomentToday(u.uuid)) throw new FeedException(400, "Du hast heute schon einen Moment gepostet.");
            p.day = m.day;
            p.lateMin = t <= m.end ? 0 : (int) ((t - m.end) / 60_000L) + 1;
        }
        data.posts.add(p);
        c[0]++;
        u.lastPost = t;
        save();
        return p;
    }

    /** Beitraege fuer einen Betrachter. scope: all, following, moments. before: nur aeltere als diese Zeit (0 = neueste). */
    public synchronized List<Post> feed(User viewer, String scope, long before, int limit) {
        String day = moment(now()).day;
        if ("moments".equals(scope) && !postedMomentToday(viewer.uuid)) {
            throw new FeedException(403, "Poste zuerst deinen eigenen Moment, dann siehst du die der anderen.");
        }
        List<Post> out = new ArrayList<>();
        List<Post> sorted = new ArrayList<>(data.posts);
        sorted.sort(Comparator.comparingLong((Post p) -> p.time).reversed());
        for (Post p : sorted) {
            if (p.hidden || (before > 0 && p.time >= before)) continue;
            User author = data.users.get(p.uuid);
            if (author != null && author.banned) continue;
            if ("moments".equals(scope) && !("moment".equals(p.kind) && day.equals(p.day))) continue;
            if ("following".equals(scope) && !(p.uuid.equals(viewer.uuid) || viewer.following.contains(p.uuid))) continue;
            if ("all".equals(scope) && "moment".equals(p.kind) && !p.uuid.equals(viewer.uuid)
                    && !(day.equals(p.day) ? postedMomentToday(viewer.uuid) : true)) continue;
            out.add(p);
            if (out.size() >= limit) break;
        }
        return out;
    }

    public synchronized List<Post> postsOf(User viewer, String uuid, int limit) {
        List<Post> out = new ArrayList<>();
        List<Post> sorted = new ArrayList<>(data.posts);
        sorted.sort(Comparator.comparingLong((Post p) -> p.time).reversed());
        String day = moment(now()).day;
        for (Post p : sorted) {
            if (!p.uuid.equals(uuid) || p.hidden) continue;
            if ("moment".equals(p.kind) && day.equals(p.day) && !p.uuid.equals(viewer.uuid)
                    && !postedMomentToday(viewer.uuid)) continue;
            out.add(p);
            if (out.size() >= limit) break;
        }
        return out;
    }

    public synchronized User findUser(String key) {
        if (data.users.containsKey(key)) return data.users.get(key);
        for (User u : data.users.values()) if (u.name != null && u.name.equalsIgnoreCase(key)) return u;
        throw new FeedException(404, "Spieler nicht gefunden.");
    }

    public synchronized int followers(String uuid) {
        int n = 0;
        for (User u : data.users.values()) if (u.following.contains(uuid)) n++;
        return n;
    }

    public synchronized boolean toggleLike(User u, String postId) {
        Post p = post(postId);
        if (p.hidden) throw new FeedException(404, "Beitrag nicht gefunden.");
        boolean on = p.likes.add(u.uuid);
        if (!on) p.likes.remove(u.uuid);
        save();
        return on;
    }

    public synchronized Comment addComment(User u, String postId, String text) {
        Post p = post(postId);
        if (p.hidden) throw new FeedException(404, "Beitrag nicht gefunden.");
        String t = cleanText(text, MAX_COMMENT);
        if (t.isEmpty()) throw new FeedException(400, "Der Kommentar ist leer.");
        if (now() - u.lastComment < 2_500) throw new FeedException(429, "Nicht so schnell.");
        if (p.comments.size() >= 200) throw new FeedException(400, "Hier sind keine Kommentare mehr moeglich.");
        Comment c = new Comment();
        c.id = randomHex(6);
        c.uuid = u.uuid;
        c.name = u.name;
        c.text = t;
        c.time = now();
        p.comments.add(c);
        u.lastComment = c.time;
        save();
        return c;
    }

    public synchronized void deleteComment(User u, String postId, String commentId, boolean admin) {
        Post p = post(postId);
        boolean removed = p.comments.removeIf(c -> c.id.equals(commentId) && (admin || c.uuid.equals(u.uuid)
                || p.uuid.equals(u.uuid)));
        if (!removed) throw new FeedException(404, "Kommentar nicht gefunden.");
        save();
    }

    /** Profil anpassen; unbekannte Werte werden abgelehnt, null-Felder bleiben unveraendert. */
    public synchronized void setProfile(User u, String bio, String accent, String banner, String avatar, String pinned) {
        if (accent != null && !ACCENTS.contains(accent)) throw new FeedException(400, "Unbekannte Farbe.");
        if (banner != null && !BANNERS.contains(banner)) throw new FeedException(400, "Unbekanntes Banner.");
        if (avatar != null && !AVATARS.contains(avatar)) throw new FeedException(400, "Unbekannter Avatar.");
        if (pinned != null && !pinned.isEmpty()) {
            Post p = post(pinned);
            if (!p.uuid.equals(u.uuid)) throw new FeedException(403, "Du kannst nur eigene Beitraege anpinnen.");
        }
        if (bio != null) u.bio = cleanText(bio, 120);
        if (accent != null) u.accent = accent;
        if (banner != null) u.banner = banner;
        if (avatar != null) u.avatar = avatar;
        if (pinned != null) u.pinned = pinned.isEmpty() ? null : pinned;
        save();
    }

    public synchronized boolean toggleFollow(User u, String targetUuid) {
        if (u.uuid.equals(targetUuid)) throw new FeedException(400, "Du kannst dir nicht selbst folgen.");
        if (!data.users.containsKey(targetUuid)) throw new FeedException(404, "Spieler nicht gefunden.");
        boolean on = u.following.add(targetUuid);
        if (!on) u.following.remove(targetUuid);
        save();
        return on;
    }

    /** Meldung: nach REPORTS_TO_HIDE verschiedenen Meldungen wird der Beitrag versteckt. */
    public synchronized void report(User u, String postId) {
        Post p = post(postId);
        if (p.uuid.equals(u.uuid)) throw new FeedException(400, "Das ist dein eigener Beitrag.");
        p.reports.add(u.uuid);
        if (p.reports.size() >= REPORTS_TO_HIDE) p.hidden = true;
        save();
    }

    /** Beitrag loeschen: eigene oder (admin) alle. Gibt die Bild-ID zurueck. */
    public synchronized String delete(User u, String postId, boolean admin) {
        Post p = post(postId);
        if (!admin && !p.uuid.equals(u.uuid)) throw new FeedException(403, "Das ist nicht dein Beitrag.");
        data.posts.remove(p);
        save();
        try {
            Path f = imageFile(p.id);
            if (f != null) Files.deleteIfExists(f);
        } catch (IOException ignored) {
            // Bild bleibt liegen, Beitrag ist trotzdem weg
        }
        return p.id;
    }

    // ------------------------------------------------------------------ Admin

    public synchronized void setBanned(String key, boolean banned) {
        User u = findUser(key);
        u.banned = banned;
        if (banned) data.tokens.values().removeIf(id -> id.equals(u.uuid));
        save();
    }

    public synchronized List<Post> hiddenPosts() {
        List<Post> out = new ArrayList<>();
        for (Post p : data.posts) if (p.hidden) out.add(p);
        return out;
    }

    public synchronized void unhide(String postId) {
        Post p = post(postId);
        p.hidden = false;
        p.reports.clear();
        save();
    }

    public synchronized Set<String> allUuids() { return new HashSet<>(data.users.keySet()); }

    public synchronized String nameOf(String uuid) {
        User u = data.users.get(uuid);
        return u == null ? "?" : u.name;
    }
}
