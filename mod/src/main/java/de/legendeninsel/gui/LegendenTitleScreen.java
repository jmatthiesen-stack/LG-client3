package de.legendeninsel.gui;

import de.legendeninsel.LegendenInselClient;
import de.legendeninsel.util.Theme;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.gui.screen.Screen;
import net.minecraft.client.gui.screen.multiplayer.MultiplayerScreen;
import net.minecraft.client.gui.screen.option.OptionsScreen;
import net.minecraft.client.gui.screen.world.SelectWorldScreen;
import net.minecraft.client.gui.widget.ButtonWidget;
import net.minecraft.text.Text;

import java.util.Random;

/** Eigenes Hauptmenue: Nachthimmel, schwebende Insel, Wasserfall, Menue links. */
public class LegendenTitleScreen extends Screen {
    private static final long START = System.currentTimeMillis();
    private final float[][] stars = new float[70][4]; // x, y (0..1), phase, size

    public LegendenTitleScreen() {
        super(Text.literal("Legenden Insel"));
        Random r = new Random(7);
        for (float[] s : stars) {
            s[0] = r.nextFloat();
            s[1] = r.nextFloat() * 0.6f;
            s[2] = r.nextFloat() * 6.28f;
            s[3] = r.nextBoolean() ? 1 : 2;
        }
    }

    @Override
    protected void init() {
        int x = 30;
        int y = this.height / 2 - 40;
        int w = 140;
        this.addDrawableChild(ButtonWidget.builder(Text.literal("Einzelspieler"),
                b -> this.client.setScreen(new SelectWorldScreen(this))).dimensions(x, y, w, 22).build());
        this.addDrawableChild(ButtonWidget.builder(Text.literal("Mehrspieler"),
                b -> this.client.setScreen(new MultiplayerScreen(this))).dimensions(x, y + 26, w, 22).build());
        this.addDrawableChild(ButtonWidget.builder(Text.literal("Mod-Menue"),
                b -> this.client.setScreen(new ModMenuScreen(this))).dimensions(x, y + 52, w, 22).build());
        this.addDrawableChild(ButtonWidget.builder(Text.literal("Optionen"),
                b -> this.client.setScreen(new OptionsScreen(this, this.client.options)))
                .dimensions(x, y + 78, w, 22).build());
        this.addDrawableChild(ButtonWidget.builder(Text.literal("Beenden"),
                b -> this.client.scheduleStop()).dimensions(x, y + 104, w, 22).build());
    }

    @Override
    public boolean shouldCloseOnEsc() {
        return false;
    }

    @Override
    public void render(DrawContext ctx, int mouseX, int mouseY, float delta) {
        double t = (System.currentTimeMillis() - START) / 1000.0;
        int seaY = (int) (this.height * 0.72);

        ctx.fillGradient(0, 0, this.width, seaY, 0xFF060E1C, 0xFF0E3A52);
        ctx.fillGradient(0, seaY, this.width, this.height, 0xFF0F5A73, 0xFF061B2B);

        for (float[] s : stars) {
            double a = 0.5 + 0.5 * Math.sin(t * 1.5 + s[2]);
            int alpha = (int) (80 + 175 * a);
            int sx = (int) (s[0] * this.width);
            int sy = (int) (s[1] * this.height);
            ctx.fill(sx, sy, sx + (int) s[3], sy + (int) s[3], (alpha << 24) | 0xF4F1E8);
        }

        drawIsland(ctx, t, seaY);
        drawWaves(ctx, t, seaY);

        ctx.getMatrices().push();
        ctx.getMatrices().scale(2.5f, 2.5f, 1f);
        ctx.drawTextWithShadow(this.textRenderer, "LEGENDEN", (int) (30 / 2.5f), (int) ((this.height / 2 - 100) / 2.5f), Theme.GOLD);
        ctx.drawTextWithShadow(this.textRenderer, "INSEL", (int) (30 / 2.5f), (int) ((this.height / 2 - 76) / 2.5f), Theme.GOLD);
        ctx.getMatrices().pop();
        ctx.drawTextWithShadow(this.textRenderer, "Dein Weg zur Legende", 31, this.height / 2 - 52, Theme.AQUA);

        ctx.drawTextWithShadow(this.textRenderer, "Legenden Insel 0.1.0  |  Minecraft 1.20.1", 6,
                this.height - 12, Theme.MUTED);
        super.render(ctx, mouseX, mouseY, delta);
    }

    private void drawIsland(DrawContext ctx, double t, int seaY) {
        int cx = (int) (this.width * 0.68);
        int top = (int) (this.height * 0.40 + Math.sin(t) * 4);
        int half = Math.max(40, (int) (this.width * 0.16));
        int depth = (int) (this.height * 0.26);

        // Felsen-Unterseite: nach unten verjuengt
        for (int dy = 0; dy < depth; dy++) {
            double f = 1.0 - Math.pow(dy / (double) depth, 1.4);
            int hw = (int) (half * f);
            int shade = 0x3A4A63 + ((dy * 40 / depth) << 8);
            ctx.fill(cx - hw, top + dy, cx + hw, top + dy + 1, 0xFF000000 | shade);
        }
        // Gras-Deckel
        for (int dy = -8; dy < 4; dy++) {
            double f = 1.0 - Math.abs(dy) / 12.0;
            int hw = (int) (half * (0.78 + 0.22 * f));
            ctx.fill(cx - hw, top + dy, cx + hw, top + dy + 1, 0xFF1F8F6B);
        }
        // Baeume
        for (int k = 0; k < 3; k++) {
            int tx = cx + (k - 1) * half / 2;
            ctx.fill(tx - 1, top - 14, tx + 1, top - 8, 0xFF5B3A29);
            for (int row = 0; row < 12; row++) {
                ctx.fill(tx - row / 2 - 1, top - 30 + row, tx + row / 2 + 2, top - 29 + row, 0xFF0F6B4F);
            }
        }
        // Wasserfall
        int wx = cx + half - 10;
        ctx.fill(wx, top + 2, wx + 3, seaY + 6, 0xAA7FE9F0);
        int sparkle = (int) ((t * 40) % Math.max(1, seaY - top));
        ctx.fill(wx, top + sparkle, wx + 3, top + sparkle + 6, 0xFFE8FFFF);

        // Gluehwuermchen
        for (int k = 0; k < 10; k++) {
            double a = 0.5 + 0.5 * Math.sin(t * 2 + k);
            int fx = cx + (int) (Math.sin(t * 0.7 + k * 1.7) * half * 1.2);
            int fy = top - 20 - (int) (Math.abs(Math.cos(t * 0.5 + k)) * 50);
            int alpha = (int) (60 + 195 * a);
            ctx.fill(fx, fy, fx + 2, fy + 2, (alpha << 24) | (k % 2 == 0 ? 0x2DE2E6 : 0xF2B84B));
        }
    }

    private void drawWaves(DrawContext ctx, double t, int seaY) {
        for (int k = 0; k < 3; k++) {
            int base = seaY + 10 + k * 14;
            for (int x = 0; x < this.width; x += 2) {
                int y = base + (int) (Math.sin(t * 1.3 + x * 0.04 + k) * 2.5);
                ctx.fill(x, y, x + 2, y + 1, 0x802DE2E6);
            }
        }
    }
}
