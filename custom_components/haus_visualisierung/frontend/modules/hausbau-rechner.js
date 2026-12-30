/* Haus Visualisierung – Hausbaukasten, Lichtberechnung: rechnet ein Bild der Szene mit echter Lichtausbreitung im Browser
 * (three-gpu-pathtracer unter vendor/pathtracer, WebGL 2, läuft auch über http), entrauscht es und stimmt die Farben ab.
 * Welche Bilder gerechnet werden, steht in hausbau-bilder.js. Zwischen den Kacheln kommt der Browser zum Zug, damit der
 * Rechner bedienbar bleibt; die Kachelgröße passt sich der Grafikkarte an. */

import { FRONTEND } from "./version.js";
import { ladeDrei, T } from "./hausbau-netz.js";

const { max, min, round, sqrt } = Math;
const VERT = "varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }";
/* Hilfsbilder fürs Entrauschen: Grundfarbe, Normale, Lage */
const HILFS_V = `out vec3 vN; out vec3 vP; out vec2 vU; out vec3 vC; uniform mat3 uvT;
void main(){ vC = color; vU = (uvT * vec3(uv, 1.)).xy; vN = mat3(modelMatrix) * normal; vec4 w = modelMatrix * vec4(position, 1.); vP = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`;
const HILFS_F = `layout(location=0) out vec4 a; layout(location=1) out vec4 n; layout(location=2) out vec4 p; in vec3 vN; in vec3 vP; in vec2 vU; in vec3 vC; uniform vec3 farbe; uniform sampler2D map; uniform bool hatMap;
void main(){ vec3 c = farbe * vC; if (hatMap) c *= texture(map, vU).rgb; vec3 N = normalize(vN); if (dot(N, cameraPosition - vP) < 0.) N = -N; a = vec4(c, 1.); n = vec4(N, 1.); p = vec4(vP, 1.); }`;
/* Durch die Grundfarbe teilen, Ausreißer kappen, Rauschen aus dem Vergleich mit dem halb fertigen Bild schätzen */
const VORBEREITEN = `varying vec2 vUv; uniform sampler2D tF, tH, tA;
vec4 wert(ivec2 q){ return vec4(texelFetch(tF, q, 0).rgb / (texelFetch(tA, q, 0).rgb + .03), 1.); }
float hell(vec3 c){ return dot(c, vec3(.2126, .7152, .0722)); }
void main(){ ivec2 q = ivec2(gl_FragCoord.xy), g = textureSize(tF, 0) - 1; vec3 c = wert(q).rgb; float mx = 0., v = 0., s = 0.;
  for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) if (x != 0 || y != 0) mx = max(mx, hell(wert(clamp(q + ivec2(x, y), ivec2(0), g)).rgb));
  float l = hell(c); if (l > mx * 1.15 + .001) c *= (mx * 1.15 + .001) / l;
  for (int y = -2; y <= 2; y++) for (int x = -2; x <= 2; x++) { ivec2 r = clamp(q + ivec2(x, y), ivec2(0), g); vec3 k = texelFetch(tA, r, 0).rgb + .03; float e = hell((texelFetch(tF, r, 0).rgb - texelFetch(tH, r, 0).rgb) / k); v += min(e * e, 4. * mx * mx + .01); s += 1.; }
  gl_FragColor = vec4(c, v / s); }`;
/* Glätten, ohne über Kanten (Normale, Lage, Helligkeit) hinweg zu mischen */
const GLAETTEN = `varying vec2 vUv; uniform sampler2D tI, tN, tP; uniform int schritt; uniform float staerke; uniform vec3 kam;
float hell(vec3 c){ return dot(c, vec3(.2126, .7152, .0722)); }
void main(){ ivec2 q = ivec2(gl_FragCoord.xy), g = textureSize(tI, 0) - 1; vec4 c = texelFetch(tI, q, 0); vec4 nn = texelFetch(tN, q, 0); if (nn.a < .01) { gl_FragColor = c; return; }
  vec3 N = normalize(nn.rgb), P = texelFetch(tP, q, 0).rgb / nn.a; float l = hell(c.rgb), sl = staerke * sqrt(max(c.a, 0.)) + .015 * l + 1e-4, ab = .0025 * length(P - kam) * float(schritt) + .002;
  float k[3]; k[0] = 1.; k[1] = 2. / 3.; k[2] = 1. / 6.; vec3 s = c.rgb; float w = 1., v = c.a;
  for (int y = -2; y <= 2; y++) for (int x = -2; x <= 2; x++) { if (x == 0 && y == 0) continue; ivec2 r = q + ivec2(x, y) * schritt; if (any(lessThan(r, ivec2(0))) || any(greaterThan(r, g))) continue;
    vec4 m = texelFetch(tN, r, 0); if (m.a < .01) continue; vec4 d = texelFetch(tI, r, 0); vec3 pd = texelFetch(tP, r, 0).rgb / m.a - P;
    float e = k[abs(x)] * k[abs(y)] * pow(max(0., dot(N, normalize(m.rgb))), 48.) * exp(-abs(dot(pd, N)) / ab - abs(hell(d.rgb) - l) / sl);
    s += d.rgb * e; w += e; v += d.a * e * e; }
  gl_FragColor = vec4(s / w, v / (w * w)); }`;
/* Belichtung, Tonwerte (AgX), etwas mehr Farbe und Kontrast; `frei` = durchsichtig neben dem Modell */
const fertigF = () => `#include <common>
varying vec2 vUv; uniform sampler2D tI, tA, tN; uniform bool roh, frei; uniform float bel; uniform float toneMappingExposure;
${T.ShaderChunk.tonemapping_pars_fragment.replace(/#ifndef saturate[\s\S]*?#endif/, "").replace("uniform float toneMappingExposure;", "")}
void main(){ ivec2 q = ivec2(vUv * vec2(textureSize(tI, 0))); vec3 c = texelFetch(tI, q, 0).rgb; if (!roh) c *= texelFetch(tA, q, 0).rgb + .03; float a = 1.;
  if (frei) { a = clamp(texelFetch(tN, q, 0).a, 0., 1.); c /= max(a, .25); }
  c = AgXToneMapping(max(c, 0.) * bel); float l = dot(c, vec3(.2126, .7152, .0722)); c = mix(vec3(l), c, 1.16); c = max(c, 0.); c = mix(c, c * c * (3. - 2. * c), .3);
  c = mix(1.055 * pow(clamp(c, 0., 1.), vec3(1. / 2.4)) - .055, clamp(c, 0., 1.) * 12.92, vec3(lessThan(c, vec3(.0031308)))); gl_FragColor = vec4(c * a, a); }`;

/* Im Hintergrund bremst der Browser setTimeout auf eine Sekunde, Nachrichten nicht */
const kanal = new MessageChannel(), schlange = [];
kanal.port1.onmessage = () => { const f = schlange.shift(); if (f) f(); };
const takt = () => new Promise((r) => { if (document.hidden) { schlange.push(r); kanal.port2.postMessage(0); } else setTimeout(r, 0); });
class Abbruch extends Error {}

class Rechner {
  /** r = WebGLRenderer, der nur noch hierfür genutzt wird; P = Modul aus vendor/pathtracer */
  constructor(r, P) {
    this.r = r; this.P = P; this.gl = r.getContext(); this.kacheln = 4; this.schwarz = new T.Color(0x000001);
    r.setPixelRatio(1); r.toneMapping = T.NoToneMapping;
    for (const e of ["EXT_color_buffer_float", "EXT_float_blend", "OES_texture_float_linear"]) r.extensions.get(e);
    const u = (o) => Object.fromEntries(Object.entries(o).map(([k, value]) => [k, { value }]));
    const quad = (uniforms, fragmentShader) => new P.FullScreenQuad(new T.ShaderMaterial({ uniforms: u(uniforms), vertexShader: VERT, fragmentShader, depthTest: false, depthWrite: false, blending: T.NoBlending, toneMapped: false }));
    this.q = { vor: quad({ tF: null, tH: null, tA: null }, VORBEREITEN), glatt: quad({ tI: null, tN: null, tP: null, schritt: 1, staerke: 2, kam: new T.Vector3() }, GLAETTEN),
      kopie: quad({ t: null }, "varying vec2 vUv; uniform sampler2D t; void main(){ gl_FragColor = texelFetch(t, ivec2(gl_FragCoord.xy), 0); }"),
      fertig: quad({ tI: null, tA: null, tN: null, roh: true, frei: false, bel: 1, toneMappingExposure: 1 }, fertigF()) };
    this.masken = [1, 0].map((v) => new T.ShaderMaterial({ vertexShader: "void main(){ gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }", fragmentShader: `void main(){ gl_FragColor = vec4(${v}.); }`, side: T.DoubleSide, blending: T.NoBlending, toneMapped: false }));
  }
  /** Name der Grafikkarte, wenn der Browser ihn verrät */
  get karte() { const e = this.gl.getExtension("WEBGL_debug_renderer_info"); return String(this.gl.getParameter(e ? e.UNMASKED_RENDERER_WEBGL : this.gl.RENDERER)); }
  /** Szene übernehmen (baut den Suchbaum für die Strahlen); nach jeder Änderung an Netzen oder Sichtbarkeit nötig */
  lade(szene, kamera) {
    if (!this.pt) this.pt = Object.assign(new this.P.WebGLPathTracer(this.r), { renderToCanvas: false, rasterizeScene: false, dynamicLowRes: false, renderDelay: 0, minSamples: 0, fadeDuration: 0, filterGlossyFactor: 0.6, multipleImportanceSampling: true, bounces: 5, transmissiveBounces: 4 });
    this.szene = szene; this.kamera = kamera; szene.environment = null; szene.background = this.schwarz; szene.updateMatrixWorld(true);
    this.pt.setScene(szene, kamera);
  }
  /** Netze mit Ersatz-Werkstoffen zeichnen; ersatz(Netz) → Werkstoff oder null (nicht zeichnen) */
  ersetzt(ersatz, ziel) {
    const { r, szene, kamera } = this, alt = [], bg = szene.background, env = szene.environment;
    szene.traverse((o) => { if (o.isMesh) { alt.push([o, o.material, o.visible]); const m = ersatz(o); if (m) o.material = m; else o.visible = false; } });
    szene.background = szene.environment = null; r.setRenderTarget(ziel); r.setClearColor(0, 0); r.clear(); r.render(szene, kamera); r.setRenderTarget(null); szene.background = bg; szene.environment = env;
    for (const [o, m, v] of alt) { o.material = m; o.visible = v; }
  }
  hilfsbilder(w, h) {
    if (this.gb) this.gb.dispose();
    this.gb = new T.WebGLRenderTarget(w, h, { count: 3, type: T.HalfFloatType, minFilter: T.NearestFilter, magFilter: T.NearestFilter, samples: 4 });
    const neu = new Map();
    this.ersetzt(({ material: m }) => {
      if (m.userData.glas || m.transparent) return null;
      if (m.map) m.map.updateMatrix();
      if (!neu.has(m)) neu.set(m, new T.ShaderMaterial({ glslVersion: T.GLSL3, vertexColors: true, side: T.DoubleSide, vertexShader: HILFS_V, fragmentShader: HILFS_F, uniforms: { farbe: { value: m.metalness > 0.5 ? new T.Color(1, 1, 1) : m.color }, map: { value: m.map }, hatMap: { value: !!m.map }, uvT: { value: m.map ? m.map.matrix : new T.Matrix3() } } }));
      return neu.get(m);
    }, this.gb);
    neu.forEach((m) => m.dispose());
  }
  /** Schablone: weiß, wo ein Netz mit weiss(Netz) zu sehen ist, sonst durchsichtig; Ergebnis auf der Leinwand des Renderers */
  schablone(w, h, weiss) { this.r.setSize(w, h, false); this.ersetzt((o) => (o.material.userData.glas || o.material.transparent ? null : this.masken[weiss(o) ? 0 : 1]), null); return this.r.domElement; }
  zeichne(tex, roh, a) {
    const u = this.q.fertig.material.uniforms;
    u.tI.value = tex; u.roh.value = roh; u.bel.value = a.belichtung; u.frei.value = !!a.frei; u.tA.value = this.gb.textures[0]; u.tN.value = this.gb.textures[1];
    this.r.setRenderTarget(null); this.q.fertig.render(this.r);
  }
  /** Ein Bild rechnen; die Kamera steht schon. a: { w, h, proben, umgebung, hintergrund, belichtung, frei }; zeige(Leinwand) sofort auslesen. */
  async bild(a, { zeige, stand, abbruch }) {
    const { r, pt, gl, szene, kamera } = this;
    r.setSize(a.w, a.h, false); szene.environment = a.umgebung || null; szene.background = a.hintergrund ? a.umgebung : this.schwarz;
    this.hilfsbilder(a.w, a.h);
    pt.updateMaterials(); pt.updateEnvironment(); pt.updateLights(); pt.updateCamera(); r.setClearColor(0, 0);
    const o = { minFilter: T.NearestFilter, magFilter: T.NearestFilter, type: T.FloatType, depthBuffer: false }, halb = new T.WebGLRenderTarget(a.w, a.h, o), N = max(2, a.proben), H = N >> 1;
    // sehr kleine Ausschnitte nicht in Kacheln ohne Bildpunkte teilen
    const grenze = max(1, min(12, min(a.w, a.h) >> 4));
    let zuletzt = performance.now(), halbDa = false, laengste = 0;
    try {
      this.kacheln = min(this.kacheln, grenze); pt.tiles.set(this.kacheln, this.kacheln);
      while (pt.samples < N - 1e-3) {
        if (abbruch()) throw new Abbruch("abgebrochen");
        if (gl.isContextLost()) throw new Error("Die Grafikkarte hat abgebrochen.");
        const t = performance.now(), vor = pt.samples;
        pt.renderSample();
        if (pt.isCompiling || pt.samples === vor) { stand({ phase: "vorbereiten" }); await new Promise((f) => setTimeout(f, 30)); continue; }
        const f = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0); gl.flush();
        while (f && !gl.isContextLost() && gl.clientWaitSync(f, 0, 0) === gl.TIMEOUT_EXPIRED) await takt();
        gl.deleteSync(f); await takt();
        const jetzt = performance.now(); laengste = max(laengste, jetzt - t);
        if (Math.abs(pt.samples - round(pt.samples)) < 1e-4) {
          // rund 60 ms je Kachel, damit der Rechner bedienbar bleibt
          const je = laengste, neu = round(min(grenze, max(1, this.kacheln * sqrt(je / 60)))); laengste = 0;
          if (neu !== this.kacheln && (je > 110 || je < 28)) { this.kacheln = neu; pt.tiles.set(neu, neu); pt._pathTracer._task = null; }
          if (!halbDa && pt.samples >= H) { halbDa = true; this.q.kopie.material.uniforms.t.value = pt.target.texture; r.setRenderTarget(halb); this.q.kopie.render(r); r.setRenderTarget(null); }
          if (jetzt - zuletzt > 900) { zuletzt = jetzt; this.zeichne(pt.target.texture, true, a); zeige(r.domElement); }
        }
        stand({ phase: "rechnen", anteil: pt.samples / N });
      }
      const A = new T.WebGLRenderTarget(a.w, a.h, o), B = A.clone(), v = this.q.vor.material.uniforms, g = this.q.glatt.material.uniforms;
      v.tF.value = pt.target.texture; v.tH.value = halb.texture; v.tA.value = this.gb.textures[0]; r.setRenderTarget(A); this.q.vor.render(r);
      let [x, y] = [A, B];
      g.tN.value = this.gb.textures[1]; g.tP.value = this.gb.textures[2]; g.kam.value.copy(kamera.position);
      for (const s of [1, 2, 1, 4, 8]) { g.tI.value = x.texture; g.schritt.value = s; g.staerke.value = s < 3 ? 16 : 3; r.setRenderTarget(y); this.q.glatt.render(r); [x, y] = [y, x]; }
      this.zeichne(x.texture, false, a); zeige(r.domElement); A.dispose(); B.dispose();
    } finally { halb.dispose(); }
  }
  ende() { if (this.gb) this.gb.dispose(); if (this.pt) this.pt.dispose(); Object.values(this.q).forEach((q) => { q.material.dispose(); q.dispose(); }); this.masken.forEach((m) => m.dispose()); }
}
/** Lichtberechnung nachladen */
async function ladeRechner(r) { await ladeDrei(); return new Rechner(r, await import(new URL("vendor/pathtracer/pathtracer.min.js", FRONTEND).href)); }

export { Abbruch, ladeRechner, takt };
