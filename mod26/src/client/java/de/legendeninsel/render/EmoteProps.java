package de.legendeninsel.render;

import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.model.geom.PartPose;
import net.minecraft.client.model.geom.builders.CubeListBuilder;
import net.minecraft.client.model.geom.builders.LayerDefinition;
import net.minecraft.client.model.geom.builders.MeshDefinition;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.Identifier;

import java.util.ArrayList;
import java.util.List;

/**
 * Requisiten fuer Emotes: der Stuhl (Sitzen) und die schwebende Legenden-Insel.
 * Alles in Modell-Koordinaten (Pixel, y nach unten, Fuesse bei y=24, Blick nach -z).
 */
public final class EmoteProps {
    private EmoteProps() {}

    /** Hoehe, auf der die Insel schwebt (in Pixeln, 16 = 1 Block). */
    public static final float ISLAND_LIFT = 28f;
    /** Oberkante der Sitzflaeche des Stuhls (y in Modell-Koordinaten). */
    public static final float CHAIR_SEAT = 17f;

    private static final class Piece {
        final ModelPart part;
        final Identifier tex;

        Piece(String color, float[][] boxes) {
            MeshDefinition mesh = new MeshDefinition();
            CubeListBuilder b = CubeListBuilder.create();
            for (float[] c : boxes) b = b.texOffs(0, 0).addBox(c[0], c[1], c[2], c[3], c[4], c[5]);
            mesh.getRoot().addOrReplaceChild("p", b, PartPose.ZERO);
            this.part = LayerDefinition.create(mesh, 64, 64).bakeRoot();
            this.tex = Identifier.fromNamespaceAndPath("legendeninsel", "textures/props/prop_" + color + ".png");
        }
    }

    private static List<Piece> chair;
    private static List<Piece> island;

    private static synchronized void init() {
        if (chair != null) return;
        List<Piece> c = new ArrayList<>();
        c.add(new Piece("wood", new float[][] {
                {-5.5f, 17f, -9f, 11f, 2f, 13.5f},      // Sitzflaeche
                {-5.5f, 3f, 2.5f, 11f, 14f, 2f}}));     // Lehne
        c.add(new Piece("red", new float[][] {{-4.5f, 16f, -8f, 9f, 1f, 10f}}));   // Kissen
        c.add(new Piece("dark", new float[][] {
                {-5.5f, 19f, -9f, 2f, 5f, 2f}, {3.5f, 19f, -9f, 2f, 5f, 2f},
                {-5.5f, 19f, 2.5f, 2f, 5f, 2f}, {3.5f, 19f, 2.5f, 2f, 5f, 2f}}));
        chair = c;

        float t = 24f - ISLAND_LIFT;   // Oberkante der Insel
        List<Piece> i = new ArrayList<>();
        i.add(new Piece("grass", new float[][] {{-23f, t, -23f, 46f, 3f, 46f}}));
        i.add(new Piece("stone", new float[][] {
                {-20f, t + 3f, -20f, 40f, 4f, 40f}, {-15f, t + 7f, -15f, 30f, 4f, 30f},
                {-9f, t + 11f, -9f, 18f, 3f, 18f}, {-4f, t + 14f, -4f, 8f, 3f, 8f},
                // kleiner Berg hinten
                {-10f, t - 4f, 10f, 20f, 4f, 13f}, {-7f, t - 8f, 12f, 14f, 4f, 9f},
                {-4f, t - 12f, 13.5f, 8f, 4f, 6f}, {-2f, t - 15f, 14.5f, 4f, 3f, 4f}}));
        // Wasserfaelle ueber den Rand bis zum Boden
        float fall = 24f - (t + 1f);
        i.add(new Piece("water", new float[][] {
                {-12f, t + 1f, -24.5f, 4f, fall, 1.5f}, {10f, t + 1f, 23f, 4f, fall, 1.5f},
                {23f, t + 1f, -6f, 1.5f, fall, 4f}, {-24.5f, t + 1f, 8f, 1.5f, fall, 4f}}));
        // Gelbes L (Logo) auf dem Berg
        float top = t - 15f;
        i.add(new Piece("yellow", new float[][] {
                {2f, top - 16f, 15.5f, 4f, 16f, 2.5f}, {-5f, top - 4f, 15.5f, 11f, 4f, 2.5f}}));
        island = i;
    }

    private static void draw(List<Piece> pieces, PoseStack poses, SubmitNodeCollector c, int light) {
        for (Piece p : pieces) {
            c.submitModelPart(p.part, poses, RenderTypes.entityCutout(p.tex), light, OverlayTexture.NO_OVERLAY, null);
        }
    }

    public static void drawChair(PoseStack poses, SubmitNodeCollector c, int light) {
        init();
        draw(chair, poses, c, light);
    }

    /** Schwebende Insel; bobY in Pixeln (Auf-und-ab). */
    public static void drawIsland(PoseStack poses, SubmitNodeCollector c, int light, float bobY) {
        init();
        poses.pushPose();
        poses.translate(0f, bobY / 16f, 0f);
        draw(island, poses, c, light);
        poses.popPose();
    }

    public static float islandBob(double seconds) {
        return (float) Math.sin(seconds * 1.6) * 1.2f;
    }
}
