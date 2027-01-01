const ICON = {
  pause: '<svg viewBox="0 0 16 16" aria-hidden="true"><rect x="4" y="3" width="3" height="10" rx="1"/><rect x="9" y="3" width="3" height="10" rx="1"/></svg>',
  play: '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M5 3.3v9.4c0 .5.5.8.9.5l7.3-4.7c.4-.2.4-.8 0-1L5.9 2.8c-.4-.3-.9 0-.9.5z"/></svg>'};
// ---------- Smooth playback ----------
// A clip, or a group of clips that play together, starts only when every video in it has a few seconds loaded, so it never
// starts, stops and catches up. If one video runs dry, the whole group waits and goes on together.
const AHEAD = 4;   // seconds to have loaded before starting; less when the browser itself expects no stop
const ahead = v => { const t = v.currentTime, b = v.buffered; for (let i = 0; i < b.length; i++) if (b.start(i) <= t + 0.1 && b.end(i) > t) return b.end(i) - t; return 0; };
const isFull = v => v.readyState > 0 && v.buffered.length === 1 && v.buffered.start(0) < 0.1 && v.buffered.end(0) > v.duration - 0.3;
const isReady = v => !v.seeking && v.readyState >= 3 && ahead(v) >= Math.min(v.readyState === 4 ? 1.5 : AHEAD, v.duration - v.currentTime - 0.3);
const playerOf = new WeakMap(), pending = new Set();   // pending: players on screen that are still loading
// Loading ahead of time: one group after another, and only while nothing on screen is still waiting.
const soon = []; let last = null, lastAt = 0;
setInterval(() => {
  if (pending.size || !soon.length || (last && performance.now() - lastAt < 3000 && !last.vids.every(v => v.error || isReady(v)))) return;
  const [now, near] = soon.shift(); if (near()) { last = now(); lastAt = performance.now(); last.load(); }
}, 200);

function player(vids, { loop = true } = {}) {
  const lead = vids[0], rest = vids.slice(1), subs = [];
  let want = false, on = false, held = false, rate = 1, since = 0, timer = 0, dry = 0;
  const changed = () => subs.forEach(f => f());
  const stills = () => vids.forEach(v => { if (v.dataset.poster) { v.poster = v.dataset.poster; delete v.dataset.poster; } });
  const load = () => { stills(); vids.forEach(v => {
    if (!v.getAttribute("src") && v.dataset.src) v.src = v.dataset.src;
    if (v.preload !== "auto") v.preload = "auto";
    if (v.readyState === 0 && v.networkState !== 2) v.load();
  }); };
  const stop = () => { on = false; pending.delete(P); clearTimeout(timer); clearTimeout(dry); timer = dry = 0; vids.forEach(v => { if (!v.paused) v.pause(); }); };
  const go = () => {
    on = true; pending.delete(P);
    vids.forEach(v => { v.playbackRate = rate; const p = v.play(); if (p) p.catch(e => { if (v === lead && e.name === "NotAllowedError") { want = false; stop(); changed(); } }); });
  };
  const tick = () => {
    timer = 0;
    if (!want || on || held) return;
    const t = lead.currentTime, waited = performance.now() - since;
    rest.forEach(v => { if (!v.seeking && v.readyState > 0 && Math.abs(v.currentTime - t) > 0.08) v.currentTime = Math.min(t, Math.max(0, v.duration - 0.05)); });
    // a file that failed must not block the others; some phones load nothing until play() is called
    const giveUp = v => v.error || v.networkState === 3 || (v.networkState === 1 && !v.seeking && waited > 1000);
    if (vids.every(v => isReady(v) || giveUp(v)) || waited > 12000) go(); else { pending.add(P); timer = setTimeout(tick, 50); }
  };
  const wait = () => { stop(); since = performance.now(); load(); tick(); };
  const toStart = () => vids.forEach(v => { if (v.readyState > 0) v.currentTime = 0; });
  const P = {
    vids, lead, load, stills,
    get want() { return want; },
    play() { if (!want) { want = true; if (lead.ended) toStart(); changed(); } if (!on && !timer) wait(); },
    pause() { stop(); if (want) { want = false; changed(); } },
    // While the bar is dragged the group stands still, then goes on from the new place.
    hold(h) { held = h; if (h) { stop(); if (P.onhold) P.onhold(); } else if (want) wait(); },
    jump(t) { const set = v => { v.currentTime = Math.min(t, v.duration - 0.05); }; stop(); load(); vids.forEach(v => { if (v.readyState > 0) set(v); else v.addEventListener("loadedmetadata", () => set(v), { once: true }); }); if (want && !held) wait(); },
    setRate(r) { rate = r; vids.forEach(v => { v.playbackRate = r; }); },
    // Drop videos that are not shown, so that their downloads do not slow down the ones on screen.
    release() { P.pause(); vids.forEach(v => { const u = v.getAttribute("src"); if (u) { v.dataset.src = u; v.removeAttribute("src"); v.load(); } }); },
    onchange(f) { subs.push(f); }
  };
  vids.forEach(v => {
    playerOf.set(v, P);
    v.addEventListener("waiting", () => { if (on && !dry) dry = setTimeout(() => { dry = 0; if (on && vids.some(x => x.readyState < 3 && !x.ended)) wait(); }, 200); });
  });
  if (rest.length) {
    vids.forEach(v => { v.loop = false; });
    lead.addEventListener("ended", () => { if (!loop) P.pause(); else { stop(); toStart(); if (want && !held) wait(); } });
    // Videos that start together stay together. Only a gap one can see is closed, by a small change of speed.
    lead.addEventListener("timeupdate", () => { if (on) rest.forEach(v => {
      if (v.seeking || v.ended || v.readyState < 2) return;
      const d = v.currentTime - lead.currentTime, a = Math.abs(d);
      if (a > 1) wait(); else if (a > 0.12) v.playbackRate = rate * (d > 0 ? 0.92 : 1.08); else if (a < 0.03 && v.playbackRate !== rate) v.playbackRate = rate;
    }); });
    document.addEventListener("visibilitychange", () => { if (!document.hidden && want && !held) wait(); });
  }
  return P;
}

// Load a little before a clip scrolls into view, play it while it is on screen.
function whileOnScreen(box, now, st, threshold = 0.2) {
  if (!("IntersectionObserver" in window)) { now().play(); return; }
  const watch = (f, o) => new IntersectionObserver(es => f(es[es.length - 1].isIntersecting), o).observe(box);
  let near = false;
  watch(n => { near = n; if (n) { now().stills(); soon.push([now, () => near]); } }, { rootMargin: "700px 0px" });
  watch(on => { if (!on) now().pause(); else if (!st().user) now().play(); }, { threshold });
}

// Pause / resume: a small round button on the first video of each group; clicking any video of the group does the same.
// A pause made by the viewer sticks: scrolling away and back does not restart those videos.
function pauseControl(P, single) {
  const { vids } = P, st = { user: false };
  const w = document.createElement("div"); w.className = single ? "vw one" : "vw";
  vids[0].before(w); w.append(vids[0]);
  const b = document.createElement("button"); b.type = "button"; b.className = "vt"; w.append(b);
  let raf = 0;
  const paint = () => { raf = 0; const p = !P.want;
    b.innerHTML = p ? ICON.play : ICON.pause; b.classList.toggle("off", p);
    b.setAttribute("aria-label", p ? (single ? "Play video" : "Play these videos") : (single ? "Pause video" : "Pause these videos")); };
  P.onchange(() => { if (!raf) raf = requestAnimationFrame(paint); });
  paint();
  const toggle = () => {
    if (P.want) { st.user = true; P.pause(); return; }
    st.user = false;
    vids.forEach(v => { if (v.readyState < 3) { v.play().catch(() => {}); v.pause(); } });   // some phones allow and load a video only from a tap
    P.play();
  };
  b.addEventListener("click", e => { e.stopPropagation(); toggle(); });
  vids.forEach(v => { v.classList.add("tap"); v.addEventListener("click", toggle); });
  return st;
}

// Progress bars: one under each video. Dragging (or clicking) any bar moves every video of its group to the same moment.
function scrubbers(P) {
  const { vids, lead } = P;
  const bars = vids.map(v => {
    const s = document.createElement("div");
    s.className = "scrub"; s.tabIndex = 0;
    s.setAttribute("role", "slider");
    s.setAttribute("aria-label", vids.length > 1 ? "Position of all videos in this group" : "Video position");
    s.setAttribute("aria-valuemin", "0"); s.setAttribute("aria-valuemax", "100"); s.setAttribute("aria-valuenow", "0");
    s.append(document.createElement("i"), document.createElement("b"));
    v.insertAdjacentElement("afterend", s);
    return s;
  });
  const frac = () => (isFinite(lead.duration) && lead.duration > 0 ? Math.min(1, lead.currentTime / lead.duration) : 0);
  let drag = null, raf = 0, want = null, shown = -1, pct = -1, last = 0;
  const paint = f => {
    if (Math.abs(f - shown) > 0.0003) { shown = f; bars.forEach(s => s.style.setProperty("--p", f.toFixed(4))); }
    const p = Math.round(f * 100); if (p !== pct) { pct = p; bars.forEach(s => s.setAttribute("aria-valuenow", String(p))); }
  };
  const loop = t => {   // about 30 times a second
    raf = 0;
    if (drag !== null || t - last > 28) { last = t; paint(drag ?? frac()); }
    if (!lead.paused || drag !== null) raf = requestAnimationFrame(loop); else paint(drag ?? frac());
  };
  const kick = () => { if (!raf) raf = requestAnimationFrame(loop); };
  ["play", "pause", "seeked", "timeupdate", "loadedmetadata"].forEach(e => lead.addEventListener(e, kick));
  // Seek all videos to the latest wanted position; while one seek is running, only the newest request is kept.
  const apply = () => {
    if (want === null) return;
    if (!isFinite(lead.duration)) { lead.addEventListener("loadedmetadata", apply, { once: true }); return; }
    if (lead.seeking) { lead.addEventListener("seeked", apply, { once: true }); return; }
    const t = Math.min(lead.duration - 0.05, Math.max(0, want * lead.duration)); want = null;
    vids.forEach(v => { v.currentTime = t; });
  };
  const seekTo = f => { want = f; P.load(); requestAnimationFrame(apply); };
  bars.forEach(s => {
    const at = e => { const r = s.getBoundingClientRect(); return Math.min(1, Math.max(0, (e.clientX - r.left) / r.width)); };
    s.addEventListener("pointerdown", e => {
      if (e.button !== 0) return;
      e.preventDefault(); s.setPointerCapture(e.pointerId); s.classList.add("on");
      P.hold(true);
      drag = at(e); kick(); seekTo(drag);
    });
    s.addEventListener("pointermove", e => { if (drag === null) return; drag = at(e); seekTo(drag); });
    const end = () => {
      if (drag === null) return;
      drag = null; s.classList.remove("on"); kick();
      requestAnimationFrame(() => requestAnimationFrame(() => P.hold(false)));   // after the last seek has been asked for
    };
    s.addEventListener("pointerup", end); s.addEventListener("pointercancel", end);
    s.addEventListener("keydown", e => {
      const step = { ArrowRight: 2, ArrowLeft: -2 }[e.key];
      if (!step || !isFinite(lead.duration)) return;
      e.preventDefault(); P.jump(Math.min(lead.duration - 0.05, Math.max(0, lead.currentTime + step))); kick();
    });
  });
}

// Single clips (scene grid, Motivation figures).
document.querySelectorAll(".dgrid video, .mfig video, .pipe video.solo").forEach(v => {
  if (v.closest(".simset")) return;
  const P = player([v]); scrubbers(P);
  const st = pauseControl(P, true);
  whileOnScreen(v, () => P, () => st, 0.25);
});

// Measurement clips: no progress bar on these small ones.
document.querySelectorAll(".meas video").forEach(v => {
  const P = player([v]), st = pauseControl(P, true);
  whileOnScreen(v, () => P, () => st, 0.25);
});

// Sixteen-task explorer: the tiles follow the clip; choosing a task jumps to it.
document.querySelectorAll(".mtasks").forEach(box => {
  const v = box.querySelector("video"), P = playerOf.get(v), bs = [...box.querySelectorAll("li button")], t0 = bs.map(b => +b.dataset.t), step = t0[1] - t0[0];
  let cur = -2, raf = 0;
  const paint = () => {
    const t = v.currentTime + 0.05, i = t < t0[0] ? -1 : Math.min(bs.length - 1, Math.floor((t - t0[0]) / step));
    if (i !== cur) {
      cur = i;
      bs.forEach((b, k) => { if (k === i) b.setAttribute("aria-current", "true"); else b.removeAttribute("aria-current"); });
    }
    raf = v.paused ? 0 : requestAnimationFrame(paint);
  };
  const kick = () => { if (!raf) raf = requestAnimationFrame(paint); };
  ["play", "seeked", "loadedmetadata"].forEach(e => v.addEventListener(e, kick));
  bs.forEach((b, i) => b.addEventListener("click", () => P.jump(t0[i] + (P.want ? 0.2 : step - 0.2))));   // paused: the finished labels
});

// Groups that play in step: the pipeline and the four robot clips.
document.querySelectorAll(".pipe, .simset").forEach(box => {
  const P = player([...box.querySelectorAll("video:not(.solo)")]); scrubbers(P);
  const st = pauseControl(P);
  whileOnScreen(box, () => P, () => st);
});

// Opening strip: one scene at a time; the tabs switch all its videos together.
const heroBox = document.getElementById("hero");
if (heroBox) {
  const sets = [...heroBox.querySelectorAll(".herov")], bs = [...heroBox.querySelectorAll(".hsw button")];
  const P = new Map(sets.map(s => { const p = player([...s.querySelectorAll("video")]); scrubbers(p); return [s, p]; }));
  const st = new Map(sets.map(s => [s, pauseControl(P.get(s))]));
  const setOf = b => sets.find(s => s.dataset.k === b.dataset.k);
  let cur = sets.find(s => !s.hidden) || sets[0], recent = [cur], seen = false;
  // Keep the last few finished scenes in memory; stop the downloads of every other one.
  const tidy = keep => sets.forEach(s => { if (s === cur || s === keep) return; const p = P.get(s), i = recent.indexOf(s); if (i < 0 || i > 3 || !p.vids.every(isFull)) p.release(); });
  P.forEach(p => { p.onhold = () => tidy(); });   // a new position needs the connection for itself
  // Once the scene on screen has loaded, load the next one, so that its tab opens at once.
  setInterval(() => {
    if (!seen || document.hidden || (navigator.connection && navigator.connection.saveData)) return;
    const next = sets[(sets.indexOf(cur) + 1) % sets.length];
    if (!pending.size && P.get(cur).vids.every(v => isFull(v) || ahead(v) > 15)) P.get(next).load();
  }, 1000);
  whileOnScreen(heroBox, () => P.get(cur), () => st.get(cur), 0.1);
  if ("IntersectionObserver" in window) new IntersectionObserver(es => { seen = es[es.length - 1].isIntersecting; }, { threshold: 0.1 }).observe(heroBox); else seen = true;
  bs.forEach(b => {
    b.addEventListener("pointerenter", () => { const s = setOf(b); if (s && s !== cur) P.get(s).load(); });
    b.addEventListener("click", () => {
      const next = setOf(b);
      if (!next || next === cur) return;
      P.get(cur).pause();
      cur.hidden = true; next.hidden = false; cur = next; st.get(cur).user = false;
      recent = [cur, ...recent.filter(s => s !== cur)];
      bs.forEach(x => x.setAttribute("aria-pressed", String(x === b)));
      const strip = b.parentElement;   // on phones the tabs scroll sideways: bring the chosen one into view
      if (strip.scrollWidth > strip.clientWidth) strip.scrollTo({left: b.offsetLeft - strip.offsetLeft - (strip.clientWidth - b.offsetWidth) / 2, behavior: "smooth"});
      tidy();
      P.get(cur).jump(0); P.get(cur).play();
    });
  });
}

// Reconstructions: play with buttons; load only when opened.
document.querySelectorAll("details.rp").forEach(sec => {
  const P = player([...sec.querySelectorAll(".row video")], { loop: false }), play = sec.querySelector(".play"), rate = sec.querySelector(".rate");
  scrubbers(P);
  sec.addEventListener("toggle", () => { if (sec.open) P.load(); else P.pause(); });
  play.addEventListener("click", () => { if (P.want) P.pause(); else P.play(); });
  sec.querySelector(".restart").addEventListener("click", () => P.jump(0));
  rate.addEventListener("change", () => P.setRate(+rate.value));
  P.onchange(() => { play.textContent = P.want ? "Pause all" : "Play all"; });
});

// "play at m:ss" in a worked example: open that scene's videos and start just before the moment.
document.querySelectorAll("a.seek").forEach(a => a.addEventListener("click", e => {
  e.preventDefault();
  const sec = document.getElementById(a.dataset.scene);
  for (let p = sec; p; p = p.parentElement) if (p.tagName === "DETAILS") p.open = true;
  const P = playerOf.get(sec.querySelector(".row video"));
  sec.scrollIntoView({ behavior: "smooth", block: "start" });
  P.jump(Math.max(0, +a.dataset.t - 1.5)); P.play();
}));

// Click a photo to see it large.
const lb = document.getElementById("lb"), lbImg = lb.querySelector("img");
document.querySelectorAll(".egrid img, .pipe img, .kgrid img, .xgrid img, .wgrid img, .tools img, .m8 img, .pg2 img").forEach(i => i.addEventListener("click", () => { lbImg.src = i.src; lbImg.alt = i.alt; lb.hidden = false; }));
const lbClose = () => { lb.hidden = true; };
lb.addEventListener("click", lbClose);
document.addEventListener("keydown", e => { if (e.key === "Escape") lbClose(); });

// LPIPS chart: plays the six hours at a constant speed while it is on screen, holds the end, starts again. A click pauses it.
document.querySelectorAll(".lpx").forEach(s => {
  if (!("IntersectionObserver" in window) || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  const [x0, x1] = s.dataset.x.split(",").map(Number), clip = s.querySelector("clipPath rect"), now = s.querySelector(".now"), RUN = +s.dataset.run || 13, HOLD = 4;
  const L = [...s.querySelectorAll(".ag")].map((g, i) => {
    const h = s.querySelectorAll(".hd")[i];
    return { k: [...g.querySelectorAll("path")].flatMap(p => p.getAttribute("d").slice(1).split("L").map(q => q.split(",").map(Number))), h, c: h.firstChild, t: h.lastChild, w: 0, y: null };
  });
  const val = (k, x) => { let i = 1; while (i < k.length - 1 && k[i][0] < x) i++; const [a, u] = k[i - 1], [b, v] = k[i]; return b > a ? u + (v - u) * Math.min(1, (x - a) / (b - a)) : v; };
  let T = 0, last = 0, raf = 0, on = false, held = false;
  const draw = dt => {
    const x = x0 + (x1 - x0) * Math.min(1, T / RUN);
    clip.setAttribute("width", x); if (now) { now.setAttribute("x1", x); now.setAttribute("x2", x); now.setAttribute("visibility", T < RUN ? "visible" : "hidden"); }
    const V = L.filter(l => { const v = x >= l.k[0][0]; l.h.setAttribute("visibility", v ? "visible" : "hidden"); if (!v) l.y = null; return v; });
    V.forEach(l => {
      const e = Math.min(x, l.k[l.k.length - 1][0]), y = val(l.k, e); l.w = l.w || l.t.getComputedTextLength();
      l.c.setAttribute("cx", e); l.c.setAttribute("cy", y);
      const r = Math.min(x1, e + 9 + l.w), up = Math.min(1, Math.max(0, (e + 9 + l.w - x1) / 30)); l.t.setAttribute("x", r); l.a = y + 4.3 + (l.h.dataset.y ? l.h.dataset.y - y - 4.3 : -13.3) * up;
    });
    V.sort((a, b) => a.a - b.a);                                       // names keep 14 px between them
    for (let n = 0; n < 4; n++) for (let i = 1; i < V.length; i++) { const d = 14 - (V[i].a - V[i - 1].a); if (d > 0) { V[i].a += d / 2; V[i - 1].a -= d / 2; } }
    V.forEach(l => { l.y = l.y === null ? l.a : l.y + (l.a - l.y) * Math.min(1, dt * 14); l.t.setAttribute("y", l.y); });
  };
  const step = ms => { const dt = last ? Math.min(0.1, (ms - last) / 1000) : 0; last = ms; T += dt; if (T > RUN + HOLD) { T = 0; L.forEach(l => { l.y = null; }); } draw(dt); raf = requestAnimationFrame(step); };
  const run = () => { const go = on && !held; if (go && !raf) { last = 0; raf = requestAnimationFrame(step); } if (!go && raf) { cancelAnimationFrame(raf); raf = 0; } };
  s.addEventListener("click", () => { held = !held; run(); });
  new IntersectionObserver(es => { on = es[es.length - 1].isIntersecting; run(); }, { threshold: 0.3 }).observe(s);
  s.seek = t => { held = true; run(); T = t; L.forEach(l => { l.y = null; }); draw(1); };
});

// Verification chart: an endless loop of 18 seconds while it is on screen; a click pauses it. el.at(seconds) freezes it.
document.querySelectorAll(".vrow .gv").forEach(el => {
  const phone = matchMedia("(max-width: 720px)"), calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  let t = calm ? 14 : 0, on = false, held = calm, raf = 0, last = 0;
  const draw = () => { el.innerHTML = GV.svg(t, { climb: 1, ring: 1, geo: phone.matches ? "n" : "f" }); };
  const step = n => { t = (t + (last ? Math.min(0.1, (n - last) / 1000) : 0)) % GV.T; last = n; draw(); raf = requestAnimationFrame(step); };
  const run = () => { const go = on && !held; if (go && !raf) { last = 0; raf = requestAnimationFrame(step); } if (!go && raf) { cancelAnimationFrame(raf); raf = 0; } };
  draw(); phone.addEventListener("change", draw);
  el.addEventListener("click", () => { held = !held; run(); });
  new IntersectionObserver(es => { on = es[es.length - 1].isIntersecting; run(); }, { rootMargin: "60px" }).observe(el);
  el.at = s => { held = true; run(); t = s; draw(); };
});

// Failure Modes: one row per measurement, the film and the rebuilds as one synchronous strip (media/fm/<key>.mp4), drawn into one canvas per panel.
// The strip stops at the measured frame, where one line (or outline) per picture shows the measurement: white in the film, red (outside the tolerance) or green (within) in the rebuilds.
// The rows come in the order of fm.json (one 2D, one 3D); the buttons show all, only 2D or only 3D. #failures opens the page here.
(() => {
  const box = document.getElementById("failure-modes"), data = document.getElementById("fm-data"); if (!box || !data) return;
  const X = JSON.parse(data.textContent), NAME = { astra: "GPT-6.3 Astra", opus: "Claude Opus 5.6", carbon: "Gemini 4 Carbon" }, H = 360, NUM = 6, STOP = 3000;
  const grid = box.querySelector(".fmg"), more = box.querySelector(".fmore"), calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  let shown = NUM, kind = 0, drawn = false, rows = [];
  const pairs = a => a.reduce((r, v, i) => (i % 2 ? r[r.length - 1].push(v) : r.push([v]), r), []), str = L => L.map(p => p.map(v => +v.toFixed(1)).join()).join(" ");
  const two = (el, a, b, w, extra = "") => `<${el} points="${a}" stroke="#000" stroke-opacity=".55" stroke-width="${w * 1.8}"/><${el} points="${a}" stroke="${b}" stroke-width="${w}"${extra}/>`;
  const marks = (p, i, c) => {
    const col = i ? (p.ok ? "#46d36a" : "#ff5a4f") : "#fff"; let s = "";
    for (const q of p.poly || []) s += two("polygon", str(pairs(q)), col, 3);
    if (p.line) {                                                              // one solid line with a small mark across each end
      const [a, b] = pairs(p.line), x = b[0] - a[0], y = b[1] - a[1], n = Math.hypot(x, y) || 1, d = Math.min(7, 3 + n / 10), u = -y / n * d, v = x / n * d, E = [[a, b], ...[a, b].map(q => [[q[0] - u, q[1] - v], [q[0] + u, q[1] + v]])];
      for (const [c, w, o] of [["#000", 5.2, ".55"], [col, 2.8, "1"]]) s += E.map(l => `<polyline points="${str(l)}" stroke="${c}" stroke-opacity="${o}" stroke-width="${w}"/>`).join("");
    }
    if (p.sw) s += `<rect x="${c.sw[0]}" y="${c.sw[1]}" width="${c.sw[2]}" height="${c.sw[2]}" rx="4" fill="${p.sw}" stroke="#fff" stroke-width="2.5"/>`;      // the measured colour
    return `<svg viewBox="0 0 ${p.w} ${H}" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><g fill="none" stroke-linejoin="round">${s}</g></svg>`;
  };
  const html = c => {
    const order = c.p.map((p, i) => i);
    const text = i => { const p = c.p[i]; return i ? [NAME[p.m], `${p.v}${p.e ? ", " + p.e : ""}`] : [c.l, p.v ? `Real: ${p.v}` : "Real"]; };
    return `<div class="fr n${order.length}" data-k="${c.k}" role="img" aria-label="${order.map(i => text(i).join(", ")).join("; ")}"><video muted playsinline preload="none"></video>${order.map(i =>
      `<figure style="flex-grow:${c.p[i].w};aspect-ratio:${c.p[i].w}/${H}"><canvas width="${c.p[i].w}" height="${H}" data-i="${i}"></canvas>${marks(c.p[i], i, c)}<figcaption class="${i ? (c.p[i].ok ? "ok" : "bad") : ""}">${text(i).join("<br>")}</figcaption></figure>`).join("")}</div>`;
  };
  function Row(el) {
    const c = X.find(q => q.k === el.dataset.k), v = el.querySelector("video"), cv = [...el.querySelectorAll("canvas")].map(a => [a.getContext("2d"), c.p[+a.dataset.i]]), tk = (c.t + 0.5) / c.f;
    let on = false, held = false, phase = 0, timer = 0, raf = 0, loaded = false;                        // phase 0: before the stop, 1: at the stop, 2: after it
    const paint = () => { if (v.readyState > 1) for (const [g, p] of cv) g.drawImage(v, p.x, 0, p.w, H, 0, 0, p.w, H); };
    const mark = b => el.classList.toggle("mk", b);
    const still = () => { phase = 1; v.pause(); v.currentTime = tk; mark(true); };
    const wait = (f, ms) => { clearTimeout(timer); timer = setTimeout(f, ms); };
    const play = () => { const r = v.play(); if (r) r.catch(e => { if (e.name === "NotAllowedError") still(); }); cancelAnimationFrame(raf); raf = requestAnimationFrame(tick); };
    const leave = () => { mark(false); phase = 2; wait(play, 280); };                          // the lines fade before the picture moves
    const tick = () => { paint(); if (phase === 0 && v.currentTime >= tk - 0.5 / c.f) { v.pause(); phase = 1; v.currentTime = tk; mark(true); wait(leave, STOP); return; } if (!v.paused) raf = requestAnimationFrame(tick); };
    const load = () => { if (!loaded) { loaded = true; v.preload = "auto"; v.src = `media/fm/${c.s || c.k}.mp4`; } };
    const run = () => {
      const go = on && !held; if (!go) { clearTimeout(timer); v.pause(); return; }
      load(); if (calm) { still(); return; } if (phase === 1) wait(leave, STOP); else play();
    };
    v.addEventListener("loadeddata", paint); v.addEventListener("seeked", paint);
    v.addEventListener("ended", () => { paint(); wait(() => { phase = 0; v.currentTime = 0; play(); }, 500); });
    el.addEventListener("click", () => { held = !held; run(); });
    const near = new IntersectionObserver(es => { if (es.some(e => e.isIntersecting)) { near.disconnect(); load(); } }, { rootMargin: "500px 0px" }), see = new IntersectionObserver(es => { on = es[es.length - 1].isIntersecting; run(); }, { threshold: 0.55 });
    near.observe(el); see.observe(el);
    el.still = () => { load(); held = true; clearTimeout(timer); still(); };
    return () => { near.disconnect(); see.disconnect(); clearTimeout(timer); cancelAnimationFrame(raf); v.pause(); v.removeAttribute("src"); v.load(); };
  }
  function draw(keep) {
    const L = X.filter(c => !kind || (c.d || 3) === kind), from = keep ? rows.length : 0;
    if (!keep) { rows.forEach(f => f()); rows = []; grid.innerHTML = ""; }
    grid.insertAdjacentHTML("beforeend", L.slice(from, shown).map(html).join("")); rows.push(...[...grid.children].slice(from).map(Row)); more.hidden = L.length <= shown;
  }
  const start = () => { drawn = true; draw(); };
  more.addEventListener("click", () => { shown += NUM; draw(true); });
  const kinds = [...box.querySelectorAll(".fmk button")];
  kinds.forEach(b => b.addEventListener("click", () => { kind = +b.dataset.d; shown = NUM; kinds.forEach(q => q.setAttribute("aria-pressed", q === b)); drawn = true; draw(); }));
  const go = () => { if (!/^#failures/.test(location.hash)) return false; for (let d = box; d; d = d.parentElement) if (d.tagName === "DETAILS") d.open = true; if (!drawn) start(); requestAnimationFrame(() => box.scrollIntoView()); return true; };
  addEventListener("hashchange", go);
  if (!go()) { const io = new IntersectionObserver(es => { if (es.some(e => e.isIntersecting)) { io.disconnect(); if (!drawn) start(); } }, { rootMargin: "900px 0px" }); io.observe(box); }
})();
