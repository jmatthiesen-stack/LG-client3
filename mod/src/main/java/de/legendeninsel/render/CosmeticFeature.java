package de.legendeninsel.render;

import de.legendeninsel.net.CosmeticSync;
import net.minecraft.client.network.AbstractClientPlayerEntity;
import net.minecraft.client.render.OverlayTexture;
import net.minecraft.client.render.RenderLayer;
import net.minecraft.client.render.VertexConsumerProvider;
import net.minecraft.client.render.entity.feature.FeatureRenderer;
import net.minecraft.client.render.entity.feature.FeatureRendererContext;
import net.minecraft.client.render.entity.model.PlayerEntityModel;
import net.minecraft.client.util.math.MatrixStack;

import java.util.Set;

/** Zeichnet die 3D-Kosmetik (Fluegel, Cape, Krone, ...) an jedem Spieler, dessen Auswahl bekannt ist. */
public class CosmeticFeature extends FeatureRenderer<AbstractClientPlayerEntity,
        PlayerEntityModel<AbstractClientPlayerEntity>> {

    public CosmeticFeature(FeatureRendererContext<AbstractClientPlayerEntity,
            PlayerEntityModel<AbstractClientPlayerEntity>> context) {
        super(context);
    }

    @Override
    public void render(MatrixStack matrices, VertexConsumerProvider vertexConsumers, int light,
                       AbstractClientPlayerEntity player, float limbAngle, float limbDistance, float tickDelta,
                       float animationProgress, float headYaw, float headPitch) {
        if (player.isInvisible() || player.isSpectator()) return;
        Set<String> ids = CosmeticSync.modelsFor(player);
        if (ids.isEmpty()) return;
        for (String id : ids) {
            CosmeticModels.Model m = CosmeticModels.get(id);
            if (m == null) continue;
            matrices.push();
            if (m.onHead) this.getContextModel().head.rotate(matrices);
            else this.getContextModel().body.rotate(matrices);
            if (m.animator != null) m.animator.apply(m.part, animationProgress, limbDistance, player.isSneaking());
            m.part.render(matrices, vertexConsumers.getBuffer(RenderLayer.getEntityCutoutNoCull(m.texture)),
                    light, OverlayTexture.DEFAULT_UV);
            matrices.pop();
        }
    }
}
