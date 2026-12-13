package de.legendeninsel.mixin;

import de.legendeninsel.render.ServerBanners;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.components.AbstractSelectionList;
import net.minecraft.client.gui.screens.multiplayer.ServerSelectionList;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.resources.Identifier;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** Zeichnet das gewaehlte Banner hinter jeden Server in der Serverliste (require = 0: faellt sonst weg). */
@Mixin(ServerSelectionList.OnlineServerEntry.class)
public abstract class ServerEntryMixin {
    @Inject(method = "extractContent(Lnet/minecraft/client/gui/GuiGraphicsExtractor;Z)V",
            at = @At("HEAD"), require = 0)
    private void legendeninsel$banner(GuiGraphicsExtractor ctx, boolean hovered, CallbackInfo ci) {
        try {
            ServerSelectionList.OnlineServerEntry self = (ServerSelectionList.OnlineServerEntry) (Object) this;
            Identifier tex = ServerBanners.get(self.getServerData().ip);
            if (tex == null) return;
            AbstractSelectionList.Entry<?> e = self;
            int x = e.getContentX(), y = e.getContentY(), w = e.getContentWidth(), h = e.getContentHeight();
            ctx.blit(RenderPipelines.GUI_TEXTURED, tex, x, y, 0f, 0f, w, h, 610, 72, 610, 72);
            ctx.fill(x, y, x + w, y + h, hovered ? 0x30000000 : 0x66000000);
        } catch (Throwable ignored) {
        }
    }
}
