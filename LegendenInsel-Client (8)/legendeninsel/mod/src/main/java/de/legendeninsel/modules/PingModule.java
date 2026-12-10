package de.legendeninsel.modules;

import de.legendeninsel.core.Category;
import de.legendeninsel.core.HudModule;
import net.minecraft.client.network.ClientPlayNetworkHandler;
import net.minecraft.client.network.PlayerListEntry;

public class PingModule extends HudModule {
    public PingModule() {
        super("ping", "Ping-Anzeige", "Latenz zum Server.", Category.INFO, true, 6, 38);
    }

    @Override
    protected String text() {
        ClientPlayNetworkHandler handler = mc().getNetworkHandler();
        if (handler == null || mc().player == null) return "Ping: -";
        PlayerListEntry entry = handler.getPlayerListEntry(mc().player.getUuid());
        int ms = entry == null ? 0 : entry.getLatency();
        return ms > 0 ? "Ping: " + ms + " ms" : "Ping: -";
    }
}
