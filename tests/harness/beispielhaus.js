// Erfundenes Beispielhaus fürs Hauspaket (echte Hausbilder und Grundrisse gehören nicht ins öffentliche Repository).
const raum = (id, name, x, y, w, h) => ({ id, name, x: x + w / 2, y: y + h / 2, flaechen: [[[x, y], [x + w, y], [x + w, y + h], [x, y + h]]],
  licht: { bilder: { abend: `licht-${id}.png` }, x, y, w, h } });
export const beispielhaus = {
  format: 1, name: "Beispielhaus", stand: "2026-12-24",
  etagen: [
    { id: "eg", name: "Erdgeschoss", w: 800, h: 500, bilder: { abend: "etage.png" },
      raeume: [raum("wohnen", "Wohnzimmer", 40, 40, 400, 240), raum("kueche", "Küche", 460, 40, 300, 240), raum("wc", "Gäste WC", 40, 300, 200, 160), raum("lager", "Abstellraum", 260, 300, 500, 160)] },
    { id: "og", name: "Obergeschoss", w: 800, h: 500, bilder: { tag: "etage-tag.png" },
      raeume: [raum("bad", "Badezimmer", 40, 40, 300, 420), raum("schlafen", "Schlafzimmer", 360, 40, 400, 420)] },
  ],
  aussen: { wand: { w: 1280, h: 800, bilder: { abend: "haus.png" }, raeume: [], autos: [], punkte: [] } },
};
const svg = (w, h, inhalt) => `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${w} ${h}" width="${w}" height="${h}">${inhalt}</svg>`;
export function beispielbild(name) {
  const r = beispielhaus.etagen.flatMap((e) => e.raeume).find((x) => name === `licht-${x.id}.png`);
  if (r) return svg(r.licht.w, r.licht.h, '<rect width="100%" height="100%" fill="#a06a20"/>');
  return svg(800, 500, '<rect width="800" height="500" rx="16" fill="#e8e4da"/><path d="M450 40V280M40 290H760M250 300V460" stroke="#8a8578" stroke-width="12"/>');
}
