import de.legendeninsel.plugin.feed.*;
import java.net.URI;
import java.net.http.*;
import java.nio.file.*;
import java.time.*;
import java.util.logging.Logger;

public class FeedSelfTest {
    static HttpClient c = HttpClient.newHttpClient();
    static String base;
    static String call(String m, String path, String token, byte[] body, String ct) throws Exception {
        var b = HttpRequest.newBuilder(URI.create(base + path)).method(m, body == null ? HttpRequest.BodyPublishers.noBody() : HttpRequest.BodyPublishers.ofByteArray(body));
        if (token != null) b.header("Authorization", "Bearer " + token);
        if (ct != null) b.header("Content-Type", ct);
        var r = c.send(b.build(), HttpResponse.BodyHandlers.ofString());
        return r.statusCode() + " " + r.body();
    }
    static void check(boolean ok, String what) { System.out.println((ok ? "OK   " : "FAIL ") + what); if (!ok) System.exit(1); }
    public static void main(String[] a) throws Exception {
        Path dir = Files.createTempDirectory("feed");
        long[] now = {ZonedDateTime.of(2026, 12, 20, 12, 0, 0, 0, ZoneId.of("Europe/Berlin")).toInstant().toEpochMilli()};
        FeedStore st = new FeedStore(dir, () -> now[0], ZoneId.of("Europe/Berlin"));
        FeedServer sv = new FeedServer(st, Logger.getLogger("t"), n -> ("res:" + n).getBytes());
        sv.start(0); base = "http://127.0.0.1:" + sv.port();
        byte[] jpg = Files.readAllBytes(Path.of(a[0]));
        check(call("GET", "/", null, null, null).startsWith("200 res:landing.html"), "static landing");
        check(call("GET", "/app", null, null, null).startsWith("200 res:index.html"), "static app");
        check(call("GET", "/sw.js", null, null, null).startsWith("200 res:sw.js"), "static sw");
        check(call("GET", "/api/me", null, null, null).startsWith("401"), "me ohne Token = 401");
        String code = st.newLoginCode("u1", "Alice");
        check(call("POST", "/api/login", null, "{\"code\":\"XXXXXXXX\"}".getBytes(), "application/json").startsWith("401"), "falscher Code");
        String r = call("POST", "/api/login", null, ("{\"code\":\"" + code.toLowerCase() + "\"}").getBytes(), "application/json");
        check(r.startsWith("200"), "login " + r);
        String tokA = r.replaceAll(".*\"token\":\"([a-f0-9]+)\".*", "$1");
        check(call("POST", "/api/login", null, ("{\"code\":\"" + code + "\"}").getBytes(), null).startsWith("401"), "Code nur einmal");
        String tokB = st.session("u2", "Bob").get("token");
        // Moment: Zeit auf vor Start -> 'moment' nicht erlaubt
        var m = st.moment(now[0]);
        now[0] = m.start() - 3600_000L;
        String pr = call("POST", "/api/post?text=Hallo%20Welt&kind=post", tokA, jpg, "image/jpeg");
        check(pr.startsWith("200") && pr.contains("Hallo Welt"), "post " + pr.substring(0, Math.min(80, pr.length())));
        String id = pr.replaceAll(".*\"id\":\"([a-f0-9]+)\".*", "$1");
        check(call("POST", "/api/post?text=x", tokA, jpg, "image/jpeg").startsWith("429"), "Postlimit 8s");
        check(call("POST", "/api/post?text=x", tokB, "kein bild".getBytes(), null).startsWith("400"), "kein Bild abgelehnt");
        check(call("GET", "/img/" + id + ".jpg", null, null, null).startsWith("200"), "Bild abrufbar");
        check(call("GET", "/img/../data.json", null, null, null).startsWith("404"), "kein Pfadausbruch");
        check(call("GET", "/api/feed", tokB, null, null).contains("Hallo Welt"), "Feed zeigt Beitrag");
        check(call("POST", "/api/like/" + id, tokB, null, null).contains("\"liked\":true"), "Like");
        check(call("POST", "/api/comment/" + id, tokB, "{\"text\":\"Cool \\u00a7cRot\"}".getBytes(), null).contains("Cool"), "Kommentar");
        check(!call("GET", "/api/feed", tokB, null, null).contains("\u00a7"), "Farbcodes entfernt");
        check(call("POST", "/api/follow/u1", tokB, null, null).contains("\"following\":true"), "Folgen");
        check(call("GET", "/api/feed?scope=following", tokB, null, null).contains("Hallo Welt"), "Folgen-Feed");
        check(call("GET", "/api/user/alice", tokB, null, null).contains("\"followers\":1"), "Profil + Follower");
        String pf = call("POST", "/api/profile", tokA, ("{\"bio\":\"Hi \\u00a7cBau\",\"accent\":\"gold\",\"banner\":\"nacht\",\"avatar\":\"figur\",\"pinned\":\"" + id + "\"}").getBytes(), "application/json");
        check(pf.startsWith("200") && pf.contains("\"accent\":\"gold\"") && pf.contains("\"pinned\":\"" + id + "\"") && !pf.contains("\u00a7"), "Profil anpassen " + pf);
        check(call("POST", "/api/profile", tokA, "{\"accent\":\"pink-evil\"}".getBytes(), null).startsWith("400"), "Profil: falsche Farbe");
        check(call("POST", "/api/profile", tokB, ("{\"pinned\":\"" + id + "\"}").getBytes(), null).startsWith("403"), "Profil: fremden Beitrag anpinnen verboten");
        check(call("GET", "/api/user/alice", tokB, null, null).contains("\"banner\":\"nacht\""), "Profil sichtbar fuer andere");
        check(call("GET", "/api/feed", tokB, null, null).contains("\"accent\":\"gold\""), "Beitrag traegt Autoren-Farbe");
        check(call("DELETE", "/api/post/" + id, tokB, null, null).startsWith("403"), "fremdes loeschen verboten");
        // Moments
        now[0] = m.start() + 60_000L;
        check(call("GET", "/api/moment", tokA, null, null).contains("\"active\":true"), "Moment aktiv");
        check(call("GET", "/api/feed?scope=moments", tokB, null, null).startsWith("403"), "Moment-Feed gesperrt ohne eigenen");
        String mp = call("POST", "/api/post?text=jetzt&kind=moment", tokA, jpg, null);
        check(mp.startsWith("200") && mp.contains("\"lateMin\":0"), "Moment rechtzeitig");
        check(call("POST", "/api/post?text=nochmal&kind=moment", tokA, jpg, null).startsWith("4"), "nur ein Moment");
        now[0] += 20_000L;
        check(call("GET", "/api/feed", tokB, null, null).contains("\"kind\":\"moment\"") == false, "Moment fuer andere versteckt bis Bob postet");
        now[0] = m.end() + 5 * 60_000L;
        String mb = call("POST", "/api/post?text=spaet&kind=moment", tokB, jpg, null);
        check(mb.contains("\"lateMin\":6") || mb.contains("\"lateMin\":5"), "Moment zu spaet markiert " + mb.replaceAll(".*(\"lateMin\":\\d+).*", "$1"));
        check(call("GET", "/api/feed?scope=moments", tokB, null, null).contains("jetzt"), "Moment-Feed nach eigenem Moment");
        // Melden
        String tokC = st.session("u3", "Cara").get("token"), tokD = st.session("u4", "Dan").get("token");
        now[0] += 60_000L;
        for (String t : new String[] {tokB, tokC, tokD}) call("POST", "/api/report/" + id, t, null, null);
        check(!call("GET", "/api/feed", tokC, null, null).contains("Hallo Welt"), "3 Meldungen verstecken");
        // Sperre
        st.setBanned("Alice", true);
        check(call("GET", "/api/me", tokA, null, null).startsWith("403") || call("GET", "/api/me", tokA, null, null).startsWith("401"), "Gesperrt");
        // Persistenz
        FeedStore st2 = new FeedStore(dir, () -> now[0], ZoneId.of("Europe/Berlin"));
        check(st2.findUser("Bob").uuid.equals("u2"), "Daten bleiben nach Neustart");
        // grosses Bild wird verkleinert
        sv.stop();
        System.out.println("ALLES OK");
    }
}
