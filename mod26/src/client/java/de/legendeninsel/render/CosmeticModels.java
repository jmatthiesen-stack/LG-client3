package de.legendeninsel.render;

import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.model.geom.PartPose;
import net.minecraft.client.model.geom.builders.CubeListBuilder;
import net.minecraft.client.model.geom.builders.LayerDefinition;
import net.minecraft.client.model.geom.builders.MeshDefinition;
import net.minecraft.client.model.geom.builders.PartDefinition;
import net.minecraft.resources.Identifier;

import java.util.HashMap;
import java.util.Map;
import java.util.function.Consumer;

/** Die 3D-Kosmetik-Modelle (aus Quadern gebaut) samt Texturen und Animationen. */
public final class CosmeticModels {
    public interface Animator {
        void apply(ModelPart root, float age, float limbDistance, boolean sneaking);
    }

    public static final class Model {
        public final String id;
        public final Identifier texture;
        public final ModelPart part;
        public final boolean onHead;
        public final Animator animator;

        Model(String id, boolean onHead, ModelPart part, Animator animator) {
            this.id = id;
            this.texture = Identifier.fromNamespaceAndPath("legendeninsel", "textures/cosmetics/" + id + ".png");
            this.part = part;
            this.onHead = onHead;
            this.animator = animator;
        }
    }

    private static final Map<String, Model> MODELS = new HashMap<>();

    private CosmeticModels() {}

    public static Model get(String id) {
        if (MODELS.isEmpty()) init();
        return MODELS.get(id);
    }

    private static ModelPart build(Consumer<PartDefinition> fill) {
        MeshDefinition mesh = new MeshDefinition();
        fill.accept(mesh.getRoot());
        return LayerDefinition.create(mesh, 64, 64).bakeRoot();
    }

    private static CubeListBuilder box(float x, float y, float z, float w, float h, float d) {
        return CubeListBuilder.create().texOffs(0, 0).addBox(x, y, z, w, h, d);
    }

    /** Federn-Fluegel: fuenf uebereinanderliegende Quader pro Seite. */
    private static ModelPart wings(float[] len, float h, float thick) {
        return build(root -> {
            for (int side = -1; side <= 1; side += 2) {
                PartDefinition wing = root.addOrReplaceChild(side < 0 ? "r" : "l", CubeListBuilder.create(),
                        PartPose.offset(side * 1.2f, 2f, 2.4f));
                for (int i = 0; i < len.length; i++) {
                    float y = -3f + i * (h - 0.2f);
                    float x = side < 0 ? -len[i] : 0f;
                    wing.addOrReplaceChild("f" + i, box(x, y, 0f, len[i], h, thick), PartPose.ZERO);
                }
            }
        });
    }

    private static Animator wingAnimator(float spread, float speed) {
        return (root, age, limb, sneak) -> {
            float flap = (float) Math.sin(age * speed) * 0.14f + limb * 0.2f;
            float tilt = sneak ? 0.5f : 0f;
            root.getChild("l").yRot = -(spread + flap);
            root.getChild("r").yRot = spread + flap;
            root.getChild("l").xRot = tilt;
            root.getChild("r").xRot = tilt;
        };
    }

    private static CubeListBuilder cubes(float[][] boxes) {
        CubeListBuilder b = CubeListBuilder.create();
        for (float[] c : boxes) b = b.texOffs(0, 0).addBox(c[0], c[1], c[2], c[3], c[4], c[5]);
        return b;
    }

    private static synchronized void init() {
        if (!MODELS.isEmpty()) return;
        MODELS.put("wings_angel", new Model("wings_angel", false,
                wings(new float[] {15, 14, 12, 9, 6}, 2.8f, 0.6f), wingAnimator(0.42f, 0.12f)));
        MODELS.put("wings_dragon", new Model("wings_dragon", false,
                wings(new float[] {20, 18, 15, 11, 7}, 3.2f, 0.6f), wingAnimator(0.5f, 0.09f)));

        MODELS.put("crown", new Model("crown", true, build(root -> root.addOrReplaceChild("c", cubes(new float[][] {
                {-4.5f, -10f, -4.5f, 9f, 2f, 1f}, {-4.5f, -10f, 3.5f, 9f, 2f, 1f},
                {-4.5f, -10f, -3.5f, 1f, 2f, 7f}, {3.5f, -10f, -3.5f, 1f, 2f, 7f},
                {-4.5f, -12f, -4.5f, 2f, 2f, 1f}, {-1f, -12.5f, -4.5f, 2f, 2.5f, 1f},
                {2.5f, -12f, -4.5f, 2f, 2f, 1f}, {-4.5f, -12f, 3.5f, 2f, 2f, 1f},
                {-1f, -12.5f, 3.5f, 2f, 2.5f, 1f}, {2.5f, -12f, 3.5f, 2f, 2f, 1f}}), PartPose.ZERO)), null));

        MODELS.put("ears", new Model("ears", true, build(root -> root.addOrReplaceChild("e", cubes(new float[][] {
                {1.2f, -10.5f, -3f, 3f, 2.5f, 1.2f}, {2f, -12.2f, -2.8f, 1.6f, 1.8f, 0.9f},
                {-4.2f, -10.5f, -3f, 3f, 2.5f, 1.2f}, {-3.6f, -12.2f, -2.8f, 1.6f, 1.8f, 0.9f}}), PartPose.ZERO)), null));

        MODELS.put("glasses", new Model("glasses", true, build(root -> root.addOrReplaceChild("g", cubes(new float[][] {
                {-4.2f, -4.8f, -4.7f, 3.6f, 2.2f, 0.7f}, {0.6f, -4.8f, -4.7f, 3.6f, 2.2f, 0.7f},
                {-0.7f, -4.4f, -4.7f, 1.4f, 0.7f, 0.7f}, {-4.5f, -4.4f, -4.7f, 0.6f, 0.7f, 8.6f},
                {3.9f, -4.4f, -4.7f, 0.6f, 0.7f, 8.6f}}), PartPose.ZERO)), null));

        MODELS.put("cape", new Model("cape", false, build(root -> root.addOrReplaceChild("cape",
                cubes(new float[][] {{-5f, 0f, 2.2f, 10f, 16f, 1f}}), PartPose.ZERO)),
                (root, age, limb, sneak) -> root.getChild("cape").xRot = 0.08f + limb * 0.7f + (sneak ? 0.3f : 0f)));
    }
}
