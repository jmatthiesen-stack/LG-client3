package de.legendeninsel.render;

import de.legendeninsel.net.EmoteSync;
import net.minecraft.client.Minecraft;
import net.minecraft.client.model.player.PlayerModel;
import net.minecraft.client.player.AbstractClientPlayer;
import net.minecraft.client.renderer.entity.state.AvatarRenderState;
import net.minecraft.world.entity.Entity;

/** Koerperhaltung fuer Emotes (eigener Spieler und andere Spieler mit dem Mod): Arme, Kopf, Koerper, Beine. */
public final class EmotePose {
    private EmotePose() {}

    /** Verschiebt den ganzen Koerper senkrecht (positiv = nach unten, in Pixeln). */
    private static void shift(PlayerModel m, float dy) {
        m.head.y += dy;
        m.body.y += dy;
        m.rightArm.y += dy;
        m.leftArm.y += dy;
        m.rightLeg.y += dy;
        m.leftLeg.y += dy;
    }

    /** Oberkoerper (Kopf, Rumpf, Arme) um die Hueften nach vorn neigen. */
    private static void lean(PlayerModel m, float a) {
        float down = 12f * (1f - (float) Math.cos(a));
        float fwd = 12f * (float) Math.sin(a);
        m.body.xRot += a;
        m.head.xRot += a;
        m.rightArm.xRot += a;
        m.leftArm.xRot += a;
        m.body.y += down;
        m.head.y += down;
        m.rightArm.y += down;
        m.leftArm.y += down;
        m.body.z -= fwd;
        m.head.z -= fwd;
        m.rightArm.z -= fwd;
        m.leftArm.z -= fwd;
    }

    private static void sitLegs(PlayerModel m, float spread) {
        m.rightLeg.xRot = -1.5f;
        m.leftLeg.xRot = -1.5f;
        m.rightLeg.yRot = -spread;
        m.leftLeg.yRot = spread;
    }

    public static void apply(PlayerModel m, AvatarRenderState st) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.level == null) return;
        Entity ent = mc.level.getEntity(st.id);
        if (!(ent instanceof AbstractClientPlayer pl)) return;
        EmoteSync.State s = EmoteSync.stateFor(pl.getUUID());
        if (s == null) return;
        String e = s.id;
        double t = s.seconds();
        float sn = (float) Math.sin(t * 12), s2 = (float) Math.sin(t * 6), s3 = (float) Math.sin(t * 8);
        float up = -3.0f;
        boolean right = s.role == 0;   // bei Doppel-Emotes: welche Hand / Seite
        float side = right ? 1f : -1f;
        switch (e) {
            case "wave":
                m.rightArm.xRot = up + 0.3f;
                m.rightArm.zRot = -0.25f + sn * 0.45f;
                m.head.zRot = 0.08f;
                break;
            case "applause":
                m.rightArm.xRot = m.leftArm.xRot = -1.3f;
                m.rightArm.yRot = -0.15f - (sn + 1) * 0.25f;
                m.leftArm.yRot = 0.15f + (sn + 1) * 0.25f;
                m.head.xRot = 0.1f;
                break;
            case "party":
            case "cheer":
                m.rightArm.xRot = m.leftArm.xRot = up;
                m.rightArm.zRot = 0.35f + sn * 0.25f;
                m.leftArm.zRot = -0.35f - sn * 0.25f;
                m.head.xRot = -0.25f;
                break;
            case "love":
                m.rightArm.xRot = m.leftArm.xRot = -1.1f;
                m.rightArm.yRot = -0.75f;
                m.leftArm.yRot = 0.75f;
                m.head.zRot = s2 * 0.15f;
                break;
            case "dance":
                m.body.yRot = s2 * 0.5f;
                m.head.yRot = -s2 * 0.4f;
                m.rightArm.xRot = -2.2f + sn * 0.7f;
                m.leftArm.xRot = -2.2f - sn * 0.7f;
                m.rightArm.zRot = 0.3f;
                m.leftArm.zRot = -0.3f;
                m.rightLeg.xRot = sn * 0.6f;
                m.leftLeg.xRot = -sn * 0.6f;
                break;
            case "spark":
                m.rightArm.zRot = 1.4f + sn * 0.12f;
                m.leftArm.zRot = -1.4f - sn * 0.12f;
                m.head.xRot = -0.2f;
                break;
            case "gg":
                m.rightArm.xRot = -1.6f;
                m.rightArm.yRot = -0.3f;
                m.head.xRot = 0.15f + s3 * 0.05f;
                break;
            case "sleep":
                m.head.xRot = 0.75f;
                m.body.xRot = 0.15f;
                m.rightArm.xRot = m.leftArm.xRot = 0.15f;
                m.rightLeg.xRot = m.leftLeg.xRot = 0f;
                break;
            case "sit":   // auf dem Stuhl
                shift(m, EmoteProps.CHAIR_SEAT - 14f);
                sitLegs(m, 0.12f);
                m.rightArm.xRot = -0.9f;
                m.leftArm.xRot = -0.9f;
                m.rightArm.zRot = 0.15f;
                m.leftArm.zRot = -0.15f;
                m.head.yRot = (float) Math.sin(t * 0.8) * 0.25f;
                break;
            case "meditate":   // Schneidersitz am Boden, leicht schwebend
                shift(m, 10f - 1.5f - (float) Math.sin(t * 1.4) * 1.0f);
                m.rightLeg.xRot = m.leftLeg.xRot = -1.5f;
                m.rightLeg.yRot = -0.75f;
                m.leftLeg.yRot = 0.75f;
                m.rightArm.xRot = m.leftArm.xRot = -0.6f;
                m.rightArm.zRot = 0.35f;
                m.leftArm.zRot = -0.35f;
                m.head.xRot = 0.12f;
                break;
            case "island":   // sitzt auf der schwebenden Insel
                shift(m, (24f - EmoteProps.ISLAND_LIFT) - 14f + EmoteProps.islandBob(t));
                sitLegs(m, 0.25f);
                m.rightArm.xRot = -0.5f;
                m.leftArm.xRot = -0.5f;
                m.rightArm.zRot = 0.35f;
                m.leftArm.zRot = -0.35f;
                m.head.yRot = (float) Math.sin(t * 0.7) * 0.35f;
                m.head.xRot = -0.1f;
                break;
            case "flex": {
                float pump = (float) Math.sin(t * 5) * 0.12f;
                m.rightArm.zRot = 1.0f + pump;
                m.leftArm.zRot = -1.0f - pump;
                m.rightArm.xRot = -0.5f;
                m.leftArm.xRot = -0.5f;
                m.head.xRot = -0.2f;
                shift(m, (float) Math.abs(Math.sin(t * 5)) * -0.8f);
                break;
            }
            case "salute":
                m.rightArm.xRot = -2.55f;
                m.rightArm.yRot = -0.55f;
                m.head.xRot = -0.1f;
                break;
            case "bow": {
                double k = Math.min(1.0, t / 2.5);
                lean(m, (float) (Math.sin(Math.PI * k) * 0.95));
                m.rightArm.xRot -= 0.8f;
                m.leftArm.xRot -= 0.8f;
                break;
            }
            case "shrug": {
                float w = (float) Math.sin(t * 5) * 0.5f + 0.5f;
                m.rightArm.zRot = 0.55f + w * 0.2f;
                m.leftArm.zRot = -0.55f - w * 0.2f;
                m.rightArm.xRot = -0.35f;
                m.leftArm.xRot = -0.35f;
                m.head.zRot = (float) Math.sin(t * 3) * 0.12f;
                m.head.yRot = (float) Math.sin(t * 2.5) * 0.3f;
                break;
            }
            case "thumbs":
                m.rightArm.xRot = -1.45f;
                m.rightArm.zRot = -0.1f;
                m.rightArm.yRot = -0.25f;
                m.head.xRot = -0.05f + s3 * 0.04f;
                break;
            case "highfive": {
                float w = (float) Math.min(1.0, t / 0.5);
                float hit = (float) Math.sin(t * 10) * 0.08f;
                float arm = -2.7f * w + hit;
                if (right) {
                    m.rightArm.xRot = arm;
                    m.rightArm.zRot = -0.12f;
                } else {
                    m.leftArm.xRot = arm;
                    m.leftArm.zRot = 0.12f;
                }
                m.head.xRot = -0.1f;
                break;
            }
            case "fistbump": {
                float w = (float) Math.min(1.0, t / 0.4);
                float push = (float) Math.max(0, Math.sin(t * 7)) * 0.12f;
                float arm = -1.5f * w - push;
                if (right) {
                    m.rightArm.xRot = arm;
                    m.rightArm.zRot = -0.05f;
                } else {
                    m.leftArm.xRot = arm;
                    m.leftArm.zRot = 0.05f;
                }
                m.head.xRot = 0.05f;
                break;
            }
            case "hug": {
                float w = (float) Math.min(1.0, t / 0.6);
                m.rightArm.xRot = m.leftArm.xRot = -1.15f * w;
                m.rightArm.yRot = -0.95f * w;
                m.leftArm.yRot = 0.95f * w;
                m.head.zRot = side * 0.2f * w;
                m.head.yRot = side * 0.2f * w;
                lean(m, 0.12f * w + (float) Math.sin(t * 2) * 0.03f);
                break;
            }
            case "duodance": {
                float ph = side * s2;
                m.body.yRot = ph * 0.5f;
                m.head.yRot = -ph * 0.4f;
                m.rightArm.xRot = -2.0f + sn * 0.6f * side;
                m.leftArm.xRot = -2.0f - sn * 0.6f * side;
                m.rightArm.zRot = 0.3f;
                m.leftArm.zRot = -0.3f;
                m.rightLeg.xRot = sn * 0.6f * side;
                m.leftLeg.xRot = -sn * 0.6f * side;
                break;
            }
            case "floss": {
                float sw = (float) Math.sin(t * 11);
                m.rightArm.xRot = m.leftArm.xRot = -0.35f;
                m.rightArm.zRot = 0.95f * sw;
                m.leftArm.zRot = 0.95f * sw;
                m.body.yRot = -sw * 0.45f;
                m.head.xRot = 0.15f;
                m.rightLeg.xRot = sw * 0.25f;
                m.leftLeg.xRot = -sw * 0.25f;
                shift(m, 1.2f);
                break;
            }
            case "robot": {
                int ph = (int) Math.floor(t * 3) % 4;
                m.rightArm.xRot = ph == 0 || ph == 3 ? -1.57f : 0f;
                m.leftArm.xRot = ph == 1 || ph == 2 ? -1.57f : 0f;
                m.rightArm.zRot = ph == 2 ? 1.2f : 0f;
                m.leftArm.zRot = ph == 3 ? -1.2f : 0f;
                m.head.yRot = ph % 2 == 0 ? 0.6f : -0.6f;
                m.body.yRot = ph < 2 ? 0.25f : -0.25f;
                m.rightLeg.xRot = ph % 2 == 0 ? 0.35f : -0.35f;
                m.leftLeg.xRot = -m.rightLeg.xRot;
                break;
            }
            case "lpose":
                m.rightArm.xRot = -3.0f;
                m.leftArm.xRot = -1.57f;
                m.leftArm.zRot = -0.1f;
                m.head.xRot = -0.15f;
                m.head.zRot = (float) Math.sin(t * 4) * 0.08f;
                break;
            case "windmill": {
                float a = (float) (t * 7);
                m.rightArm.xRot = -a;
                m.leftArm.xRot = -a + (float) Math.PI;
                m.rightArm.zRot = 0.1f;
                m.leftArm.zRot = -0.1f;
                m.body.yRot = (float) Math.sin(t * 3.5) * 0.25f;
                m.rightLeg.xRot = (float) Math.sin(t * 7) * 0.4f;
                m.leftLeg.xRot = -(float) Math.sin(t * 7) * 0.4f;
                break;
            }
            case "hype": {
                float jump = (float) Math.abs(Math.sin(t * 6));
                shift(m, -jump * 5f);
                m.rightArm.xRot = -2.9f + (float) Math.sin(t * 12) * 0.35f;
                m.leftArm.xRot = -2.9f - (float) Math.sin(t * 12) * 0.35f;
                m.rightArm.zRot = 0.3f;
                m.leftArm.zRot = -0.3f;
                m.head.xRot = -0.25f;
                m.rightLeg.xRot = -jump * 0.5f;
                m.leftLeg.xRot = -jump * 0.5f;
                break;
            }
            default:
                m.rightArm.zRot = 0.6f + sn * 0.3f;
                m.leftArm.zRot = -0.6f - sn * 0.3f;
                break;
        }
    }
}
