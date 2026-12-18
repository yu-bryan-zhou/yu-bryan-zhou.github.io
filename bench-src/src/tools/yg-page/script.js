function tog(open) { document.querySelectorAll("details").forEach(d => { d.open = open; }); }

// In each scene the real video leads: when it plays, pauses, seeks or changes speed, the renders follow it.
// Small drift is corrected by nudging each render's speed; only a drift over 1 s seeks it.
document.querySelectorAll(".scene").forEach(sec => {
  const vids = [...sec.querySelectorAll(".trio video")];
  const lead = vids[0], rest = vids.slice(1);
  const play = sec.querySelector(".play"), rate = sec.querySelector(".rate");
  const snap = () => rest.forEach(v => { if (!v.seeking && Math.abs(v.currentTime - lead.currentTime) > 0.04) v.currentTime = lead.currentTime; });
  const follow = () => {
    const base = lead.playbackRate;
    rest.forEach(v => {
      if (v.seeking || v.readyState < 2) return;
      const d = v.currentTime - lead.currentTime;
      if (Math.abs(d) > 1) { v.currentTime = lead.currentTime; v.playbackRate = base; }
      else if (Math.abs(d) > 0.06) v.playbackRate = base * Math.min(1.25, Math.max(0.75, 1 - d));
      else if (v.playbackRate !== base) v.playbackRate = base;
    });
  };
  const label = () => { play.textContent = lead.paused ? "Play all" : "Pause all"; };
  const startRest = () => rest.forEach(v => { v.playbackRate = lead.playbackRate; v.play().catch(() => {}); });
  play.addEventListener("click", () => { if (lead.paused) lead.play().catch(() => {}); else lead.pause(); });
  sec.querySelector(".restart").addEventListener("click", () => vids.forEach(v => { v.currentTime = 0; }));
  rate.addEventListener("change", () => { lead.playbackRate = +rate.value; });
  lead.addEventListener("play", () => { snap(); startRest(); label(); });
  lead.addEventListener("playing", startRest);
  lead.addEventListener("waiting", () => rest.forEach(v => v.pause()));
  lead.addEventListener("pause", () => { rest.forEach(v => v.pause()); snap(); label(); });
  lead.addEventListener("seeked", snap);
  lead.addEventListener("ratechange", () => { rest.forEach(v => { v.playbackRate = lead.playbackRate; }); rate.value = String(lead.playbackRate); });
  lead.addEventListener("timeupdate", () => { if (!lead.paused) follow(); });
  lead.addEventListener("ended", () => { rest.forEach(v => v.pause()); label(); });
  rest.forEach(v => v.addEventListener("seeked", () => { if (lead.paused && Math.abs(v.currentTime - lead.currentTime) > 0.04) v.currentTime = lead.currentTime; }));
});

// "Play from here": open the scene, scroll to its videos, start a little before the moment.
document.querySelectorAll(".seek").forEach(b => b.addEventListener("click", e => {
  e.preventDefault(); e.stopPropagation();
  const sec = document.getElementById(b.dataset.scene);
  sec.open = true;
  const lead = sec.querySelector(".trio video");
  sec.querySelector(".ctl").scrollIntoView({ behavior: "smooth", block: "start" });
  lead.currentTime = Math.max(0, +b.dataset.t - 1.5);
  lead.play().catch(() => {});
}));

// Chart question labels jump to the question card, opening it.
function openTo(id) {
  const el = document.getElementById(id);
  if (!el) return;
  for (let p = el; p; p = p.parentElement) if (p.tagName === "DETAILS") p.open = true;
  el.scrollIntoView({ behavior: "smooth", block: "start" });
}
document.querySelectorAll("svg.chart a, .jump a").forEach(a => a.addEventListener("click", e => {
  e.preventDefault();
  openTo((a.getAttribute("href") || "").slice(1));
}));

// Click any picture to see it large.
const lb = document.getElementById("lb"), lbImg = lb.querySelector("img");
document.addEventListener("click", e => {
  const img = e.target.closest(".pics img, .pair img");
  if (img) { lbImg.src = img.src; lbImg.alt = img.alt; lb.hidden = false; return; }
  if (!lb.hidden && e.target.closest("#lb")) lb.hidden = true;
});
document.addEventListener("keydown", e => { if (e.key === "Escape") lb.hidden = true; });
