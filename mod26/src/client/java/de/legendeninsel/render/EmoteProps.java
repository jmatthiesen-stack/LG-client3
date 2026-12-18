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
        /** Wie stark das Teil mit der Insel auf und ab schwingt (1 = wie die Insel, andere Werte = Wolken/Kristalle). */
        final float bob;
        /** Seitliches Treiben (Wolken). */
        final float drift;

        Piece(String color, float[][] boxes) {
            this(color, 1f, 0f, boxes);
        }

        Piece(String color, float bob, float drift, float[][] boxes) {
            this.bob = bob;
            this.drift = drift;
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
        // Sandstrand vorne und links
        i.add(new Piece("sand", new float[][] {
                {-16f, t - 0.4f, -23.3f, 32f, 3.4f, 8f}, {-23.3f, t - 0.4f, -16f, 8f, 3.4f, 16f}}));
        i.add(new Piece("stone", new float[][] {
                {-20f, t + 3f, -20f, 40f, 4f, 40f}, {-15f, t + 7f, -15f, 30f, 4f, 30f},
                {-9f, t + 11f, -9f, 18f, 3f, 18f}, {-4f, t + 14f, -4f, 8f, 3f, 8f},
                // kleiner Berg hinten
                {-10f, t - 4f, 10f, 20f, 4f, 13f}, {-7f, t - 8f, 12f, 14f, 4f, 9f},
                {-4f, t - 12f, 13.5f, 8f, 4f, 6f}, {-2f, t - 15f, 14.5f, 4f, 3f, 4f},
                // ein paar Felsbrocken am Strand
                {14f, t - 2f, -13f, 5f, 2.4f, 4f}, {16f, t - 3.6f, -12f, 3f, 1.8f, 3f}}));
        // Wasserfaelle ueber den Rand bis zum Boden, mit Gischt unten
        float fall = 24f - (t + 1f);
        i.add(new Piece("water", new float[][] {
                {-12f, t + 1f, -24.5f, 4f, fall, 1.5f}, {10f, t + 1f, 23f, 4f, fall, 1.5f},
                {23f, t + 1f, -6f, 1.5f, fall, 4f}, {-24.5f, t + 1f, 8f, 1.5f, fall, 4f}}));
        i.add(new Piece("foam", new float[][] {
                {-13f, 22.4f, -26f, 6f, 1.6f, 4f}, {9f, 22.4f, 22f, 6f, 1.6f, 4f},
                {22f, 22.4f, -7.5f, 4f, 1.6f, 6f}, {-26f, 22.4f, 6.5f, 4f, 1.6f, 6f}}));
        // Palme links vorne: schiefer Stamm und Wedel
        i.add(new Piece("trunk", new float[][] {
                {-15f, t - 6f, -8f, 2f, 6f, 2f}, {-14.4f, t - 12f, -8.4f, 2f, 6f, 2f}, {-13.8f, t - 17f, -8.8f, 2f, 5f, 2f}}));
        i.add(new Piece("leaf", new float[][] {
                {-21f, t - 19f, -9f, 14f, 1.2f, 3f}, {-15.5f, t - 19f, -14.5f, 3f, 1.2f, 14f},
                {-19f, t - 17.8f, -9f, 3f, 1.2f, 3f}, {-10f, t - 17.8f, -9f, 3f, 1.2f, 3f},
                {-15.5f, t - 17.8f, -16f, 3f, 1.2f, 3f}, {-15.5f, t - 17.8f, -5f, 3f, 1.2f, 3f}}));
        // Baum rechts hinten: Stamm mit Blaetterkrone
        i.add(new Piece("trunk", new float[][] {{14f, t - 10f, 8f, 3f, 10f, 3f}}));
        i.add(new Piece("leaf", new float[][] {
                {10.5f, t - 18f, 4.5f, 10f, 8f, 10f}, {12f, t - 21f, 6f, 7f, 3f, 7f}}));
        // Blumen auf der Wiese
        i.add(new Piece("pink", new float[][] {
                {-6f, t - 1.6f, -10f, 1.6f, 1.6f, 1.6f}, {5f, t - 1.6f, -14f, 1.6f, 1.6f, 1.6f},
                {-2f, t - 1.6f, -3f, 1.6f, 1.6f, 1.6f}, {8f, t - 1.6f, 2f, 1.6f, 1.6f, 1.6f}}));
        i.add(new Piece("red", new float[][] {
                {-9f, t - 1.6f, 0f, 1.6f, 1.6f, 1.6f}, {3f, t - 1.6f, -8f, 1.6f, 1.6f, 1.6f},
                {-13f, t - 1.6f, 6f, 1.6f, 1.6f, 1.6f}}));
        i.add(new Piece("white", new float[][] {
                {-4f, t - 1.6f, 6f, 1.6f, 1.6f, 1.6f}, {10f, t - 1.6f, -4f, 1.6f, 1.6f, 1.6f}}));
        // Schatzkiste mit Goldband
        i.add(new Piece("wood", new float[][] {{4f, t - 4f, -18f, 7f, 4f, 5f}}));
        i.add(new Piece("gold", new float[][] {{4f, t - 4.5f, -16.4f, 7f, 1.2f, 1.8f}, {7.2f, t - 3.2f, -18.4f, 1.6f, 1.6f, 0.8f}}));
        // Gelbes L (Logo) auf dem Berg, darueber eine Fahne
        float top = t - 15f;
        i.add(new Piece("yellow", new float[][] {
                {2f, top - 16f, 15.5f, 4f, 16f, 2.5f}, {-5f, top - 4f, 15.5f, 11f, 4f, 2.5f},
                {0.5f, top - 30f, 15.7f, 7f, 4.5f, 0.8f}}));
        i.add(new Piece("dark", new float[][] {{-0.5f, top - 31f, 15.5f, 1f, 14f, 1f}}));
        // Kristalle unter der Insel (schwingen leicht gegenlaeufig)
        i.add(new Piece("crystal", -0.6f, 0f, new float[][] {
                {-2f, t + 17f, -2f, 4f, 5f, 4f}, {-1f, t + 22f, -1f, 2f, 3f, 2f},
                {4f, t + 17f, 2f, 2.4f, 3.5f, 2.4f}, {-6f, t + 17f, -3f, 2f, 3f, 2f}}));
        // Wolken rund um den Sockel (treiben sanft hin und her)
        i.add(new Piece("white", 0.5f, 5f, new float[][] {
                {-16f, t + 13f, -12f, 10f, 3f, 7f}, {-12f, t + 11.5f, -10f, 6f, 2f, 5f},
                {8f, t + 14f, -8f, 12f, 3f, 8f}, {11f, t + 12.5f, -6f, 6f, 2f, 5f}}));
        i.add(new Piece("white", 0.4f, -4f, new float[][] {
                {-10f, t + 15f, 8f, 12f, 3f, 8f}, {-6f, t + 13.5f, 10f, 6f, 2f, 5f},
                {12f, t + 12f, 10f, 9f, 2.6f, 6f}}));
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

    /** Schwebende Insel; bobY in Pixeln (Auf-und-ab). Wolken und Kristalle schwingen anders mit. */
    public static void drawIsland(PoseStack poses, SubmitNodeCollector c, int light, float bobY) {
        init();
        for (Piece p : island) {
            poses.pushPose();
            poses.translate(p.drift * bobY / 16f, bobY * p.bob / 16f, 0f);
            c.submitModelPart(p.part, poses, RenderTypes.entityCutout(p.tex), light, OverlayTexture.NO_OVERLAY, null);
            poses.popPose();
        }
    }

    public static float islandBob(double seconds) {
        return (float) Math.sin(seconds * 1.6) * 1.2f;
    }
}
