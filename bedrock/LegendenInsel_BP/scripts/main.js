// Legenden Insel - Add-on fuer Minecraft Bedrock (legendeninsel.net)
// Bedienung: Kompass ODER Holzstock in der Hand + Rechtsklick -> Legenden-Menue; Uhr = Schnell-Emotes.
// Enthalten: Mod-Menue (Anzeige-Module), Freunde, Spielerliste (Tab), Nametags, Kosmetik (Effekte + Emotes),
// Shop-Bundles, Wegpunkte, Info und Legenden Insel Plus (eigener Nametag, Plus-Icon, AFK-Emote).
import { world, system } from "@minecraft/server";
import { ActionFormData, ModalFormData, MessageFormData } from "@minecraft/server-ui";

const NAME = "Legenden Insel";
const AFK_TICKS = 60 * 20;
const SERVER = "legendeninsel.net";
const DISCORD = "https://discord.gg/legendeninsel";
// SHA-256 des Plus-Codes (wird von tools/set_plus_code.py gesetzt, wie im Java-Client).
const CODE_HASH = "03ac674216f3e15c761ee1a5e255f067953623c8b388b4459e13f978d7c846f4";

// ---------------------------------------------------------------- SHA-256 (klein, ohne Bibliothek)
function sha256(str) {
  const bytes = [];
  for (const ch of unescape(encodeURIComponent(str))) bytes.push(ch.charCodeAt(0));
  const primes = [];
  for (let n = 2; primes.length < 64; n++) if (primes.every((p) => n % p)) primes.push(n);
  const frac = (x) => ((x - Math.floor(x)) * 4294967296) | 0;
  const K = primes.map((p) => frac(Math.cbrt(p)));
  const H = primes.slice(0, 8).map((p) => frac(Math.sqrt(p)));
  const len = bytes.length;
  bytes.push(0x80);
  while (bytes.length % 64 !== 56) bytes.push(0);
  const bits = len * 8;
  for (let i = 7; i >= 0; i--) bytes.push(i >= 4 ? 0 : (bits >>> (i * 8)) & 255);
  const rotr = (x, n) => (x >>> n) | (x << (32 - n));
  for (let o = 0; o < bytes.length; o += 64) {
    const w = [];
    for (let i = 0; i < 16; i++) w[i] = (bytes[o + i * 4] << 24) | (bytes[o + i * 4 + 1] << 16) | (bytes[o + i * 4 + 2] << 8) | bytes[o + i * 4 + 3];
    for (let i = 16; i < 64; i++) {
      const s0 = rotr(w[i - 15], 7) ^ rotr(w[i - 15], 18) ^ (w[i - 15] >>> 3);
      const s1 = rotr(w[i - 2], 17) ^ rotr(w[i - 2], 19) ^ (w[i - 2] >>> 10);
      w[i] = (w[i - 16] + s0 + w[i - 7] + s1) | 0;
    }
    let [a, b, c, d, e, f, g, h] = H;
    for (let i = 0; i < 64; i++) {
      const t1 = (h + (rotr(e, 6) ^ rotr(e, 11) ^ rotr(e, 25)) + ((e & f) ^ (~e & g)) + K[i] + w[i]) | 0;
      const t2 = ((rotr(a, 2) ^ rotr(a, 13) ^ rotr(a, 22)) + ((a & b) ^ (a & c) ^ (b & c))) | 0;
      h = g; g = f; f = e; e = (d + t1) | 0; d = c; c = b; b = a; a = (t1 + t2) | 0;
    }
    H[0] = (H[0] + a) | 0; H[1] = (H[1] + b) | 0; H[2] = (H[2] + c) | 0; H[3] = (H[3] + d) | 0;
    H[4] = (H[4] + e) | 0; H[5] = (H[5] + f) | 0; H[6] = (H[6] + g) | 0; H[7] = (H[7] + h) | 0;
  }
  return H.map((x) => (x >>> 0).toString(16).padStart(8, "0")).join("");
}

// ---------------------------------------------------------------- Speicher
function getJson(player, key, def) {
  try {
    const v = player.getDynamicProperty(key);
    return typeof v === "string" ? JSON.parse(v) : def;
  } catch (e) { return def; }
}
function setJson(player, key, val) {
  try { player.setDynamicProperty(key, JSON.stringify(val)); } catch (e) { /* ignorieren */ }
}

// ---------------------------------------------------------------- Partikel
const P = {
  flame: "minecraft:basic_flame_particle", heart: "minecraft:heart_particle", happy: "minecraft:villager_happy",
  rod: "minecraft:endrod", note: "minecraft:note_particle", totem: "minecraft:totem_particle",
  smoke: "minecraft:basic_smoke_particle", crit: "minecraft:critical_hit_emitter", portal: "minecraft:portal_directional",
  water: "minecraft:water_splash_particle", cloud: "minecraft:evaporation_elephant_toothpaste_vapor_particle",
};
function spawn(player, id, dx, dy, dz) {
  try {
    const l = player.location;
    player.dimension.spawnParticle(id, { x: l.x + dx, y: l.y + dy, z: l.z + dz });
  } catch (e) { /* Partikel nicht verfuegbar */ }
}
const R = () => (Math.random() - 0.5);

const EFFECTS = [
  { id: "flame_ring", name: "Flammenring", icon: "textures/items/blaze_powder", run: (p, t) => { for (let k = 0; k < 4; k++) { const a = t * 0.25 + k * Math.PI / 2; spawn(p, P.flame, Math.cos(a) * 0.8, 0.1, Math.sin(a) * 0.8); } } },
  { id: "halo", name: "Heiligenschein", icon: "textures/items/gold_nugget", run: (p, t) => { for (let k = 0; k < 4; k++) { const a = t * 0.15 + k * Math.PI / 2; spawn(p, P.rod, Math.cos(a) * 0.35, 2.0, Math.sin(a) * 0.35); } } },
  { id: "hearts", name: "Herzchen", icon: "textures/items/apple_golden", run: (p, t) => { if (t % 6 === 0) spawn(p, P.heart, R() * 1.2, Math.random() * 1.8 + 0.3, R() * 1.2); } },
  { id: "helix", name: "Doppelhelix", icon: "textures/items/nautilus_shell", run: (p, t) => { for (let s = 0; s < 2; s++) { const a = t * 0.3 + s * Math.PI; spawn(p, P.totem, Math.cos(a) * 0.6, ((t % 30) / 30) * 2.0, Math.sin(a) * 0.6); } } },
  { id: "notes", name: "Notenwolke", icon: "textures/items/record_cat", run: (p, t) => { if (t % 5 === 0) spawn(p, P.note, R(), 2.2, R()); } },
  { id: "crown", name: "Krone", icon: "textures/items/gold_ingot", run: (p, t) => { if (t % 3 === 0) for (let k = 0; k < 5; k++) { const a = k * Math.PI * 2 / 5 + t * 0.02; spawn(p, P.rod, Math.cos(a) * 0.3, 2.05, Math.sin(a) * 0.3); } } },
  { id: "storm", name: "Gewitterwolke", icon: "textures/items/bucket_water", run: (p, t) => { spawn(p, P.cloud, R() * 0.6, 2.6, R() * 0.6); if (t % 4 === 0) spawn(p, P.water, R() * 0.5, 2.3, R() * 0.5); } },
  { id: "portal", name: "Portalwirbel", icon: "textures/items/ender_pearl", run: (p, t) => { for (let s = 0; s < 3; s++) { const a = t * 0.2 + s * 2.09; spawn(p, P.portal, Math.cos(a) * 0.9, 0.3 + (t % 40) / 40 * 1.6, Math.sin(a) * 0.9); } } },
  { id: "sparks", name: "Funkenregen", icon: "textures/items/flint_and_steel", run: (p, t) => { if (t % 2 === 0) spawn(p, P.crit, R() * 1.0, 1.0 + Math.random(), R() * 1.0); } },
  { id: "smoke", name: "Rauchschweif", icon: "textures/items/coal", run: (p, t) => { if (t % 2 === 0) spawn(p, P.smoke, R() * 0.3, 0.2, R() * 0.3); } },
  { id: "wings", name: "Funkelfluegel", icon: "textures/items/feather", run: (p, t) => { for (let k = 0; k < 4; k++) { const y = 0.9 + k * 0.28; const w = 0.5 + k * 0.22; const yaw = p.getRotation().y * Math.PI / 180; const bx = Math.cos(yaw) * w, bz = Math.sin(yaw) * w; const back = 0.35; const fx = -Math.sin(yaw) * -back, fz = Math.cos(yaw) * -back; spawn(p, P.rod, bx + fx, y, bz + fz); spawn(p, P.rod, -bx + fx, y, -bz + fz); } } },
  { id: "island", name: "Inselfunke", icon: "textures/items/emerald", run: (p, t) => { const a = t * 0.12; spawn(p, P.happy, Math.cos(a) * 0.9, 1.0 + Math.sin(a * 2) * 0.4, Math.sin(a) * 0.9); } },
];

const EMOTES = [
  { id: "wave", name: "Winken", ticks: 40, run: (p, t) => spawn(p, P.happy, 0.6 + Math.sin(t * 0.6) * 0.25, 2.0, 0) },
  { id: "love", name: "Liebe", ticks: 50, run: (p) => { for (let k = 0; k < 2; k++) spawn(p, P.heart, R() * 1.6, Math.random() * 1.8 + 0.4, R() * 1.6); } },
  { id: "party", name: "Feier", ticks: 24, run: (p) => { for (let k = 0; k < 6; k++) spawn(p, P.totem, R() * 1.5, 1.8 + Math.random(), R() * 1.5); } },
  { id: "dance", name: "Tanz", ticks: 70, run: (p, t) => { for (let s = 0; s < 2; s++) { const a = t * 0.35 + s * Math.PI; spawn(p, P.note, Math.cos(a) * 0.9, (t % 30) / 30 * 2.2, Math.sin(a) * 0.9); } } },
  { id: "gg", name: "GG", ticks: 30, run: (p, t) => { spawn(p, P.rod, 0, 2.2 + (t % 20) / 20, 0); spawn(p, P.crit, R() * 0.6, 2.2, R() * 0.6); } },
  { id: "afk", name: "Schlafen (AFK)", plus: true, ticks: 60, run: (p, t) => { if (t % 8 === 0) spawn(p, P.cloud, 0.3, 2.1 + (t % 40) / 40, 0.3); } },
];

const running = new Map();
let tick = 0;

// ---------------------------------------------------------------- Legenden Insel Plus
// Plus hat, wer das Tag "li_plus" traegt: per Code eingeloest oder vom Server-Team vergeben (/tag Name add li_plus).
function isPlus(p) { return p.hasTag("li_plus"); }
function lockedMsg(player) {
  player.sendMessage("§6[Plus] §fDas gibt es nur mit §eLegenden Insel Plus§f. Oeffne Menue > Legenden Plus und loese einen Code ein.");
}
function plusMenu(player) {
  const on = isPlus(player);
  const f = new ActionFormData().title("§e§lLEGENDEN INSEL §9§lPLUS")
    .body((on ? "§a§lPLUS AKTIV§r\n\n" : "§7Plus: nicht aktiv§r\n\n")
      + "§e● §fEigener Nametag (Farben, Verlauf, Symbole)\n"
      + "§e● §fPlus-Icon §e§lL§9§l+§r§f neben deinem Namen (sonst nur §e§lL§r§f)\n"
      + "§e● §fEigenes AFK-Emote (Schlafwolken)\n"
      + "§e● §fDrachen- und Magier-Bundle\n\n"
      + "§7Alles andere im Add-on bleibt kostenlos.");
  f.button(on ? "Nametag-Editor" : "§8Nametag-Editor (Plus)");
  f.button(on ? "Plus ist schon aktiv" : "Creator-Code einloesen");
  f.show(player).then((res) => {
    if (res.canceled) return;
    if (res.selection === 0) { if (on) customTagMenu(player); else lockedMsg(player); }
    else if (!on) redeemMenu(player);
  });
}
function redeemMenu(player) {
  new ModalFormData().title("Creator-Code").textField("Code", "z. B. 1234")
    .show(player).then((res) => {
      if (res.canceled) return;
      const code = String(res.formValues[0] || "").trim();
      if (code && sha256(code) === CODE_HASH) {
        player.addTag("li_plus");
        player.sendMessage("§6[Plus] §aCode angenommen - Legenden Insel Plus ist jetzt aktiv!");
      } else {
        player.sendMessage("§c[Plus] Dieser Code ist ungueltig.");
      }
    });
}

// ---------------------------------------------------------------- Mod-Menue: Anzeige-Module
const MODULES = [
  { id: "coords", name: "Koordinaten", def: true, text: (p) => `XYZ ${Math.floor(p.location.x)} ${Math.floor(p.location.y)} ${Math.floor(p.location.z)}` },
  { id: "dir", name: "Blickrichtung", def: true, text: (p) => { const y = ((p.getRotation().y % 360) + 360) % 360; return ["S", "SW", "W", "NW", "N", "NO", "O", "SO"][Math.round(y / 45) % 8]; } },
  { id: "time", name: "Tageszeit", def: false, text: () => { const t = (world.getTimeOfDay() + 6000) % 24000; const h = Math.floor(t / 1000), m = Math.floor((t % 1000) / 1000 * 60); return `${String(h).padStart(2, "0")}:${String(m).padStart(2, "0")}`; } },
  { id: "speed", name: "Tempo", def: false, text: (p) => { const v = p.getVelocity(); return `${(Math.hypot(v.x, v.z) * 20).toFixed(1)} m/s`; } },
  { id: "online", name: "Spieler online", def: false, text: () => `${world.getAllPlayers().length} online` },
  { id: "server", name: "Servername", def: true, text: () => SERVER },
  { id: "dura", name: "Haltbarkeit (Hand)", def: false, text: (p) => durabilityText(p) },
  { id: "count", name: "Item-Anzahl (Hand)", def: false, text: (p) => itemCountText(p) },
  { id: "effects", name: "Traenke und Effekte", def: false, text: (p) => effectsText(p) },
  { id: "waypoint", name: "Wegpunkt-Pfeil", def: true, text: (p) => waypointText(p) },
];

function heldItem(p) {
  try {
    const inv = p.getComponent("minecraft:inventory");
    return inv && inv.container ? inv.container.getItem(p.selectedSlotIndex) : undefined;
  } catch (e) { return undefined; }
}
function durabilityText(p) {
  const it = heldItem(p);
  if (!it) return "";
  try {
    const d = it.getComponent("minecraft:durability");
    if (!d) return "";
    const left = d.maxDurability - d.damage;
    return `${left}/${d.maxDurability}`;
  } catch (e) { return ""; }
}
function itemCountText(p) {
  const it = heldItem(p);
  if (!it) return "";
  try {
    const c = p.getComponent("minecraft:inventory").container;
    let n = 0;
    for (let i = 0; i < c.size; i++) { const x = c.getItem(i); if (x && x.typeId === it.typeId) n += x.amount; }
    return `${n}x ${it.typeId.replace("minecraft:", "")}`;
  } catch (e) { return ""; }
}
function effectsText(p) {
  try {
    return p.getEffects().slice(0, 3).map((e) => `${e.typeId} ${Math.ceil(e.duration / 20)}s`).join(" ");
  } catch (e) { return ""; }
}
function modOn(p, m) { const s = getJson(p, "li_mods", {}); return s[m.id] === undefined ? m.def : !!s[m.id]; }

function showHud(player) {
  const parts = [];
  for (const m of MODULES) if (modOn(player, m)) { const t = m.text(player); if (t) parts.push(t); }
  if (!parts.length) return;
  try { player.onScreenDisplay.setActionBar("§6" + parts.join(" §8| §b")); } catch (e) { /* ignorieren */ }
}

function modMenu(player) {
  const form = new ModalFormData().title(NAME + " - Module");
  for (const m of MODULES) form.toggle(m.name, modOn(player, m));
  form.show(player).then((res) => {
    if (res.canceled) return;
    const s = {};
    MODULES.forEach((m, i) => { s[m.id] = !!res.formValues[i]; });
    setJson(player, "li_mods", s);
  });
}

// ---------------------------------------------------------------- Freunde
function friends(p) { return getJson(p, "li_friends", []); }
function findPlayer(name) { return world.getAllPlayers().find((x) => x.name === name); }

function friendsMenu(player) {
  const list = friends(player);
  const f = new ActionFormData().title("Freunde").body(list.length ? "Deine Freunde (gruen = online):" : "Du hast noch keine Freunde. Fuege Spieler hinzu!");
  for (const n of list) f.button((findPlayer(n) ? "§2● §r" : "§8● §r") + n);
  f.button("§l+ Freund hinzufuegen");
  f.show(player).then((res) => {
    if (res.canceled) return;
    if (res.selection < list.length) friendDetail(player, list[res.selection]);
    else addFriendMenu(player);
  });
}
function friendDetail(player, name) {
  const on = findPlayer(name);
  const f = new ActionFormData().title(name).body(on ? "Ist gerade online." : "Ist gerade offline.");
  f.button("Nachricht schicken");
  f.button("Freund entfernen");
  f.show(player).then((res) => {
    if (res.canceled) return;
    if (res.selection === 0) {
      const m = new ModalFormData().title("Nachricht an " + name).textField("Text", "Hallo!");
      m.show(player).then((r) => {
        if (r.canceled) return;
        const t = findPlayer(name);
        if (t) { t.sendMessage(`§6[Freund] §b${player.name}§r: ${r.formValues[0]}`); player.sendMessage("§aGesendet."); }
        else player.sendMessage("§c" + name + " ist offline.");
      });
    } else {
      setJson(player, "li_friends", friends(player).filter((x) => x !== name));
      player.sendMessage("§e" + name + " ist kein Freund mehr.");
    }
  });
}
function addFriendMenu(player) {
  const mine = friends(player);
  const cand = world.getAllPlayers().filter((x) => x.id !== player.id && !mine.includes(x.name));
  if (!cand.length) { player.sendMessage("§cKein weiterer Spieler online, den du hinzufuegen kannst."); return; }
  const f = new ActionFormData().title("Freund hinzufuegen");
  for (const c of cand) f.button(c.name);
  f.show(player).then((res) => {
    if (res.canceled) return;
    const t = cand[res.selection];
    mine.push(t.name);
    setJson(player, "li_friends", mine);
    player.sendMessage("§a" + t.name + " ist jetzt dein Freund.");
    t.sendMessage("§6" + player.name + " hat dich als Freund hinzugefuegt. Oeffne Menue > Freunde, um zurueckzufreunden.");
  });
}
world.afterEvents.playerSpawn.subscribe((ev) => {
  if (!ev.initialSpawn) return;
  const joined = ev.player;
  for (const p of world.getAllPlayers()) {
    if (p.id !== joined.id && friends(p).includes(joined.name)) p.sendMessage("§6[Freunde] §b" + joined.name + "§r ist online!");
  }
});

// ---------------------------------------------------------------- Spielerliste ("Tab")
function tabMenu(player) {
  const mine = friends(player);
  const all = world.getAllPlayers();
  const lines = all.map((p) => `${mine.includes(p.name) ? "§6★ " : "§f"}${p.name}${afk.get(p.id) >= AFK_TICKS ? " §7[AFK]" : ""}§r  §8${p.dimension.id.replace("minecraft:", "")}`);
  new MessageFormData().title(`${NAME} - ${all.length} online`).body(lines.join("\n")).button1("Freunde").button2("Schliessen")
    .show(player).then((res) => { if (!res.canceled && res.selection === 0) friendsMenu(player); });
}

// ---------------------------------------------------------------- Nametags
const STYLES = [
  { id: "plain", name: "Schlicht", fmt: (n) => n },
  { id: "gold", name: "Gold", fmt: (n) => `§6§l${n}` },
  { id: "aqua", name: "Tuerkis", fmt: (n) => `§b${n}` },
  { id: "island", name: "Legenden-Insel", fmt: (n) => `§b§l${n}` },
  { id: "crown", name: "Krone", fmt: (n) => `§6♛ §e§l${n} §6♛` },
  { id: "fire", name: "Feuer", fmt: (n) => `§c§l${n} §6♨` },
  { id: "star", name: "Stern", fmt: (n) => `§e✦ §f${n} §e✦` },
];
const afk = new Map();      // Spieler-ID -> Ticks ohne Bewegung
const lastPos = new Map();
const MC_COLORS = [
  ["Weiss", "f"], ["Gelb", "e"], ["Gold", "6"], ["Orange-Rot", "c"], ["Rot", "4"], ["Rosa", "d"], ["Lila", "5"],
  ["Blau", "9"], ["Hellblau", "b"], ["Tuerkis", "3"], ["Gruen", "a"], ["Dunkelgruen", "2"], ["Grau", "7"],
];
const SYMBOLS = ["", "♛", "✦", "♨", "★", "●"];
const RAINBOW = ["c", "6", "e", "a", "b", "9", "d"];
function styleOf(p) { const id = getJson(p, "li_style", "island"); return STYLES.find((s) => s.id === id) || STYLES[3]; }
/** Das Legenden-Icon: gelbes L fuer alle, gelb-blaues "L+" mit Plus. */
function badge(p) { return isPlus(p) ? "§e§lL§9§l+§r " : "§e§lL§r "; }
/** Eigener Nametag (nur Plus): Farbe(n), fett, Symbole. */
function customName(p) {
  const c = getJson(p, "li_custom", { c1: 2, c2: 8, mode: 0, bold: true, pre: 0, suf: 0 });
  const col = (i) => MC_COLORS[Math.max(0, Math.min(MC_COLORS.length - 1, i))][1];
  const bold = c.bold ? "§l" : "";
  const chars = [...p.name];
  let body = "";
  if (c.mode === 1) {
    chars.forEach((ch, i) => { body += "§" + col(i < chars.length / 2 ? c.c1 : c.c2) + bold + ch; });
  } else if (c.mode === 2) {
    chars.forEach((ch, i) => { body += "§" + RAINBOW[i % RAINBOW.length] + bold + ch; });
  } else {
    body = "§" + col(c.c1) + bold + p.name;
  }
  const pre = SYMBOLS[c.pre] ? "§" + col(c.c1) + SYMBOLS[c.pre] + " " : "";
  const suf = SYMBOLS[c.suf] ? " §" + col(c.c2) + SYMBOLS[c.suf] : "";
  return pre + body + suf;
}
function updateTag(p) {
  const style = getJson(p, "li_style", "island");
  const base = style === "custom" && isPlus(p) ? customName(p) : (STYLES.find((x) => x.id === style) || STYLES[3]).fmt(p.name);
  const full = badge(p) + base + "§r";
  const tag = (afk.get(p.id) || 0) >= AFK_TICKS ? full + " §7[AFK] Zzz" : full;
  if (p.nameTag !== tag) p.nameTag = tag;
}
function customTagMenu(player) {
  const c = getJson(player, "li_custom", { c1: 2, c2: 8, mode: 0, bold: true, pre: 0, suf: 0 });
  const names = MC_COLORS.map((x) => x[0]);
  new ModalFormData().title("Eigener Nametag")
    .dropdown("Farbe 1", names, c.c1)
    .dropdown("Farbe 2", names, c.c2)
    .dropdown("Verlauf", ["Einfarbig", "Zwei Farben (Haelfte/Haelfte)", "Regenbogen"], c.mode)
    .toggle("Fett", c.bold)
    .dropdown("Symbol davor", SYMBOLS.map((x) => x || "keins"), c.pre)
    .dropdown("Symbol dahinter", SYMBOLS.map((x) => x || "keins"), c.suf)
    .show(player).then((res) => {
      if (res.canceled) return;
      const v = res.formValues;
      setJson(player, "li_custom", { c1: v[0], c2: v[1], mode: v[2], bold: !!v[3], pre: v[4], suf: v[5] });
      setJson(player, "li_style", "custom");
      updateTag(player);
      player.sendMessage("§6[Plus] §aDein eigener Nametag ist aktiv.");
    });
}
function styleMenu(player) {
  const f = new ActionFormData().title("Nametag-Stil").body("So sehen dich andere:");
  for (const s of STYLES) f.button(s.fmt(player.name));
  f.button(isPlus(player) ? "§e§lEigener Nametag (Plus) §r- bearbeiten" : "§8Eigener Nametag (nur Plus)");
  f.show(player).then((res) => {
    if (res.canceled) return;
    if (res.selection === STYLES.length) { if (isPlus(player)) customTagMenu(player); else lockedMsg(player); return; }
    setJson(player, "li_style", STYLES[res.selection].id);
    updateTag(player);
  });
}

// ---------------------------------------------------------------- Kosmetik
function cosmeticMenu(player) {
  const f = new ActionFormData().title("Kosmetik").body("Alles kostenlos. Effekte laufen, bis du sie ausschaltest.");
  for (const fx of EFFECTS) f.button((player.hasTag("li_" + fx.id) ? "§2[AN] §r" : "§8[AUS] §r") + fx.name, fx.icon);
  for (const em of EMOTES) f.button("§5Emote: §r" + (em.plus && !isPlus(player) ? "§8" + em.name + " (Plus)" : em.name));
  f.button("Alle Effekte ausschalten");
  f.show(player).then((res) => {
    if (res.canceled) return;
    const i = res.selection;
    if (i < EFFECTS.length) { const tag = "li_" + EFFECTS[i].id; if (player.hasTag(tag)) player.removeTag(tag); else player.addTag(tag); }
    else if (i < EFFECTS.length + EMOTES.length) {
      const em = EMOTES[i - EFFECTS.length];
      if (em.plus && !isPlus(player)) lockedMsg(player);
      else running.set(player.id, { emote: em, t: 0 });
    }
    else for (const fx of EFFECTS) player.removeTag("li_" + fx.id);
  });
}

// ---------------------------------------------------------------- Wegpunkte
function waypoints(p) { return getJson(p, "li_wp", []); }
function activeWp(p) { const id = getJson(p, "li_wp_active", ""); return waypoints(p).find((w) => w.id === id); }
function waypointText(p) {
  const w = activeWp(p);
  if (!w || w.dim !== p.dimension.id) return "";
  const dx = w.x - p.location.x, dz = w.z - p.location.z;
  const dist = Math.round(Math.hypot(dx, dz));
  // Blickrichtung des Spielers: yaw 0 = Sueden (+z), Minecraft-Konvention
  const yaw = p.getRotation().y * Math.PI / 180;
  const fwd = { x: -Math.sin(yaw), z: Math.cos(yaw) };
  const ang = Math.atan2(fwd.x * dz - fwd.z * dx, fwd.x * dx + fwd.z * dz) * 180 / Math.PI;   // >0 = links
  const dirs = ["vor dir", "links vorne", "links", "links hinten", "hinter dir", "rechts hinten", "rechts", "rechts vorne"];
  const idx = (Math.round(ang / 45) + 8) % 8;
  return `${w.name}: ${dist}m ${dirs[idx]}`;
}
function waypointMenu(player) {
  const list = waypoints(player);
  const act = activeWp(player);
  const f = new ActionFormData().title("Wegpunkte").body(list.length ? "Waehle einen Wegpunkt als Ziel (Pfeil im HUD):" : "Noch keine Wegpunkte.");
  for (const w of list) f.button((act && act.id === w.id ? "§2[Ziel] §r" : "") + w.name + `\n§8${Math.round(w.x)} ${Math.round(w.y)} ${Math.round(w.z)}`);
  f.button("§l+ Hier einen Wegpunkt setzen");
  if (act) f.button("Ziel abschalten");
  f.show(player).then((res) => {
    if (res.canceled) return;
    if (res.selection < list.length) waypointDetail(player, list[res.selection]);
    else if (res.selection === list.length) {
      new ModalFormData().title("Neuer Wegpunkt").textField("Name", "Zuhause").show(player).then((r) => {
        if (r.canceled) return;
        const name = String(r.formValues[0] || "").replace(/[^\w \-äöüÄÖÜß]/g, "").trim().slice(0, 20) || "Wegpunkt";
        if (list.length >= 20) { player.sendMessage("§cMaximal 20 Wegpunkte."); return; }
        const l = player.location;
        list.push({ id: String(Date.now()), name, x: l.x, y: l.y, z: l.z, dim: player.dimension.id });
        setJson(player, "li_wp", list);
        player.sendMessage("§aWegpunkt \"" + name + "\" gesetzt.");
      });
    } else setJson(player, "li_wp_active", "");
  });
}
function waypointDetail(player, w) {
  new ActionFormData().title(w.name).body(`XYZ ${Math.round(w.x)} ${Math.round(w.y)} ${Math.round(w.z)}\n${w.dim.replace("minecraft:", "")}`)
    .button("Als Ziel waehlen").button("Loeschen")
    .show(player).then((res) => {
      if (res.canceled) return;
      if (res.selection === 0) { setJson(player, "li_wp_active", w.id); player.sendMessage("§aZiel: " + w.name + ". Der Pfeil steht im HUD (Menue > Module)."); }
      else {
        setJson(player, "li_wp", waypoints(player).filter((x) => x.id !== w.id));
        if (getJson(player, "li_wp_active", "") === w.id) setJson(player, "li_wp_active", "");
      }
    });
}

// ---------------------------------------------------------------- Shop-Bundles (Effekt + Emote + Nametag in einem Rutsch)
const BUNDLES = [
  { name: "Piraten-Bundle", desc: "Rauch, Funken, Feuer-Nametag", fx: ["smoke", "sparks"], style: "fire" },
  { name: "Drachen-Bundle", desc: "Flammenring und Fluegel (Plus)", fx: ["flame_ring", "wings"], style: "fire", plus: true },
  { name: "Koenigs-Bundle", desc: "Krone und Heiligenschein", fx: ["crown", "halo"], style: "crown" },
  { name: "Himmels-Bundle", desc: "Fluegel, Heiligenschein, Wolke", fx: ["wings", "halo", "storm"], style: "aqua" },
  { name: "Ninja-Bundle", desc: "Rauchschweif und Funken", fx: ["smoke", "sparks"], style: "plain" },
  { name: "Cyber-Bundle", desc: "Portalwirbel und Doppelhelix", fx: ["portal", "helix"], style: "aqua" },
  { name: "Winter-Bundle", desc: "Notenwolke und Funken", fx: ["notes", "sparks"], style: "star" },
  { name: "Magier-Bundle", desc: "Helix, Portal und Sterne (Plus)", fx: ["helix", "portal", "island"], style: "star", plus: true },
  { name: "Blumen-Power", desc: "Herzchen und Inselfunke", fx: ["hearts", "island"], style: "gold" },
];
function bundleMenu(player) {
  const f = new ActionFormData().title("Shop - Bundles").body("Alle kostenlos (zwei brauchen Plus). Ein Klick schaltet die Effekte und den Nametag ein.");
  for (const b of BUNDLES) f.button(`${b.plus && !isPlus(player) ? "§8" : "§6"}${b.name}§r\n§8${b.desc}`);
  f.button("Alle Effekte ausschalten");
  f.show(player).then((res) => {
    if (res.canceled) return;
    for (const fx of EFFECTS) player.removeTag("li_" + fx.id);
    if (res.selection >= BUNDLES.length) return;
    const b = BUNDLES[res.selection];
    if (b.plus && !isPlus(player)) { lockedMsg(player); return; }
    for (const id of b.fx) player.addTag("li_" + id);
    setJson(player, "li_style", b.style);
    updateTag(player);
    player.sendMessage("§6[Shop] §a" + b.name + " ist angelegt.");
  });
}

// ---------------------------------------------------------------- Info
function infoMenu(player) {
  new MessageFormData().title("Legenden Insel")
    .body(`§6Server: §f${SERVER}\n§6Bedrock-Port: §f19132\n§6Discord: §f${DISCORD}\n\n`
      + "§7Dieses Add-on laeuft in deiner eigenen Bedrock-Welt. Auf dem Server legendeninsel.net (ueber Geyser) "
      + "regelt das Server-Plugin Kosmetik und Menues: tippe dort /kosmetik.")
    .button1("Schliessen").button2("Legenden Plus").show(player)
    .then((res) => { if (!res.canceled && res.selection === 1) plusMenu(player); });
}

// ---------------------------------------------------------------- Schnell-Emotes (Uhr in der Hand)
function quickEmotes(player) {
  const f = new ActionFormData().title("Emotes");
  for (const em of EMOTES) f.button(em.plus && !isPlus(player) ? "§8" + em.name + " (Plus)" : em.name);
  f.show(player).then((res) => {
    if (res.canceled) return;
    const em = EMOTES[res.selection];
    if (em.plus && !isPlus(player)) lockedMsg(player); else running.set(player.id, { emote: em, t: 0 });
  });
}

// ---------------------------------------------------------------- Hauptmenue
function mainMenu(player) {
  const f = new ActionFormData().title("§6Legenden Insel").body((isPlus(player) ? "§e§lL§9§l+§r §aPlus aktiv\n" : "§e§lL§r §7Kostenlos-Version\n") + SERVER)
    .button("Module (Anzeige)").button("Freunde").button("Spielerliste (Tab)").button("Nametag-Stil").button("Kosmetik & Emotes")
    .button("Shop - Bundles").button("Wegpunkte").button(isPlus(player) ? "§e§lLegenden Plus" : "§e§lLegenden §9§lPlus").button("Info");
  f.show(player).then((res) => {
    if (res.canceled) return;
    [modMenu, friendsMenu, tabMenu, styleMenu, cosmeticMenu, bundleMenu, waypointMenu, plusMenu, infoMenu][res.selection](player);
  });
}
world.afterEvents.itemUse.subscribe((ev) => {
  const t = ev.itemStack && ev.itemStack.typeId;
  if (t === "minecraft:compass" || t === "minecraft:stick") mainMenu(ev.source);
  else if (t === "minecraft:clock") quickEmotes(ev.source);
});

// ---------------------------------------------------------------- Haupt-Schleife
system.runInterval(() => {
  tick += 2;
  for (const player of world.getAllPlayers()) {
    for (const fx of EFFECTS) if (player.hasTag("li_" + fx.id)) fx.run(player, tick);
    const st = running.get(player.id);
    if (st) { st.emote.run(player, st.t); st.t += 2; if (st.t > st.emote.ticks) running.delete(player.id); }

    // AFK: eine Minute ohne Bewegung -> Schlaf-Emote fuer alle sichtbar
    const l = player.location, o = lastPos.get(player.id);
    const moved = !o || Math.abs(l.x - o.x) > 0.05 || Math.abs(l.y - o.y) > 0.05 || Math.abs(l.z - o.z) > 0.05;
    lastPos.set(player.id, { x: l.x, y: l.y, z: l.z });
    afk.set(player.id, moved ? 0 : (afk.get(player.id) || 0) + 2);
    if (isPlus(player) && (afk.get(player.id) || 0) >= AFK_TICKS && tick % 8 === 0) spawn(player, P.cloud, 0.3, 2.1 + (tick % 40) / 40, 0.3);
    if (tick % 20 === 0) updateTag(player);
    if (tick % 10 === 0) showHud(player);
  }
}, 2);
