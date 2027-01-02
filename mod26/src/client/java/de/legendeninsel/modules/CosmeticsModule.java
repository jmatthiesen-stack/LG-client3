package de.legendeninsel.modules;

import com.mojang.blaze3d.platform.InputConstants;
import de.legendeninsel.LegendenInselClient;
import de.legendeninsel.core.Category;
import de.legendeninsel.core.Setting;
import net.fabricmc.fabric.api.client.keymapping.v1.KeyMappingHelper;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.player.AbstractClientPlayer;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.player.Player;

import java.util.ArrayList;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Random;
import java.util.Set;

/**
 * Kosmetik-Effekte und Emotes (nur auf deinem Bildschirm sichtbar). Alles ist kostenlos.
 */
public class CosmeticsModule extends LogicModule {
    public enum Type { EFFECT, EMOTE, MODEL }

    public static final class Item {
        public final String id, name, desc;
        public final Type type;
        public final int color;
        public String slot = "";

        Item(String id, String name, String desc, Type type, int color) {
            this.id = id;
            this.name = name;
            this.desc = desc;
            this.type = type;
            this.color = color;
        }
    }

    private static Item model(String id, String name, String desc, int color, String slot) {
        Item it = new Item(id, name, desc, Type.MODEL, color);
        it.slot = slot;
        return it;
    }

    public static final List<Item> CATALOG = List.of(
            model("wings_angel", "Engelsfluegel (3D)", "Weisse Federfluegel, die sanft schlagen.", 0xFFF4F1E8, "back"),
            model("wings_dragon", "Drachenfluegel (3D) [Plus]", "Grosse dunkelrote Drachenfluegel.", 0xFFB02A5A, "back"),
            model("cape", "Insel-Cape (3D)", "Ein Cape mit der Legenden Insel darauf.", 0xFF0B2A4E, "cape"),
            model("crown", "Goldkrone (3D) [Plus]", "Eine Krone mit Edelsteinen.", 0xFFF2B84B, "head"),
            model("ears", "Katzenohren (3D)", "Schwarze Katzenohren.", 0xFF303040, "head"),
            model("glasses", "Sonnenbrille (3D)", "Cool bleiben.", 0xFF101018, "face"),

            // ---- Animierte Capes ----
            model("cape_galaxy", "Galaxie-Cape (animiert)", "Funkelnde Sterne auf tiefem Violett.", 0xFF6A2FB8, "cape"),
            model("cape_flame", "Flammen-Cape (animiert)", "Zuengelnde Flammen wandern nach oben.", 0xFFFF7A1A, "cape"),
            model("cape_aurora", "Polarlicht-Cape (animiert)", "Gruene und violette Lichtwellen.", 0xFF50F0AA, "cape"),
            model("cape_ocean", "Ozean-Cape (animiert)", "Wellen mit weissen Schaumkronen.", 0xFF2F8FD8, "cape"),
            model("cape_matrix", "Matrix-Cape (animiert)", "Gruener Code regnet herab.", 0xFF1EDC46, "cape"),
            model("cape_rainbow", "Regenbogen-Cape (animiert)", "Wandernde Regenbogenfarben.", 0xFFFF7BC8, "cape"),
            model("cape_lava", "Lava-Cape (animiert)", "Fliessende, gluehende Lava.", 0xFFFF5A14, "cape"),
            model("cape_sakura", "Kirschblueten-Cape (animiert)", "Rosa mit fallenden Blueten.", 0xFFFFA6C9, "cape"),
            model("cape_ice", "Eis-Cape (animiert)", "Glitzernde Eiskristalle.", 0xFF8CD2FF, "cape"),
            model("cape_royal", "Koenigs-Cape (3D)", "Purpur mit goldenem Rand und Wappen.", 0xFF8C143C, "cape"),
            model("cape_sunset", "Sonnenuntergang-Cape", "Orange bis Violett wie ein Abendhimmel.", 0xFFE8703A, "cape"),
            model("cape_neon", "Neon-Cape (animiert) [Plus]", "Pulsierender Neon-Rand.", 0xFFFF28C8, "cape"),
            model("cape_pirate", "Piraten-Cape", "Totenkopf auf schwarzem Tuch.", 0xFF2A2A34, "cape"),
            model("cape_dragon", "Drachen-Cape (animiert) [Plus]", "Gruene Schuppen mit Glut.", 0xFF3C9E48, "cape"),
            model("cape_checker", "Schachbrett-Cape (animiert)", "Schwarz-weiss im Wechsel.", 0xFFE6E6E6, "cape"),
            model("cape_snow", "Schnee-Cape (animiert)", "Schneeflocken fallen herab.", 0xFFA8C6EC, "cape"),
            model("cape_thunder", "Gewitter-Cape (animiert)", "Blitze in dunklen Wolken.", 0xFF4A4F78, "cape"),
            model("cape_forest", "Wald-Cape (animiert)", "Gruenes Laub mit Gluehwuermchen.", 0xFF3C8C3C, "cape"),
            model("cape_candy", "Zuckerstangen-Cape (animiert)", "Rot-weisse Streifen.", 0xFFE62846, "cape"),
            model("cape_shadow", "Schatten-Cape (animiert) [Plus]", "Dunkle Nebel mit violetten Augen.", 0xFF321E50, "cape"),
            model("cape_gold", "Gold-Cape (animiert) [Plus]", "Glaenzendes Gold mit Lichtreflex.", 0xFFFAD250, "cape"),
            model("cape_nebula", "Nebel-Cape (animiert) [Plus]", "Ein Sternennebel in Rosa und Violett.", 0xFFC83CA0, "cape"),
            model("cape_legend", "Legenden-Insel-Cape (animiert) [Plus]", "Das gelbe L ueber dem Meer.", 0xFFFACC28, "cape"),
            model("cape_heart", "Herz-Cape (animiert)", "Ein schlagendes Herz.", 0xFFFF6AA0, "cape"),
            // ---- Stirnbaender ----
            model("band_red", "Stirnband Rot", "Klassisch und sportlich.", 0xFFD22832, "band"),
            model("band_blue", "Stirnband Blau", "Cool und ruhig.", 0xFF285AD2, "band"),
            model("band_gold", "Stirnband Gold", "Fuer wahre Legenden.", 0xFFF2B84B, "band"),
            model("band_pink", "Stirnband Pink", "Mit kleinen Punkten.", 0xFFFF78B4, "band"),
            model("band_ninja", "Ninja-Stirnband", "Mit wehenden Bandenden.", 0xFF181820, "band"),
            model("band_rainbow", "Regenbogen-Stirnband (animiert)", "Die Farben wandern um deinen Kopf.", 0xFFFF7BC8, "band"),
            model("band_flame", "Flammen-Stirnband (animiert)", "Mit lodernder Flamme auf der Stirn.", 0xFFFF7A1A, "band"),
            // ---- Huete & Kopfschmuck ----
            model("hat_top", "Zylinder", "Elegant mit roter Schleife.", 0xFF14141A, "head"),
            model("hat_wizard", "Zauberhut", "Violett mit goldenen Sternen.", 0xFF4628A0, "head"),
            model("hat_santa", "Weihnachtsmuetze", "Passend zur Jahreszeit.", 0xFFD21E28, "head"),
            model("hat_straw", "Strohhut", "Bereit fuer das Abenteuer.", 0xFFE8C878, "head"),
            model("hat_viking", "Wikingerhelm", "Mit zwei maechtigen Hoernern.", 0xFF969AA0, "head"),
            model("hat_cowboy", "Cowboyhut", "Yeehaw!", 0xFF8C5A32, "head"),
            model("hat_pirate", "Piratenhut", "Arrr! Mit Totenkopf.", 0xFF1C1C24, "head"),
            model("horns_devil", "Teufelshoerner", "Kleine rote Hoerner.", 0xFFC81E28, "head"),
            model("bunny_ears", "Hasenohren", "Lange, flauschige Ohren.", 0xFFFAF5F5, "head"),
            model("antlers", "Geweih", "Wie ein stolzer Hirsch.", 0xFF966432, "head"),
            // ---- Gesicht ----
            model("eyepatch", "Augenklappe", "Ahoi, Kapitaen!", 0xFF121216, "face"),
            model("mustache", "Schnurrbart", "Ein feiner Bart.", 0xFF46281A, "face"),
            model("mask_ninja", "Ninja-Maske", "Verdeckt Mund und Kinn.", 0xFF16161E, "face"),
            model("visor", "Cyber-Visier (animiert)", "Leuchtendes Visier.", 0xFF2DE2E6, "face"),
            // ---- Ruecken ----
            model("backpack", "Rucksack", "Fuer alles, was du so sammelst.", 0xFF965A32, "pack"),
            model("jetpack", "Jetpack", "Zwei Tanks mit Duesen.", 0xFF8C94A0, "pack"),
            model("wings_butterfly", "Schmetterlingsfluegel (animiert)", "Orange und flatternd.", 0xFFFF9628, "back"),
            model("wings_bat", "Fledermausfluegel", "Dunkle Fluegel der Nacht.", 0xFF282037, "back"),
            model("wings_fairy", "Feenfluegel (animiert) [Plus]", "Zarte, glitzernde Fluegel.", 0xFF96E6FF, "back"),
            model("wings_aurora", "Polarlicht-Fluegel (animiert) [Plus]", "Gruen-violette Lichtfluegel.", 0xFF28C896, "back"),
            // ---- Begleiter ----
            model("pet_slime", "Mini-Schleim", "Huepft neben deiner Schulter.", 0xFF5AD25A, "pet"),
            model("pet_ghost", "Mini-Geist", "Ein freundlicher kleiner Geist.", 0xFFF0F4FF, "pet"),
            model("pet_chick", "Kueken", "Piep!", 0xFFFFE05A, "pet"),
            model("pet_crystal", "Schwebender Kristall (animiert) [Plus]", "Ein funkelnder Kristall.", 0xFF28A0E6, "pet"),
            new Item("flame_ring", "Flammenring", "Ein Ring aus Flammen um deine Fuesse.", Type.EFFECT, 0xFFFF8A3D),
            new Item("halo", "Heiligenschein", "Ein leuchtender Ring ueber dem Kopf.", Type.EFFECT, 0xFFF2E6A0),
            new Item("hearts", "Herzchen", "Kleine Herzen schweben um dich.", Type.EFFECT, 0xFFFF6B9A),
            new Item("helix", "Doppelhelix", "Zwei Seelenfeuer-Spiralen steigen auf.", Type.EFFECT, 0xFF4FD6E8),
            new Item("wings", "Engelsfluegel", "Leuchtende Fluegel auf deinem Ruecken.", Type.EFFECT, 0xFFF4F1E8),
            new Item("rain", "Regenwolke", "Eine kleine Wolke ueber dir, es regnet.", Type.EFFECT, 0xFF8FA3BF),
            new Item("firework", "Feuerwerk-Spur", "Beim Laufen funkelt eine Spur hinter dir.", Type.EFFECT, 0xFFFF5A5F),
            new Item("notes", "Notenwolke", "Bunte Noten tanzen um deinen Kopf.", Type.EFFECT, 0xFF9AE66E),
            new Item("dragon", "Drachenatem [Plus]", "Violetter Drachenatem wirbelt um dich.", Type.EFFECT, 0xFFA78BFA),
            new Item("snow", "Schneewolke", "Schneeflocken rieseln ueber dir.", Type.EFFECT, 0xFFDDEBFF),
            new Item("galaxy", "Galaxie-Aura [Plus]", "Portal-Partikel kreisen wie Sterne um dich.", Type.EFFECT,
                    0xFF7A4DFF),
            new Item("royal", "Funkelkrone [Plus]", "Eine funkelnde Krone ueber deinem Kopf.", Type.EFFECT, 0xFFF2B84B),
            new Item("lightning", "Blitzaura", "Funken zucken ueber deinen Koerper.", Type.EFFECT, 0xFF2DE2E6),
            new Item("sakura", "Kirschbluete", "Rosa Blaetter fallen sanft herab.", Type.EFFECT, 0xFFFFB3D1),
            new Item("soul", "Seelenwirbel", "Blaue Seelenflammen steigen um dich auf.", Type.EFFECT, 0xFF2DE2E6),
            new Item("bubbles", "Seifenblasen", "Bunte Blasen schweben um dich.", Type.EFFECT, 0xFF4FA3FF),
            new Item("glow", "Gluehwuermchen", "Goldene Lichtpunkte tanzen um dich.", Type.EFFECT, 0xFFF2E6A0),
            new Item("ash", "Aschewolke", "Dunkle Asche wirbelt um deine Fuesse.", Type.EFFECT, 0xFF4A4F5C),
            new Item("magic", "Zauberfunken", "Magische Runen umkreisen dich.", Type.EFFECT, 0xFFA78BFA),
            new Item("lava", "Lavaregen", "Gluehende Tropfen fallen von oben.", Type.EFFECT, 0xFFFF6A2E),
            new Item("wave", "Winken", "Du winkst freundlich in die Runde.", Type.EMOTE, 0xFF4ADE80),
            new Item("applause", "Applaus", "Funken und Beifall fuer alle.", Type.EMOTE, 0xFFF2B84B),
            new Item("party", "Feier", "Ein kleines Feuerwerk ueber dir.", Type.EMOTE, 0xFFFF5A5F),
            new Item("love", "Liebe", "Ein Herzregen rund um dich.", Type.EMOTE, 0xFFFF6B9A),
            new Item("dance", "Tanz", "Noten wirbeln in einer Spirale hoch.", Type.EMOTE, 0xFFA78BFA),
            new Item("spark", "Funkenschlag", "Ein Blitz aus Funken umgibt dich.", Type.EMOTE, 0xFF2DE2E6),
            new Item("gg", "GG", "Ein goldenes GG fuer deine Mitspieler.", Type.EMOTE, 0xFFF2B84B),
            new Item("cheer", "Jubel", "Ein kleiner Funkenregen vor Freude.", Type.EMOTE, 0xFFF4F1E8),
            new Item("sleep", "Schlafen", "Zzz - du machst ein Nickerchen.", Type.EMOTE, 0xFF8FA3BF),
            new Item("sit", "Sitzen", "Du setzt dich auf einen Stuhl (bis du dich bewegst).", Type.EMOTE, 0xFFB07C45),
            new Item("meditate", "Meditieren", "Schneidersitz, ruhig schwebend (bis du dich bewegst).", Type.EMOTE, 0xFF8BD3C7),
            new Item("island", "Legenden-Insel", "Eine schwebende Insel mit Wasserfaellen und dem gelben L.", Type.EMOTE, 0xFFFACC28),
            new Item("flex", "Muskeln", "Du zeigst deine Muskeln.", Type.EMOTE, 0xFFFF8A4C),
            new Item("salute", "Salutieren", "Ein zackiger Gruss.", Type.EMOTE, 0xFF9CB4D8),
            new Item("bow", "Verbeugen", "Eine hoefliche Verbeugung.", Type.EMOTE, 0xFFE6C9A8),
            new Item("shrug", "Schulterzucken", "Keine Ahnung...", Type.EMOTE, 0xFFC4C4D0),
            new Item("thumbs", "Daumen hoch", "Alles klar!", Type.EMOTE, 0xFF7BE07B),
            new Item("highfive", "Handklatsch (Doppel)", "Zwei Spieler klatschen ab. Stell dich neben jemanden.", Type.EMOTE, 0xFFF2B84B),
            new Item("fistbump", "Faustgruss (Doppel)", "Zwei Spieler stossen die Faeuste zusammen.", Type.EMOTE, 0xFFFF7A59),
            new Item("hug", "Umarmung (Doppel)", "Zwei Spieler umarmen sich.", Type.EMOTE, 0xFFFF6B9A),
            new Item("duodance", "Paartanz (Doppel)", "Zwei Spieler tanzen zusammen.", Type.EMOTE, 0xFFA78BFA),
            new Item("floss", "Zahnseide-Tanz", "Arme schwingen quer zur Huefte - ein Klassiker.", Type.EMOTE, 0xFF4CC9F0),
            new Item("robot", "Roboter-Tanz", "Eckige Roboter-Bewegungen.", Type.EMOTE, 0xFF9AA5B1),
            new Item("lpose", "L-Pose", "Ein grosses L - fuer Legende!", Type.EMOTE, 0xFFFACC28),
            new Item("windmill", "Windmuehle", "Die Arme kreisen wie Windmuehlenfluegel.", Type.EMOTE, 0xFF80ED99),
            new Item("hype", "Hype-Sprung", "Huepfen mit hochgerissenen Armen.", Type.EMOTE, 0xFFFF5D8F));

    private final KeyMapping emoteKey = KeyMappingHelper.registerKeyMapping(new KeyMapping(
            "key.legendeninsel.emotes", InputConstants.Type.KEYBOARD, InputConstants.KEY_V, LegendenInselClient.CATEGORY));
    private final KeyMapping cosmeWheelKey = KeyMappingHelper.registerKeyMapping(new KeyMapping(
            "key.legendeninsel.cosmewheel", InputConstants.Type.KEYBOARD, InputConstants.KEY_G, LegendenInselClient.CATEGORY));
    private final KeyMapping shopKey = KeyMappingHelper.registerKeyMapping(new KeyMapping(
            "key.legendeninsel.shop", InputConstants.Type.KEYBOARD, InputConstants.KEY_J, LegendenInselClient.CATEGORY));
    private final Setting intensity = add(Setting.integer("intensity", "Effekt-Staerke", 2, 1, 3, 1, ""));
    private final Setting height = add(Setting.integer("height", "Hoehe deiner Kosmetik", 0, -50, 100, 5, " cm"));
    private final Setting scale = add(Setting.integer("scale", "Groesse deiner 3D-Teile", 100, 50, 150, 5, "%"));
    private final Setting firstPerson = add(Setting.bool("firstperson", "Effekte in Ego-Sicht", true));
    private final Setting doubles = add(Setting.bool("doubles", "Doppel-Emotes annehmen", true));

    private static CosmeticsModule instance;
    private final Random rnd = new Random();
    private final Set<String> equipped = new LinkedHashSet<>();
    private int ticks;
    private int syncTimer;
    private String emote = "";
    private int emoteTick;
    private long emoteStartMs;
    private java.util.UUID emotePartner;

    /** Aktives Emote (leer = keins) fuer die Koerper-Animation. */
    public String activeEmote() { return emote; }

    /** Sekunden seit Emote-Start (gleichmaessig, unabhaengig von Tick-Rate). */
    public double emoteSeconds() { return (System.currentTimeMillis() - emoteStartMs) / 1000.0; }

    public CosmeticsModule() {
        super("cosmetics", "Kosmetik", "Effekte & Emotes - alles kostenlos (nur fuer dich sichtbar).",
                Category.VISUAL, true);
        instance = this;
    }

    public static CosmeticsModule get() { return instance; }

    public Setting heightSetting() { return height; }
    public Setting scaleSetting() { return scale; }
    /** Hoehen-Versatz in Bloecken (nur fuer dich selbst). */
    public double heightBlocks() { return height.asInt() / 100.0; }
    public float scaleFactor() { return scale.asInt() / 100f; }

    // ----------------------------------------------------------------- Shop-Zugriff
    public boolean isEquipped(String id) { return equipped.contains(id) && !de.legendeninsel.net.PlusSync.locked(id); }

    /** Getragene Teile (ohne die, die Legenden Insel Plus brauchen, solange Plus nicht aktiv ist). */
    public Set<String> equippedIds() {
        Set<String> out = new java.util.LinkedHashSet<>();
        for (String id : equipped) if (!de.legendeninsel.net.PlusSync.locked(id)) out.add(id);
        return out;
    }

    public void equip(String id) {
        if (!equipped.contains(id) && de.legendeninsel.net.PlusSync.locked(id)) {
            if (mc().player != null) {
                mc().player.sendOverlayMessage(Component.literal("Das gibt es nur mit Legenden Insel Plus"));
            }
            return;
        }
        if (!equipped.remove(id)) {
            Item it = find(id);
            if (it != null && it.type == Type.MODEL) {   // pro Platz (Ruecken/Kopf/Gesicht) nur ein Teil
                equipped.removeIf(o -> {
                    Item x = find(o);
                    return x != null && x.type == Type.MODEL && x.slot.equals(it.slot);
                });
            }
            equipped.add(id);
        }
        de.legendeninsel.net.CosmeticSync.sendMine();
    }

    /** Spielt ein Emote ab. Doppel-Emotes suchen den naechsten Spieler in der Naehe als Partner. */
    public void playEmote(String id) {
        if (find(id) == null || mc().player == null || mc().level == null) return;
        java.util.UUID partner = null;
        if (EmoteInfo.isDouble(id)) {
            Player best = null;
            double bd = 4.0 * 4.0;
            for (AbstractClientPlayer o : mc().level.players()) {
                if (o == mc().player) continue;
                double d = o.distanceToSqr(mc().player);
                if (d < bd) {
                    bd = d;
                    best = o;
                }
            }
            if (best == null) {
                mc().player.sendOverlayMessage(Component.literal("Doppel-Emote: stell dich neben einen anderen Spieler"));
            } else {
                partner = best.getUUID();
            }
        }
        startEmote(id, partner);
    }

    /** Ein anderer Spieler hat ein Doppel-Emote mit mir gestartet: mitmachen (wenn erlaubt). */
    public void joinDouble(String id, java.util.UUID partner) {
        if (!doubles.asBool() || mc().player == null || !emote.isEmpty()) return;
        startEmote(id, partner);
    }

    private void startEmote(String id, java.util.UUID partner) {
        emote = id;
        emoteTick = 0;
        emoteStartMs = System.currentTimeMillis();
        emotePartner = partner;
        de.legendeninsel.net.EmoteSync.setLocal(mc().player.getUUID(), id, partner);
        de.legendeninsel.net.EmoteSync.sendPlay(id, partner);
        if (partner != null && mc().level != null) {
            Player o = mc().level.getPlayerByUUID(partner);
            if (o != null) {   // dem Partner zuwenden
                double dx = o.getX() - mc().player.getX(), dz = o.getZ() - mc().player.getZ();
                float yaw = (float) (Math.toDegrees(Math.atan2(dz, dx)) - 90.0);
                mc().player.setYRot(yaw);
                mc().player.setYHeadRot(yaw);
            }
        }
        Item it = find(id);
        if (it != null) mc().player.sendOverlayMessage(Component.literal("Emote: " + it.name));
        sound(SoundEvents.AMETHYST_BLOCK_CHIME, 1.2f);
    }

    /** Beendet das eigene Emote (und meldet es den anderen). */
    public void endEmote() {
        if (emote.isEmpty()) return;
        emote = "";
        emotePartner = null;
        if (mc().player != null) de.legendeninsel.net.EmoteSync.clear(mc().player.getUUID());
        de.legendeninsel.net.EmoteSync.sendStop();
    }

    public static Item find(String id) {
        for (Item i : CATALOG) if (i.id.equals(id)) return i;
        return customItem(id);
    }

    private static final java.util.Map<String, Item> CUSTOM = new java.util.HashMap<>();

    private static Item customItem(String id) {
        if (id == null || !de.legendeninsel.render.CustomCapes.isCustom(id)) return null;
        return CUSTOM.computeIfAbsent(id, k -> model(k, "Eigenes Cape: " + k.substring(de.legendeninsel.render.CustomCapes.PREFIX.length()),
                "Dein eigenes Cape aus dem Launcher (nur fuer dich sichtbar).", 0xFFFACC28, "cape"));
    }

    public static List<Item> of(Type t) {
        List<Item> out = new ArrayList<>();
        for (Item i : CATALOG) if (i.type == t) out.add(i);
        if (t == Type.MODEL) {
            for (String n : de.legendeninsel.render.CustomCapes.names()) {
                Item c = customItem(de.legendeninsel.render.CustomCapes.PREFIX + n);
                if (c != null) out.add(c);
            }
        }
        return out;
    }

    /** Tastaturtaste, die ein Rad geoeffnet hat (fuer "halten und loslassen"); -1, wenn es keine Tastaturtaste ist. */
    private static int holdKey(KeyMapping km) {
        try {
            InputConstants.Key k = KeyMappingHelper.getBoundKeyOf(km);
            return k.getType() == InputConstants.Type.KEYBOARD ? k.getValue() : -1;
        } catch (Throwable t) {
            return -1;
        }
    }

    // ----------------------------------------------------------------- Takt
    @Override
    public void tick() {
        LocalPlayer p = mc().player;
        if (p == null || mc().level == null) return;
        ticks++;
        if (mc().gui.screen() == null) {
            while (emoteKey.consumeClick())
                mc().setScreenAndShow(new de.legendeninsel.gui.EmoteWheelScreen(de.legendeninsel.gui.EmoteWheel.EMOTES, holdKey(emoteKey)));
            while (cosmeWheelKey.consumeClick())
                mc().setScreenAndShow(new de.legendeninsel.gui.EmoteWheelScreen(de.legendeninsel.gui.EmoteWheel.COSMETICS, holdKey(cosmeWheelKey)));
            while (shopKey.consumeClick()) mc().setScreenAndShow(new de.legendeninsel.gui.ShopScreen(null, Type.EFFECT));
        }
        boolean show = firstPerson.asBool() || !mc().options.getCameraType().isFirstPerson();
        if (show) for (String id : equipped) effect(p, id);
        if (++syncTimer >= 200) {   // regelmaessig melden (z.B. kurz nach dem Beitritt)
            syncTimer = 0;
            de.legendeninsel.net.CosmeticSync.sendMine();
        }
        for (AbstractClientPlayer o : mc().level.players()) {
            if (o == p || o.distanceToSqr(p) > 48 * 48) continue;
            for (String id : de.legendeninsel.net.CosmeticSync.idsFor(o)) effect(o, id);
        }
        if (!emote.isEmpty()) {
            emoteStep(p);
            if (!emote.isEmpty() && emoteTick > 10) {
                var v = p.getDeltaMovement();
                boolean moved = v.x * v.x + v.z * v.z > 0.0025 || v.y > 0.05 || p.isShiftKeyDown();
                if (moved || (!EmoteInfo.persists(emote) && emoteTick > EmoteInfo.ticks(emote))) endEmote();
            }
        }
    }

    private void spawn(ParticleOptions type, double x, double y, double z, double vx, double vy, double vz) {
        mc().level.addParticle(type, x, y, z, vx, vy, vz);
    }

    private void sound(SoundEvent ev, float pitch) {
        LocalPlayer p = mc().player;
        mc().level.playLocalSound(p.getX(), p.getY(), p.getZ(), ev, SoundSource.PLAYERS, 0.8f, pitch, false);
    }

    private void effect(Player p, String id) {
        int n = intensity.asInt();
        double x = p.getX(), y = p.getY() + (p == mc().player ? heightBlocks() : 0), z = p.getZ(), h = p.getBbHeight();
        switch (id) {
            case "flame_ring":
                for (int k = 0; k < n * 2; k++) {
                    double a = ticks * 0.25 + k * Math.PI * 2 / (n * 2);
                    spawn(ParticleTypes.FLAME, x + Math.cos(a) * 0.8, y + 0.1, z + Math.sin(a) * 0.8, 0, 0.005, 0);
                }
                break;
            case "halo":
                for (int k = 0; k < n * 2; k++) {
                    double a = ticks * 0.15 + k * Math.PI * 2 / (n * 2);
                    spawn(ParticleTypes.END_ROD, x + Math.cos(a) * 0.35, y + h + 0.3, z + Math.sin(a) * 0.35,
                            0, 0, 0);
                }
                break;
            case "hearts":
                if (ticks % Math.max(2, 10 - n * 2) == 0) {
                    spawn(ParticleTypes.HEART, x + (rnd.nextDouble() - 0.5) * 1.2, y + h * rnd.nextDouble() + 0.3,
                            z + (rnd.nextDouble() - 0.5) * 1.2, 0, 0.02, 0);
                }
                break;
            case "helix":
                for (int s = 0; s < 2; s++) {
                    double a = ticks * 0.3 + s * Math.PI;
                    double yy = y + ((ticks % 30) / 30.0) * (h + 0.4);
                    spawn(ParticleTypes.SOUL_FIRE_FLAME, x + Math.cos(a) * 0.6, yy, z + Math.sin(a) * 0.6, 0, 0, 0);
                }
                break;
            case "wings":
                wings(p, n);
                break;
            case "rain":
                for (int k = 0; k < n; k++) {
                    double ox = (rnd.nextDouble() - 0.5) * 0.9, oz = (rnd.nextDouble() - 0.5) * 0.9;
                    spawn(ParticleTypes.CLOUD, x + ox, y + h + 0.8, z + oz, 0, 0, 0);
                    spawn(ParticleTypes.FALLING_WATER, x + ox, y + h + 0.7, z + oz, 0, 0, 0);
                }
                break;
            case "firework":
                if (p.getDeltaMovement().horizontalDistanceSqr() > 0.002) {
                    for (int k = 0; k < n; k++) {
                        spawn(ParticleTypes.FIREWORK, x, y + 0.1, z, (rnd.nextDouble() - 0.5) * 0.05,
                                0.02, (rnd.nextDouble() - 0.5) * 0.05);
                    }
                }
                break;
            case "dragon":
                for (int k = 0; k < n; k++) {
                    double a = ticks * 0.2 + k * 2.1;
                    spawn(net.minecraft.core.particles.PowerParticleOption.create(ParticleTypes.DRAGON_BREATH, 1.0f), x + Math.cos(a) * 0.7, y + 0.2 + rnd.nextDouble() * h,
                            z + Math.sin(a) * 0.7, 0, 0.01, 0);
                }
                break;
            case "snow":
                for (int k = 0; k < n; k++) {
                    spawn(ParticleTypes.SNOWFLAKE, x + (rnd.nextDouble() - 0.5) * 1.2, y + h + 0.6,
                            z + (rnd.nextDouble() - 0.5) * 1.2, 0, -0.03, 0);
                }
                break;
            case "galaxy":
                for (int k = 0; k < n; k++) {
                    double a = ticks * 0.1 + k * 2.4, r = 0.8 + 0.3 * Math.sin(ticks * 0.07 + k);
                    spawn(ParticleTypes.REVERSE_PORTAL, x + Math.cos(a) * r, y + 0.3 + (a * 0.3 % 1.6),
                            z + Math.sin(a) * r, 0, 0, 0);
                }
                break;
            case "royal":
                for (int k = 0; k < 5; k++) {
                    double a = k * Math.PI * 2 / 5 + ticks * 0.02;
                    if (ticks % 3 == 0) {
                        spawn(ParticleTypes.END_ROD, x + Math.cos(a) * 0.3, y + h + 0.45, z + Math.sin(a) * 0.3,
                                0, 0, 0);
                    }
                    if (ticks % 6 == 0) {
                        spawn(ParticleTypes.END_ROD, x + Math.cos(a) * 0.3, y + h + 0.3, z + Math.sin(a) * 0.3,
                                0, 0, 0);
                    }
                }
                break;
            case "lightning":
                if (ticks % Math.max(1, 5 - n) == 0) {
                    spawn(ParticleTypes.ELECTRIC_SPARK, x + (rnd.nextDouble() - 0.5) * 0.8,
                            y + rnd.nextDouble() * h, z + (rnd.nextDouble() - 0.5) * 0.8,
                            (rnd.nextDouble() - 0.5) * 0.3, (rnd.nextDouble() - 0.5) * 0.3,
                            (rnd.nextDouble() - 0.5) * 0.3);
                }
                break;
            case "sakura":
                for (int k = 0; k < n; k++) {
                    spawn(ParticleTypes.CHERRY_LEAVES, x + (rnd.nextDouble() - 0.5) * 1.6, y + h + 0.8,
                            z + (rnd.nextDouble() - 0.5) * 1.6, 0, -0.02, 0);
                }
                break;
            case "soul":
                for (int k = 0; k < n; k++) {
                    double a = ticks * 0.18 + k * 2.1;
                    spawn(ParticleTypes.SOUL, x + Math.cos(a) * 0.6, y + 0.1 + (ticks % 40) / 40.0 * h,
                            z + Math.sin(a) * 0.6, 0, 0.02, 0);
                }
                break;
            case "bubbles":
                if (ticks % Math.max(2, 7 - n * 2) == 0) {
                    spawn(ParticleTypes.BUBBLE, x + (rnd.nextDouble() - 0.5) * 1.2, y + rnd.nextDouble() * h,
                            z + (rnd.nextDouble() - 0.5) * 1.2, 0, 0.03, 0);
                }
                break;
            case "glow":
                for (int k = 0; k < n; k++) {
                    spawn(ParticleTypes.GLOW, x + (rnd.nextDouble() - 0.5) * 1.4, y + rnd.nextDouble() * (h + 0.4),
                            z + (rnd.nextDouble() - 0.5) * 1.4, 0, 0.005, 0);
                }
                break;
            case "ash":
                for (int k = 0; k < n; k++) {
                    spawn(ParticleTypes.ASH, x + (rnd.nextDouble() - 0.5) * 1.0, y + 0.1 + rnd.nextDouble() * 0.5,
                            z + (rnd.nextDouble() - 0.5) * 1.0, 0, 0.01, 0);
                }
                break;
            case "magic":
                for (int k = 0; k < n * 2; k++) {
                    double a = ticks * 0.12 + k * Math.PI / n;
                    spawn(ParticleTypes.ENCHANT, x + Math.cos(a) * 0.5, y + 0.4 + (k * 0.35) % (h),
                            z + Math.sin(a) * 0.5, Math.cos(a) * 0.05, 0.05, Math.sin(a) * 0.05);
                }
                break;
            case "lava":
                if (ticks % Math.max(2, 6 - n) == 0) {
                    spawn(ParticleTypes.FALLING_LAVA, x + (rnd.nextDouble() - 0.5) * 0.9, y + h + 0.6,
                            z + (rnd.nextDouble() - 0.5) * 0.9, 0, 0, 0);
                }
                break;
            case "notes":
                if (ticks % Math.max(2, 8 - n * 2) == 0) {
                    spawn(ParticleTypes.NOTE, x + (rnd.nextDouble() - 0.5), y + h + 0.5,
                            z + (rnd.nextDouble() - 0.5), rnd.nextDouble(), 0, 0);
                }
                break;
            default:
                break;
        }
    }

    private void wings(Player p, int n) {
        double yaw = Math.toRadians(p.yBodyRot);
        double backX = Math.sin(yaw), backZ = -Math.cos(yaw);
        double rightX = -Math.cos(yaw), rightZ = -Math.sin(yaw);
        double flap = 0.85 + 0.15 * Math.sin(ticks * 0.2);
        for (int side = -1; side <= 1; side += 2) {
            for (int k = 0; k < n * 2; k++) {
                double u = rnd.nextDouble();
                double lateral = side * (0.2 + u * 0.9) * flap;
                double up = 1.0 + 0.55 * Math.sin(u * Math.PI) - u * u * 0.3;
                spawn(ParticleTypes.END_ROD, p.getX() + backX * 0.3 + rightX * lateral,
                        p.getY() + up, p.getZ() + backZ * 0.3 + rightZ * lateral, 0, 0, 0);
            }
        }
    }

    private Player emotePart() {
        return emotePartner == null || mc().level == null ? null : mc().level.getPlayerByUUID(emotePartner);
    }

    /** Mitte zwischen mir und meinem Partner (fuer Teilchen). */
    private double mx(LocalPlayer p) {
        Player o = emotePart();
        return o == null ? p.getX() : (p.getX() + o.getX()) / 2.0;
    }

    private double mz(LocalPlayer p) {
        Player o = emotePart();
        return o == null ? p.getZ() : (p.getZ() + o.getZ()) / 2.0;
    }

    private void emoteStep(LocalPlayer p) {
        double x = p.getX(), y = p.getY(), z = p.getZ(), h = p.getBbHeight();
        int t = emoteTick++;
        switch (emote) {
            case "wave": {
                double yaw = Math.toRadians(p.yBodyRot);
                double rx = -Math.cos(yaw), rz = -Math.sin(yaw);
                double off = 0.6 + Math.sin(t * 0.6) * 0.25;
                spawn(ParticleTypes.HAPPY_VILLAGER, x + rx * off, y + h + 0.2, z + rz * off, 0, 0, 0);
                if (t > 60) endEmote();
                break;
            }
            case "applause":
                if (t % 4 == 0) {
                    for (int k = 0; k < 6; k++) {
                        spawn(ParticleTypes.CRIT, x + (rnd.nextDouble() - 0.5) * 0.6, y + 1.2,
                                z + (rnd.nextDouble() - 0.5) * 0.6, (rnd.nextDouble() - 0.5) * 0.3,
                                rnd.nextDouble() * 0.2, (rnd.nextDouble() - 0.5) * 0.3);
                    }
                    if (t % 8 == 0) sound(SoundEvents.AMETHYST_BLOCK_CHIME, 1.5f);
                }
                if (t > 40) endEmote();
                break;
            case "party":
                if (t < 6) {
                    for (int k = 0; k < 12; k++) {
                        double a = rnd.nextDouble() * Math.PI * 2;
                        spawn(ParticleTypes.FIREWORK, x, y + h + 1.0, z, Math.cos(a) * 0.15,
                                (rnd.nextDouble() - 0.3) * 0.2, Math.sin(a) * 0.15);
                    }
                }
                if (t > 20) endEmote();
                break;
            case "love":
                for (int k = 0; k < 2; k++) {
                    spawn(ParticleTypes.HEART, x + (rnd.nextDouble() - 0.5) * 1.6, y + h * rnd.nextDouble() + 0.4,
                            z + (rnd.nextDouble() - 0.5) * 1.6, 0, 0.03, 0);
                }
                if (t > 50) endEmote();
                break;
            case "dance":
                for (int s = 0; s < 2; s++) {
                    double a = t * 0.35 + s * Math.PI;
                    spawn(ParticleTypes.NOTE, x + Math.cos(a) * 0.9, y + (t % 30) / 30.0 * (h + 0.6),
                            z + Math.sin(a) * 0.9, rnd.nextDouble(), 0, 0);
                }
                if (t > 70) endEmote();
                break;
            case "gg":
                spawn(ParticleTypes.END_ROD, x, y + h + 0.3 + (t % 20) / 20.0, z, 0, 0.02, 0);
                if (t % 3 == 0) {
                    spawn(ParticleTypes.CRIT, x + (rnd.nextDouble() - 0.5) * 0.6, y + h + 0.3,
                            z + (rnd.nextDouble() - 0.5) * 0.6, 0, 0.1, 0);
                }
                if (t > 30) endEmote();
                break;
            case "cheer":
                if (t < 12) {
                    for (int k = 0; k < 5; k++) {
                        spawn(ParticleTypes.FIREWORK, x, y + h + 0.5, z, (rnd.nextDouble() - 0.5) * 0.2,
                                0.1 + rnd.nextDouble() * 0.1, (rnd.nextDouble() - 0.5) * 0.2);
                    }
                }
                if (t > 24) endEmote();
                break;
            case "sleep":
                if (t % 8 == 0) {
                    spawn(ParticleTypes.CLOUD, x + 0.3, y + h + 0.2, z + 0.3, 0.0, 0.05, 0.0);
                }
                if (t > 60) endEmote();
                break;
            case "floss":
            case "robot":
            case "lpose":
            case "windmill":
            case "sit":
            case "flex":
            case "salute":
            case "bow":
            case "shrug":
            case "thumbs":
                break;
            case "hype":
                if (t % 10 == 0) {
                    spawn(ParticleTypes.FIREWORK, x, y + 2.1, z, (rnd.nextDouble() - 0.5) * 0.1, 0.1, (rnd.nextDouble() - 0.5) * 0.1);
                }
                break;
            case "meditate":
                if (t % 10 == 0) {
                    spawn(ParticleTypes.END_ROD, x + (rnd.nextDouble() - 0.5) * 0.8, y + 0.2,
                            z + (rnd.nextDouble() - 0.5) * 0.8, 0, 0.04, 0);
                }
                break;
            case "island":
                if (t % 3 == 0) {
                    spawn(ParticleTypes.CLOUD, x + (rnd.nextDouble() - 0.5) * 2.6, y + 0.45,
                            z + (rnd.nextDouble() - 0.5) * 2.6, 0, -0.01, 0);
                }
                if (t % 5 == 0) {
                    spawn(ParticleTypes.END_ROD, x + (rnd.nextDouble() - 0.5) * 2.0, y + 1.4 + rnd.nextDouble(),
                            z + (rnd.nextDouble() - 0.5) * 2.0, 0, 0.01, 0);
                }
                if (t % 6 == 0) {   // Bluetenblaetter wehen ueber die Insel
                    spawn(ParticleTypes.CHERRY_LEAVES, x + (rnd.nextDouble() - 0.5) * 3.0, y + 2.4 + rnd.nextDouble(),
                            z + (rnd.nextDouble() - 0.5) * 3.0, 0.02, -0.01, 0.01);
                }
                break;
            case "highfive":
            case "fistbump":
                if (t == 14 || t == 15) {
                    if (emotePartner != null && emotePart() != null) {
                        for (int k2 = 0; k2 < 8; k2++) {
                            spawn(ParticleTypes.CRIT, mx(p), y + 1.5, mz(p), (rnd.nextDouble() - 0.5) * 0.4,
                                    rnd.nextDouble() * 0.3, (rnd.nextDouble() - 0.5) * 0.4);
                        }
                    }
                    if (t == 14) sound(SoundEvents.AMETHYST_BLOCK_CHIME, 1.7f);
                }
                break;
            case "hug":
                if (t % 6 == 0) {
                    spawn(ParticleTypes.HEART, mx(p), y + 1.9, mz(p), 0, 0.04, 0);
                }
                break;
            case "duodance":
                if (t % 3 == 0) {
                    double a = t * 0.3;
                    spawn(ParticleTypes.NOTE, mx(p) + Math.cos(a) * 0.9, y + (t % 30) / 30.0 * 2.0,
                            mz(p) + Math.sin(a) * 0.9, rnd.nextDouble(), 0, 0);
                }
                break;
            default:
                if (t < 10) {
                    for (int k = 0; k < 6; k++) {
                        spawn(ParticleTypes.ELECTRIC_SPARK, x + (rnd.nextDouble() - 0.5), y + rnd.nextDouble() * h,
                                z + (rnd.nextDouble() - 0.5), (rnd.nextDouble() - 0.5) * 0.4,
                                (rnd.nextDouble() - 0.5) * 0.4, (rnd.nextDouble() - 0.5) * 0.4);
                    }
                }
                if (t > 20) endEmote();
                break;
        }
    }

    // ----------------------------------------------------------------- Speichern
    @Override
    public String saveData() {
        return String.join(",", equipped);
    }

    @Override
    public void loadData(String data) {
        equipped.clear();
        // Altes Format ("Muenzen|Effekt|Besitz") wird mitgelesen
        String list = data.contains("|") ? data.split("\\|", -1)[1] : data;
        for (String id : list.split(",")) {
            Item it = find(id.trim());
            if (it != null && it.type != Type.EMOTE) equipped.add(it.id);
        }
    }
}
