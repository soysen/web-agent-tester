// shadcn/ui Full-Bleed Split Workbench: Lucide SVG icons, zero emojis, linked master-detail navigation,
// live trace hotspot overlays, accessible copy-fix-prompt buttons, and IME-safe keyboard shortcuts.
"use strict";

const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

// Crisp 24x24 Lucide-compatible inline SVG icons (zero emojis)
const ICONS = {
  brand: (id) => '<svg viewBox="100 100 824 824" aria-hidden="true"><defs><linearGradient id="bg{ID}" x1="100" y1="100" x2="924" y2="924" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#38BDF8"/><stop offset=".5" stop-color="#2563EB"/><stop offset="1" stop-color="#1E3A8A"/></linearGradient></defs><polygon points="924.0,512.0 924.0,593.6 923.9,619.7 923.8,638.6 923.6,654.0 923.4,667.2 923.1,679.0 922.8,689.5 922.4,699.2 922.0,708.2 921.5,716.5 921.0,724.4 920.4,731.8 919.7,738.8 919.1,745.5 918.3,751.9 917.5,758.1 916.7,763.9 915.8,769.6 914.9,775.0 913.9,780.2 912.8,785.3 911.7,790.2 910.6,794.9 909.4,799.5 908.1,803.9 906.8,808.2 905.4,812.4 904.0,816.5 902.5,820.4 901.0,824.2 899.4,828.0 897.7,831.6 896.0,835.1 894.2,838.5 892.4,841.9 890.5,845.1 888.6,848.3 886.6,851.3 884.5,854.3 882.3,857.2 880.1,860.1 877.9,862.8 875.5,865.5 873.1,868.1 870.7,870.7 868.1,873.1 865.5,875.5 862.8,877.9 860.1,880.1 857.2,882.3 854.3,884.5 851.3,886.6 848.3,888.6 845.1,890.5 841.9,892.4 838.5,894.2 835.1,896.0 831.6,897.7 828.0,899.4 824.2,901.0 820.4,902.5 816.5,904.0 812.4,905.4 808.2,906.8 803.9,908.1 799.5,909.4 794.9,910.6 790.2,911.7 785.3,912.8 780.2,913.9 775.0,914.9 769.6,915.8 763.9,916.7 758.1,917.5 751.9,918.3 745.5,919.1 738.8,919.7 731.8,920.4 724.4,921.0 716.5,921.5 708.2,922.0 699.2,922.4 689.5,922.8 679.0,923.1 667.2,923.4 654.0,923.6 638.6,923.8 619.7,923.9 593.6,924.0 512.0,924.0 430.4,924.0 404.3,923.9 385.4,923.8 370.0,923.6 356.8,923.4 345.0,923.1 334.5,922.8 324.8,922.4 315.8,922.0 307.5,921.5 299.6,921.0 292.2,920.4 285.2,919.7 278.5,919.1 272.1,918.3 265.9,917.5 260.1,916.7 254.4,915.8 249.0,914.9 243.8,913.9 238.7,912.8 233.8,911.7 229.1,910.6 224.5,909.4 220.1,908.1 215.8,906.8 211.6,905.4 207.5,904.0 203.6,902.5 199.8,901.0 196.0,899.4 192.4,897.7 188.9,896.0 185.5,894.2 182.1,892.4 178.9,890.5 175.7,888.6 172.7,886.6 169.7,884.5 166.8,882.3 163.9,880.1 161.2,877.9 158.5,875.5 155.9,873.1 153.3,870.7 150.9,868.1 148.5,865.5 146.1,862.8 143.9,860.1 141.7,857.2 139.5,854.3 137.4,851.3 135.4,848.3 133.5,845.1 131.6,841.9 129.8,838.5 128.0,835.1 126.3,831.6 124.6,828.0 123.0,824.2 121.5,820.4 120.0,816.5 118.6,812.4 117.2,808.2 115.9,803.9 114.6,799.5 113.4,794.9 112.3,790.2 111.2,785.3 110.1,780.2 109.1,775.0 108.2,769.6 107.3,763.9 106.5,758.1 105.7,751.9 104.9,745.5 104.3,738.8 103.6,731.8 103.0,724.4 102.5,716.5 102.0,708.2 101.6,699.2 101.2,689.5 100.9,679.0 100.6,667.2 100.4,654.0 100.2,638.6 100.1,619.7 100.0,593.6 100.0,512.0 100.0,430.4 100.1,404.3 100.2,385.4 100.4,370.0 100.6,356.8 100.9,345.0 101.2,334.5 101.6,324.8 102.0,315.8 102.5,307.5 103.0,299.6 103.6,292.2 104.3,285.2 104.9,278.5 105.7,272.1 106.5,265.9 107.3,260.1 108.2,254.4 109.1,249.0 110.1,243.8 111.2,238.7 112.3,233.8 113.4,229.1 114.6,224.5 115.9,220.1 117.2,215.8 118.6,211.6 120.0,207.5 121.5,203.6 123.0,199.8 124.6,196.0 126.3,192.4 128.0,188.9 129.8,185.5 131.6,182.1 133.5,178.9 135.4,175.7 137.4,172.7 139.5,169.7 141.7,166.8 143.9,163.9 146.1,161.2 148.5,158.5 150.9,155.9 153.3,153.3 155.9,150.9 158.5,148.5 161.2,146.1 163.9,143.9 166.8,141.7 169.7,139.5 172.7,137.4 175.7,135.4 178.9,133.5 182.1,131.6 185.5,129.8 188.9,128.0 192.4,126.3 196.0,124.6 199.8,123.0 203.6,121.5 207.5,120.0 211.6,118.6 215.8,117.2 220.1,115.9 224.5,114.6 229.1,113.4 233.8,112.3 238.7,111.2 243.8,110.1 249.0,109.1 254.4,108.2 260.1,107.3 265.9,106.5 272.1,105.7 278.5,104.9 285.2,104.3 292.2,103.6 299.6,103.0 307.5,102.5 315.8,102.0 324.8,101.6 334.5,101.2 345.0,100.9 356.8,100.6 370.0,100.4 385.4,100.2 404.3,100.1 430.4,100.0 512.0,100.0 593.6,100.0 619.7,100.1 638.6,100.2 654.0,100.4 667.2,100.6 679.0,100.9 689.5,101.2 699.2,101.6 708.2,102.0 716.5,102.5 724.4,103.0 731.8,103.6 738.8,104.3 745.5,104.9 751.9,105.7 758.1,106.5 763.9,107.3 769.6,108.2 775.0,109.1 780.2,110.1 785.3,111.2 790.2,112.3 794.9,113.4 799.5,114.6 803.9,115.9 808.2,117.2 812.4,118.6 816.5,120.0 820.4,121.5 824.2,123.0 828.0,124.6 831.6,126.3 835.1,128.0 838.5,129.8 841.9,131.6 845.1,133.5 848.3,135.4 851.3,137.4 854.3,139.5 857.2,141.7 860.1,143.9 862.8,146.1 865.5,148.5 868.1,150.9 870.7,153.3 873.1,155.9 875.5,158.5 877.9,161.2 880.1,163.9 882.3,166.8 884.5,169.7 886.6,172.7 888.6,175.7 890.5,178.9 892.4,182.1 894.2,185.5 896.0,188.9 897.7,192.4 899.4,196.0 901.0,199.8 902.5,203.6 904.0,207.5 905.4,211.6 906.8,215.8 908.1,220.1 909.4,224.5 910.6,229.1 911.7,233.8 912.8,238.7 913.9,243.8 914.9,249.0 915.8,254.4 916.7,260.1 917.5,265.9 918.3,272.1 919.1,278.5 919.7,285.2 920.4,292.2 921.0,299.6 921.5,307.5 922.0,315.8 922.4,324.8 922.8,334.5 923.1,345.0 923.4,356.8 923.6,370.0 923.8,385.4 923.9,404.3 924.0,430.4" fill="url(#bg{ID})"/><g fill="none" stroke="#FFFFFF" stroke-width="30" stroke-linecap="round" stroke-linejoin="round"><rect x="232" y="288" width="430" height="336" rx="44"/><line x1="232" y1="372" x2="662" y2="372" stroke-linecap="butt"/><polyline points="318,520 410,450 500,530" stroke-width="18"/><rect x="572" y="404" width="208" height="340" rx="48" fill="#2563EB"/><polyline points="622,576 664,618 730,532"/></g><g fill="#FFFFFF"><circle cx="318" cy="520" r="24"/><circle cx="410" cy="450" r="24"/><circle cx="500" cy="530" r="24"/></g></svg>'.replaceAll("{ID}", id),
  layers: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m12.83 2.18a2 2 0 0 0-1.66 0L2.6 6.08a1 1 0 0 0 0 1.83l8.58 3.91a2 2 0 0 0 1.66 0l8.58-3.9a1 1 0 0 0 0-1.83Z"/><path d="m22 17.65-9.17 4.16a2 2 0 0 1-1.66 0L2 17.65"/><path d="m22 12.65-9.17 4.16a2 2 0 0 1-1.66 0L2 12.65"/></svg>',
  globe: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><path d="M12 2a14.5 14.5 0 0 0 0 20 14.5 14.5 0 0 0 0-20"/><path d="M2 12h20"/></svg>',
  search: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/></svg>',
  sliders: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><line x1="21" x2="14" y1="4" y2="4"/><line x1="10" x2="3" y1="4" y2="4"/><line x1="21" x2="12" y1="12" y2="12"/><line x1="8" x2="3" y1="12" y2="12"/><line x1="21" x2="16" y1="20" y2="20"/><line x1="12" x2="3" y1="20" y2="20"/><line x1="14" x2="14" y1="2" y2="6"/><line x1="8" x2="8" y1="10" y2="14"/><line x1="16" x2="16" y1="18" y2="22"/></svg>',
  chevronDown: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m6 9 6 6 6-6"/></svg>',
  chevronLeft: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m15 18-6-6 6-6"/></svg>',
  chevronRight: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m9 18 6-6-6-6"/></svg>',
  chevronsUpDown: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="m7 15 5 5 5-5"/><path d="m7 9 5-5 5 5"/></svg>',
  play: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="6 3 20 12 6 21 6 3"/></svg>',
  stop: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect width="14" height="14" x="5" y="5" rx="2"/></svg>',
  rotateCcw: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/></svg>',
  panelLeft: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect width="18" height="18" x="3" y="3" rx="2"/><path d="M9 3v18"/></svg>',
  crosshair: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="22" x2="18" y1="12" y2="12"/><line x1="6" x2="2" y1="12" y2="12"/><line x1="12" x2="12" y1="6" y2="2"/><line x1="12" x2="12" y1="22" y2="18"/></svg>',
  copy: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect width="14" height="14" x="8" y="8" rx="2" ry="2"/><path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2"/></svg>',
  check: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 6 9 17l-5-5"/></svg>',
  smartphone: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect width="14" height="20" x="5" y="2" rx="2" ry="2"/><path d="M12 18h.01"/></svg>',
  monitor: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect width="20" height="14" x="2" y="3" rx="2"/><line x1="8" x2="16" y1="21" y2="21"/><line x1="12" x2="12" y1="17" y2="21"/></svg>',
  coins: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="8" cy="8" r="6"/><path d="M18.09 10.37A6 6 0 1 1 10.34 18"/><path d="M7 6h1v4"/><path d="m16.71 13.88.7.71-2.82 2.82"/></svg>',
  gauge: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="m12 14 4-4"/><path d="M3.34 19a10 10 0 1 1 17.32 0"/></svg>',
  alert: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"/><path d="M12 9v4"/><path d="M12 17h.01"/></svg>',
  checkCircle: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><path d="m9 12 2 2 4-4"/></svg>',
  columns: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect width="18" height="18" x="3" y="3" rx="2"/><path d="M12 3v18"/></svg>',
  map: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M14.106 5.553a2 2 0 0 0 1.788 0l3.659-1.83A1 1 0 0 1 21 4.619v12.764a1 1 0 0 1-.553.894l-4.553 2.277a2 2 0 0 1-1.788 0l-4.212-2.106a2 2 0 0 0-1.788 0l-3.659 1.83A1 1 0 0 1 3 19.381V6.618a1 1 0 0 1 .553-.894l4.553-2.277a2 2 0 0 1 1.788 0z"/><path d="M15 5.764v15"/><path d="M9 3.236v15"/></svg>',
  zoom: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><polyline points="15 3 21 3 21 9"/><polyline points="9 21 3 21 3 15"/><line x1="21" x2="14" y1="3" y2="10"/><line x1="3" x2="10" y1="21" y2="14"/></svg>',
  sunMoon: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/></svg>',
  loader: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12a9 9 0 1 1-6.219-8.56"/></svg>',
  download: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" x2="12" y1="15" y2="3"/></svg>',
  fileCheck: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/><path d="m9 15 2 2 4-4"/></svg>',
};

function iconNode(name, extraClass = "") {
  const span = document.createElement("span");
  span.className = `btn-svg${extraClass ? " " + extraClass : ""}`;
  span.setAttribute("aria-hidden", "true");
  span.innerHTML = ICONS[name] || "";
  return span;
}

function h(tag, attrs = {}, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === undefined || v === null || v === false) continue;
    if (k === "class") el.className = v;
    else if (k === "style") el.style.cssText = v;
    else if (k.startsWith("on") && typeof v === "function") el.addEventListener(k.slice(2), v);
    else el.setAttribute(k, v === true ? "" : String(v));
  }
  for (const kid of kids.flat()) {
    if (kid === null || kid === undefined || kid === false) continue;
    el.append(kid instanceof Node ? kid : document.createTextNode(String(kid)));
  }
  return el;
}

const fmtNum = (n) => Number(n || 0).toLocaleString("en-US");
const fmtCompact = (n) => {
  const v = Number(n || 0);
  if (v >= 1_000_000) return `${(v / 1_000_000).toFixed(2)}M`;
  if (v >= 1_000) return `${(v / 1_000).toFixed(1)}k`;
  return String(v);
};

const S = {
  personas: [],
  plans: [],
  doctor: null,
  runs: [],
  currentRunId: null,
  currentRun: null,
  selectedShot: {}, // persona -> filename
  openDrawers: {}, // persona -> boolean (bottom collapsible stream-findings state)
  scopeFilter: "all",
  severityFilter: "all",
  searchQuery: "",
  selectedIssueKey: "",
  highlightedFindingTitle: "",
  deviceFilter: "all",
  activeDeviceId: "",
  hoveredPersona: "",
  showHotspots: true,
  activeTab: "issues",
  sbsOpen: false,
  sbsMobile: "",
  sbsDesktop: "",
  sbsIndex: 0,
  lightboxCtx: null, // { runId, card, index }
  pollTimer: null,
  scrollObserver: null,
};

async function apiGet(path) {
  const r = await fetch(path, { headers: { Accept: "application/json" } });
  const data = await r.json();
  if (!r.ok) throw new Error(data.error || `HTTP ${r.status}`);
  return data;
}

async function apiPost(path, body = {}) {
  const r = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Studio": "1" },
    body: JSON.stringify(body),
  });
  const data = await r.json();
  if (!r.ok) throw new Error(data.error || `HTTP ${r.status}`);
  return data;
}

// ---------- Accessible Copy Helper (Modern Web Guidance copy-button) ----------

const copyTimers = new WeakMap();
let lastCopyAnnounce = "";

function legacyCopyText(text) {
  const field = Object.assign(document.createElement("textarea"), { value: text });
  field.setAttribute("readonly", "");
  field.style.cssText = "position:fixed;inset-block-start:0;opacity:0";
  document.body.append(field);
  field.select();
  try {
    return document.execCommand("copy");
  } finally {
    field.remove();
  }
}

async function copyTextWithFeedback(button, text) {
  if (!text) return;
  let ok = false;
  try {
    await navigator.clipboard.writeText(text);
    ok = true;
  } catch {
    ok = legacyCopyText(text);
  }

  const tip = button.nextElementSibling;
  const iconSlot = button.querySelector(".btn-svg");
  clearTimeout(copyTimers.get(button));
  button.removeAttribute("data-copied");
  button.removeAttribute("data-failed");

  let msg = ok ? "已複製" : "複製失敗";
  if (msg === lastCopyAnnounce) msg += "\u00A0"; // VoiceOver repeat announcement fix
  lastCopyAnnounce = msg;

  if (tip) tip.textContent = "";
  if (iconSlot && ok) iconSlot.innerHTML = ICONS.check;
  void button.offsetWidth;
  button.setAttribute(ok ? "data-copied" : "data-failed", "");
  if (tip) requestAnimationFrame(() => { tip.textContent = msg; });

  copyTimers.set(
    button,
    setTimeout(() => {
      button.removeAttribute("data-copied");
      button.removeAttribute("data-failed");
      if (tip) tip.textContent = "";
      if (iconSlot) iconSlot.innerHTML = ICONS.copy;
    }, 1800)
  );
}

function buildFixPrompt(url, issue, hitContext = "") {
  const lines = [
    `請協助修復以下網頁雙端測試發現的問題：`,
    `- 受測網址：${url || "(本機專案)"}`,
    `- 問題現象：${issue.title}`,
    `- 嚴重等級：${issue.severity || "minor"}${issue.screen ? `（畫面：${issue.screen}）` : ""}`,
  ];
  if (hitContext) lines.push(`- 命中裝置與截圖：${hitContext}`);
  if (issue.root_cause || issue.detail) lines.push(`- 問題癥結：${issue.root_cause || issue.detail}`);
  if (issue.fix) lines.push(`- 建議修正方向：${issue.fix}`);
  return lines.join("\n");
}

function makeCopyFixButton(url, issue, hitContext = "", labelText = "複製修復指令") {
  const btn = h(
    "button",
    {
      type: "button",
      class: "sh-btn outline xs",
      "aria-label": `${labelText}：${issue.title}`,
      onclick: (ev) => {
        ev.stopPropagation();
        copyTextWithFeedback(btn, buildFixPrompt(url, issue, hitContext));
      },
    },
    iconNode("copy", "muted"),
    h("span", {}, labelText)
  );
  return h("span", { class: "copy-wrap" }, btn, h("span", { class: "copy-tip", role: "status" }));
}

// ---------- Static Icons, Resizable Split Pane & Dialog Setup ----------

function mountStaticIcons() {
  $("#brand-icon").innerHTML = ICONS.brand("a");
  $("#icon-globe").innerHTML = ICONS.globe;
  $("#icon-search").innerHTML = ICONS.search;
  $("#icon-sliders").innerHTML = ICONS.sliders;
  $("#icon-sliders-view").innerHTML = ICONS.sliders;
  $("#icon-chevron").innerHTML = ICONS.chevronDown;
  $("#icon-chevron-report").innerHTML = ICONS.chevronDown;
  $("#icon-download").innerHTML = ICONS.download;
  $("#icon-play").innerHTML = ICONS.play;
  $("#icon-stop").innerHTML = ICONS.stop;
  $("#icon-rerun").innerHTML = ICONS.rotateCcw;
  $("#theme-toggle").innerHTML = ICONS.sunMoon;
  $("#icon-empty").innerHTML = ICONS.brand("b");
}

function stepCardFrame(personaId, delta) {
  if (!S.currentRun) return;
  const card = (S.currentRun.cards || []).find((c) => c.persona === personaId);
  if (!card || !card.screenshots.length) return;
  const curFile = (S.selectedShot[personaId] && card.screenshots.includes(S.selectedShot[personaId]))
    ? S.selectedShot[personaId]
    : card.latest_screen;
  const curIdx = Math.max(0, card.screenshots.indexOf(curFile));
  const nextIdx = Math.max(0, Math.min(card.screenshots.length - 1, curIdx + delta));
  if (nextIdx === curIdx) return;
  const nextFile = card.screenshots[nextIdx];
  if (nextFile === card.latest_screen) delete S.selectedShot[personaId];
  else S.selectedShot[personaId] = nextFile;
  renderVerticalStream(S.currentRun);
}

function initFormAndDialog() {
  const dialog = $("#inspector-dialog");
  $("#dialog-close").addEventListener("click", () => dialog.close());
  dialog.addEventListener("close", () => {
    S.lightboxCtx = null;
    dialog.classList.remove("is-map-modal");
    $("#dialog-body").replaceChildren();
  });

  // 阻斷 Safari / macOS WKWebView 觸控板滾輪從 Modal / backdrop 穿透到背景頁
  dialog.addEventListener("wheel", (ev) => {
    if (dialog.classList.contains("is-map-modal")) {
      ev.preventDefault();
      return;
    }
    const body = $("#dialog-body");
    if (!body || !body.contains(ev.target)) {
      ev.preventDefault();
      return;
    }
    const canScrollY = body.scrollHeight > body.clientHeight + 1;
    const canScrollX = body.scrollWidth > body.clientWidth + 1;
    if (!canScrollY && !canScrollX) {
      ev.preventDefault();
      return;
    }
    if (canScrollY && ev.deltaY !== 0) {
      const atTop = body.scrollTop <= 0 && ev.deltaY < 0;
      const atBottom = body.scrollTop + body.clientHeight >= body.scrollHeight - 1 && ev.deltaY > 0;
      if (atTop || atBottom) ev.preventDefault();
    }
  }, { passive: false });

  if (!("closedBy" in HTMLDialogElement.prototype)) {
    dialog.addEventListener("click", (ev) => {
      if (ev.target !== dialog) return;
      const r = dialog.getBoundingClientRect();
      const inside = r.top <= ev.clientY && ev.clientY <= r.bottom && r.left <= ev.clientX && ev.clientX <= r.right;
      if (!inside) dialog.close();
    });
  }

  $("#dialog-prev").addEventListener("click", () => stepLightbox(-1));
  $("#dialog-next").addEventListener("click", () => stepLightbox(1));

  // Global IME-safe keyboard shortcuts (Modern Web Guidance ime-safe-enter-submit)
  document.addEventListener("keydown", (ev) => {
    if (ev.isComposing || ev.keyCode === 229) return;

    if (dialog.open && S.lightboxCtx) {
      if (ev.key === "ArrowLeft") {
        ev.preventDefault();
        stepLightbox(-1);
      } else if (ev.key === "ArrowRight") {
        ev.preventDefault();
        stepLightbox(1);
      }
      return;
    }

    const tag = (ev.target && ev.target.tagName) ? ev.target.tagName.toLowerCase() : "";
    const isTyping = tag === "input" || tag === "textarea" || tag === "select" || (ev.target && ev.target.isContentEditable);
    if (isTyping) return;

    if (ev.key === "/" && !ev.metaKey && !ev.ctrlKey && !ev.altKey) {
      ev.preventDefault();
      $("#target-url").focus();
      $("#target-url").select();
    } else if (ev.key === "[" || ev.key === "]") {
      const targetPersona = S.hoveredPersona || S.activeDeviceId;
      if (targetPersona) {
        ev.preventDefault();
        stepCardFrame(targetPersona, ev.key === "[" ? -1 : 1);
      }
    }
  });

  // Cmd/Ctrl+Enter inside custom goal textarea
  $("#custom-goal").addEventListener("keydown", (ev) => {
    if (ev.isComposing || ev.keyCode === 229) return;
    if (ev.key === "Enter" && (ev.metaKey || ev.ctrlKey)) {
      ev.preventDefault();
      $("#launch-form").requestSubmit();
    }
  });

  const urlInput = $("#target-url");
  urlInput.addEventListener("blur", () => {
    if (urlInput.value && !urlInput.validity.valid) {
      $("#url-error").dataset.forceShow = "true";
      urlInput.setAttribute("aria-invalid", "true");
    }
  });
  urlInput.addEventListener("input", () => {
    if (urlInput.validity.valid) {
      $("#url-error").dataset.forceShow = "false";
      urlInput.setAttribute("aria-invalid", "false");
    }
  });
}

// ---------- Environment Doctor & Pre-run Token Estimator ----------

async function refreshDoctor() {
  try {
    const d = await apiGet("/api/doctor");
    S.doctor = d;

    const setBadge = (el, ok, text) => {
      el.hidden = false;
      el.className = `sh-badge ${ok ? "ok" : "outline"}`;
      el.replaceChildren(h("span", { class: "dot" }), text);
    };

    setBadge($("#doc-pw"), d.playwright, d.playwright ? "Playwright 就緒" : "Playwright 未就緒");
    $("#btn-install-pw").hidden = d.playwright || (d.setup && d.setup.status === "running");

    setBadge($("#doc-agy"), d.antigravity_bridge, d.antigravity_bridge ? "Antigravity 已連線" : "Antigravity 離線");
    if (d.gh_authenticated || d.copilot_cli) {
      setBadge($("#doc-gh"), true, d.copilot_cli ? `Copilot (${d.gh_account || "就緒"})` : `GitHub (${d.gh_account})`);
    } else {
      $("#doc-gh").hidden = true;
    }

    S.doctor = d;
    applyModeAvailability(d);
    if (!S._modeInit) {
      S._modeInit = true;
      $("#mode-select").value = d.antigravity_bridge ? "antigravity" : "robot";
    }
    ensureAvailableMode();

    if (d.setup && d.setup.status === "running") {
      $("#setup-log-box").hidden = false;
      $("#setup-log-pre").textContent = d.setup.log || "";
    }
  } catch {
    $("#doc-pw").textContent = "連線異常";
  }
}

function selectedPersonas() {
  return $$('input[name="persona"]:checked').map((cb) => cb.value);
}

function updateConfigSummaryAndEstimate() {
  const chosen = new Set(selectedPersonas());
  let mCount = 0;
  let dCount = 0;
  for (const p of S.personas) {
    if (!chosen.has(p.id)) continue;
    if (p.form_factor === "desktop") dCount++;
    else mCount++;
  }
  $("#config-summary-text").textContent = `${mCount} 手機 · ${dCount} 桌機`;

  const totalDevices = mCount + dCount;
  const mode = $("#mode-select").value;
  const steps = Number($("#depth-select").value || 8);
  const estEl = $("#token-estimate");

  if (mode === "robot" || totalDevices === 0) {
    estEl.textContent = "預估 0 tokens";
    return;
  }
  const perStepTokens = mode === "gh_models" ? 2800 : mode === "antigravity" ? 16000 : 12000;
  const est = totalDevices * steps * perStepTokens;
  estEl.textContent = `預估淨消耗 ~${fmtCompact(est)} tokens`;
}

function updateModeControls() {
  const m = $("#mode-select").value;
  const wrap = $("#api-extra-wrap");
  const customFields = $("#custom-api-fields");
  const mInput = $("#model-input");

  wrap.hidden = m === "robot" || m === "copilot" || m === "desktop_ai";
  customFields.hidden = m !== "agent";
  if (m === "antigravity" && !["flash_lite", "flash", "pro"].includes(mInput.value)) mInput.value = "flash";
  else if (m === "gh_models" && !mInput.value.includes("/")) mInput.value = "openai/gpt-4.1-mini";
  else if (m === "agent" && (mInput.value === "flash" || mInput.value.includes("/"))) mInput.value = "sonnet";
  updateConfigSummaryAndEstimate();
}

const MODE_REASONS = {
  antigravity: ["antigravity_bridge", "需從 Antigravity 內建終端機啟動"],
  copilot: ["copilot_cli", "未找到 copilot CLI"],
  agent: ["claude_cli", "未找到 claude CLI"],
  gh_models: ["gh_authenticated", "gh 尚未登入"],
};

function applyModeAvailability(d) {
  $$("#mode-select option").forEach((o) => {
    if (!o.dataset.label) o.dataset.label = o.textContent;
    const r = MODE_REASONS[o.value];
    const bad = r && !d[r[0]] && !(o.value === "agent" && d.api_key_in_env);
    o.disabled = !!bad;
    o.textContent = bad ? `${o.dataset.label}（不可用：${r[1]}）` : o.dataset.label;
  });
}

function ensureAvailableMode() {
  const sel = $("#mode-select");
  const cur = sel.selectedOptions[0];
  if (!cur || cur.disabled) sel.value = "robot";
  updateModeControls();
}

function populateComposerFromRun(run) {
  if (!run) return;
  if (run.url && run.url.startsWith("http")) {
    $("#target-url").value = run.url;
    $("#target-url").dispatchEvent(new Event("input", { bubbles: true }));
  }
  if (run.mode && $$("#mode-select option").some((o) => o.value === run.mode)) {
    $("#mode-select").value = run.mode;
  }
  ensureAvailableMode();
  if (run.plan && $$("#plan-select option").some((o) => o.value === run.plan)) {
    $("#plan-select").value = run.plan;
    $("#custom-goal-wrap").hidden = run.plan !== "custom";
  }
  if (run.custom_goal) {
    $("#custom-goal").value = run.custom_goal;
  }
  if (Array.isArray(run.personas) && run.personas.length) {
    const set = new Set(run.personas);
    $$('input[name="persona"]').forEach((cb) => { cb.checked = set.has(cb.value); });
    updateConfigSummaryAndEstimate();
  }
  const fb = $("#form-feedback");
  fb.className = "feedback-inline";
  fb.textContent = "已帶入此紀錄的網址與裝置設定，點擊「開始測試」即可重測。";
  $("#btn-launch").focus();
}

// ---------- Composer Drawer Setup ----------

function renderPersonasAndPlans() {
  const planSel = $("#plan-select");
  planSel.replaceChildren(...S.plans.map((p) => h("option", { value: p.id }, p.name)));
  const syncPlan = () => {
    const cur = S.plans.find((p) => p.id === planSel.value) || S.plans[0];
    $("#plan-desc").textContent = cur ? cur.description : "";
    $("#custom-goal-wrap").hidden = planSel.value !== "custom";
  };
  planSel.addEventListener("change", () => {
    syncPlan();
    applyRecommendedPersonas();
  });
  syncPlan();

  const renderList = (box, list) => {
    box.replaceChildren(
      ...list.map((p) =>
        h(
          "label",
          { class: "persona-row" },
          h("input", {
            type: "checkbox",
            name: "persona",
            value: p.id,
            onchange: () => {
              $("#persona-error").dataset.forceShow = "false";
              updateConfigSummaryAndEstimate();
            },
          }),
          h(
            "div",
            { class: "persona-info" },
            h(
              "div",
              { class: "persona-title" },
              iconNode(p.form_factor === "desktop" ? "monitor" : "smartphone", "muted"),
              p.id,
              h("span", { class: "sh-badge" }, p.viewport || p.emulate),
              p.theme === "dark" ? h("span", { class: "sh-badge outline" }, "深色") : null
            ),
            h("span", { class: "persona-sub" }, `${p.name} · ${p.locale}`)
          )
        )
      )
    );
  };

  renderList($("#personas-mobile"), S.personas.filter((p) => p.form_factor !== "desktop"));
  renderList($("#personas-desktop"), S.personas.filter((p) => p.form_factor === "desktop"));
  applyRecommendedPersonas();
}

function applyRecommendedPersonas() {
  const cur = S.plans.find((p) => p.id === $("#plan-select").value) || S.plans[0];
  const rec = new Set((cur && cur.recommended_personas) || []);
  $$('input[name="persona"]').forEach((cb) => { cb.checked = rec.has(cb.value); });
  updateConfigSummaryAndEstimate();
}

// ---------- History & Polling ----------

async function refreshRunsList(selectId = null) {
  const data = await apiGet("/api/runs");
  S.runs = data.runs || [];
  const sel = $("#history-select");
  if (!S.runs.length) {
    sel.replaceChildren(h("option", { value: "" }, "尚無測試紀錄"));
    return;
  }
  sel.replaceChildren(
    ...S.runs.map((r) => {
      const host = (r.url || "").replace(/^https?:\/\//, "").slice(0, 28);
      return h("option", { value: r.run_id }, `${r.run_id.replace(/^web-/, "")} · ${host || "歷史紀錄"}`);
    })
  );
  const target = selectId || S.currentRunId || S.runs[0].run_id;
  if (target) {
    sel.value = target;
    await loadRun(target);
  }
}

async function loadRun(runId) {
  if (!runId) return;
  S.currentRunId = runId;
  const run = await apiGet(`/api/runs/${encodeURIComponent(runId)}`);
  S.currentRun = run;
  renderWorkspace(run);
  clearTimeout(S.pollTimer);
  if (isActiveRun(run)) {
    S.pollTimer = setTimeout(() => loadRun(runId), 1800);
  }
}

function screenUrl(runId, persona, file) {
  return `/api/runs/${encodeURIComponent(runId)}/screen?persona=${encodeURIComponent(persona)}&file=${encodeURIComponent(file)}`;
}

// ---------- Rendering Split Workbench ----------

const SEV_META = {
  blocker: { label: "阻斷", cls: "bad" },
  major: { label: "重大", cls: "warn" },
  minor: { label: "次要", cls: "outline" },
  cosmetic: { label: "微瑕", cls: "outline" },
};

const SCOPE_LABELS = {
  both: "雙端共通",
  mobile_only: "僅手機端",
  desktop_only: "僅桌機端",
};

const STATUS_META = {
  queued: { label: "排隊中", cls: "outline" },
  running: { label: "測試進行中", cls: "warn" },
  done: { label: "已完成", cls: "ok" },
  failed: { label: "執行異常", cls: "bad" },
  stopped: { label: "已停止", cls: "outline" },
  waiting_agent: { label: "等待 Desktop AI", cls: "outline" },
};

const isActiveRun = (run) => ["running", "queued", "waiting_agent"].includes(run.status);

function renderAgentPanel(run) {
  const panel = $("#agent-prompt-panel");
  const on = run.mode === "desktop_ai";
  panel.hidden = !on;
  if (!on) return;
  const cards = run.cards || [];
  const done = cards.filter((c) => c.status === "done").length;
  const phase = {
    waiting_agent: "等待 Desktop AI 開始…（請複製提示詞貼給它）",
    running: `Desktop AI 測試中：${done} / ${cards.length} 個裝置完成`,
    completed: "Desktop AI 已完成，結果已匯入",
    stopped: "已停止",
    failed: "執行異常",
  }[run.status] || run.status;
  $("#agent-phase").textContent = phase;
  const ta = $("#agent-prompt-text");
  if (run.agent_prompt && ta.dataset.run !== `${run.run_id}:${run.agent_prompt.length}`) {
    ta.value = run.agent_prompt;
    ta.dataset.run = `${run.run_id}:${run.agent_prompt.length}`;
  }
  $("#btn-regen-prompt").hidden = run.status !== "waiting_agent" && run.status !== "running";
}

function renderWorkspace(run) {
  const running = isActiveRun(run);
  renderAgentPanel(run);
  $("#empty-stage").hidden = true;
  $("#run-workspace").hidden = false;
  $("#btn-rerun-cfg").hidden = running || !run.url || !run.url.startsWith("http");
  $("#btn-stop").hidden = !running;
  $("#btn-launch").disabled = running;

  const cards = run.cards || [];
  const doneCount = cards.filter((c) => c.status === "done").length;
  const pct = cards.length ? Math.round((doneCount / cards.length) * 100) : 0;
  const tu = run.token_usage || { available: false, total_tokens: 0 };

  const st = runStats(run);
  const verdict = verdictFor(run, st);
  const badge = $("#verdict-badge");
  badge.textContent = verdict.badge;
  badge.dataset.tone = verdict.tone;
  $("#verdict-title").textContent = verdict.title;
  $("#verdict-sub").textContent = `${run.url || run.run_id} · ${run.created_at || ""}`;
  $("#verdict-sub").title = run.url || run.run_id;

  const kpi = (label, value, tone = "") =>
    h("div", { class: `kpi${tone ? " " + tone : ""}` }, h("span", { class: "kpi-value tabular" }, value), h("span", { class: "kpi-label" }, label));
  $("#kpi-row").replaceChildren(
    kpi("阻斷問題", st.blocker, st.blocker ? "bad" : "ok"),
    kpi("重大問題", st.major, st.major ? "warn" : "ok"),
    kpi("其他問題", st.other),
    kpi("手機評分", st.mAvg, "score"),
    kpi("桌機評分", st.dAvg, "score")
  );
  const allFlows = cards.flatMap((c) => (c.findings && Array.isArray(c.findings.flows) ? c.findings.flows.filter((f) => f && f.name) : []));
  const doneFlows = allFlows.filter((f) => f.completed === true).length;
  const flowSuffix = allFlows.length ? ` · 流程覆蓋 ${doneFlows}/${allFlows.length}` : "";

  $("#metric-progress-bar").parentElement.hidden = !running;
  $("#metric-progress-bar").style.width = `${Math.max(12, pct)}%`;
  $("#verdict-foot").textContent = running
    ? `執行中 · 已完成 ${doneCount}/${cards.length} 台裝置${flowSuffix}`
    : `${cards.length} 台裝置 · 雙端共通 ${st.both} · 僅手機 ${st.mobileOnly} · 僅桌機 ${st.desktopOnly} · ${
        tu.available && tu.total_tokens ? `Token ${fmtCompact(tu.total_tokens)}` : "0 Token"
      }${flowSuffix}`;
  $("#tab-issues-count").textContent = st.total;
  $("#tab-devices-count").textContent = cards.length;
  $("#btn-open-map").disabled = !run.has_map;

  renderDeviceNav(run);
  if (S.sbsOpen) renderSideBySide(run);
  renderDigest(run);
  renderVerticalStream(run);
  syncExpandAllButtonLabel(run);
}

function runStats(run) {
  const cd = run.cross_device || { counts: {}, avg_score: {}, items: [] };
  const items = cd.items || [];
  const blocker = items.filter((x) => x.severity === "blocker").length;
  const major = items.filter((x) => x.severity === "major").length;
  const fmt = (v) => (v === null || v === undefined ? "—" : String(v));
  return {
    items,
    total: items.length,
    blocker,
    major,
    other: items.length - blocker - major,
    both: (cd.counts && cd.counts.both) || 0,
    mobileOnly: (cd.counts && cd.counts.mobile_only) || 0,
    desktopOnly: (cd.counts && cd.counts.desktop_only) || 0,
    mAvg: fmt(cd.avg_score && cd.avg_score.mobile),
    dAvg: fmt(cd.avg_score && cd.avg_score.desktop),
  };
}

function verdictFor(run, st) {
  if (run.status === "waiting_agent") return { tone: "run", badge: "等待中", title: "等待 Desktop AI 開始測試…" };
  if (isActiveRun(run)) return { tone: "run", badge: "進行中", title: "測試進行中…" };
  if (run.status === "failed") return { tone: "bad", badge: "異常", title: "測試執行異常，請查看裝置畫面中的紀錄" };
  if (st.blocker) return { tone: "bad", badge: "未通過", title: `發現 ${st.blocker} 項阻斷問題，建議優先修正` };
  if (st.major) return { tone: "warn", badge: "需改善", title: `發現 ${st.major} 項重大問題，請安排修正` };
  if (st.total) return { tone: "ok", badge: "大致通過", title: `無阻斷或重大問題，另有 ${st.other} 項次要問題` };
  return { tone: "ok", badge: "通過", title: "未發現問題" };
}

function renderDeviceNav(run) {
  const rail = $("#device-nav-rail");
  const cards = run.cards || [];
  if (!S.activeDeviceId && cards.length) {
    S.activeDeviceId = cards[0].persona;
  }

  rail.replaceChildren(
    ...cards.map((c) => {
      const issuesCount = (c.findings && Array.isArray(c.findings.issues)) ? c.findings.issues.length : 0;
      const hasBlocker = (c.findings && Array.isArray(c.findings.issues)) && c.findings.issues.some((i) => i.severity === "blocker");
      const scoreVal = c.findings && typeof c.findings.score === "number" ? `${c.findings.score}分` : null;
      const isCurrent = S.activeDeviceId === c.persona;

      return h(
        "button",
        {
          type: "button",
          class: "device-chip tabular",
          "data-nav-persona": c.persona,
          "aria-current": isCurrent ? "true" : "false",
          title: `${c.persona} · ${c.device}（點擊捲動至右側卡片）`,
          onclick: () => jumpToDeviceScreen(c.persona, null),
        },
        iconNode(c.form_factor === "desktop" ? "monitor" : "smartphone", "muted"),
        h("span", {}, c.persona),
        h(
          "span",
          { class: "device-chip-meta" },
          scoreVal ? `${scoreVal} · ${issuesCount}項` : (c.status === "running" ? `${c.screenshots.length}步` : `${issuesCount}項`)
        ),
        hasBlocker ? h("span", { class: "step-issue-dot bad", title: "含阻斷級問題" }) : null
      );
    })
  );
}

function setupStreamScrollSpy() {
  if (S.scrollObserver) S.scrollObserver.disconnect();
  const cards = $$(".stream-card", $("#live-stream"));
  if (!cards.length) return;

  S.scrollObserver = new IntersectionObserver(
    (entries) => {
      for (const entry of entries) {
        if (entry.isIntersecting) {
          const pid = entry.target.getAttribute("data-persona");
          if (pid && pid !== S.activeDeviceId) {
            S.activeDeviceId = pid;
            $$("[data-nav-persona]").forEach((btn) => {
              btn.setAttribute("aria-current", btn.dataset.navPersona === pid ? "true" : "false");
            });
          }
          break;
        }
      }
    },
    { rootMargin: "-22% 0px -58% 0px", threshold: 0 }
  );
  cards.forEach((el) => S.scrollObserver.observe(el));
}

function setTab(name) {
  S.activeTab = name;
  $$(".tab-btn").forEach((b) => b.setAttribute("aria-selected", b.dataset.tab === name ? "true" : "false"));
  $("#tabpanel-issues").hidden = name !== "issues";
  $("#tabpanel-devices").hidden = name !== "devices";
}

function jumpToDeviceScreen(personaId, screenTag, issueTitle = "") {
  setTab("devices");
  if (S.deviceFilter !== "all") {
    S.deviceFilter = "all";
    $$("#device-filter .seg-btn").forEach((b) => b.classList.toggle("active", b.dataset.ff === "all"));
  }
  S.activeDeviceId = personaId;
  if (screenTag !== null || issueTitle) {
    S.openDrawers[personaId] = true;
  }
  S.highlightedFindingTitle = issueTitle || "";

  if (screenTag && S.currentRun) {
    const card = (S.currentRun.cards || []).find((c) => c.persona === personaId);
    if (card) {
      const pad = String(screenTag).padStart(2, "0");
      const match = card.screenshots.find((fn) => fn.replace(/\.(png|svg)$/, "") === pad);
      if (match) S.selectedShot[personaId] = match;
    }
  }
  if (S.currentRun) {
    renderDeviceNav(S.currentRun);
    renderVerticalStream(S.currentRun);
    syncExpandAllButtonLabel(S.currentRun);
  }
  const el = document.getElementById(`device-card-${personaId}`);
  if (el) {
    el.scrollIntoView({ behavior: "smooth", block: "start" });
    el.classList.add("flash-focus");
    setTimeout(() => el.classList.remove("flash-focus"), 1500);
  }
}

function renderDigest(run) {
  const listEl = $("#digest-list");
  const q = S.searchQuery.trim().toLowerCase();
  const rawItems = (run.cross_device && run.cross_device.items) || [];

  const filtered = rawItems.filter((it) => {
    if (S.scopeFilter !== "all" && it.scope !== S.scopeFilter) return false;
    if (S.severityFilter === "major" ? !["blocker", "major"].includes(it.severity) : S.severityFilter !== "all" && it.severity !== S.severityFilter) return false;
    if (q) {
      const hay = `${it.title || ""} ${it.screen || ""} ${it.root_cause || ""} ${it.fix || ""} ${(it.mobile_hits || []).map((x) => x.persona).join(" ")} ${(it.desktop_hits || []).map((x) => x.persona).join(" ")}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });

  $("#digest-count-badge").textContent = `${filtered.length} / ${rawItems.length} 項`;

  if (!filtered.length) {
    const running = isActiveRun(run);
    listEl.replaceChildren(
      h("div", { class: "muted-note", style: "padding: 8px 2px;" }, running ? "正在即時探索與彙整重點問題…" : "目前篩選或搜尋條件下無符合問題。")
    );
    return;
  }

  listEl.replaceChildren(
    ...filtered.slice(0, 60).map((it, idx) => {
      const sev = SEV_META[it.severity] || SEV_META.minor;
      const hits = [...(it.mobile_hits || []), ...(it.desktop_hits || [])];
      const issueKey = `${idx}:${it.title}`;
      const isSelected = S.selectedIssueKey === issueKey;
      const hitSummary = hits
        .map((x) => `${x.persona}${x.screens && x.screens.length ? `(#${x.screens.join(",#")})` : ""}`)
        .join(", ");

      return h(
        "div",
        { class: `digest-item-card${isSelected ? " is-selected" : ""}` },
        h(
          "button",
          {
            type: "button",
            class: "digest-jump-area",
            "aria-expanded": isSelected ? "true" : "false",
            title: "點擊展開癥結、修正方式與對應裝置",
            onclick: () => {
              S.selectedIssueKey = isSelected ? "" : issueKey;
              renderDigest(run);
            },
          },
          h(
            "div",
            { class: "digest-row-top" },
            h("span", { class: `sh-badge ${sev.cls}` }, sev.label),
            h("span", { class: "sh-badge outline" }, SCOPE_LABELS[it.scope] || it.scope),
            it.screen ? h("span", { class: "sh-badge" }, it.screen) : null
          ),
          h("div", { class: "digest-title" }, it.title),
          isSelected && it.root_cause ? h("div", { class: "digest-meta-line" }, h("b", {}, "癥結："), it.root_cause) : null,
          isSelected && it.fix ? h("div", { class: "digest-meta-line" }, h("b", {}, "修正："), it.fix) : null
        ),
        isSelected
          ? h(
              "div",
              { class: "digest-foot" },
              h(
                "div",
                { class: "hit-pills" },
                ...hits.map((hit) => {
                  const s0 = hit.screens && hit.screens[0] ? hit.screens[0] : null;
                  return h(
                    "button",
                    {
                      type: "button",
                      class: "hit-pill tabular",
                      title: `查看 ${hit.persona} (${hit.device})${s0 ? ` #${s0}` : ""} 的畫面`,
                      onclick: () => jumpToDeviceScreen(hit.persona, s0, it.title),
                    },
                    `${hit.persona}${s0 ? ` #${String(s0).padStart(2, "0")}` : ""}`
                  );
                })
              ),
              makeCopyFixButton(run.url, it, hitSummary, "複製修復指令")
            )
          : null
      );
    })
  );
}

function renderSideBySide(run) {
  const box = $("#sbs-body");
  const mCards = (run.cards || []).filter((c) => c.form_factor !== "desktop" && c.screenshots.length);
  const dCards = (run.cards || []).filter((c) => c.form_factor === "desktop" && c.screenshots.length);

  if (!S.sbsMobile || !mCards.some((c) => c.persona === S.sbsMobile)) S.sbsMobile = mCards[0] ? mCards[0].persona : "";
  if (!S.sbsDesktop || !dCards.some((c) => c.persona === S.sbsDesktop)) S.sbsDesktop = dCards[0] ? dCards[0].persona : "";

  const mCur = mCards.find((c) => c.persona === S.sbsMobile);
  const dCur = dCards.find((c) => c.persona === S.sbsDesktop);
  const maxLen = Math.max(mCur ? mCur.screenshots.length : 0, dCur ? dCur.screenshots.length : 0);
  if (S.sbsIndex >= maxLen) S.sbsIndex = Math.max(0, maxLen - 1);

  if (!maxLen) {
    box.replaceChildren(h("p", { class: "muted-note" }, "等待雙端截圖產出後即可並排檢視。"));
    return;
  }

  const mFile = mCur ? mCur.screenshots[Math.min(S.sbsIndex, mCur.screenshots.length - 1)] : null;
  const dFile = dCur ? dCur.screenshots[Math.min(S.sbsIndex, dCur.screenshots.length - 1)] : null;

  box.replaceChildren(
    h(
      "div",
      { class: "sbs-bar" },
      mCards.length
        ? h(
            "select",
            { class: "sh-select sm", "aria-label": "選擇並排手機角色", onchange: (e) => { S.sbsMobile = e.target.value; renderSideBySide(run); } },
            ...mCards.map((c) => h("option", { value: c.persona, selected: c.persona === S.sbsMobile }, `手機：${c.persona} (${c.device})`))
          )
        : null,
      dCards.length
        ? h(
            "select",
            { class: "sh-select sm", "aria-label": "選擇並排桌機角色", onchange: (e) => { S.sbsDesktop = e.target.value; renderSideBySide(run); } },
            ...dCards.map((c) => h("option", { value: c.persona, selected: c.persona === S.sbsDesktop }, `桌機：${c.persona} (${c.device})`))
          )
        : null,
      h(
        "button",
        {
          type: "button",
          class: "sh-btn outline sm",
          disabled: S.sbsIndex <= 0,
          onclick: () => { S.sbsIndex = Math.max(0, S.sbsIndex - 1); renderSideBySide(run); },
        },
        "上一步"
      ),
      h("input", {
        type: "range",
        class: "sbs-slider",
        min: 0,
        max: Math.max(0, maxLen - 1),
        value: S.sbsIndex,
        "aria-label": "同步步驟滑桿",
        oninput: (e) => { S.sbsIndex = Number(e.target.value); renderSideBySide(run); },
      }),
      h("span", { class: "sh-badge tabular" }, `步驟 #${String(S.sbsIndex + 1).padStart(2, "0")} / ${maxLen}`),
      h(
        "button",
        {
          type: "button",
          class: "sh-btn outline sm",
          disabled: S.sbsIndex >= maxLen - 1,
          onclick: () => { S.sbsIndex = Math.min(maxLen - 1, S.sbsIndex + 1); renderSideBySide(run); },
        },
        "下一步"
      )
    ),
    h(
      "div",
      { class: "sbs-grid" },
      h(
        "div",
        { class: "sbs-frame" },
        h("div", { class: "muted-note" }, mCur ? `${mCur.persona} · ${mCur.device} (${mFile || ""})` : "未選擇手機角色"),
        mFile ? h("img", { src: screenUrl(run.run_id, mCur.persona, mFile), alt: `${mCur.persona} ${mFile}` }) : null
      ),
      h(
        "div",
        { class: "sbs-frame" },
        h("div", { class: "muted-note" }, dCur ? `${dCur.persona} · ${dCur.device} (${dFile || ""})` : "未選擇桌機角色"),
        dFile ? h("img", { src: screenUrl(run.run_id, dCur.persona, dFile), alt: `${dCur.persona} ${dFile}` }) : null
      )
    )
  );
}

function buildHotspotNodes(ev) {
  if (!S.showHotspots || !ev || !Array.isArray(ev.size) || ev.size[0] <= 0 || ev.size[1] <= 0) return [];
  const [vw, vh] = ev.size;
  const nodes = [];
  if (Array.isArray(ev.bounds) && ev.bounds.length === 4) {
    const [x1, y1, x2, y2] = ev.bounds;
    const left = Math.max(0, Math.min(100, (x1 / vw) * 100));
    const top = Math.max(0, Math.min(100, (y1 / vh) * 100));
    const width = Math.max(1, Math.min(100 - left, ((x2 - x1) / vw) * 100));
    const height = Math.max(1, Math.min(100 - top, ((y2 - y1) / vh) * 100));
    nodes.push(h("span", { class: "hotspot-bounds", style: `left:${left}%;top:${top}%;width:${width}%;height:${height}%`, "aria-hidden": "true" }));
  }
  const pt = Array.isArray(ev.point) && ev.point.length === 2 ? ev.point : (Array.isArray(ev.from) && ev.from.length === 2 ? ev.from : null);
  if (pt) {
    const px = Math.max(0, Math.min(100, (pt[0] / vw) * 100));
    const py = Math.max(0, Math.min(100, (pt[1] / vh) * 100));
    nodes.push(h("span", { class: "hotspot-pin", style: `left:${px}%;top:${py}%`, title: ev.label || "", "aria-hidden": "true" }));
  }
  return nodes;
}

function syncExpandAllButtonLabel(run) {
  const cards = (run && run.cards) || [];
  const allOpen = cards.length > 0 && cards.every((c) => Boolean(S.openDrawers[c.persona]));
  const btn = $("#btn-expand-all-drawers");
  btn.dataset.open = allOpen ? "true" : "false";
  $("#expand-all-label").textContent = allOpen ? "全部收合診斷" : "全部展開診斷";
}

function renderVerticalStream(run) {
  const stream = $("#live-stream");
  const allCards = run.cards || [];
  const visibleCards = allCards.filter((c) => S.deviceFilter === "all" || c.form_factor === S.deviceFilter);
  $("#stream-subtitle").textContent = `顯示 ${visibleCards.length} / ${allCards.length} 台裝置 · 滑鼠懸停按 [ ] 快速切換步驟畫面`;

  stream.replaceChildren(
    ...visibleCards.map((c) => {
      const manualShot = S.selectedShot[c.persona];
      const activeShot = manualShot && c.screenshots.includes(manualShot) ? manualShot : c.latest_screen;
      const activeIdx = activeShot ? c.screenshots.indexOf(activeShot) : -1;
      const activeTag = activeShot ? activeShot.replace(/\.(png|svg)$/, "") : "";
      const stMeta = STATUS_META[c.status] || STATUS_META.queued;
      const u = c.usage;
      const issues = (c.findings && Array.isArray(c.findings.issues)) ? c.findings.issues : [];
      const score = c.findings && typeof c.findings.score === "number" ? `${c.findings.score} / 10` : null;
      const summaryText = (c.findings && c.findings.summary) || "";
      const eventsMap = c.screen_events || {};
      const activeEv = activeTag ? eventsMap[activeTag] : null;

      // Map step tags ("01", "08", ...) -> issues affecting that frame
      const stepIssuesMap = {};
      for (const iss of issues) {
        for (const sn of (Array.isArray(iss.screens) ? iss.screens : [])) {
          const pad = String(sn).padStart(2, "0");
          if (!stepIssuesMap[pad]) stepIssuesMap[pad] = [];
          stepIssuesMap[pad].push(iss);
        }
      }
      const activeStepIssues = activeTag ? (stepIssuesMap[activeTag] || []) : [];

      const tokenBadge = u
        ? h(
            "span",
            {
              class: "sh-badge outline tabular",
              title:
                u.total_tokens === 0
                  ? "極速巡檢：0 Token"
                  : `新增輸入 ${fmtNum(u.input_tokens)} · 輸出 ${fmtNum(u.output_tokens)} · 快取讀取 ${fmtNum(u.cache_read_tokens)}（共 ${u.turns || 0} 回合）`,
            },
            iconNode("coins", "muted"),
            u.total_tokens === 0 ? "0 tokens" : `${fmtCompact(u.total_tokens)} tokens · ${u.turns || 0} 回合`
          )
        : null;

      const statusBadge = h(
        "span",
        { class: `sh-badge ${stMeta.cls}` },
        c.status === "running" ? iconNode("loader", "spin") : h("span", { class: "dot" }),
        stMeta.label
      );

      // Visual Screenshot Stage + Prev/Next Buttons + Hotspot Overlay + Step Telemetry Bar
      const visualCol = h(
        "div",
        { class: "stream-visual" },
        h(
          "div",
          {
            class: "visual-canvas",
            onclick: () => { if (activeShot) openLightbox(run.run_id, c, activeShot); },
          },
          c.screenshots.length > 1
            ? h(
                "button",
                {
                  type: "button",
                  class: "stage-nav-btn prev",
                  disabled: activeIdx <= 0,
                  "aria-label": "上一步截圖",
                  title: "上一步截圖 ([)",
                  onclick: (ev) => { ev.stopPropagation(); stepCardFrame(c.persona, -1); },
                },
                iconNode("chevronLeft")
              )
            : null,
          activeShot
            ? h(
                "div",
                { class: "shot-stage-inner" },
                h("img", { src: screenUrl(run.run_id, c.persona, activeShot), alt: `${c.device} 截圖 ${activeShot}` }),
                ...buildHotspotNodes(activeEv)
              )
            : h("span", { class: "muted-note" }, c.status === "failed" ? "瀏覽器執行中斷，請展開下方診斷查看紀錄" : "正在啟動瀏覽器並擷取首張畫面…"),
          c.screenshots.length > 1
            ? h(
                "button",
                {
                  type: "button",
                  class: "stage-nav-btn next",
                  disabled: activeIdx < 0 || activeIdx >= c.screenshots.length - 1,
                  "aria-label": "下一步截圖",
                  title: "下一步截圖 (])",
                  onclick: (ev) => { ev.stopPropagation(); stepCardFrame(c.persona, 1); },
                },
                iconNode("chevronRight")
              )
            : null,
          activeShot
            ? h(
                "button",
                {
                  type: "button",
                  class: "zoom-hint-btn",
                  "aria-label": "放大檢視高解析截圖",
                  title: "放大檢視（支援鍵盤 ← → 翻頁）",
                  onclick: (ev) => { ev.stopPropagation(); openLightbox(run.run_id, c, activeShot); },
                },
                iconNode("zoom")
              )
            : null
        ),
        activeShot
          ? h(
              "div",
              { class: "step-caption-bar" },
              h(
                "div",
                { class: "step-caption-left" },
                h("span", { class: "sh-badge accent tabular" }, `步驟 #${activeTag} / ${String(c.screenshots.length).padStart(2, "0")}`),
                h(
                  "span",
                  { class: "step-action-text" },
                  activeEv ? activeEv.label : (activeIdx === 0 ? "初始載入受測首頁畫面" : "探索結束狀態畫面")
                )
              ),
              activeStepIssues.length
                ? h(
                    "button",
                    {
                      type: "button",
                      class: `sh-badge ${activeStepIssues.some((i) => i.severity === "blocker") ? "bad" : "warn"}`,
                      style: "cursor:pointer;",
                      title: "點擊展開下方問題診斷抽屜",
                      onclick: () => {
                        S.openDrawers[c.persona] = true;
                        S.highlightedFindingTitle = activeStepIssues[0].title || "";
                        renderVerticalStream(run);
                        syncExpandAllButtonLabel(run);
                      },
                    },
                    `此步命中 ${activeStepIssues.length} 項問題 · 檢視癥結`
                  )
                : null
            )
          : null,
        c.screenshots.length
          ? h(
              "div",
              { class: "step-strip" },
              ...c.screenshots.map((fn) => {
                const tag = fn.replace(/\.(png|svg)$/, "");
                const isLatest = fn === c.latest_screen && !manualShot;
                const isSelected = fn === activeShot;
                const hitIssues = stepIssuesMap[tag] || [];
                const dotCls = hitIssues.some((i) => i.severity === "blocker")
                  ? "bad"
                  : hitIssues.some((i) => i.severity === "major")
                  ? "warn"
                  : hitIssues.length
                  ? "minor"
                  : "";
                const evInfo = eventsMap[tag];
                const pillTip = [
                  evInfo ? `動作：${evInfo.label}` : `畫面 #${tag}`,
                  ...hitIssues.map((i) => `[${(SEV_META[i.severity] || SEV_META.minor).label}] ${i.title}`),
                ].join(" ｜ ");

                return h(
                  "button",
                  {
                    type: "button",
                    class: `step-pill${isSelected ? " active" : ""}`,
                    title: pillTip,
                    onclick: () => {
                      if (fn === c.latest_screen) delete S.selectedShot[c.persona];
                      else S.selectedShot[c.persona] = fn;
                      renderVerticalStream(run);
                    },
                  },
                  `#${tag}${isLatest && c.status === "running" ? " · 最新" : ""}`,
                  dotCls ? h("span", { class: `step-issue-dot ${dotCls}`, "aria-hidden": "true" }) : null
                );
              })
            )
          : null
      );

      // Bottom Collapsible Findings Accordion
      const blockerN = issues.filter((x) => x.severity === "blocker").length;
      const majorN = issues.filter((x) => x.severity === "major").length;
      const minorN = issues.length - blockerN - majorN;
      const isOpen = Boolean(S.openDrawers[c.persona]);

      const summaryBar = summaryText
        ? h("div", { class: "stream-summary-bar" }, h("strong", {}, "重點摘要："), summaryText)
        : null;

      const navSteps = c.findings && c.findings.actions != null ? c.findings.actions : c.nav_steps;
      const flowList = c.findings && Array.isArray(c.findings.flows) ? c.findings.flows.filter((f) => f && f.name) : [];
      const flowBar = flowList.length
        ? h(
            "div",
            { class: "stream-summary-bar" },
            h(
              "strong",
              {},
              `流程覆蓋（${flowList.filter((f) => f.completed === true).length}/${flowList.length} 完成，導覽 ${navSteps ?? "?"}${c.nav_budget ? `/${c.nav_budget}` : ""} 步）：`
            ),
            ...flowList.map((f) =>
              h(
                "div",
                { style: "display:flex;align-items:center;gap:6px;margin-top:3px" },
                iconNode(f.completed === true ? "checkCircle" : "alert", "muted"),
                h("span", {}, `${f.name}：${f.start || ""} → ${f.reached || ""}${f.blocker ? `（阻擋：${f.blocker}）` : ""}`)
              )
            )
          )
        : null;
      const findingsContent = h(
        "div",
        { class: "stream-findings" },
        flowBar,
        issues.length
          ? h(
              "div",
              { class: "finding-cards" },
              ...issues.map((iss) => {
                const sev = SEV_META[iss.severity] || SEV_META.minor;
                const shots = Array.isArray(iss.screens) ? iss.screens : [];
                const causeText = iss.root_cause || iss.detail || "";
                const fixText = iss.fix || "";
                const isHighlighted = S.highlightedFindingTitle && S.highlightedFindingTitle === iss.title;
                const hitCtx = `${c.persona} (${c.device})${shots.length ? ` 截圖 #${shots.join(", #")}` : ""}`;

                return h(
                  "div",
                  { class: `finding-item${isHighlighted ? " highlight-finding" : ""}` },
                  h(
                    "div",
                    { class: "finding-top" },
                    h("span", { class: `sh-badge ${sev.cls}` }, sev.label),
                    iss.screen ? h("span", { class: "sh-badge" }, iss.screen) : null,
                    h("span", { class: "finding-title" }, iss.title),
                    shots.length
                      ? h(
                          "span",
                          { class: "jump-shots" },
                          ...shots.map((sn) =>
                            h(
                              "button",
                              {
                                type: "button",
                                class: "jump-btn tabular",
                                title: `切換上方畫面至 #${sn}`,
                                onclick: () => {
                                  const pad = String(sn).padStart(2, "0");
                                  const match = c.screenshots.find((f) => f.startsWith(pad + "."));
                                  if (match) {
                                    S.selectedShot[c.persona] = match;
                                    renderVerticalStream(run);
                                    const cardEl = document.getElementById(`device-card-${c.persona}`);
                                    if (cardEl) cardEl.scrollIntoView({ behavior: "smooth", block: "nearest" });
                                  }
                                },
                              },
                              `#${String(sn).padStart(2, "0")}`
                            )
                          )
                        )
                      : null,
                    makeCopyFixButton(run.url, iss, hitCtx, "複製修復指令")
                  ),
                  causeText || fixText
                    ? h(
                        "div",
                        { class: "diagnosis-grid" },
                        causeText
                          ? h(
                              "div",
                              { class: "diag-box cause-box" },
                              h("span", { class: "diag-label" }, "問題癥結（Root Cause）"),
                              h("div", {}, causeText)
                            )
                          : null,
                        fixText
                          ? h(
                              "div",
                              { class: "diag-box fix-box" },
                              h("span", { class: "diag-label" }, "具體修正建議（Fix）"),
                              h("div", {}, fixText)
                            )
                          : null
                      )
                    : null
                );
              })
            )
          : h(
              "div",
              { class: "muted-note", style: "padding: 4px 0;" },
              c.status === "running"
                ? `已擷取 ${c.screenshots.length} 張畫面（共 ${c.steps} 步操作${navSteps != null ? ` · 導覽 ${navSteps}${c.nav_budget ? `/${c.nav_budget}` : ""} 步` : ""}），正在探索並產出中文癥結與修正建議…`
                : c.status === "failed"
                ? c.log_tail || "未產出結構化報告"
                : "此裝置未發現版面破版、阻斷錯誤或無障礙問題。"
            ),
        c.report_md
          ? h(
              "details",
              { class: "raw-summary-details" },
              h("summary", {}, "展開完整 Markdown 診斷報告 (report.md)"),
              h("pre", { class: "mono-pre" }, c.report_md)
            )
          : null
      );

      const drawer = h(
        "details",
        {
          class: "findings-drawer",
          open: isOpen ? "" : false,
          ontoggle: (ev) => {
            S.openDrawers[c.persona] = ev.currentTarget.open;
            syncExpandAllButtonLabel(run);
          },
        },
        h(
          "summary",
          { class: "findings-trigger" },
          h(
            "span",
            { class: "findings-trigger-left" },
            iconNode(issues.length ? "alert" : "checkCircle", issues.length ? "" : "muted"),
            issues.length
              ? `問題診斷與修正癥結（共 ${issues.length} 項）`
              : (c.status === "running" ? "測試探索中（點擊查看即時狀態）" : "無異常問題"),
            blockerN ? h("span", { class: "sh-badge bad tabular" }, `阻斷 ${blockerN}`) : null,
            majorN ? h("span", { class: "sh-badge warn tabular" }, `重大 ${majorN}`) : null,
            minorN > 0 ? h("span", { class: "sh-badge outline tabular" }, `次要/微瑕 ${minorN}`) : null
          ),
          h(
            "span",
            { class: "findings-trigger-right" },
            h("span", {}, isOpen ? "收合診斷明細" : "展開問題與修正方式"),
            iconNode("chevronDown", "findings-chevron muted")
          )
        ),
        findingsContent
      );

      return h(
        "article",
        {
          id: `device-card-${c.persona}`,
          class: "sh-card stream-card",
          "data-ff": c.form_factor,
          "data-persona": c.persona,
          tabindex: "-1",
          onmouseenter: () => { S.hoveredPersona = c.persona; },
          onmouseleave: () => { if (S.hoveredPersona === c.persona) S.hoveredPersona = ""; },
        },
        h(
          "div",
          { class: "stream-card-head" },
          h(
            "div",
            { class: "stream-identity" },
            h("span", { class: "device-icon-box" }, iconNode(c.form_factor === "desktop" ? "monitor" : "smartphone")),
            h(
              "div",
              {},
              h("strong", {}, `${c.persona} · ${c.device}`),
              h("small", {}, `${c.form_factor === "desktop" ? "桌機瀏覽器" : "行動瀏覽器"} · ${c.engine} · ${c.viewport} · ${c.theme === "dark" ? "深色" : "淺色"} · ${c.locale}`)
            )
          ),
          h(
            "div",
            { class: "stream-badges" },
            tokenBadge,
            navSteps != null ? h("span", { class: "sh-badge outline tabular" }, `導覽 ${navSteps}${c.nav_budget ? `/${c.nav_budget}` : ""} 步`) : null,
            score ? h("span", { class: "sh-badge outline tabular" }, `評分 ${score}`) : null,
            h("span", { class: "sh-badge tabular" }, `${issues.length} 項問題`),
            statusBadge
          )
        ),
        h("div", { class: "stream-card-body" }, visualCol, summaryBar, drawer)
      );
    })
  );

  setupStreamScrollSpy();
}

// ---------- Modals: Step-Navigable Lightbox & Interactive Map ----------

function renderLightboxFrame() {
  const ctx = S.lightboxCtx;
  if (!ctx) return;
  const { runId, card, index } = ctx;
  const file = card.screenshots[index];
  if (!file) return;
  const tag = file.replace(/\.(png|svg)$/, "");
  const ev = (card.screen_events || {})[tag];

  $("#dialog-title").textContent = `${card.persona} · ${card.device} — 截圖 #${tag}`;
  $("#dialog-sub").textContent = `${card.engine} · ${card.viewport}`;
  $("#dialog-step-controls").hidden = card.screenshots.length <= 1;
  $("#dialog-step-counter").textContent = `#${tag} / ${String(card.screenshots.length).padStart(2, "0")}`;
  $("#dialog-prev").disabled = index <= 0;
  $("#dialog-next").disabled = index >= card.screenshots.length - 1;

  const src = screenUrl(runId, card.persona, file);
  const ext = $("#dialog-ext-link");
  ext.href = src;
  ext.hidden = false;

  $("#dialog-body").replaceChildren(
    h("div", { class: "lightbox-img-wrap" }, h("img", { src, alt: `${card.device} ${file}` })),
    h(
      "div",
      { class: "lightbox-caption" },
      ev ? `步驟動作：${ev.label}` : "可使用鍵盤 ← / → 左右方向鍵快速切換前後步驟畫面"
    )
  );
}

function stepLightbox(delta) {
  if (!S.lightboxCtx) return;
  const { card, index } = S.lightboxCtx;
  const next = Math.max(0, Math.min(card.screenshots.length - 1, index + delta));
  if (next === index) return;
  S.lightboxCtx.index = next;
  renderLightboxFrame();
}

function openLightbox(runId, card, file) {
  const idx = Math.max(0, card.screenshots.indexOf(file));
  S.lightboxCtx = { runId, card, index: idx };
  renderLightboxFrame();
  const dlg = $("#inspector-dialog");
  dlg.classList.remove("is-map-modal");
  dlg.showModal();
}

async function openMapModal() {
  if (!S.currentRunId) return;
  S.lightboxCtx = null;
  $("#dialog-step-controls").hidden = true;
  const res = await apiPost(`/api/runs/${encodeURIComponent(S.currentRunId)}/map`);
  const dlg = $("#inspector-dialog");
  $("#dialog-title").textContent = "互動式畫面路徑與熱區地圖";
  $("#dialog-sub").textContent = "自動將 Mobile 與 Desktop 探索軌跡繪製為流程卡片與點擊熱區";
  const ext = $("#dialog-ext-link");
  ext.href = res.map_url;
  ext.hidden = false;
  const embedUrl = `${res.map_url}${res.map_url.includes("?") ? "&" : "?"}embed=1`;
  const iframe = h("iframe", { src: embedUrl, class: "map-modal-frame", title: "互動式畫面地圖" });
  iframe.addEventListener("load", () => {
    try { iframe.contentWindow?.focus(); } catch { /* ignore focus errors */ }
  });
  dlg.classList.add("is-map-modal");
  $("#dialog-body").replaceChildren(iframe);
  dlg.showModal();
}

// ---------- Downloadable Report (standalone HTML; PDF via print) ----------

let verdictTipTimer = null;
function flashVerdictTip(msg) {
  const tip = $("#verdict-card .copy-tip");
  tip.textContent = msg;
  clearTimeout(verdictTipTimer);
  verdictTipTimer = setTimeout(() => { tip.textContent = ""; }, 2600);
}

const escHtml = (v) =>
  String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

async function thumbDataUrl(url, maxW = 280) {
  try {
    const blob = await (await fetch(url)).blob();
    const bmpUrl = URL.createObjectURL(blob);
    const img = await new Promise((res, rej) => {
      const i = new Image();
      i.onload = () => res(i);
      i.onerror = rej;
      i.src = bmpUrl;
    });
    const scale = Math.min(1, maxW / (img.naturalWidth || maxW));
    const c = document.createElement("canvas");
    c.width = Math.max(1, Math.round((img.naturalWidth || maxW) * scale));
    c.height = Math.max(1, Math.round((img.naturalHeight || maxW) * scale));
    c.getContext("2d").drawImage(img, 0, 0, c.width, c.height);
    URL.revokeObjectURL(bmpUrl);
    return c.toDataURL("image/jpeg", 0.72);
  } catch {
    return "";
  }
}

async function buildReportHtml(run, { autoPrint = false } = {}) {
  const st = runStats(run);
  const verdict = verdictFor(run, st);
  const cards = run.cards || [];
  const thumbs = await Promise.all(
    cards.map((c) => (c.latest_screen ? thumbDataUrl(screenUrl(run.run_id, c.persona, c.latest_screen)) : ""))
  );
  const TOP_N = 10;
  const top = st.items.slice(0, TOP_N);
  const toneColor = { ok: "#15803d", warn: "#b45309", bad: "#dc2626", run: "#2563eb", idle: "#71717a" }[verdict.tone];

  const issueRows = top
    .map((it) => {
      const sev = SEV_META[it.severity] || SEV_META.minor;
      const devs = [...(it.mobile_hits || []), ...(it.desktop_hits || [])].map((x) => x.persona).join("、");
      return `<tr><td class="nw"><span class="tag ${escHtml(it.severity)}">${sev.label}</span></td>
        <td><strong>${escHtml(it.title)}</strong>${it.screen ? `<div class="m">畫面：${escHtml(it.screen)}</div>` : ""}
        ${it.root_cause ? `<div class="m"><b>癥結：</b>${escHtml(it.root_cause)}</div>` : ""}
        ${it.fix ? `<div class="m"><b>修正：</b>${escHtml(it.fix)}</div>` : ""}</td>
        <td>${escHtml(SCOPE_LABELS[it.scope] || it.scope)}<div class="m">${escHtml(devs)}</div></td></tr>`;
    })
    .join("");

  const deviceRows = cards
    .map((c, i) => {
      const n = c.findings && Array.isArray(c.findings.issues) ? c.findings.issues.length : 0;
      const score = c.findings && typeof c.findings.score === "number" ? `${c.findings.score} / 10` : "—";
      return `<tr><td class="th">${thumbs[i] ? `<img src="${thumbs[i]}" alt="">` : ""}</td>
        <td><strong>${escHtml(c.persona)}</strong><div class="m">${escHtml(c.device)}</div>
        <div class="m">${c.form_factor === "desktop" ? "桌機" : "手機"} · ${escHtml(c.viewport)}</div></td>
        <td class="nw">${escHtml((STATUS_META[c.status] || STATUS_META.queued).label)}</td>
        <td class="nw">${score}</td><td class="nw">${n} 項</td></tr>`;
    })
    .join("");

  const flowEntries = cards.flatMap((c) =>
    (c.findings && Array.isArray(c.findings.flows) ? c.findings.flows : [])
      .filter((f) => f && f.name)
      .map((f) => ({ persona: c.persona, ...f }))
  );
  const doneFlows = flowEntries.filter((f) => f.completed === true).length;
  const flowRows = flowEntries
    .map((f) => {
      const route = [f.start, f.reached].filter(Boolean).join(" → ") || "—";
      const ok = f.completed === true;
      return `<tr><td class="nw">${escHtml(f.persona)}</td><td><strong>${escHtml(f.name)}</strong></td>
        <td>${escHtml(route)}</td>
        <td class="nw"><span class="tag ${ok ? "ok" : "major"}">${ok ? "完成" : "未完成"}</span></td>
        <td>${escHtml(f.blocker || "—")}</td></tr>`;
    })
    .join("");

  return `<!doctype html>
<html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>測試報告 ${escHtml(run.run_id)}</title>
<style>
*{box-sizing:border-box}body{font:14px/1.6 -apple-system,"PingFang TC","Noto Sans TC",sans-serif;color:#18181b;max-width:900px;margin:0 auto;padding:32px 24px}
h1{font-size:22px;margin:0 0 4px}h2{font-size:16px;margin:28px 0 10px;padding-bottom:6px;border-bottom:1px solid #e4e4e7}
.meta{color:#71717a;font-size:12.5px;word-break:break-all}
.verdict{margin:18px 0;padding:16px 18px;border:1px solid #e4e4e7;border-left:6px solid ${toneColor};border-radius:8px;background:#fafafa}
.verdict b{color:${toneColor};font-size:18px}.verdict p{margin:4px 0 0}
.kpis{display:grid;grid-template-columns:repeat(5,1fr);gap:10px;margin:14px 0}
.kpi{border:1px solid #e4e4e7;border-radius:8px;padding:10px;text-align:center}.kpi span{display:block;font-size:22px;font-weight:700}.kpi small{color:#71717a}
.kpi.bad span{color:#dc2626}.kpi.warn span{color:#b45309}
table{width:100%;border-collapse:collapse;table-layout:auto}td,th{padding:8px 8px;border-bottom:1px solid #e4e4e7;vertical-align:top;overflow-wrap:anywhere;word-break:break-word;text-align:left}
th{font-size:12px;color:#52525b;font-weight:600}
.m{color:#52525b;font-size:12.5px;margin-top:2px}.nw{white-space:nowrap;overflow-wrap:normal}.th{width:96px}.th img{width:84px;border:1px solid #e4e4e7;border-radius:4px;display:block}
td:last-child:not(.nw){width:auto}table.issues td:last-child{width:110px;white-space:normal}
.tag{display:inline-block;padding:1px 8px;border-radius:999px;font-size:12px;border:1px solid #d4d4d8}.tag.ok{background:#dcfce7;color:#15803d;border-color:#bbf7d0}.tag.blocker{background:#fee2e2;color:#dc2626;border-color:#fecaca}.tag.major{background:#fef3c7;color:#b45309;border-color:#fde68a}
.foot{margin-top:28px;color:#71717a;font-size:12px}
@media print{body{padding:0}h2{break-after:avoid}tr{break-inside:avoid}}
</style></head><body>
<h1>網站雙端測試報告</h1>
<div class="meta">${escHtml(run.url || "")}<br>執行編號 ${escHtml(run.run_id)} · ${escHtml(run.created_at || "")} · 方案：${escHtml(run.plan_name || run.plan || "")}</div>
<div class="verdict"><b>${verdict.badge}</b><p>${escHtml(verdict.title)}</p></div>
<div class="kpis">
<div class="kpi ${st.blocker ? "bad" : ""}"><span>${st.blocker}</span><small>阻斷問題</small></div>
<div class="kpi ${st.major ? "warn" : ""}"><span>${st.major}</span><small>重大問題</small></div>
<div class="kpi"><span>${st.other}</span><small>其他問題</small></div>
<div class="kpi"><span>${escHtml(st.mAvg)}</span><small>手機評分 / 10</small></div>
<div class="kpi"><span>${escHtml(st.dAvg)}</span><small>桌機評分 / 10</small></div></div>
${flowEntries.length ? `<h2>流程覆蓋摘要（${doneFlows} / ${flowEntries.length} 完成）</h2><table><thead><tr><th>裝置</th><th>流程名稱</th><th>起點 → 終點</th><th>狀態</th><th>阻擋點</th></tr></thead><tbody>${flowRows}</tbody></table>` : ""}
<h2>重點問題（前 ${Math.min(TOP_N, st.total)} 項，共 ${st.total} 項）</h2>
${top.length ? `<table class="issues">${issueRows}</table>` : "<p>未發現問題。</p>"}
${st.total > TOP_N ? `<p class="m">其餘 ${st.total - TOP_N} 項請於測試台「重點問題」分頁查看。</p>` : ""}
<h2>測試裝置（${cards.length} 台）</h2>
<table>${deviceRows}</table>
<p class="foot">由 Web Testing Studio 產生 · ${escHtml(new Date().toLocaleString("zh-TW"))}</p>
${autoPrint ? "<script>window.addEventListener('load',()=>setTimeout(()=>window.print(),300))</script>" : ""}
</body></html>`;
}

// ---------- Boot & Event Wiring ----------

async function boot() {
  mountStaticIcons();
  initFormAndDialog();

  $("#theme-toggle").addEventListener("click", () => {
    const cur = document.documentElement.getAttribute("data-theme");
    const isDark = cur ? cur === "dark" : window.matchMedia("(prefers-color-scheme: dark)").matches;
    document.documentElement.setAttribute("data-theme", isDark ? "light" : "dark");
  });

  $$(".tab-btn").forEach((btn) => btn.addEventListener("click", () => setTab(btn.dataset.tab)));

  // Close dropdown menus on outside click / Esc / after choosing an item
  document.addEventListener("click", (ev) => {
    $$("details.menu[open]").forEach((m) => {
      if (!m.contains(ev.target) || ev.target.closest(".menu-item")) m.open = false;
    });
  });
  document.addEventListener("keydown", (ev) => {
    if (ev.key === "Escape") $$("details.menu[open]").forEach((m) => { m.open = false; });
  });

  $("#btn-dl-html").addEventListener("click", async () => {
    if (!S.currentRun) return;
    const html = await buildReportHtml(S.currentRun);
    const blob = new Blob([html], { type: "text/html;charset=utf-8" });
    const a = h("a", { href: URL.createObjectURL(blob), download: `test-report-${S.currentRun.run_id}.html` });
    document.body.append(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 2000);
    flashVerdictTip("已下載 HTML 報告");
  });

  $("#btn-dl-pdf").addEventListener("click", async () => {
    if (!S.currentRun) return;
    flashVerdictTip("正在準備列印視窗…");
    const html = await buildReportHtml(S.currentRun, { autoPrint: false });
    const oldFrame = $("#pdf-print-frame");
    if (oldFrame) oldFrame.remove();
    const frame = h("iframe", {
      id: "pdf-print-frame",
      "aria-hidden": "true",
      style: "position:fixed;inline-size:0;block-size:0;border:0;opacity:0;pointer-events:none",
    });
    const cleanup = () => { setTimeout(() => frame.remove(), 1000); };
    frame.addEventListener("load", () => {
      const cw = frame.contentWindow;
      if (!cw) { cleanup(); return; }
      cw.addEventListener("afterprint", cleanup, { once: true });
      setTimeout(() => {
        try {
          cw.focus();
          cw.print();
        } catch {
          flashVerdictTip("列印啟動失敗，請改用「HTML 報告」下載後列印");
          cleanup();
        }
      }, 150);
    }, { once: true });
    frame.srcdoc = html;
    document.body.append(frame);
  });

  $("#btn-rerun-cfg").addEventListener("click", () => {
    if (!S.currentRun) return;
    populateComposerFromRun(S.currentRun);
    $("#launch-form").requestSubmit();
  });

  $("#btn-copy-prompt").addEventListener("click", async (ev) => {
    const ta = $("#agent-prompt-text");
    const btn = ev.currentTarget;
    let ok = false;
    try { await navigator.clipboard.writeText(ta.value); ok = true; } catch { ta.select(); ok = legacyCopyText(ta.value); }
    btn.textContent = ok ? "已複製 ✓" : "複製失敗，請手動全選複製";
    setTimeout(() => { btn.textContent = "複製提示詞"; }, 1800);
  });
  $("#btn-regen-prompt").addEventListener("click", async () => {
    if (!S.currentRunId) return;
    try {
      await apiPost(`/api/runs/${encodeURIComponent(S.currentRunId)}/prompt`);
      await loadRun(S.currentRunId);
    } catch (err) {
      flashVerdictTip(err.message);
    }
  });

  $("#btn-copy-summary").addEventListener("click", async () => {
    if (!S.currentRun || !S.currentRun.summary_md) return;
    let ok = false;
    try { await navigator.clipboard.writeText(S.currentRun.summary_md); ok = true; } catch { ok = legacyCopyText(S.currentRun.summary_md); }
    flashVerdictTip(ok ? "已複製 Markdown 報告" : "複製失敗");
  });

  $("#btn-toggle-hotspots").addEventListener("click", (ev) => {
    S.showHotspots = !S.showHotspots;
    ev.currentTarget.setAttribute("aria-pressed", S.showHotspots ? "true" : "false");
    $("#hotspot-state").textContent = S.showHotspots ? "開" : "關";
    if (S.currentRun) renderVerticalStream(S.currentRun);
  });

  $("#btn-expand-all-drawers").addEventListener("click", () => {
    if (!S.currentRun) return;
    const cards = S.currentRun.cards || [];
    const nextOpen = !cards.every((c) => Boolean(S.openDrawers[c.persona]));
    cards.forEach((c) => { S.openDrawers[c.persona] = nextOpen; });
    renderVerticalStream(S.currentRun);
    syncExpandAllButtonLabel(S.currentRun);
  });

  $("#btn-toggle-config").addEventListener("click", () => {
    const drawer = $("#config-drawer");
    const next = drawer.hidden;
    drawer.hidden = !next;
    $("#btn-toggle-config").setAttribute("aria-expanded", next ? "true" : "false");
  });

  $("#mode-select").addEventListener("change", updateModeControls);
  $("#depth-select").addEventListener("change", updateConfigSummaryAndEstimate);

  $$("[data-fill-url]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const val = btn.dataset.fillUrl === "self" ? window.location.origin : btn.dataset.fillUrl;
      const input = $("#target-url");
      input.value = val;
      input.dispatchEvent(new Event("input", { bubbles: true }));
      input.focus();
    });
  });

  $("#btn-sel-recommended").addEventListener("click", applyRecommendedPersonas);
  $("#btn-sel-all").addEventListener("click", () => {
    $$('input[name="persona"]').forEach((cb) => { cb.checked = true; });
    updateConfigSummaryAndEstimate();
  });

  $("#btn-install-pw").addEventListener("click", async () => {
    await apiPost("/api/setup");
    $("#setup-log-box").hidden = false;
    const poll = async () => {
      await refreshDoctor();
      if (S.doctor && S.doctor.setup && S.doctor.setup.status === "running") setTimeout(poll, 1400);
    };
    poll();
  });
  $("#btn-close-setup-log").addEventListener("click", () => { $("#setup-log-box").hidden = true; });

  $("#history-select").addEventListener("change", (e) => {
    S.selectedShot = {};
    S.openDrawers = {};
    S.selectedIssueKey = "";
    S.highlightedFindingTitle = "";
    S.activeDeviceId = "";
    if (e.target.value) loadRun(e.target.value);
  });

  $("#digest-search").addEventListener("input", (e) => {
    S.searchQuery = e.target.value || "";
    if (S.currentRun) renderDigest(S.currentRun);
  });

  $("#digest-filter").addEventListener("change", (e) => {
    S.scopeFilter = e.target.value;
    if (S.currentRun) renderDigest(S.currentRun);
  });

  $("#severity-filter").addEventListener("change", (e) => {
    S.severityFilter = e.target.value;
    if (S.currentRun) renderDigest(S.currentRun);
  });

  $$("#device-filter .seg-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      S.deviceFilter = btn.dataset.ff;
      $$("#device-filter .seg-btn").forEach((b) => b.classList.toggle("active", b === btn));
      if (S.currentRun) renderVerticalStream(S.currentRun);
    });
  });

  $("#btn-toggle-sbs").addEventListener("click", () => {
    S.sbsOpen = !S.sbsOpen;
    $("#btn-toggle-sbs").classList.toggle("active-toggle", S.sbsOpen);
    $("#sbs-panel").hidden = !S.sbsOpen;
    if (S.sbsOpen && S.currentRun) {
      renderSideBySide(S.currentRun);
      $("#sbs-panel").scrollIntoView({ behavior: "smooth", block: "nearest" });
    }
  });
  $("#btn-close-sbs").addEventListener("click", () => {
    S.sbsOpen = false;
    $("#btn-toggle-sbs").classList.remove("active-toggle");
    $("#sbs-panel").hidden = true;
  });

  $("#btn-open-map").addEventListener("click", () => {
    openMapModal().catch((err) => alert(err.message));
  });

  $("#launch-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fb = $("#form-feedback");
    fb.className = "feedback-inline";
    fb.textContent = "";

    const urlInput = $("#target-url");
    if (!urlInput.checkValidity()) {
      $("#url-error").dataset.forceShow = "true";
      urlInput.focus();
      return;
    }
    const personas = selectedPersonas();
    if (!personas.length) {
      $("#config-drawer").hidden = false;
      $("#persona-error").dataset.forceShow = "true";
      return;
    }

    try {
      $("#btn-launch").disabled = true;
      fb.textContent = "正在啟動雙端測試環境…";
      $("#config-drawer").hidden = true;
      $("#btn-toggle-config").setAttribute("aria-expanded", "false");
      S.selectedShot = {};
      S.openDrawers = {};
      S.selectedIssueKey = "";
      S.highlightedFindingTitle = "";

      const created = await apiPost("/api/runs", {
        url: urlInput.value.trim(),
        mode: $("#mode-select").value,
        plan: $("#plan-select").value,
        custom_goal: $("#custom-goal").value.trim(),
        personas,
        concurrency: Number($("#concurrency-select").value || 2),
        max_nav: Number($("#depth-select").value || 8),
        headed: $("#headed-check").checked,
        model: $("#model-input").value.trim(),
        llm_base_url: $("#base-url-input").value.trim(),
        llm_api_key: $("#api-key-input").value,
      });
      fb.textContent = "";
      await refreshRunsList(created.run_id);
    } catch (err) {
      $("#btn-launch").disabled = false;
      fb.className = "feedback-inline err";
      fb.textContent = err.message;
    }
  });

  $("#btn-stop").addEventListener("click", async () => {
    if (!S.currentRunId) return;
    await apiPost(`/api/runs/${encodeURIComponent(S.currentRunId)}/stop`);
    await loadRun(S.currentRunId);
  });

  await refreshDoctor();
  const meta = await apiGet("/api/personas");
  S.personas = meta.personas || [];
  S.plans = meta.plans || [];
  renderPersonasAndPlans();
  await refreshRunsList();
}

boot();
