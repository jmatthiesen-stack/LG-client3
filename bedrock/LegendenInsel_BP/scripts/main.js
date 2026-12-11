// Legenden Insel - Add-on fuer Minecraft Bedrock (legendeninsel.net)
// Bedienung: Kompass ODER Holzstock in der Hand + Rechtsklick -> Legenden-Menue.
// Enthalten: Mod-Menue (Anzeige-Module), Freunde, Spielerliste (Tab), Nametags, Kosmetik (Effekte + Emotes).
import { world, system } from "@minecraft/server";
import { ActionFormData, ModalFormData, MessageFormData } from "@minecraft/server-ui";

const NAME = "Legenden Insel";
const AFK_TICKS = 60 * 20;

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
  { id: "afk", name: "Schlafen (AFK)", ticks: 60, run: (p, t) => { if (t % 8 === 0) spawn(p, P.cloud, 0.3, 2.1 + (t % 40) / 40, 0.3); } },
];

const running = new Map();
let tick = 0;

// ---------------------------------------------------------------- Mod-Menue: Anzeige-Module
const MODULES = [
  { id: "coords", name: "Koordinaten", def: true, text: (p) => `XYZ ${Math.floor(p.location.x)} ${Math.floor(p.location.y)} ${Math.floor(p.location.z)}` },
  { id: "dir", name: "Blickrichtung", def: true, text: (p) => { const y = ((p.getRotation().y % 360) + 360) % 360; return ["S", "SW", "W", "NW", "N", "NO", "O", "SO"][Math.round(y / 45) % 8]; } },
  { id: "time", name: "Tageszeit", def: false, text: () => { const t = (world.getTimeOfDay() + 6000) % 24000; const h = Math.floor(t / 1000), m = Math.floor((t % 1000) / 1000 * 60); return `${String(h).padStart(2, "0")}:${String(m).padStart(2, "0")}`; } },
  { id: "speed", name: "Tempo", def: false, text: (p) => { const v = p.getVelocity(); return `${(Math.hypot(v.x, v.z) * 20).toFixed(1)} m/s`; } },
  { id: "online", name: "Spieler online", def: false, text: () => `${world.getAllPlayers().length} online` },
  { id: "server", name: "Servername", def: true, text: () => "legendeninsel.net" },
];
function modOn(p, m) { const s = getJson(p, "li_mods", {}); return s[m.id] === undefined ? m.def : !!s[m.id]; }

function showHud(player) {
  const parts = [];
  for (const m of MODULES) if (modOn(player, m)) parts.push(m.text(player));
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
  { id: "island", name: "Legenden-Insel", fmt: (n) => `§8[§6L§8] §b${n}` },
  { id: "crown", name: "Krone", fmt: (n) => `§6♛ §e§l${n} §6♛` },
  { id: "fire", name: "Feuer", fmt: (n) => `§c§l${n} §6♨` },
  { id: "star", name: "Stern", fmt: (n) => `§e✦ §f${n} §e✦` },
];
const afk = new Map();      // Spieler-ID -> Ticks ohne Bewegung
const lastPos = new Map();
function styleOf(p) { const id = getJson(p, "li_style", "island"); return STYLES.find((s) => s.id === id) || STYLES[3]; }
function updateTag(p) {
  const base = styleOf(p).fmt(p.name);
  const tag = (afk.get(p.id) || 0) >= AFK_TICKS ? base + " §7[AFK] Zzz" : base;
  if (p.nameTag !== tag) p.nameTag = tag;
}
function styleMenu(player) {
  const f = new ActionFormData().title("Nametag-Stil").body("So sehen dich andere:");
  for (const s of STYLES) f.button(s.fmt(player.name));
  f.show(player).then((res) => { if (res.canceled) return; setJson(player, "li_style", STYLES[res.selection].id); updateTag(player); });
}

// ---------------------------------------------------------------- Kosmetik
function cosmeticMenu(player) {
  const f = new ActionFormData().title("Kosmetik").body("Alles kostenlos. Effekte laufen, bis du sie ausschaltest.");
  for (const fx of EFFECTS) f.button((player.hasTag("li_" + fx.id) ? "§2[AN] §r" : "§8[AUS] §r") + fx.name, fx.icon);
  for (const em of EMOTES) f.button("§5Emote: §r" + em.name);
  f.button("Alle Effekte ausschalten");
  f.show(player).then((res) => {
    if (res.canceled) return;
    const i = res.selection;
    if (i < EFFECTS.length) { const tag = "li_" + EFFECTS[i].id; if (player.hasTag(tag)) player.removeTag(tag); else player.addTag(tag); }
    else if (i < EFFECTS.length + EMOTES.length) running.set(player.id, { emote: EMOTES[i - EFFECTS.length], t: 0 });
    else for (const fx of EFFECTS) player.removeTag("li_" + fx.id);
  });
}

// ---------------------------------------------------------------- Hauptmenue
function mainMenu(player) {
  const f = new ActionFormData().title("§6Legenden Insel").body("legendeninsel.net")
    .button("Module (Anzeige)").button("Freunde").button("Spielerliste (Tab)").button("Nametag-Stil").button("Kosmetik & Emotes");
  f.show(player).then((res) => {
    if (res.canceled) return;
    [modMenu, friendsMenu, tabMenu, styleMenu, cosmeticMenu][res.selection](player);
  });
}
world.afterEvents.itemUse.subscribe((ev) => {
  const t = ev.itemStack && ev.itemStack.typeId;
  if (t === "minecraft:compass" || t === "minecraft:stick") mainMenu(ev.source);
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
    if ((afk.get(player.id) || 0) >= AFK_TICKS && tick % 8 === 0) spawn(player, P.cloud, 0.3, 2.1 + (tick % 40) / 40, 0.3);
    if (tick % 20 === 0) updateTag(player);
    if (tick % 10 === 0) showHud(player);
  }
}, 2);
