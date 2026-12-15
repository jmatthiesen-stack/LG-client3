package de.legendeninsel.mixin;

import net.minecraft.client.multiplayer.ServerData;
import net.minecraft.client.multiplayer.ServerList;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** Der verifizierte Server legendeninsel.net kann in der Serverliste nicht geloescht werden. */
@Mixin(ServerList.class)
public abstract class ServerListMixin {
    @Inject(method = "remove", at = @At("HEAD"), cancellable = true, require = 0)
    private void legendeninsel$keep(ServerData data, CallbackInfo ci) {
        if (data != null && data.ip != null && data.ip.trim().toLowerCase().startsWith("legendeninsel.net")) {
            ci.cancel();
        }
    }
}
