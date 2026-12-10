package de.legendeninsel.render;

import net.minecraft.client.model.ModelData;
import net.minecraft.client.model.ModelPart;
import net.minecraft.client.model.ModelPartBuilder;
import net.minecraft.client.model.ModelPartData;
import net.minecraft.client.model.ModelTransform;
import net.minecraft.client.model.TexturedModelData;
import net.minecraft.util.Identifier;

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
            this.texture = new Identifier("legendeninsel", "textures/cosmetics/" + id + ".png");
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

    private static ModelPart build(Consumer<ModelPartData> fill) {
        ModelData data = new ModelData();
        fill.accept(data.getRoot());
        return TexturedModelData.of(data, 64, 64).createModel();
    }

    private static ModelPartBuilder box(float x, float y, float z, float w, float h, float d) {
        return ModelPartBuilder.create().uv(0, 0).cuboid(x, y, z, w, h, d);
    }

    /** Federn-Fluegel: fuenf uebereinanderliegende Quader pro Seite. */
    private static ModelPart wings(float[] len, float h, float thick) {
        return build(root -> {
            for (int side = -1; side <= 1; side += 2) {
                ModelPartData wing = root.addChild(side < 0 ? "r" : "l", ModelPartBuilder.create(),
                        ModelTransform.pivot(side * 1.2f, 2f, 2.4f));
                for (int i = 0; i < len.length; i++) {
                    float y = -3f + i * (h - 0.2f);
                    float x = side < 0 ? -len[i] : 0f;
                    wing.addChild("f" + i, box(x, y, 0f, len[i], h, thick), ModelTransform.NONE);
                }
            }
        });
    }

    private static Animator wingAnimator(float spread, float speed) {
        return (root, age, limb, sneak) -> {
            float flap = (float) Math.sin(age * speed) * 0.14f + limb * 0.2f;
            float tilt = sneak ? 0.5f : 0f;
            root.getChild("l").yaw = -(spread + flap);
            root.getChild("r").yaw = spread + flap;
            root.getChild("l").pitch = tilt;
            root.getChild("r").pitch = tilt;
        };
    }

    private static synchronized void init() {
        if (!MODELS.isEmpty()) return;
        MODELS.put("wings_angel", new Model("wings_angel", false,
                wings(new float[] {15, 14, 12, 9, 6}, 2.8f, 0.6f), wingAnimator(0.42f, 0.12f)));
        MODELS.put("wings_dragon", new Model("wings_dragon", false,
                wings(new float[] {20, 18, 15, 11, 7}, 3.2f, 0.6f), wingAnimator(0.5f, 0.09f)));

        MODELS.put("crown", new Model("crown", true, build(root -> root.addChild("c", ModelPartBuilder.create()
                .uv(0, 0).cuboid(-4.5f, -10f, -4.5f, 9f, 2f, 1f)
                .uv(0, 0).cuboid(-4.5f, -10f, 3.5f, 9f, 2f, 1f)
                .uv(0, 0).cuboid(-4.5f, -10f, -3.5f, 1f, 2f, 7f)
                .uv(0, 0).cuboid(3.5f, -10f, -3.5f, 1f, 2f, 7f)
                .uv(0, 0).cuboid(-4.5f, -12f, -4.5f, 2f, 2f, 1f)
                .uv(0, 0).cuboid(-1f, -12.5f, -4.5f, 2f, 2.5f, 1f)
                .uv(0, 0).cuboid(2.5f, -12f, -4.5f, 2f, 2f, 1f)
                .uv(0, 0).cuboid(-4.5f, -12f, 3.5f, 2f, 2f, 1f)
                .uv(0, 0).cuboid(-1f, -12.5f, 3.5f, 2f, 2.5f, 1f)
                .uv(0, 0).cuboid(2.5f, -12f, 3.5f, 2f, 2f, 1f), ModelTransform.NONE)), null));

        MODELS.put("ears", new Model("ears", true, build(root -> root.addChild("e", ModelPartBuilder.create()
                .uv(0, 0).cuboid(1.2f, -10.5f, -3f, 3f, 2.5f, 1.2f)
                .uv(0, 0).cuboid(2f, -12.2f, -2.8f, 1.6f, 1.8f, 0.9f)
                .uv(0, 0).cuboid(-4.2f, -10.5f, -3f, 3f, 2.5f, 1.2f)
                .uv(0, 0).cuboid(-3.6f, -12.2f, -2.8f, 1.6f, 1.8f, 0.9f), ModelTransform.NONE)), null));

        MODELS.put("glasses", new Model("glasses", true, build(root -> root.addChild("g", ModelPartBuilder.create()
                .uv(0, 0).cuboid(-4.2f, -4.8f, -4.7f, 3.6f, 2.2f, 0.7f)
                .uv(0, 0).cuboid(0.6f, -4.8f, -4.7f, 3.6f, 2.2f, 0.7f)
                .uv(0, 0).cuboid(-0.7f, -4.4f, -4.7f, 1.4f, 0.7f, 0.7f)
                .uv(0, 0).cuboid(-4.5f, -4.4f, -4.7f, 0.6f, 0.7f, 8.6f)
                .uv(0, 0).cuboid(3.9f, -4.4f, -4.7f, 0.6f, 0.7f, 8.6f), ModelTransform.NONE)), null));

        MODELS.put("cape", new Model("cape", false, build(root -> root.addChild("cape", ModelPartBuilder.create()
                .uv(0, 0).cuboid(-5f, 0f, 2.2f, 10f, 16f, 1f), ModelTransform.NONE)),
                (root, age, limb, sneak) -> root.getChild("cape").pitch = 0.08f + limb * 0.7f + (sneak ? 0.3f : 0f)));
    }
}
