package de.legendeninsel.mixin;

import de.legendeninsel.render.EmotePose;
import net.minecraft.client.model.player.PlayerModel;
import net.minecraft.client.renderer.entity.state.AvatarRenderState;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** Wendet die Emote-Haltung nach der normalen Animation auf das Spielermodell an. */
@Mixin(PlayerModel.class)
public abstract class PlayerModelMixin {
    @Inject(method = "setupAnim(Lnet/minecraft/client/renderer/entity/state/AvatarRenderState;)V",
            at = @At("TAIL"), require = 0)
    private void legendeninsel$emote(AvatarRenderState state, CallbackInfo ci) {
        try {
            EmotePose.apply((PlayerModel) (Object) this, state);
        } catch (Throwable ignored) {
        }
    }
}
