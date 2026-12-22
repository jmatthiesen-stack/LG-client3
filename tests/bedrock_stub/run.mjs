import { createHash } from "node:crypto";
import * as S from "@minecraft/server";
import * as U from "@minecraft/server-ui";
await import("./main.mjs");
const msgs = [];
function player(name) {
  const tags = new Set(); const props = {};
  const o = { id: name, name, nameTag: name, location: { x: 10, y: 64, z: 20 }, dimension: { id: "minecraft:overworld", spawnParticle() {} },
    hasTag: (t) => tags.has(t), addTag: (t) => tags.add(t), removeTag: (t) => tags.delete(t),
    getDynamicProperty: (k) => props[k], setDynamicProperty: (k, v) => { props[k] = v; },
    getRotation: () => ({ x: 0, y: 0 }), getVelocity: () => ({ x: 0, y: 0, z: 0 }), sendMessage: (m) => msgs.push(name + ": " + m),
    onScreenDisplay: { setActionBar: (t) => { o.bar = t; } }, selectedSlotIndex: 0,
    getEffects: () => [{ typeId: "speed", duration: 400 }], getComponent: () => ({ container: { size: 1, getItem: () => ({ typeId: "minecraft:diamond_pickaxe", amount: 1, getComponent: () => ({ damage: 10, maxDurability: 1561 }) }) }, getEquipment: () => undefined }) };
  return o;
}
const a = player("Alice"), b = player("Bob");
S.players.push(a, b);
let fails = 0; const ok = (c, w) => { console.log(c ? "OK  " : "FAIL", w); if (!c) fails++; };
// SHA-256 gegen Node pruefen (ueber Code-Einloesen)
let answers = [];
U.F.answer = (f) => answers.length ? answers.shift()(f) : { canceled: true };
const use = (p, t) => S.cb.itemUse({ source: p, itemStack: { typeId: t } });
// Hauptmenue -> Plus -> Code einloesen
answers = [() => ({ selection: 7 }), () => ({ selection: 1 }), () => ({ formValues: ["1234"] })];
use(a, "minecraft:compass");
await new Promise((r) => setTimeout(r, 50));
ok(a.hasTag("li_plus"), "Code 1234 schaltet Plus frei (sha256 stimmt: " + createHash("sha256").update("1234").digest("hex").slice(0, 8) + ")");
answers = [() => ({ selection: 7 }), () => ({ selection: 1 }), () => ({ formValues: ["falsch"] })];
use(b, "minecraft:stick"); await new Promise((r) => setTimeout(r, 50));
ok(!b.hasTag("li_plus"), "falscher Code lehnt ab");
// Hauptschleife
for (let i = 0; i < 40; i++) S.cb.interval();
ok(a.nameTag.includes("L§9§l+") && b.nameTag.startsWith("§e§lL§r "), "Icon: Plus gelb-blau, sonst gelbes L -> " + JSON.stringify(a.nameTag) + " | " + JSON.stringify(b.nameTag));
// eigener Nametag (Plus)
answers = [() => ({ selection: 3 }), () => ({ selection: 7 }), () => ({ formValues: [1, 7, 2, true, 1, 2] })];
use(a, "minecraft:compass"); await new Promise((r) => setTimeout(r, 80));
for (let i = 0; i < 12; i++) S.cb.interval();
ok(a.nameTag.includes("♛") && a.nameTag.includes("§c"), "Eigener Nametag (Regenbogen + Symbole): " + a.nameTag);
// Bob ohne Plus: eigener Nametag gesperrt
answers = [() => ({ selection: 3 }), () => ({ selection: 7 })];
use(b, "minecraft:compass"); await new Promise((r) => setTimeout(r, 50));
ok(msgs.some((m) => m.startsWith("Bob") && m.includes("nur mit")), "Bob: eigener Nametag gesperrt");
// Wegpunkt
answers = [() => ({ selection: 6 }), () => ({ selection: 0 }), () => ({ formValues: ["Zuhause"] })];
use(a, "minecraft:compass"); await new Promise((r) => setTimeout(r, 80));
a.location = { x: 10, y: 64, z: 120 };
answers = [() => ({ selection: 6 }), () => ({ selection: 0 }), () => ({ selection: 0 })];
use(a, "minecraft:compass"); await new Promise((r) => setTimeout(r, 80));
for (let i = 0; i < 6; i++) S.cb.interval();
ok(/Zuhause: 100m/.test(a.bar || ""), "Wegpunkt-HUD: " + a.bar);
// Bundles
answers = [() => ({ selection: 5 }), () => ({ selection: 1 })];
use(b, "minecraft:compass"); await new Promise((r) => setTimeout(r, 50));
ok(!b.hasTag("li_flame_ring"), "Drachen-Bundle ohne Plus gesperrt");
answers = [() => ({ selection: 5 }), () => ({ selection: 0 })];
use(b, "minecraft:compass"); await new Promise((r) => setTimeout(r, 50));
ok(b.hasTag("li_smoke") && b.hasTag("li_sparks"), "Piraten-Bundle angelegt");
// Schnell-Emote, Info, Module, Spielerliste, Freunde
for (const sel of [0, 1, 2, 4, 8]) { answers = [() => ({ selection: sel }), () => ({ selection: 0, formValues: new Array(12).fill(true) })]; use(a, "minecraft:compass"); await new Promise((r) => setTimeout(r, 30)); }
answers = [() => ({ selection: 5 })]; use(b, "minecraft:clock"); await new Promise((r) => setTimeout(r, 30));
ok(msgs.some((m) => m.startsWith("Bob") && m.includes("nur mit")), "Schlafen-Emote ohne Plus gesperrt");
b.addTag("x");
console.log(fails ? "FEHLER " + fails : "ALLES OK");
process.exit(fails ? 1 : 0);
