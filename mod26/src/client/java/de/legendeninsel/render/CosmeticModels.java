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
        private final Identifier[] frames;
        public final ModelPart part;
        public final boolean onHead;
        public final Animator animator;

        Model(String id, boolean onHead, ModelPart part, Animator animator) {
            this(id, onHead, part, animator, 1);
        }

        /** frames > 1: animierte Textur aus <id>_f0.png ... und wird der Reihe nach gezeigt. */
        Model(String id, boolean onHead, ModelPart part, Animator animator, int frames) {
            this(id, onHead, part, animator, frames, null);
        }

        /** override != null: feste Textur (eigene Capes). */
        Model(String id, boolean onHead, ModelPart part, Animator animator, int frames, Identifier override) {
            this.id = id;
            this.texture = override != null ? override : Identifier.fromNamespaceAndPath("legendeninsel", "textures/cosmetics/" + id + ".png");
            this.frames = new Identifier[Math.max(1, frames)];
            for (int i = 0; i < this.frames.length; i++) {
                this.frames[i] = override != null ? override : frames > 1
                        ? Identifier.fromNamespaceAndPath("legendeninsel", "textures/cosmetics/" + id + "_f" + i + ".png")
                        : this.texture;
            }
            this.part = part;
            this.onHead = onHead;
            this.animator = animator;
        }

        public Identifier textureAt(float age) {
            if (id.startsWith(CustomCapes.PREFIX)) {
                Identifier t = CustomCapes.frameTexture(id, age);
                return t != null ? t : texture;
            }
            if (frames.length == 1) return texture;
            return frames[((int) (age / 3f) % frames.length + frames.length) % frames.length];
        }
    }

    private static final Map<String, Model> MODELS = new HashMap<>();

    private CosmeticModels() {}

    public static Model get(String id) {
        if (MODELS.isEmpty()) init();
        if (id != null && id.startsWith(CustomCapes.PREFIX)) {
            Identifier tex = CustomCapes.texture(id);
            if (tex == null) return null;
            Model m = MODELS.get(id);
            if (m == null || !tex.equals(m.texture)) {
                m = new Model(id, false, build(root -> root.addOrReplaceChild("cape",
                        cubes(new float[][] {{-5f, 0f, 2.2f, 10f, 16f, 1f}}), PartPose.ZERO)),
                        (root, age, limb, sneak) -> root.getChild("cape").xRot = 0.08f + limb * 0.7f + (sneak ? 0.3f : 0f),
                        1, tex);
                MODELS.put(id, m);
            }
            return m;
        }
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

        // ---- Capes (animiert) ----
        for (String c : new String[] {"cape_galaxy", "cape_flame", "cape_aurora", "cape_ocean", "cape_matrix",
                "cape_rainbow", "cape_lava", "cape_sakura", "cape_ice"}) {
            MODELS.put(c, capeModel(c, 8));
        }
        MODELS.put("cape_royal", capeModel("cape_royal", 1));
        MODELS.put("cape_sunset", capeModel("cape_sunset", 1));
        MODELS.put("cape_neon", capeModel("cape_neon", 8));
        MODELS.put("cape_pirate", capeModel("cape_pirate", 1));
        MODELS.put("cape_dragon", capeModel("cape_dragon", 8));
        MODELS.put("cape_checker", capeModel("cape_checker", 8));
        MODELS.put("cape_snow", capeModel("cape_snow", 8));
        MODELS.put("cape_thunder", capeModel("cape_thunder", 8));
        MODELS.put("cape_forest", capeModel("cape_forest", 8));
        MODELS.put("cape_candy", capeModel("cape_candy", 8));
        MODELS.put("cape_shadow", capeModel("cape_shadow", 8));
        MODELS.put("cape_gold", capeModel("cape_gold", 8));
        MODELS.put("cape_nebula", capeModel("cape_nebula", 8));
        MODELS.put("cape_legend", capeModel("cape_legend", 8));
        MODELS.put("cape_heart", capeModel("cape_heart", 8));

        // ---- Stirnbaender ----
        for (String b : new String[] {"band_red", "band_blue", "band_gold", "band_pink"}) {
            MODELS.put(b, headModel(b, 1, band(null)));
        }
        MODELS.put("band_ninja", headModel("band_ninja", 1, band(new float[][] {
                {-2f, -6.3f, 4.5f, 1.5f, 5f, 0.6f}, {0.6f, -6.3f, 4.5f, 1.5f, 6.5f, 0.6f}})));
        MODELS.put("band_rainbow", headModel("band_rainbow", 8, band(null)));
        MODELS.put("band_flame", headModel("band_flame", 8, band(new float[][] {
                {-1f, -8.8f, -4.6f, 2f, 2f, 0.8f}, {-3f, -8.2f, -4.6f, 1.6f, 1.4f, 0.8f}, {1.4f, -8.2f, -4.6f, 1.6f, 1.4f, 0.8f}})));

        // ---- Huete & Kopfschmuck ----
        MODELS.put("hat_top", headModel("hat_top", 1, cubes(new float[][] {
                {-6f, -8.4f, -6f, 12f, 1f, 12f}, {-3.6f, -15f, -3.6f, 7.2f, 6.6f, 7.2f}, {-3.8f, -10.4f, -3.8f, 7.6f, 1.2f, 7.6f}})));
        MODELS.put("hat_wizard", headModel("hat_wizard", 1, cubes(new float[][] {
                {-6f, -8.4f, -6f, 12f, 1f, 12f}, {-4f, -11f, -4f, 8f, 2.6f, 8f}, {-3f, -13.5f, -3f, 6f, 2.6f, 6f},
                {-2f, -16f, -2f, 4f, 2.6f, 4f}, {-1f, -18f, -1f, 2f, 2.4f, 2f}})));
        MODELS.put("hat_santa", headModel("hat_santa", 1, cubes(new float[][] {
                {-4.6f, -9.6f, -4.6f, 9.2f, 1.6f, 9.2f}, {-3.8f, -12f, -3.8f, 7.6f, 2.6f, 7.6f},
                {-2.6f, -14f, -2.6f, 5.2f, 2.2f, 5.2f}, {-1.6f, -13.2f, 2f, 3.2f, 2.2f, 3.2f}, {-1f, -12f, 5f, 2f, 2f, 2f}})));
        MODELS.put("hat_straw", headModel("hat_straw", 1, cubes(new float[][] {
                {-8f, -8.4f, -8f, 16f, 0.8f, 16f}, {-4.4f, -11.2f, -4.4f, 8.8f, 3f, 8.8f}, {-4.6f, -9.6f, -4.6f, 9.2f, 1f, 9.2f}})));
        MODELS.put("hat_viking", headModel("hat_viking", 1, cubes(new float[][] {
                {-4.6f, -9.4f, -4.6f, 9.2f, 2f, 9.2f}, {-3.8f, -10.6f, -3.8f, 7.6f, 1.4f, 7.6f},
                {-6.4f, -9.6f, -1f, 2f, 1.2f, 2f}, {-7.4f, -11.6f, -1f, 1.5f, 2.2f, 1.5f}, {-7f, -13.2f, -0.7f, 1f, 2f, 1f},
                {4.4f, -9.6f, -1f, 2f, 1.2f, 2f}, {5.9f, -11.6f, -1f, 1.5f, 2.2f, 1.5f}, {6f, -13.2f, -0.7f, 1f, 2f, 1f}})));
        MODELS.put("hat_cowboy", headModel("hat_cowboy", 1, cubes(new float[][] {
                {-7f, -8.4f, -5.5f, 14f, 0.8f, 11f}, {-4f, -11.4f, -4f, 8f, 3.2f, 8f},
                {-7.6f, -9.2f, -5.5f, 1f, 1f, 11f}, {6.6f, -9.2f, -5.5f, 1f, 1f, 11f}})));
        MODELS.put("hat_pirate", headModel("hat_pirate", 1, cubes(new float[][] {
                {-4.6f, -9.4f, -4.6f, 9.2f, 1.6f, 9.2f}, {-3.8f, -11.6f, -3.8f, 7.6f, 2.4f, 7.6f},
                {-7f, -10.4f, -2f, 14f, 2f, 4f}, {-2f, -10.4f, -6.8f, 4f, 1.8f, 2.4f},
                {-1.2f, -11.4f, -4.9f, 2.4f, 2f, 0.6f}})));
        MODELS.put("horns_devil", headModel("horns_devil", 1, cubes(new float[][] {
                {-4.2f, -9f, -1.5f, 1.6f, 1.6f, 1.6f}, {-4.6f, -10.6f, -1.3f, 1.2f, 1.8f, 1.2f}, {-4.2f, -12f, -1.1f, 0.9f, 1.6f, 0.9f},
                {2.6f, -9f, -1.5f, 1.6f, 1.6f, 1.6f}, {3.4f, -10.6f, -1.3f, 1.2f, 1.8f, 1.2f}, {3.3f, -12f, -1.1f, 0.9f, 1.6f, 0.9f}})));
        MODELS.put("bunny_ears", headModel("bunny_ears", 1, cubes(new float[][] {
                {-3.2f, -16f, -1f, 2.2f, 7.5f, 1.2f}, {1f, -16f, -1f, 2.2f, 7.5f, 1.2f}})));
        MODELS.put("antlers", headModel("antlers", 1, cubes(new float[][] {
                {-3.4f, -12.5f, -1f, 1f, 4.5f, 1f}, {-5.4f, -13.5f, -1f, 2.2f, 1f, 1f}, {-5.4f, -15.5f, -1f, 1f, 2.2f, 1f},
                {-4.4f, -15f, -1f, 1f, 1f, 1f},
                {2.4f, -12.5f, -1f, 1f, 4.5f, 1f}, {3.2f, -13.5f, -1f, 2.2f, 1f, 1f}, {4.4f, -15.5f, -1f, 1f, 2.2f, 1f},
                {3.4f, -15f, -1f, 1f, 1f, 1f}})));

        // ---- Gesicht ----
        MODELS.put("eyepatch", headModel("eyepatch", 1, cubes(new float[][] {
                {-3.8f, -5f, -4.7f, 3f, 2.6f, 0.7f}, {-4.5f, -4.6f, -4.5f, 0.6f, 0.5f, 9f}, {3.9f, -4.6f, -4.5f, 0.6f, 0.5f, 9f},
                {-4.5f, -4.6f, 3.9f, 9f, 0.5f, 0.6f}, {-4.5f, -4.6f, -4.5f, 3f, 0.5f, 0.6f}})));
        MODELS.put("mustache", headModel("mustache", 1, cubes(new float[][] {
                {-2.6f, -1.8f, -4.7f, 5.2f, 1f, 0.7f}, {-3.4f, -1.2f, -4.7f, 1.4f, 1.2f, 0.7f}, {2f, -1.2f, -4.7f, 1.4f, 1.2f, 0.7f}})));
        MODELS.put("mask_ninja", headModel("mask_ninja", 1, cubes(new float[][] {{-4.4f, -3.4f, -4.4f, 8.8f, 3.4f, 8.8f}})));
        MODELS.put("visor", headModel("visor", 8, cubes(new float[][] {
                {-4.5f, -5.4f, -4.8f, 9f, 2.2f, 0.9f}, {-4.8f, -5.4f, -4.8f, 0.6f, 2.2f, 9.6f}, {4.2f, -5.4f, -4.8f, 0.6f, 2.2f, 9.6f}})));

        // ---- Ruecken ----
        MODELS.put("backpack", backModel("backpack", 1, cubes(new float[][] {
                {-3.6f, 1f, 2.2f, 7.2f, 9f, 3.6f}, {-2.4f, 6.5f, 5.6f, 4.8f, 3.5f, 1.2f}, {-3.2f, 0f, 2.6f, 6.4f, 1f, 2.8f}})));
        MODELS.put("jetpack", backModel("jetpack", 1, cubes(new float[][] {
                {-4.4f, 1f, 2.2f, 3.4f, 9f, 3.4f}, {1f, 1f, 2.2f, 3.4f, 9f, 3.4f},
                {-3.6f, 10f, 2.8f, 2f, 1.4f, 2f}, {1.6f, 10f, 2.8f, 2f, 1.4f, 2f}})));
        MODELS.put("wings_butterfly", new Model("wings_butterfly", false,
                wings(new float[] {10, 13, 11, 7}, 3.4f, 0.5f), wingAnimator(0.35f, 0.35f), 8));
        MODELS.put("wings_bat", new Model("wings_bat", false,
                wings(new float[] {16, 14, 11, 8, 5}, 2.6f, 0.4f), wingAnimator(0.55f, 0.1f)));
        MODELS.put("wings_fairy", new Model("wings_fairy", false,
                wings(new float[] {9, 12, 10, 6}, 2.8f, 0.3f), wingAnimator(0.3f, 0.3f), 8));
        MODELS.put("wings_aurora", new Model("wings_aurora", false,
                wings(new float[] {14, 15, 13, 10, 7}, 3f, 0.5f), wingAnimator(0.45f, 0.08f), 8));

        // ---- Begleiter (schweben neben der Schulter) ----
        MODELS.put("pet_slime", pet("pet_slime", 1, new float[][] {{-2f, -2f, -2f, 4f, 4f, 4f}}));
        MODELS.put("pet_ghost", pet("pet_ghost", 1, new float[][] {{-2f, -3f, -1.5f, 4f, 5f, 3f}, {-1.5f, 2f, -1f, 3f, 1.5f, 2f}}));
        MODELS.put("pet_chick", pet("pet_chick", 1, new float[][] {
                {-2f, -2f, -2f, 4f, 4f, 4f}, {-1.5f, -5f, -1.5f, 3f, 3f, 3f}, {-0.6f, -4f, -2.4f, 1.2f, 0.8f, 0.9f}}));
        MODELS.put("pet_crystal", pet("pet_crystal", 8, new float[][] {{-1.5f, -4f, -1.5f, 3f, 8f, 3f}, {-2.5f, -1f, -2.5f, 5f, 2f, 5f}}));
    }

    // ---------------------------------------------------------------- Bauhilfen fuer die neuen Teile
    private static float[][] band(float[][] extra) {
        float y = -6.8f, h = 1.8f;
        java.util.List<float[]> l = new java.util.ArrayList<>(java.util.List.of(
                new float[] {-4.5f, y, -4.5f, 9f, h, 1f}, new float[] {-4.5f, y, 3.5f, 9f, h, 1f},
                new float[] {-4.5f, y, -3.5f, 1f, h, 7f}, new float[] {3.5f, y, -3.5f, 1f, h, 7f}));
        if (extra != null) l.addAll(java.util.List.of(extra));
        return l.toArray(new float[0][]);
    }

    private static Model headModel(String id, int frames, float[][] boxes) {
        return new Model(id, true, build(root -> root.addOrReplaceChild("p", cubes(boxes), PartPose.ZERO)), null, frames);
    }

    private static Model backModel(String id, int frames, CubeListBuilder b) {
        return new Model(id, false, build(root -> root.addOrReplaceChild("p", b, PartPose.ZERO)), null, frames);
    }

    private static Model headModel(String id, int frames, CubeListBuilder b) {
        return new Model(id, true, build(root -> root.addOrReplaceChild("p", b, PartPose.ZERO)), null, frames);
    }

    private static Model capeModel(String id, int frames) {
        return new Model(id, false, build(root -> root.addOrReplaceChild("cape",
                cubes(new float[][] {{-5f, 0f, 2.2f, 10f, 16f, 1f}}), PartPose.ZERO)),
                (root, age, limb, sneak) -> root.getChild("cape").xRot = 0.08f + limb * 0.7f + (sneak ? 0.3f : 0f), frames);
    }

    private static Model pet(String id, int frames, float[][] boxes) {
        return new Model(id, false, build(root -> root.addOrReplaceChild("p", cubes(boxes), PartPose.offset(-9f, -4f, 0f))),
                (root, age, limb, sneak) -> {
                    var p = root.getChild("p");
                    p.y = -4f + (float) Math.sin(age * 0.12f) * 1.6f - (sneak ? 1f : 0f);
                    p.x = -9f + (float) Math.sin(age * 0.05f) * 1.2f;
                    p.yRot = age * 0.06f;
                }, frames);
    }
}
