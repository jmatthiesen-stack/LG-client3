package de.legendeninsel.modules;

import de.legendeninsel.core.Category;
import com.mojang.blaze3d.platform.InputConstants;
import de.legendeninsel.LegendenInselClient;
import net.fabricmc.fabric.api.client.keymapping.v1.KeyMappingHelper;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.multiplayer.PlayerInfo;
import net.minecraft.client.player.AbstractClientPlayer;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;

import de.legendeninsel.core.Setting;

import java.util.HashMap;
import java.util.Iterator;
import java.util.Map;
import java.util.Random;
import java.util.UUID;

/**
 * AFK-Emote fuer ALLE Spieler: Wer sich eine Weile nicht bewegt oder umschaut, bekommt ein Schlaf-Emote
 * (aufsteigende Wolken und ein [AFK]-Tag im Nametag). Jeder Client erkennt das selbst - es braucht weder
 * Server noch Plugin, und es funktioniert auch bei Spielern ohne den Legenden-Client.
 */
public class AfkModule extends LogicModule {
    private static final class State {
        double x, y, z;
        float yaw, pitch;
        int still;   // Ticks ohne Bewegung
    }

    private static AfkModule instance;

    private final Setting seconds = add(Setting.integer("seconds", "AFK nach", 60, 15, 300, 15, " s"));
    private final Setting particles = add(Setting.bool("particles", "Schlaf-Wolken zeigen", true));
    private final Setting tag = add(Setting.bool("tag", "[AFK] im Nametag", true));
    private final Setting afkEmote = add(Setting.choice("afkemote", "Eigenes AFK-Emote (nur Plus)", 0,
            "Aus", "Sitzen auf Stuhl", "Meditieren", "Legenden-Insel", "Schlafen"));
    private boolean afkPlayed;
    private final Map<UUID, State> states = new HashMap<>();
    private final Random rnd = new Random();
    private int ticks;

    public AfkModule() {
        super("afk", "AFK-Emote", "Nach 1 Minute Stillstand schlaeft ein Spieler ein (fuer alle sichtbar).",
                Category.SOCIAL, true);
        instance = this;
    }

    public static boolean isAfk(UUID id) {
        if (instance == null || !instance.isEnabled() || !instance.tag.asBool()) return false;
        State s = instance.states.get(id);
        return s != null && s.still >= instance.seconds.asInt() * 20;
    }

    @Override
    public void tick() {
        if (mc().level == null) {
            states.clear();
            return;
        }
        ticks++;
        for (AbstractClientPlayer p : mc().level.players()) {
            State s = states.computeIfAbsent(p.getUUID(), k -> new State());
            double dx = p.getX() - s.x, dy = p.getY() - s.y, dz = p.getZ() - s.z;
            boolean moved = dx * dx + dy * dy + dz * dz > 0.0004
                    || Math.abs(p.getYRot() - s.yaw) > 1f || Math.abs(p.getXRot() - s.pitch) > 1f;
            if (moved || p.isShiftKeyDown() && s.still == 0) {
                s.still = 0;
            } else {
                s.still++;
            }
            s.x = p.getX();
            s.y = p.getY();
            s.z = p.getZ();
            s.yaw = p.getYRot();
            s.pitch = p.getXRot();
            if (particles.asBool() && s.still >= seconds.asInt() * 20 && ticks % 12 == 0
                    && p.distanceToSqr(mc().player) < 48 * 48) {
                double a = rnd.nextDouble() * Math.PI * 2;
                mc().level.addParticle(ParticleTypes.CLOUD, p.getX() + Math.cos(a) * 0.3, p.getY() + p.getBbHeight() + 0.3,
                        p.getZ() + Math.sin(a) * 0.3, 0.0, 0.04, 0.0);
            }
        }
        // Legenden Insel Plus: eigenes AFK-Emote automatisch abspielen
        State me = mc().player == null ? null : states.get(mc().player.getUUID());
        if (me != null) {
            if (me.still == 0) afkPlayed = false;
            if (!afkPlayed && afkEmote.asInt() > 0 && de.legendeninsel.net.PlusSync.active()
                    && me.still >= seconds.asInt() * 20) {
                afkPlayed = true;
                CosmeticsModule c = CosmeticsModule.get();
                if (c != null) c.playEmote(new String[] {"", "sit", "meditate", "island", "sleep"}[afkEmote.asInt()]);
            }
        }
        // Spieler, die nicht mehr in der Welt sind, vergessen
        Iterator<UUID> it = states.keySet().iterator();
        while (it.hasNext()) {
            UUID id = it.next();
            if (mc().level.getPlayerByUUID(id) == null) it.remove();
        }
    }
}
