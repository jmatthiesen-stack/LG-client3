package de.legendeninsel.gui;

import com.mojang.authlib.GameProfile;
import de.legendeninsel.util.Theme;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.gui.screens.multiplayer.JoinMultiplayerScreen;
import net.minecraft.client.gui.screens.options.OptionsScreen;
import net.minecraft.client.gui.screens.worldselection.SelectWorldScreen;
import net.minecraft.client.input.MouseButtonEvent;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.client.resources.DefaultPlayerSkin;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.player.PlayerModelType;
import net.minecraft.world.entity.player.PlayerSkin;

import java.net.URI;
import java.util.Random;



/**
 * Eigenes Hauptmenue: Nachthimmel mit Nordlicht, schwebende Insel, auf der die Figur des
 * Spielers (sein echter Skin) steht, Menue links im Glas-Look.
 */
public class LegendenTitleScreen extends Screen {
    /** Mausposition aus dem letzten Zeichnen (GUI-Koordinaten) - zuverlaessiger als die Klick-Koordinaten. */
    private double lastMx, lastMy;
    public static final String DISCORD_URL = "https://discord.gg/cGymzd9NJ";
    private static final long START = System.currentTimeMillis();
    private final float[][] stars = new float[90][4]; // x, y (0..1), phase, size

    public LegendenTitleScreen() {
        super(Component.literal("Legenden Insel"));
        Random r = new Random(7);
        for (float[] s : stars) {
            s[0] = r.nextFloat();
            s[1] = r.nextFloat() * 0.62f;
            s[2] = r.nextFloat() * 6.28f;
            s[3] = r.nextInt(5) == 0 ? 2 : 1;
        }
    }

    private static void openUrl(String url) {
        try {
            String os = System.getProperty("os.name", "").toLowerCase(java.util.Locale.ROOT);
            if (os.contains("win")) new ProcessBuilder("rundll32", "url.dll,FileProtocolHandler", url).start();
            else if (os.contains("mac")) new ProcessBuilder("open", url).start();
            else new ProcessBuilder("xdg-open", url).start();
        } catch (Exception ignored) {
            // Link konnte nicht geoeffnet werden
        }
    }

    private record Btn(String label, Runnable action) {}

    private Btn[] buttons;
    private volatile Identifier skinTexture;
    private volatile boolean slim;
    private String playerName = "";
    private boolean skinStarted;
    private final float[] hover = new float[8];

    private static final int BX = 30, BW = 168, BH = 24, BGAP = 4;

    private int btnY(int i) {
        return this.height / 2 - 34 + (BH + BGAP) * i;
    }

    private void loadSkin() {
        if (skinStarted) return;
        skinStarted = true;
        Minecraft mc = this.minecraft;
        try {
            GameProfile profile = mc.getGameProfile();
            playerName = mc.getUser().getName();
            apply(DefaultPlayerSkin.get(profile));
            mc.getSkinManager().get(profile).thenAccept(opt -> opt.ifPresent(sk -> mc.execute(() -> apply(sk))));
        } catch (Throwable ignored) {
            // kein Skin verfuegbar: Figur wird nicht gezeichnet
        }
    }

    private void apply(PlayerSkin sk) {
        skinTexture = sk.body().texturePath();
        slim = sk.model() == PlayerModelType.SLIM;
    }

    @Override
    protected void init() {
        loadSkin();
        buttons = new Btn[] {
                new Btn("Einzelspieler", () -> this.minecraft.setScreenAndShow(new SelectWorldScreen(this))),
                new Btn("Mehrspieler", () -> this.minecraft.setScreenAndShow(new JoinMultiplayerScreen(this))),
                new Btn("Mod-Menue", () -> this.minecraft.setScreenAndShow(new ModMenuScreen(this))),
                new Btn("Kosmetik", () -> this.minecraft.setScreenAndShow(new ShopScreen(this,
                        de.legendeninsel.modules.CosmeticsModule.Type.EFFECT))),
                new Btn("Optionen", () -> this.minecraft.setScreenAndShow(new OptionsScreen(this, this.minecraft.options))),
                new Btn("Discord", () -> openUrl(DISCORD_URL)),
                new Btn("Beenden", () -> this.minecraft.stop())
        };
    }

    @Override
    public boolean mouseClicked(MouseButtonEvent ev, boolean dbl) {
        System.out.println("[Legenden] Klick button=" + ev.button() + " evx=" + ev.x() + " evy=" + ev.y() + " mx=" + lastMx + " my=" + lastMy);
        if (ev.button() == 0 && buttons != null) {
            for (int i = 0; i < buttons.length; i++) {
                if (lastMx >= BX && lastMx < BX + BW && lastMy >= btnY(i) && lastMy < btnY(i) + BH) {
                    buttons[i].action().run();
                    return true;
                }
            }
        }
        return super.mouseClicked(ev, dbl);
    }

    private void drawButtons(GuiGraphicsExtractor ctx, int mx, int my) {
        if (buttons == null) return;
        for (int i = 0; i < buttons.length; i++) {
            int y = btnY(i);
            boolean over = mx >= BX && mx < BX + BW && my >= y && my < y + BH;
            hover[i] += ((over ? 1f : 0f) - hover[i]) * 0.28f;
            float h = hover[i];
            int bg = 0x88 + (int) (0x44 * h);
            ctx.fill(BX, y, BX + BW, y + BH, (bg << 24) | 0x0B1A2E);
            int glow = (int) (0x55 * h);
            if (glow > 0) ctx.fillGradient(BX, y, BX + BW, y + BH, (glow << 24) | 0xF2B84B, 0x00F2B84B);
            ctx.fill(BX, y, BX + 2 + (int) (3 * h), y + BH, Theme.GOLD);
            ctx.fill(BX, y + BH - 1, BX + BW, y + BH, 0x33F4F1E8);
            ctx.text(this.font, buttons[i].label(), BX + 12 + (int) (4 * h), y + (BH - 8) / 2,
                    h > 0.5f ? Theme.GOLD : Theme.CREAM, true);
        }
    }

    private void drawSkinFigure(GuiGraphicsExtractor ctx, int cx, int feetY, int k) {
        Identifier tex = skinTexture;
        if (tex == null) return;
        int x0 = cx - 8 * k, y0 = feetY - 32 * k;
        int aw = slim ? 3 : 4;
        int g = Math.max(1, k / 4);
        part(ctx, tex, x0 + 4 * k, y0 + 20 * k, 4, 12, 4, 20, k, 0);
        part(ctx, tex, x0 + 8 * k, y0 + 20 * k, 4, 12, 20, 52, k, 0);
        part(ctx, tex, x0 + 4 * k, y0 + 20 * k, 4, 12, 4, 36, k, g);
        part(ctx, tex, x0 + 8 * k, y0 + 20 * k, 4, 12, 4, 52, k, g);
        part(ctx, tex, x0 + 4 * k, y0 + 8 * k, 8, 12, 20, 20, k, 0);
        part(ctx, tex, x0 + 4 * k, y0 + 8 * k, 8, 12, 20, 36, k, g);
        int rx = x0 + (4 - aw) * k;
        part(ctx, tex, rx, y0 + 8 * k, aw, 12, 44, 20, k, 0);
        part(ctx, tex, rx, y0 + 8 * k, aw, 12, 44, 36, k, g);
        part(ctx, tex, x0 + 12 * k, y0 + 8 * k, aw, 12, 36, 52, k, 0);
        part(ctx, tex, x0 + 12 * k, y0 + 8 * k, aw, 12, 52, 52, k, g);
        part(ctx, tex, x0 + 4 * k, y0, 8, 8, 8, 8, k, 0);
        part(ctx, tex, x0 + 4 * k, y0, 8, 8, 40, 8, k, g);
    }

    private static void part(GuiGraphicsExtractor ctx, Identifier tex, int x, int y, int w, int h, int u, int v,
                             int k, int grow) {
        ctx.blit(RenderPipelines.GUI_TEXTURED, tex, x - grow, y - grow, (float) u, (float) v,
                w * k + 2 * grow, h * k + 2 * grow, w, h, 64, 64);
    }

    @Override
    public boolean shouldCloseOnEsc() {
        return false;
    }

    @Override
    public void extractRenderState(GuiGraphicsExtractor ctx, int mouseX, int mouseY, float delta) {
        lastMx = mouseX;
        lastMy = mouseY;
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
        ctx.pose().pushMatrix();
        ctx.pose().scale(2.4f, 2.4f);
        ctx.text(this.font, "LEGENDEN", (int) (30 / 2.4f), (int) ((this.height / 2 - 100) / 2.4f), Theme.GOLD, true);
        ctx.text(this.font, "INSEL", (int) (30 / 2.4f), (int) ((this.height / 2 - 76) / 2.4f), Theme.CREAM, true);
        ctx.pose().popMatrix();
        // Glanzlinie, die ueber den Schriftzug wandert
        int shimmer = 30 + (int) (((t * 60) % 190));
        ctx.fillGradient(shimmer, this.height / 2 - 100, shimmer + 6, this.height / 2 - 62, 0x00FFFFFF, 0x30FFFFFF);
        ctx.text(this.font, "Dein Weg zur Legende", 31, this.height / 2 - 52, Theme.AQUA, true);

        ctx.text(this.font, "Legenden Insel 0.8  |  Minecraft 26.3", 6,
                this.height - 12, Theme.MUTED, true);
        String who = playerName;
        if (!who.isEmpty()) {
            String text = "Angemeldet als " + who;
            ctx.text(this.font, text, this.width - this.font.width(text) - 8,
                    this.height - 12, Theme.MUTED, true);
        }
        drawButtons(ctx, mouseX, mouseY);
        super.extractRenderState(ctx, mouseX, mouseY, delta);
    }

    /** Spielerfigur auf der Insel: Schatten, Glow, Schwebe-Bewegung, Namensschild. */
    private void drawFigure(GuiGraphicsExtractor ctx, double t, int cx, int top) {
        if (skinTexture == null) {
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
        drawSkinFigure(ctx, cx, feetY + bob, k);
        // Namensschild
        String name = playerName;
        if (!name.isEmpty()) {
            int tw = this.font.width(name);
            int ty = feetY - 32 * k - 18 + bob;
            ctx.fill(cx - tw / 2 - 5, ty - 3, cx + tw / 2 + 5, ty + 11, 0x99050B18);
            ctx.fill(cx - tw / 2 - 5, ty + 11, cx + tw / 2 + 5, ty + 12, Theme.GOLD);
            ctx.text(this.font, name, cx - tw / 2, ty, Theme.CREAM, true);
        }
    }

    private void drawAurora(GuiGraphicsExtractor ctx, double t, float px) {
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

    private void drawIsland(GuiGraphicsExtractor ctx, double t, int seaY, int cx, int top) {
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

    private void drawWaves(GuiGraphicsExtractor ctx, double t, int seaY) {
        for (int k = 0; k < 3; k++) {
            int base = seaY + 10 + k * 14;
            for (int x = 0; x < this.width; x += 2) {
                int y = base + (int) (Math.sin(t * 1.3 + x * 0.04 + k) * 2.5);
                ctx.fill(x, y, x + 2, y + 1, 0x802DE2E6);
            }
        }
    }
}
