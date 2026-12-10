package de.legendeninsel.util;

import com.mojang.authlib.GameProfile;
import com.mojang.authlib.minecraft.MinecraftProfileTexture;
import com.mojang.blaze3d.systems.RenderSystem;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.util.DefaultSkinHelper;
import net.minecraft.util.Identifier;

import java.util.UUID;

/**
 * Zeichnet den Skin des angemeldeten Spielers als Ganzkoerper-Figur (Vorderansicht, 2D).
 * Bewusst ohne 3D-Zustand: kann im Hauptmenue nie das Rendering stoeren.
 * Der echte Skin wird im Hintergrund nachgeladen, bis dahin gilt der Standard-Skin.
 */
public final class PlayerSkinFigure {
    private static volatile Identifier texture;
    private static volatile boolean slim;
    private static boolean started;

    private PlayerSkinFigure() {
    }

    /** Startet (einmalig) das Laden des Skins. Sicher mehrfach aufrufbar. */
    public static void ensureLoaded() {
        if (started) {
            return;
        }
        started = true;
        MinecraftClient mc = MinecraftClient.getInstance();
        try {
            GameProfile profile = mc.getSession().getProfile();
            UUID id = profile.getId() != null ? profile.getId() : UUID.randomUUID();
            texture = DefaultSkinHelper.getTexture(id);
            slim = "slim".equals(DefaultSkinHelper.getModel(id));
            Thread t = new Thread(() -> {
                try {
                    mc.getSessionService().fillProfileProperties(profile, true);
                } catch (Throwable ignored) {
                    // offline oder gesperrt: Standard-Skin bleibt
                }
                mc.execute(() -> {
                    try {
                        mc.getSkinProvider().loadSkin(profile, (type, tex, meta) -> {
                            if (type == MinecraftProfileTexture.Type.SKIN) {
                                slim = "slim".equals(meta.getMetadata("model"));
                                texture = tex;
                            }
                        }, true);
                    } catch (Throwable ignored) {
                        // Standard-Skin bleibt
                    }
                });
            }, "LegendenInsel-Skin");
            t.setDaemon(true);
            t.start();
        } catch (Throwable ignored) {
            // kein Skin verfuegbar: Figur wird nicht gezeichnet
        }
    }

    public static boolean ready() {
        return texture != null;
    }

    /**
     * @param cx    Mitte der Figur
     * @param feetY Y-Koordinate der Fuesse
     * @param k     Bildschirm-Pixel pro Skin-Pixel (Figur ist 16 x 32 Skin-Pixel gross)
     */
    public static void draw(DrawContext ctx, int cx, int feetY, int k) {
        Identifier tex = texture;
        if (tex == null) {
            return;
        }
        RenderSystem.enableBlend();
        int x0 = cx - 8 * k;
        int y0 = feetY - 32 * k;
        int aw = slim ? 3 : 4;
        int g = Math.max(1, k / 4); // zweite Schicht steht leicht ab

        // Beine
        layer(ctx, tex, x0 + 4 * k, y0 + 20 * k, 4, 12, 4, 20, k, 0);       // rechtes Bein
        layer(ctx, tex, x0 + 8 * k, y0 + 20 * k, 4, 12, 20, 52, k, 0);      // linkes Bein
        layer(ctx, tex, x0 + 4 * k, y0 + 20 * k, 4, 12, 4, 36, k, g);       // Hose rechts
        layer(ctx, tex, x0 + 8 * k, y0 + 20 * k, 4, 12, 4, 52, k, g);       // Hose links
        // Koerper
        layer(ctx, tex, x0 + 4 * k, y0 + 8 * k, 8, 12, 20, 20, k, 0);
        layer(ctx, tex, x0 + 4 * k, y0 + 8 * k, 8, 12, 20, 36, k, g);
        // Arme (Figur von vorn: rechter Arm links im Bild)
        int rx = x0 + (4 - aw) * k;
        layer(ctx, tex, rx, y0 + 8 * k, aw, 12, 44, 20, k, 0);
        layer(ctx, tex, rx, y0 + 8 * k, aw, 12, 44, 36, k, g);
        layer(ctx, tex, x0 + 12 * k, y0 + 8 * k, aw, 12, 36, 52, k, 0);
        layer(ctx, tex, x0 + 12 * k, y0 + 8 * k, aw, 12, 52, 52, k, g);
        // Kopf
        layer(ctx, tex, x0 + 4 * k, y0, 8, 8, 8, 8, k, 0);
        layer(ctx, tex, x0 + 4 * k, y0, 8, 8, 40, 8, k, g);
        RenderSystem.disableBlend();
    }

    /** Zeichnet einen Texturausschnitt (u,v,w,h in Skin-Pixeln) vergroessert; grow = Rand ausserhalb. */
    private static void layer(DrawContext ctx, Identifier tex, int x, int y, int w, int h, int u, int v, int k, int grow) {
        ctx.drawTexture(tex, x - grow, y - grow, w * k + 2 * grow, h * k + 2 * grow,
                (float) u, (float) v, w, h, 64, 64);
    }

    public static String name() {
        try {
            return MinecraftClient.getInstance().getSession().getUsername();
        } catch (Throwable t) {
            return "";
        }
    }
}
