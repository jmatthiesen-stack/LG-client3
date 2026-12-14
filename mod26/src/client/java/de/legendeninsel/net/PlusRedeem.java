package de.legendeninsel.net;

import net.fabricmc.loader.api.FabricLoader;

import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;

/**
 * Legenden-Insel-Plus per Creator-Code. Der Code steht nur als Pruefsumme im Client (CODE_HASH) und wird
 * mit tools/set_plus_code.py geaendert. Wer einen gueltigen Code eingeloest hat, behaelt Plus fuer immer
 * (auch wenn der Code spaeter geaendert wird).
 */
public final class PlusRedeem {
    /** SHA-256 des aktuellen Codes (wird von tools/set_plus_code.py gesetzt). */
    static final String CODE_HASH = "03ac674216f3e15c761ee1a5e255f067953623c8b388b4459e13f978d7c846f4";

    private static Boolean redeemed;

    private PlusRedeem() {}

    private static Path file() {
        return FabricLoader.getInstance().getConfigDir().resolve("legendeninsel_plus.txt");
    }

    public static synchronized boolean redeemed() {
        if (redeemed == null) {
            try {
                redeemed = Files.exists(file()) && Files.readString(file(), StandardCharsets.UTF_8).trim().equals("plus=1");
            } catch (Exception e) {
                redeemed = false;
            }
        }
        return redeemed;
    }

    /** Code pruefen; bei Erfolg Plus dauerhaft freischalten. */
    public static synchronized boolean redeem(String input) {
        if (input == null) return false;
        String in = input.trim();
        if (in.isEmpty() || in.length() > 64 || !sha256(in).equals(CODE_HASH)) return false;
        redeemed = true;
        try {
            Files.writeString(file(), "plus=1", StandardCharsets.UTF_8);
        } catch (Exception ignored) {
            // gilt dann bis zum Neustart
        }
        return true;
    }

    private static String sha256(String s) {
        try {
            byte[] d = MessageDigest.getInstance("SHA-256").digest(s.getBytes(StandardCharsets.UTF_8));
            StringBuilder b = new StringBuilder();
            for (byte x : d) b.append(String.format("%02x", x));
            return b.toString();
        } catch (Exception e) {
            return "";
        }
    }
}
