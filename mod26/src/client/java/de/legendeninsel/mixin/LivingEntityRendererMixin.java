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
            state.nameTag = NametagModule.apply(state.nameTag, entity.getUUID());
            legendeninsel$musicLine(entity, state);
            double[] off = NametagModule.offset();
            if (off != null && state.nameTagAttachment != null) {
                state.nameTagAttachment = state.nameTagAttachment.add(off[0], off[1], 0.0);
            }
        }
    }

    /** Musik eines Spielers (nur Plus): unter oder ueber dem Namen. */
    private static void legendeninsel$musicLine(LivingEntity entity, LivingEntityRenderState state) {
        try {
            if (!de.legendeninsel.modules.MusicModule.showOthers() || state.scoreText != null) return;
            de.legendeninsel.net.MusicSync.Line ln = de.legendeninsel.net.MusicSync.lineOf(entity.getUUID());
            if (ln == null || !de.legendeninsel.net.PlusList.hasPlus(entity.getUUID())) return;
            net.minecraft.network.chat.Component music = net.minecraft.network.chat.Component.literal("\u266a ")
                    .withStyle(net.minecraft.ChatFormatting.AQUA)
                    .append(net.minecraft.network.chat.Component.literal(ln.text())
                            .withStyle(net.minecraft.ChatFormatting.WHITE));
            if (ln.above()) {   // Zeile "unter dem Namen" ist die Punkte-Zeile von Minecraft: hier tauschen wir
                state.scoreText = state.nameTag;
                state.nameTag = music;
            } else {
                state.scoreText = music;
            }
        } catch (RuntimeException ignored) {
            // Anzeige darf nie das Rendern stoeren
        }
    }
}
