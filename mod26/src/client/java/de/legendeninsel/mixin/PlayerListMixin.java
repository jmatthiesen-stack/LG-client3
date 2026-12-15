package de.legendeninsel.mixin;

import de.legendeninsel.host.HostManager;
import net.minecraft.server.players.PlayerList;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/** Eigenes Spielerlimit fuer die geoeffnete Einzelspieler-Welt. */
@Mixin(PlayerList.class)
public abstract class PlayerListMixin {
    @Inject(method = "getMaxPlayers", at = @At("HEAD"), cancellable = true, require = 0)
    private void legendeninsel$max(CallbackInfoReturnable<Integer> cir) {
        int m = HostManager.maxPlayers;
        if (m > 0) cir.setReturnValue(m);
    }
}
