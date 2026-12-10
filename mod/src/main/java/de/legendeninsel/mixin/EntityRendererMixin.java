package de.legendeninsel.mixin;

import de.legendeninsel.modules.NametagModule;
import net.minecraft.client.render.entity.EntityRenderer;
import net.minecraft.text.Text;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.ModifyVariable;

@Mixin(EntityRenderer.class)
public abstract class EntityRendererMixin {
    /** Spielernamen ueber dem Kopf im Legenden-Stil (require = 0: fehlt die Stelle, startet das Spiel trotzdem). */
    @ModifyVariable(method = "renderLabelIfPresent", at = @At("HEAD"), argsOnly = true, require = 0)
    private Text legendeninsel$styleName(Text text) {
        return NametagModule.apply(text);
    }
}
