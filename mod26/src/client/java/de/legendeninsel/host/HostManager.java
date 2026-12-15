package de.legendeninsel.host;

import net.minecraft.client.Minecraft;
import net.minecraft.client.server.IntegratedServer;
import net.minecraft.server.MinecraftServer;
import net.minecraft.world.level.GameType;

import java.io.IOException;
import java.net.DatagramPacket;
import java.net.DatagramSocket;
import java.net.HttpURLConnection;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.NetworkInterface;
import java.net.URI;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.Collections;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** Einzelspieler-Welt fuer Freunde oeffnen (LAN-Server von Minecraft) inkl. Spielerzahl, Cheats und optional UPnP. */
public final class HostManager {
    /** Eigenes Spielerlimit (0 = Standard). Wird vom PlayerListMixin gelesen. */
    public static volatile int maxPlayers = 0;
    private static volatile String publicIp = "";
    private static volatile String status = "";
    private static volatile int mappedPort = 0;
    private static volatile Upnp upnp;

    private HostManager() { }

    public static IntegratedServer server() {
        return Minecraft.getInstance().getSingleplayerServer();
    }

    public static boolean hosting() {
        IntegratedServer s = server();
        return s != null && s.isPublished();
    }

    public static int port() {
        IntegratedServer s = server();
        return s != null && s.isPublished() ? s.getPort() : 0;
    }

    public static String status() { return status; }
    public static String publicIp() { return publicIp; }
    public static boolean internetOpen() { return mappedPort > 0; }

    /** Adresse fuer Freunde im selben WLAN/LAN. */
    public static String lanAddress() {
        String ip = lanIp();
        return (ip.isEmpty() ? "localhost" : ip) + ":" + port();
    }

    /** Adresse fuer Freunde im Internet (nur wenn UPnP geklappt hat). */
    public static String internetAddress() {
        return internetOpen() && !publicIp.isEmpty() ? publicIp + ":" + mappedPort : "";
    }

    public static String bestAddress() {
        String a = internetAddress();
        return a.isEmpty() ? lanAddress() : a;
    }

    /** Startet das Hosting. Muss auf dem Client-Thread laufen. Gibt eine Fehlermeldung oder null zurueck. */
    public static String start(GameType type, boolean cheats, int max, boolean internet) {
        IntegratedServer s = server();
        if (s == null) return "Du musst in einer Einzelspieler-Welt sein.";
        if (s.isPublished()) return "Die Welt ist schon geoeffnet.";
        maxPlayers = Math.max(2, Math.min(40, max));
        try {
            s.setDefaultGameType(type);
            s.setWorldGameType(type);
            int port = freePort();
            if (!s.publishServer(MinecraftServer.MultiplayerScope.LAN, cheats, port)) {
                maxPlayers = 0;
                return "Die Welt konnte nicht geoeffnet werden.";
            }
        } catch (Throwable t) {
            maxPlayers = 0;
            return "Fehler: " + t.getClass().getSimpleName();
        }
        status = "Offen im lokalen Netzwerk.";
        if (internet) openInternet(s.getPort());
        return null;
    }

    /** Beendet das Hosting sofort (wird auch beim Verlassen der Welt aufgerufen). */
    public static void stop() {
        IntegratedServer s = server();
        try {
            if (s != null && s.isPublished()) s.unpublishServer();
        } catch (Throwable ignored) {
        }
        cleanup();
    }

    /** Raeumt UPnP-Freigabe und Zustand auf (auch ohne laufenden Server). */
    public static void cleanup() {
        Upnp u = upnp;
        upnp = null;
        int p = mappedPort;
        mappedPort = 0;
        publicIp = "";
        status = "";
        maxPlayers = 0;
        if (u != null && p > 0) {
            Thread t = new Thread(() -> u.remove(p), "legendeninsel-upnp-close");
            t.setDaemon(true);
            t.start();
        }
    }

    private static int freePort() {
        try (java.net.ServerSocket ss = new java.net.ServerSocket(0)) {
            return ss.getLocalPort();
        } catch (IOException e) {
            return 25565 + (int) (Math.random() * 1000);
        }
    }

    private static void openInternet(int port) {
        status = "Internet-Freigabe wird versucht ...";
        Thread t = new Thread(() -> {
            try {
                Upnp u = Upnp.discover();
                if (u == null) {
                    status = "Router hat kein UPnP. Freunde im selben WLAN koennen trotzdem joinen.";
                    return;
                }
                if (!u.add(port, lanIp())) {
                    status = "Router hat die Freigabe abgelehnt. Freunde im selben WLAN koennen joinen.";
                    return;
                }
                upnp = u;
                mappedPort = port;
                String ip = u.externalIp();
                if (ip == null || ip.isEmpty()) ip = lookupPublicIp();
                publicIp = ip == null ? "" : ip;
                status = publicIp.isEmpty() ? "Freigabe offen, aber die oeffentliche Adresse ist unbekannt."
                        : "Fuer das Internet freigegeben.";
            } catch (Throwable e) {
                status = "Internet-Freigabe fehlgeschlagen.";
            }
        }, "legendeninsel-upnp");
        t.setDaemon(true);
        t.start();
    }

    static String lookupPublicIp() {
        try {
            HttpURLConnection c = (HttpURLConnection) new URL("https://api.ipify.org").openConnection();
            c.setConnectTimeout(4000);
            c.setReadTimeout(4000);
            try (var in = c.getInputStream()) {
                String s = new String(in.readAllBytes(), StandardCharsets.UTF_8).trim();
                return s.matches("[0-9.]{7,15}") ? s : "";
            }
        } catch (Exception e) {
            return "";
        }
    }

    public static String lanIp() {
        try {
            for (NetworkInterface ni : Collections.list(NetworkInterface.getNetworkInterfaces())) {
                if (!ni.isUp() || ni.isLoopback() || ni.isVirtual()) continue;
                for (InetAddress a : Collections.list(ni.getInetAddresses())) {
                    if (a instanceof java.net.Inet4Address && a.isSiteLocalAddress()) return a.getHostAddress();
                }
            }
        } catch (Exception ignored) {
        }
        return "";
    }

    // ------------------------------------------------------------------ UPnP (Router-Portfreigabe)
    static final class Upnp {
        private final String controlUrl;
        private final String service;

        private Upnp(String controlUrl, String service) {
            this.controlUrl = controlUrl;
            this.service = service;
        }

        static Upnp discover() throws Exception {
            String msg = "M-SEARCH * HTTP/1.1\r\nHOST: 239.255.255.250:1900\r\nMAN: \"ssdp:discover\"\r\nMX: 2\r\n"
                    + "ST: urn:schemas-upnp-org:device:InternetGatewayDevice:1\r\n\r\n";
            byte[] b = msg.getBytes(StandardCharsets.US_ASCII);
            String location = null;
            try (DatagramSocket s = new DatagramSocket()) {
                s.setSoTimeout(2500);
                s.send(new DatagramPacket(b, b.length, new InetSocketAddress("239.255.255.250", 1900)));
                byte[] buf = new byte[2048];
                long end = System.currentTimeMillis() + 3000;
                while (System.currentTimeMillis() < end && location == null) {
                    DatagramPacket p = new DatagramPacket(buf, buf.length);
                    try {
                        s.receive(p);
                    } catch (java.net.SocketTimeoutException e) {
                        break;
                    }
                    String r = new String(p.getData(), 0, p.getLength(), StandardCharsets.US_ASCII);
                    Matcher m = Pattern.compile("(?im)^location:\\s*(\\S+)").matcher(r);
                    if (m.find()) location = m.group(1);
                }
            }
            if (location == null) return null;
            String xml = http("GET", location, null, null);
            Matcher m = Pattern.compile("(?s)<serviceType>(urn:schemas-upnp-org:service:WAN(?:IP|PPP)Connection:\\d)</serviceType>"
                    + ".*?<controlURL>([^<]+)</controlURL>").matcher(xml);
            if (!m.find()) return null;
            String ctl = URI.create(location).resolve(m.group(2)).toString();
            return new Upnp(ctl, m.group(1));
        }

        boolean add(int port, String lanIp) {
            if (lanIp.isEmpty()) return false;
            String body = "<NewRemoteHost></NewRemoteHost><NewExternalPort>" + port + "</NewExternalPort>"
                    + "<NewProtocol>TCP</NewProtocol><NewInternalPort>" + port + "</NewInternalPort>"
                    + "<NewInternalClient>" + lanIp + "</NewInternalClient><NewEnabled>1</NewEnabled>"
                    + "<NewPortMappingDescription>Legenden Insel</NewPortMappingDescription>"
                    + "<NewLeaseDuration>14400</NewLeaseDuration>";
            return soap("AddPortMapping", body) != null;
        }

        void remove(int port) {
            soap("DeletePortMapping", "<NewRemoteHost></NewRemoteHost><NewExternalPort>" + port
                    + "</NewExternalPort><NewProtocol>TCP</NewProtocol>");
        }

        String externalIp() {
            String r = soap("GetExternalIPAddress", "");
            if (r == null) return null;
            Matcher m = Pattern.compile("<NewExternalIPAddress>([^<]*)</NewExternalIPAddress>").matcher(r);
            return m.find() ? m.group(1).trim() : null;
        }

        private String soap(String action, String args) {
            try {
                String env = "<?xml version=\"1.0\"?><s:Envelope xmlns:s=\"http://schemas.xmlsoap.org/soap/envelope/\" "
                        + "s:encodingStyle=\"http://schemas.xmlsoap.org/soap/encoding/\"><s:Body><u:" + action
                        + " xmlns:u=\"" + service + "\">" + args + "</u:" + action + "></s:Body></s:Envelope>";
                return http("POST", controlUrl, env, "\"" + service + "#" + action + "\"");
            } catch (Exception e) {
                return null;
            }
        }

        private static String http(String method, String url, String body, String soapAction) throws IOException {
            HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
            c.setConnectTimeout(3000);
            c.setReadTimeout(4000);
            c.setRequestMethod(method);
            if (body != null) {
                c.setDoOutput(true);
                c.setRequestProperty("Content-Type", "text/xml; charset=\"utf-8\"");
                c.setRequestProperty("SOAPAction", soapAction);
                c.getOutputStream().write(body.getBytes(StandardCharsets.UTF_8));
            }
            if (c.getResponseCode() >= 300) throw new IOException("HTTP " + c.getResponseCode());
            try (var in = c.getInputStream()) {
                return new String(in.readAllBytes(), StandardCharsets.UTF_8);
            }
        }
    }
}
