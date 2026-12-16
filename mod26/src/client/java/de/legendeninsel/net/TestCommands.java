package de.legendeninsel.net;

import net.fabricmc.fabric.api.client.command.v2.ClientCommandManager;
import net.fabricmc.fabric.api.client.command.v2.ClientCommandRegistrationCallback;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.minecraft.network.chat.Component;

/** Test-Befehl: /legendeninsel crash laesst das Spiel absichtlich abstuerzen (zum Testen der Absturz-Analyse im Launcher). */
public final class TestCommands {
    private static volatile int countdown = -1;

    private TestCommands() { }

    public static void init() {
        ClientCommandRegistrationCallback.EVENT.register((dispatcher, registryAccess) ->
                dispatcher.register(ClientCommandManager.literal("legendeninsel")
                        .then(ClientCommandManager.literal("crash").executes(ctx -> {
                            ctx.getSource().sendFeedback(Component.literal(
                                    "Test-Absturz in 1 Sekunde ... (Der Launcher analysiert ihn danach.)"));
                            countdown = 20;
                            return 1;
                        }))));
        ClientTickEvents.END_CLIENT_TICK.register(client -> {
            if (countdown > 0 && --countdown == 0) {
                countdown = -1;
                // Absichtlicher Fehler: wird vom Spiel als Absturz mit Bericht behandelt.
                throw new IllegalStateException("Absichtlicher Test-Absturz (/legendeninsel crash)");
            }
        });
    }
}
