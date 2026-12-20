package de.legendeninsel.util;

import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.FontDescription;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.network.chat.Style;
import net.minecraft.resources.Identifier;

/**
 * Das Legenden-Icon neben dem Nametag: gelbes L fuer alle, gelb-blaues L mit Legenden Insel Plus.
 * Im Nametag kommt es ueber eine eigene Schrift (font/badge.json), in Menues wird die Grafik direkt gezeichnet.
 */
public final class Badge {
    private static final FontDescription FONT = new FontDescription.Resource(
            Identifier.fromNamespaceAndPath("legendeninsel", "badge"));
    private static final Identifier TEX = Identifier.fromNamespaceAndPath("legendeninsel", "textures/font/badge.png");

    private Badge() {}

    /** Icon als Text (mit Leerzeichen dahinter) fuer Nametags. */
    public static MutableComponent text(boolean plus) {
        MutableComponent icon = Component.literal(plus ? "\ue001" : "\ue000")
                .setStyle(Style.EMPTY.withFont(FONT).withColor(0xFFFFFF));
        return Component.literal("").append(icon).append(Component.literal(" "));
    }

    /** Icon in einem Menue zeichnen (size Pixel breit und hoch). */
    public static void draw(GuiGraphicsExtractor c, int x, int y, int size, boolean plus) {
        c.blit(RenderPipelines.GUI_TEXTURED, TEX, x, y, plus ? 32f : 0f, 0f, size, size, 32, 32, 64, 32);
    }
}
