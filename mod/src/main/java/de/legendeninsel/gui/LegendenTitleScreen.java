package de.legendeninsel.gui;

import de.legendeninsel.util.PlayerSkinFigure;
import de.legendeninsel.util.Theme;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.gui.screen.Screen;
import net.minecraft.client.gui.screen.multiplayer.MultiplayerScreen;
import net.minecraft.client.gui.screen.option.OptionsScreen;
import net.minecraft.client.gui.screen.world.SelectWorldScreen;
import net.minecraft.text.Text;
import net.minecraft.util.Util;

import java.net.URI;
import java.util.Random;

/**
 * Eigenes Hauptmenue: Nachthimmel mit Nordlicht, schwebende Insel, auf der die Figur des
 * Spielers (sein echter Skin) steht, Menue links im Glas-Look.
 */
public class LegendenTitleScreen extends Screen {
    public static final String DISCORD_URL = "https://discord.gg/cGymzd9NJ";
    private static final long START = System.currentTimeMillis();
    private final float[][] stars = new float[90][4]; // x, y (0..1), phase, size

    public LegendenTitleScreen() {
        super(Text.literal("Legenden Insel"));
        Random r = new Random(7);
        for (float[] s : stars) {
            s[0] = r.nextFloat();
            s[1] = r.nextFloat() * 0.62f;
            s[2] = r.nextFloat() * 6.28f;
            s[3] = r.nextInt(5) == 0 ? 2 : 1;
        }
    }

    @Override
    protected void init() {
        PlayerSkinFigure.ensureLoaded();
        int x = 30;
        int w = 168;
        int h = 24;
        int gap = 4;
        int y = this.height / 2 - 34;
        int i = 0;
        this.addDrawableChild(new MenuButton(x, y + (h + gap) * i++, w, h, Text.literal("Einzelspieler"),
                b -> this.client.setScreen(new SelectWorldScreen(this))));
        this.addDrawableChild(new MenuButton(x, y + (h + gap) * i++, w, h, Text.literal("Mehrspieler"),
                b -> this.client.setScreen(new MultiplayerScreen(this))));
        this.addDrawableChild(new MenuButton(x, y + (h + gap) * i++, w, h, Text.literal("Mod-Menue"),
                b -> this.client.setScreen(new ModMenuScreen(this))));
        this.addDrawableChild(new MenuButton(x, y + (h + gap) * i++, w, h, Text.literal("Optionen"),
                b -> this.client.setScreen(new OptionsScreen(this, this.client.options))));
        this.addDrawableChild(new MenuButton(x, y + (h + gap) * i++, w, h, Text.literal("Discord"),
                b -> Util.getOperatingSystem().open(URI.create(DISCORD_URL))));
        this.addDrawableChild(new MenuButton(x, y + (h + gap) * i, w, h, Text.literal("Beenden"),
                b -> this.client.scheduleStop()));
    }

    @Override
    public boolean shouldCloseOnEsc() {
        return false;
    }

    @Override
    public void render(DrawContext ctx, int mouseX, int mouseY, float delta) {
        double t = (System.currentTimeMillis() - START) / 1000.0;
        int seaY = (int) (this.height * 0.72);
        float px = (mouseX / (float) Math.max(1, this.width) - 0.5f); // Parallax -0.5..0.5

        ctx.fillGradient(0, 0, this.width, seaY, 0xFF050B18, 0xFF0E3A52);
        ctx.fillGradient(0, seaY, this.width, this.height, 0xFF0F5A73, 0xFF061B2B);

        drawAurora(ctx, t, px);
        for (float[] s : stars) {
            double a = 0.5 + 0.5 * Math.sin(t * 1.5 + s[2]);
            int alpha = (int) (70 + 185 * a);
            int sx = (int) (s[0] * this.width - px * 6 * s[3]);
            int sy = (int) (s[1] * this.height);
            ctx.fill(sx, sy, sx + (int) s[3], sy + (int) s[3], (alpha << 24) | 0xF4F1E8);
        }

        int cx = (int) (this.width * 0.70 - px * 10);
        int top = (int) (this.height * 0.47 + Math.sin(t) * 4);
        drawIsland(ctx, t, seaY, cx, top);
        drawFigure(ctx, t, cx, top);
        drawWaves(ctx, t, seaY);

        // Glas-Panel hinter dem Menue
        int panelX = 18;
        int panelTop = this.height / 2 - 112;
        int panelBottom = this.height / 2 + 140;
        ctx.fillGradient(panelX, panelTop, panelX + 204, panelBottom, 0x66050B18, 0x33050B18);
        ctx.fill(panelX, panelTop, panelX + 1, panelBottom, 0x44F4F1E8);

        // Logo
        ctx.getMatrices().push();
        ctx.getMatrices().scale(2.4f, 2.4f, 1f);
        ctx.drawTextWithShadow(this.textRenderer, "LEGENDEN", (int) (30 / 2.4f), (int) ((this.height / 2 - 100) / 2.4f), Theme.GOLD);
        ctx.drawTextWithShadow(this.textRenderer, "INSEL", (int) (30 / 2.4f), (int) ((this.height / 2 - 76) / 2.4f), Theme.CREAM);
        ctx.getMatrices().pop();
        // Glanzlinie, die ueber den Schriftzug wandert
        int shimmer = 30 + (int) (((t * 60) % 190));
        ctx.fillGradient(shimmer, this.height / 2 - 100, shimmer + 6, this.height / 2 - 62, 0x00FFFFFF, 0x30FFFFFF);
        ctx.drawTextWithShadow(this.textRenderer, "Dein Weg zur Legende", 31, this.height / 2 - 52, Theme.AQUA);

        ctx.drawTextWithShadow(this.textRenderer, "Legenden Insel 0.2.0  |  Minecraft 1.20.1", 6,
                this.height - 12, Theme.MUTED);
        String who = PlayerSkinFigure.name();
        if (!who.isEmpty()) {
            String text = "Angemeldet als " + who;
            ctx.drawTextWithShadow(this.textRenderer, text, this.width - this.textRenderer.getWidth(text) - 8,
                    this.height - 12, Theme.MUTED);
        }
        super.render(ctx, mouseX, mouseY, delta);
    }

    /** Spielerfigur auf der Insel: Schatten, Glow, Schwebe-Bewegung, Namensschild. */
    private void drawFigure(DrawContext ctx, double t, int cx, int top) {
        if (!PlayerSkinFigure.ready()) {
            return;
        }
        int k = Math.max(2, Math.min(8, (int) (this.height * 0.30 / 32)));
        int feetY = top - 4;
        // Boden-Glow
        for (int i = 0; i < 6; i++) {
            int rw = 10 * k - i * k;
            ctx.fill(cx - rw, feetY + i, cx + rw, feetY + i + 1, ((18 + i * 6) << 24) | 0x2DE2E6);
        }
        int bob = (int) Math.round(Math.sin(t * 2.0) * 1.5);
        PlayerSkinFigure.draw(ctx, cx, feetY + bob, k);
        // Namensschild
        String name = PlayerSkinFigure.name();
        if (!name.isEmpty()) {
            int tw = this.textRenderer.getWidth(name);
            int ty = feetY - 32 * k - 18 + bob;
            ctx.fill(cx - tw / 2 - 5, ty - 3, cx + tw / 2 + 5, ty + 11, 0x99050B18);
            ctx.fill(cx - tw / 2 - 5, ty + 11, cx + tw / 2 + 5, ty + 12, Theme.GOLD);
            ctx.drawTextWithShadow(this.textRenderer, name, cx - tw / 2, ty, Theme.CREAM);
        }
    }

    private void drawAurora(DrawContext ctx, double t, float px) {
        int[] colors = {0x2DE2E6, 0x7C5CFF, 0x35D68A};
        for (int band = 0; band < colors.length; band++) {
            int base = (int) (this.height * (0.16 + band * 0.07));
            for (int x = 0; x < this.width; x += 3) {
                double wave = Math.sin(x * 0.012 + t * 0.5 + band * 1.7) * 14
                        + Math.sin(x * 0.027 - t * 0.35 + band) * 7;
                int y = base + (int) wave - (int) (px * 8);
                int a = (int) (34 + 22 * Math.sin(x * 0.01 + t * 0.8 + band));
                ctx.fillGradient(x, y, x + 3, y + 46, (a << 24) | colors[band], colors[band]);
            }
        }
    }

    private void drawIsland(DrawContext ctx, double t, int seaY, int cx, int top) {
        int half = Math.max(46, (int) (this.width * 0.17));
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
        // Baeume links/rechts der Figur
        for (int k = 0; k < 3; k++) {
            if (k == 1) {
                continue;
            }
            int tx = cx + (k - 1) * half * 3 / 5;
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
        for (int k = 0; k < 12; k++) {
            double a = 0.5 + 0.5 * Math.sin(t * 2 + k);
            int fx = cx + (int) (Math.sin(t * 0.7 + k * 1.7) * half * 1.2);
            int fy = top - 20 - (int) (Math.abs(Math.cos(t * 0.5 + k)) * 60);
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
