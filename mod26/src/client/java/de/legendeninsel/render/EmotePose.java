package de.legendeninsel.render;

import de.legendeninsel.modules.CosmeticsModule;
import net.minecraft.client.Minecraft;
import net.minecraft.client.model.player.PlayerModel;
import net.minecraft.client.renderer.entity.state.AvatarRenderState;

/** Koerperhaltung fuer Emotes: bewegt Arme, Kopf, Koerper und Beine des eigenen Spielers (sichtbar in der 3. Person). */
public final class EmotePose {
    private EmotePose() {}

    public static void apply(PlayerModel m, AvatarRenderState st) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.player == null || st.id != mc.player.getId()) return;
        CosmeticsModule c = CosmeticsModule.get();
        if (c == null) return;
        String e = c.activeEmote();
        if (e == null || e.isEmpty()) return;
        double t = c.emoteSeconds();
        float s = (float) Math.sin(t * 12), s2 = (float) Math.sin(t * 6), s3 = (float) Math.sin(t * 8);
        float up = -3.0f;
        switch (e) {
            case "wave":
                m.rightArm.xRot = up + 0.3f;
                m.rightArm.zRot = -0.25f + s * 0.45f;
                m.head.zRot = 0.08f;
                break;
            case "applause":
                m.rightArm.xRot = m.leftArm.xRot = -1.3f;
                m.rightArm.yRot = -0.15f - (s + 1) * 0.25f;
                m.leftArm.yRot = 0.15f + (s + 1) * 0.25f;
                m.head.xRot = 0.1f;
                break;
            case "party":
            case "cheer":
                m.rightArm.xRot = m.leftArm.xRot = up;
                m.rightArm.zRot = 0.35f + s * 0.25f;
                m.leftArm.zRot = -0.35f - s * 0.25f;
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
                m.rightArm.xRot = -2.2f + s * 0.7f;
                m.leftArm.xRot = -2.2f - s * 0.7f;
                m.rightArm.zRot = 0.3f;
                m.leftArm.zRot = -0.3f;
                m.rightLeg.xRot = s * 0.6f;
                m.leftLeg.xRot = -s * 0.6f;
                break;
            case "spark":
                m.rightArm.zRot = 1.4f + s * 0.12f;
                m.leftArm.zRot = -1.4f - s * 0.12f;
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
            default:
                m.rightArm.zRot = 0.6f + s * 0.3f;
                m.leftArm.zRot = -0.6f - s * 0.3f;
                break;
        }
    }
}
