package de.legendeninsel.mixin;

import de.legendeninsel.modules.NametagModule;
import net.minecraft.client.renderer.entity.LivingEntityRenderer;
import net.minecraft.client.renderer.entity.state.AvatarRenderState;
import net.minecraft.client.renderer.entity.state.LivingEntityRenderState;
import net.minecraft.world.entity.LivingEntity;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(LivingEntityRenderer.class)
public abstract class LivingEntityRendererMixin {
    /** Spielernamen ueber dem Kopf im Legenden-Stil (require = 0: fehlt die Stelle, startet das Spiel trotzdem). */
    @Inject(method = "extractRenderState(Lnet/minecraft/world/entity/LivingEntity;"
            + "Lnet/minecraft/client/renderer/entity/state/LivingEntityRenderState;F)V",
            at = @At("TAIL"), require = 0)
    private void legendeninsel$styleName(LivingEntity entity, LivingEntityRenderState state, float partial,
                                         CallbackInfo ci) {
        if (state instanceof AvatarRenderState && state.nameTag != null) {
            state.nameTag = NametagModule.apply(state.nameTag);
            double[] off = NametagModule.offset();
            if (off != null && state.nameTagAttachment != null) {
                state.nameTagAttachment = state.nameTagAttachment.add(off[0], off[1], 0.0);
            }
        }
    }
}
