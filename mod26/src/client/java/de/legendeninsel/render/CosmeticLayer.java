package de.legendeninsel.render;

import com.mojang.blaze3d.vertex.PoseStack;
import de.legendeninsel.net.CosmeticSync;
import de.legendeninsel.net.EmoteSync;
import net.minecraft.client.Minecraft;
import net.minecraft.client.model.player.PlayerModel;
import net.minecraft.client.player.AbstractClientPlayer;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.entity.RenderLayerParent;
import net.minecraft.client.renderer.entity.layers.RenderLayer;
import net.minecraft.client.renderer.entity.state.AvatarRenderState;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.world.entity.Entity;

import java.util.Set;

/** Zeichnet die 3D-Kosmetik (Fluegel, Cape, Krone, ...) an jedem Spieler, dessen Auswahl bekannt ist. */
public class CosmeticLayer extends RenderLayer<AvatarRenderState, PlayerModel> {
    public CosmeticLayer(RenderLayerParent<AvatarRenderState, PlayerModel> parent) {
        super(parent);
    }

    @Override
    public void submit(PoseStack poses, SubmitNodeCollector collector, int light, AvatarRenderState state,
                       float yRot, float xRot) {
        if (state.isInvisible || state.isSpectator) return;
        Minecraft mc = Minecraft.getInstance();
        if (mc.level == null) return;
        Entity e = mc.level.getEntity(state.id);
        if (!(e instanceof AbstractClientPlayer player)) return;
        EmoteSync.State em = EmoteSync.stateFor(player.getUUID());
        if (em != null) {
            if (em.id.equals("sit")) {
                EmoteProps.drawChair(poses, collector, light);
            } else if (em.id.equals("island")) {
                EmoteProps.drawIsland(poses, collector, light, EmoteProps.islandBob(em.seconds()));
            }
        }
        Set<String> ids = CosmeticSync.modelsFor(player);
        if (ids.isEmpty()) return;
        for (String id : ids) {
            CosmeticModels.Model m = CosmeticModels.get(id);
            if (m == null) continue;
            poses.pushPose();
            if (m.onHead) this.getParentModel().head.translateAndRotate(poses);
            else this.getParentModel().body.translateAndRotate(poses);
            var shop = de.legendeninsel.modules.CosmeticsModule.get();
            if (shop != null && player == mc.player) {
                poses.translate(0f, (float) -shop.heightBlocks(), 0f);
                float sc = shop.scaleFactor();
                poses.scale(sc, sc, sc);
            }
            if (m.animator != null) m.animator.apply(m.part, state.ageInTicks, state.walkAnimationSpeed, state.isCrouching);
            collector.submitModelPart(m.part, poses, RenderTypes.entityCutout(m.textureAt(state.ageInTicks)), light,
                    OverlayTexture.NO_OVERLAY, null);
            poses.popPose();
        }
    }
}
