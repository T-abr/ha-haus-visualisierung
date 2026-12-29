// Erfundenes Beispielhaus fürs Hauspaket (echte Hausbilder und Grundrisse gehören nicht ins öffentliche Repository).
const raum = (id, name, x, y, w, h) => ({ id, name, x: x + w / 2, y: y + h / 2, flaechen: [[[x, y], [x + w, y], [x + w, y + h], [x, y + h]]],
  licht: { bilder: { abend: `licht-${id}.png` }, x, y, w, h } });
const aussenraum = (id, name, x, y) => ({ id, name, x, y, flaechen: [], licht: { bilder: { abend: `licht-aussen-${id}.png` }, x: x - 60, y: y - 50, w: 120, h: 80 } });
const auto = (id, name, x, y) => ({ id, name, x, y: y + 60, ebene: { bilder: { abend: `auto-${id}.png` }, x: x - 110, y: y - 60, w: 220, h: 100 } });
// Rollo mit eigenem Bild bzw. ohne (dann zeichnet die Bühne Lamellen)
const rollo = (id, name, x, y, bild) => ({ id, name, raum: id, ecken: [[x, y], [x + 50, y + 2], [x + 50, y + 80], [x, y + 78]],
  ...(bild ? { ebene: { bilder: { abend: `rollo-${id}.png` }, x: x - 5, y: y - 5, w: 60, h: 90 } } : {}) });
// Mülltonnen nebeneinander, die erste bei x, y
const tonnen = (x, y) => ["rest", "bio", "gelb", "blau"].map((art, i) => ({ art, ebene: { bilder: { abend: `tonne-${art}.png`, tag_regen: `tonne-${art}-regen.png` }, x: x + i * 70, y, w: 50, h: 80 } }));
// Nahansicht eines Raums: Bild, Licht als Ebene, Geräte als Punkte
const nah = (id, name, punkte) => ({ w: 1280, h: 800, bilder: { tag: "nah-tag.png", abend: "nah.png" }, autos: [], punkte,
  raeume: [{ id, name, x: 560, y: 420, flaechen: [[[200, 160], [920, 160], [920, 700], [200, 700]]], licht: { bilder: { abend: "licht-nah.png" }, x: 200, y: 160, w: 720, h: 540 } }] });
export const beispielhaus = {
  format: 1, name: "Beispielhaus", stand: "2026-12-24",
  etagen: [
    { id: "eg", name: "Erdgeschoss", w: 800, h: 500, bilder: { abend: "etage.png" }, boden: "boden-eg.png",
      raeume: [raum("wohnen", "Wohnzimmer", 40, 40, 400, 240), raum("kueche", "Küche", 460, 40, 300, 240), raum("wc", "Gäste WC", 40, 300, 200, 160), raum("lager", "Abstellraum", 260, 300, 500, 160)] },
    { id: "og", name: "Obergeschoss", w: 800, h: 500, bilder: { tag: "etage-tag.png" },
      raeume: [raum("bad", "Badezimmer", 40, 40, 300, 420), raum("schlafen", "Schlafzimmer", 360, 40, 400, 420)] },
  ],
  aussen: {
    wand: { w: 1280, h: 800, bilder: { tag: "haus-tag.png", abend: "haus.png", nacht: "haus-nacht.png", morgen: "haus-morgen.png", tag_bedeckt: "haus-tag-bedeckt.png", tag_regen: "haus-tag-regen.png", nacht_schnee: "haus-nacht-schnee.png" },
      raeume: [aussenraum("wohnen", "Wohnzimmer", 520, 420), aussenraum("kueche", "Küche", 760, 420), aussenraum("schlafen", "Schlafzimmer", 640, 270)],
      autos: [auto("auto1", "Kombi", 520, 600), auto("auto2", "Stadtauto", 820, 600)], rollos: [rollo("wohnen", "Wohnzimmer", 460, 420, true), rollo("schlafen", "Schlafzimmer", 600, 240, false), rollo("kueche", "Küche", 760, 420, true)], punkte: [{ art: "pv", name: "Dach", x: 900, y: 160 }], tonnen: tonnen(460, 600) },
    energie: { w: 1280, h: 800, bilder: { abend: "haus-energie.png" }, raeume: [], autos: [auto("auto1", "Kombi", 520, 600)],
      punkte: [{ art: "pv", name: "Dach", x: 800, y: 160 }, { art: "pv", name: "Garten", x: 1000, y: 400 }, { art: "akku", name: "Akku", x: 440, y: 480 }, { art: "haus", name: "Haus", x: 640, y: 400 },
        { art: "wallbox", name: "Wallbox", x: 780, y: 520 }, { art: "speicher", name: "Speicher", x: 480, y: 260 }] },
    sicherheit: { w: 1280, h: 800, bilder: { abend: "haus-sicherheit.png" }, raeume: [], autos: [],
      punkte: [{ art: "fenster", name: "Schlafzimmer", raum: "schlafen", x: 640, y: 270 }, { art: "fenster", name: "", x: 900, y: 300 }, { art: "tuer", name: "Terrasse", raum: "wohnen", x: 520, y: 420 }, { art: "tuer", name: "Haustür", x: 760, y: 460 },
        { art: "tor", name: "Garagentor", x: 880, y: 480 }, { art: "fenster", name: "Nirgendwo", x: 900, y: 300 }, { art: "kamera", name: "Einfahrt", x: 960, y: 260, blick: [[960, 260], [760, 700], [1100, 700]] }] },
    handy: { w: 390, h: 520, bilder: { abend: "haus-handy.png" }, raeume: [], autos: [], rollos: [rollo("wohnen", "Wohnzimmer", 150, 280, true)], tonnen: tonnen(40, 380), punkte: [] },
    kalender: { w: 1280, h: 800, bilder: { tag: "haus-tag.png", abend: "haus.png", nacht: "haus-nacht.png", tag_regen: "haus-tag-regen.png" }, raeume: [], autos: [], tonnen: tonnen(460, 600), punkte: [] },
    musik: { ...nah("wohnen", "Wohnzimmer", [{ art: "lautsprecher", name: "Regal", x: 640, y: 420 }]), effekt: { bilder: { abend: "effekt.png" }, x: 440, y: 320, w: 400, h: 200 } },
    listen: nah("kueche", "Küche", [{ art: "korb", name: "Einkauf", x: 560, y: 480 }]),
    pflege: nah("lager", "Abstellraum", [{ art: "heizung", name: "Heizung", x: 420, y: 380 }, { art: "speicher", name: "Speicher", x: 600, y: 340 }, { art: "lueftung", name: "Lüftung", x: 760, y: 300 }, { art: "akku", name: "Hausakku", x: 520, y: 560 }]),
  },
  nah: { wohnen: nah("wohnen", "Wohnzimmer", [{ art: "lautsprecher", name: "Regal", x: 640, y: 420 }]) },
};
const svg = (w, h, inhalt) => `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${w} ${h}" width="${w}" height="${h}">${inhalt}</svg>`;
export function beispielbild(name) {
  const r = beispielhaus.etagen.flatMap((e) => e.raeume).find((x) => name === `licht-${x.id}.png`);
  if (r) return svg(r.licht.w, r.licht.h, '<rect width="100%" height="100%" fill="#a06a20"/>');
  // sichtbarer Boden: die Räume ohne ein Möbelstück im Wohnzimmer
  if (name === "boden-eg.png") return svg(800, 500, '<path fill="#fff" fill-rule="evenodd" d="M40 40H440V280H40ZM100 120H200V200H100ZM460 40H760V280H460ZM40 300H240V460H40ZM260 300H760V460H260Z"/>');
  if (name.startsWith("licht-aussen")) return svg(120, 80, '<rect width="120" height="80" fill="#c08a30"/>');
  if (name.startsWith("rollo-")) return svg(60, 90, '<path d="M5 5L55 7V85L5 83Z" fill="#9aa1a8"/>');
  if (name === "licht-nah.png") return svg(720, 540, '<rect width="720" height="540" fill="#8a5a1c"/>');
  if (name === "effekt.png") return svg(400, 200, '<ellipse cx="200" cy="100" rx="180" ry="80" fill="none" stroke="#c9a8ff" stroke-width="8"/>');
  if (name.startsWith("nah")) return svg(1280, 800, `<rect x="200" y="160" width="720" height="540" rx="20" fill="${name.includes("tag") ? "#efe6cf" : "#8d8676"}"/><rect x="300" y="420" width="260" height="120" rx="20" fill="#5b6a86"/>`);
  if (name.startsWith("tonne-")) return svg(50, 80, '<rect x="5" y="10" width="40" height="66" rx="6" fill="#6b7280"/>');
  if (name.startsWith("auto-")) return svg(220, 100, '<rect x="5" y="30" width="210" height="50" rx="20" fill="#c9ccd6"/><rect x="50" y="5" width="110" height="40" rx="16" fill="#8f95a8"/>');
  if (name.startsWith("haus")) {
    const handy = name.includes("handy"), [w, h] = handy ? [390, 520] : [1280, 800], [himmel, wand] = name.includes("morgen") ? ["#f3c39a", "#efe0c0"] : name.includes("bedeckt") ? ["#a7afb8", "#cfc9b8"] : name.includes("regen") ? ["#828c98", "#b5b0a2"] : name.includes("schnee") ? ["#1a2138", "#4a4a5c"] : name.includes("tag") ? ["#8fb4e0", "#efe6cf"] : name.includes("nacht") ? ["#0b0d1c", "#3a3a4c"] : ["#3c4270", "#8d8676"];
    const k = handy ? 0.36 : 1, X = (v) => (v - (handy ? 100 : 0)) * k, Y = (v) => v * k + (handy ? 120 : 0);
    return svg(w, h, `<rect width="${w}" height="${h}" fill="${himmel}"/><rect y="${Y(560)}" width="${w}" height="${h}" fill="#23263c"/><rect x="${X(420)}" y="${Y(230)}" width="${560 * k}" height="${330 * k}" fill="${wand}"/><path d="M${X(380)} ${Y(230)}L${X(700)} ${Y(90)}L${X(1020)} ${Y(230)}Z" fill="#2b2d3f"/>`);
  }
  return svg(800, 500, '<rect width="800" height="500" rx="16" fill="#e8e4da"/><path d="M450 40V280M40 290H760M250 300V460" stroke="#8a8578" stroke-width="12"/>');
}
