import { CAMERA_PRESETS, STUDIO_ZONES } from "./creations.js?v=20261225r17";
import { StudySpace3D } from "./scene.js?v=20261225r17";

const INTERACTION_LABELS = {
  pet: "QK 正溫柔摸緊 Pypy 個頭，Sun 喺旁邊微笑望住，Pypy 開心到搖晒尾 ♥",
  paw: "「Pypy 比手手！」Pypy 乖乖遞起白雪雪嘅前腳掌，Sun 喺旁邊開心打氣 🐾",
  music: "書房響起輕柔節奏，QK、Sun 同 Pypy 一齊跟住音樂搖擺 ♪",
  cozy: "暖燈之下，QK、Sun 同 Pypy 靜靜享受書房嘅安寧時光"
};

document.addEventListener("DOMContentLoaded", () => {
  const loaderEl = document.getElementById("loader");
  const cameraBar = document.getElementById("camera-bar");
  const toastEl = document.getElementById("interaction-toast");

  const drawerEl = document.getElementById("drawer");
  const drawerBadge = document.getElementById("drawer-badge");
  const drawerTitle = document.getElementById("drawer-title");
  const drawerSubtitle = document.getElementById("drawer-subtitle");
  const drawerDesc = document.getElementById("drawer-desc");
  const drawerInteractBox = document.getElementById("drawer-interact-box");
  const drawerItems = document.getElementById("drawer-items");
  const drawerClose = document.getElementById("drawer-close");

  const lightboxEl = document.getElementById("lightbox");
  const lightboxImg = document.getElementById("lightbox-img");
  const lightboxCaption = document.getElementById("lightbox-caption");
  const lightboxClose = document.getElementById("lightbox-close");

  let toastTimer = null;
  function showToast(msg) {
    toastEl.textContent = msg;
    toastEl.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => {
      toastEl.hidden = true;
    }, 3200);
  }

  function setActivePresetBtn(presetId) {
    document.querySelectorAll(".cam-btn").forEach((b) => {
      const isAct = b.dataset.preset === presetId;
      b.classList.toggle("active", isAct);
      b.setAttribute("aria-selected", isAct ? "true" : "false");
    });
  }

  function syncInteractionButtons(mode) {
    document.querySelectorAll(".act-btn").forEach((b) => {
      const isAct = b.dataset.action === mode;
      b.classList.toggle("active", isAct);
      b.setAttribute("aria-pressed", isAct ? "true" : "false");
    });
  }

  function openLightbox(src, caption) {
    lightboxImg.src = src;
    lightboxImg.alt = caption || "";
    lightboxCaption.textContent = caption || "";
    lightboxEl.hidden = false;
  }

  function closeLightbox() {
    lightboxEl.hidden = true;
  }

  lightboxClose.addEventListener("click", closeLightbox);
  lightboxEl.addEventListener("click", (e) => {
    if (e.target === lightboxEl) closeLightbox();
  });

  function openZoneDrawer(zoneId) {
    const zone = STUDIO_ZONES[zoneId];
    if (!zone) return;
    setActivePresetBtn(zone.preset);

    drawerBadge.textContent = zone.badge;
    drawerTitle.textContent = zone.title;
    drawerSubtitle.textContent = zone.subtitle;
    drawerDesc.textContent = zone.description;
    drawerInteractBox.hidden = !zone.showInteractions;

    drawerItems.innerHTML = "";
    zone.items.forEach((item) => {
      const card = document.createElement("article");
      card.className = `creation-item${item.placeholder ? " placeholder" : ""}`;

      if (item.image) {
        const img = document.createElement("img");
        img.className = "creation-thumb";
        img.src = item.image;
        img.alt = item.title;
        img.loading = "lazy";
        if (item.thumbPos) {
          img.style.objectPosition = item.thumbPos;
        }
        img.addEventListener("click", () => openLightbox(item.image, `${item.title} — ${item.caption}`));
        card.appendChild(img);
      }

      const content = document.createElement("div");
      content.className = "creation-content";
      content.innerHTML = `
        <div class="creation-meta">
          <span>${item.tag}</span>
          <span>${item.date}</span>
        </div>
        <h3>${item.title}</h3>
        <p>${item.caption}</p>
      `;
      card.appendChild(content);
      drawerItems.appendChild(card);
    });

    drawerEl.classList.add("open");
    drawerEl.setAttribute("aria-hidden", "false");
    document.body.classList.add("drawer-open");
    syncInteractionButtons(space.interactMode);
  }

  function closeDrawer() {
    drawerEl.classList.remove("open");
    drawerEl.setAttribute("aria-hidden", "true");
    document.body.classList.remove("drawer-open");
    if (space) space.setActiveHotspot(null);
  }

  drawerClose.addEventListener("click", closeDrawer);

  // Keyboard accessibility: Esc closes Lightbox first, then Drawer
  window.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      if (!lightboxEl.hidden) {
        closeLightbox();
      } else if (drawerEl.classList.contains("open")) {
        closeDrawer();
      }
    }
  });

  // Initialize 3D Scene powered by Blender GLB
  const space = new StudySpace3D({
    container: document.getElementById("canvas-wrap"),
    hotspotLayer: document.getElementById("hotspot-layer"),
    emoteLayer: document.getElementById("emote-layer"),
    onSelectZone: (zoneId) => {
      if (!zoneId) {
        closeDrawer();
      } else {
        openZoneDrawer(zoneId);
      }
    },
    onInteractModeChange: (mode) => {
      syncInteractionButtons(mode);
      showToast(INTERACTION_LABELS[mode] || "");
    },
    onLoaded: () => {
      loaderEl.classList.add("hidden");
      showToast("歡迎嚟到 QK、Sun & Pypy 嘅創作書房 — 拖曳可環視，點擊呼吸圓點即可展開作品面板");
    }
  });

  // Populate Bottom Camera Navigation Bar (moves 3D camera only; 2D drawer opens only on 3D hotspot dot click)
  CAMERA_PRESETS.forEach((preset, idx) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.role = "tab";
    btn.className = `cam-btn${idx === 0 ? " active" : ""}`;
    btn.setAttribute("aria-selected", idx === 0 ? "true" : "false");
    btn.dataset.preset = preset.id;
    btn.textContent = preset.label;
    btn.addEventListener("click", () => {
      setActivePresetBtn(preset.id);
      closeDrawer();
      space.goToPreset(preset.id);
    });
    cameraBar.appendChild(btn);
  });

  // Sync initial active state across all interaction buttons
  syncInteractionButtons(space.interactMode);

  // Interaction Buttons (bottom dock & inside QK/Pypy drawer)
  document.querySelectorAll(".act-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const mode = btn.dataset.action;
      space.setInteractionMode(mode, true);
      if (!drawerEl.classList.contains("open")) {
        space.goToPreset("qk-pypy");
        setActivePresetBtn("qk-pypy");
      }
    });
  });

  // Lighting Mode Toggle (Warm Evening vs Soft Morning)
  const btnLighting = document.getElementById("btn-lighting");
  const lightingDot = document.getElementById("lighting-dot");
  const lightingLabel = document.getElementById("lighting-label");
  let isEvening = true;
  btnLighting.addEventListener("click", () => {
    isEvening = !isEvening;
    const mode = isEvening ? "evening" : "morning";
    space.setLightingMode(mode);
    lightingDot.className = `status-dot ${mode}`;
    lightingLabel.textContent = isEvening ? "暖夜燈光" : "晨光模式";
    btnLighting.setAttribute("aria-pressed", (!isEvening).toString());
  });

  // Hotspots Show/Hide Toggle
  const btnHotspots = document.getElementById("btn-hotspots");
  let showSpots = true;
  btnHotspots.addEventListener("click", () => {
    showSpots = !showSpots;
    space.setHotspotsVisible(showSpots);
    btnHotspots.classList.toggle("is-on", showSpots);
    btnHotspots.setAttribute("aria-pressed", showSpots.toString());
  });
});
