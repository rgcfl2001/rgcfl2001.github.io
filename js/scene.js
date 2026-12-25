import * as THREE from "../vendor/three.module.min.js";
import { GLTFLoader } from "../vendor/GLTFLoader.js";
import { CAMERA_PRESETS, STUDIO_POV_CAMERA, STUDIO_ZONES } from "./creations.js?v=20261225r19";

const X_AXIS = new THREE.Vector3(1, 0, 0);
const Y_AXIS = new THREE.Vector3(0, 1, 0);
const Z_AXIS = new THREE.Vector3(0, 0, 1);

function getIdealFov() {
  const aspect = window.innerWidth / Math.max(1, window.innerHeight);
  if (aspect < 0.85) return 68;
  if (aspect < 1.25) return 61;
  return 56;
}

function isPortrait() {
  return window.innerWidth / Math.max(1, window.innerHeight) < 0.85;
}

export class StudySpace3D {
  constructor({ container, hotspotLayer, emoteLayer, onSelectZone, onInteractModeChange, onOpenStudio, onLoaded }) {
    this.container = container;
    this.hotspotLayer = hotspotLayer;
    this.emoteLayer = emoteLayer;
    this.onSelectZone = onSelectZone;
    this.onInteractModeChange = onInteractModeChange;
    this.onOpenStudio = onOpenStudio;
    this.onLoaded = onLoaded;

    this.interactMode = "pet";
    this.lightingMode = "evening";
    this.hotspotsVisible = true;
    this.activeHotspotId = null;
    this.studioPovActive = false;
    this.audioPlaying = false;
    this.audioLevel = 0;
    this.rig = {};
    this.interfaceLeds = [];
    this.monitorMesh = null;
    this.monitorCanvas = document.createElement("canvas");
    this.monitorCanvas.width = 512;
    this.monitorCanvas.height = 288;
    this.monitorCtx = this.monitorCanvas.getContext("2d");
    this.monitorTexture = null;
    this.clickableMeshes = [];
    this.hotspotEls = [];
    this.lastEmoteTime = 0;

    this._initRenderer();
    this._initLights();
    this._initDustMotes();
    this._initCameraControls();
    this._initHotspots();
    this._loadBlenderGLB();

    this.clock = new THREE.Clock();
    this._animate = this._animate.bind(this);
    requestAnimationFrame(this._animate);
  }

  _initRenderer() {
    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color(0x231b15);
    this.scene.fog = new THREE.FogExp2(0x261d16, 0.035);

    this.camera = new THREE.PerspectiveCamera(
      getIdealFov(),
      window.innerWidth / window.innerHeight,
      0.12,
      40
    );

    this.renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: "high-performance" });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    this.renderer.setSize(window.innerWidth, window.innerHeight);
    this.renderer.outputColorSpace = THREE.SRGBColorSpace;
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.08;
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    this.container.appendChild(this.renderer.domElement);

    window.addEventListener("resize", () => {
      this.camera.fov = getIdealFov();
      this.camera.aspect = window.innerWidth / window.innerHeight;
      this.camera.updateProjectionMatrix();
      this.renderer.setSize(window.innerWidth, window.innerHeight);
    });
  }

  _initLights() {
    this.hemiLight = new THREE.HemisphereLight(0xffe9cc, 0x6b533e, 0.95);
    this.scene.add(this.hemiLight);

    // Arched floor lamp warm pool over armchair, QK & Pypy
    this.floorLamp = new THREE.PointLight(0xffbd70, 2.4, 4.8, 1.5);
    this.floorLamp.position.set(1.14, 1.35, 0.30);
    this.floorLamp.castShadow = true;
    this.floorLamp.shadow.bias = -0.0008;
    this.floorLamp.shadow.mapSize.set(1024, 1024);
    this.scene.add(this.floorLamp);

    // Left wall under-shelf warm amber LED glow
    this.shelfLightA = new THREE.PointLight(0xffa952, 1.55, 3.8, 1.5);
    this.shelfLightA.position.set(-1.25, 1.65, 0.45);
    this.scene.add(this.shelfLightA);

    this.shelfLightB = new THREE.PointLight(0xffa952, 1.45, 3.8, 1.5);
    this.shelfLightB.position.set(-1.25, 1.25, -0.65);
    this.scene.add(this.shelfLightB);

    // Soft ceiling fill
    this.ceilingFill = new THREE.PointLight(0xffe4c4, 1.1, 6.5, 1.4);
    this.ceilingFill.position.set(0.0, 2.55, 0.25);
    this.scene.add(this.ceilingFill);

    // Back window daylight fill (boosted in Morning mode!)
    this.windowLight = new THREE.DirectionalLight(0xdceeff, 0.42);
    this.windowLight.position.set(0.45, 2.25, -2.1);
    this.windowLight.target.position.set(-0.2, 0.5, 0.4);
    this.scene.add(this.windowLight);
    this.scene.add(this.windowLight.target);
  }

  setLightingMode(mode) {
    this.lightingMode = mode;
    if (mode === "morning") {
      this.hemiLight.color.setHex(0xf4f7ff);
      this.hemiLight.intensity = 1.45;
      this.windowLight.intensity = 1.55;
      this.floorLamp.intensity = 1.15;
      this.shelfLightA.intensity = 0.95;
      this.shelfLightB.intensity = 0.90;
      this.ceilingFill.intensity = 1.35;
      this.scene.fog.color.setHex(0xd9cfc2);
      this.scene.fog.density = 0.018;
      this.renderer.toneMappingExposure = 1.14;
    } else {
      this._resetPawTransform();
      this.hemiLight.color.setHex(0xffe9cc);
      this.hemiLight.intensity = 0.95;
      this.windowLight.intensity = 0.42;
      this.floorLamp.intensity = 2.4;
      this.shelfLightA.intensity = 1.55;
      this.shelfLightB.intensity = 1.45;
      this.ceilingFill.intensity = 1.1;
      this.scene.fog.color.setHex(0x261d16);
      this.scene.fog.density = 0.035;
      this.renderer.toneMappingExposure = 1.08;
    }
  }

  _initDustMotes() {
    const count = 55;
    const pos = new Float32Array(count * 3);
    for (let i = 0; i < count; i++) {
      pos[i * 3] = (Math.random() - 0.5) * 2.8;
      pos[i * 3 + 1] = 0.3 + Math.random() * 2.2;
      pos[i * 3 + 2] = (Math.random() - 0.5) * 3.8;
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    const mat = new THREE.PointsMaterial({
      color: 0xffd79c,
      size: 0.018,
      transparent: true,
      opacity: 0.45,
      depthWrite: false
    });
    this.dust = new THREE.Points(geo, mat);
    this.scene.add(this.dust);
  }

  _initCameraControls() {
    const first = CAMERA_PRESETS[0];
    const p = isPortrait() && first.mobilePos ? first.mobilePos : first.pos;
    const l = isPortrait() && first.mobileLook ? first.mobileLook : first.look;

    this.camTarget = new THREE.Vector3(...l);
    this.camPos = new THREE.Vector3(...p);
    this.camera.position.copy(this.camPos);
    this.camera.lookAt(this.camTarget);

    // Spherical orbit offsets relative to camTarget
    this.spherical = new THREE.Spherical().setFromVector3(this.camPos.clone().sub(this.camTarget));
    this.desiredSpherical = this.spherical.clone();
    this.desiredTarget = this.camTarget.clone();
    this.transition = null;

    let isDown = false;
    let downX = 0, downY = 0, prevX = 0, prevY = 0, moved = 0;
    const el = this.renderer.domElement;

    el.addEventListener("pointerdown", (e) => {
      isDown = true;
      downX = prevX = e.clientX;
      downY = prevY = e.clientY;
      moved = 0;
      this.transition = null;
    });

    window.addEventListener("pointermove", (e) => {
      if (!isDown) return;
      const dx = e.clientX - prevX;
      const dy = e.clientY - prevY;
      prevX = e.clientX;
      prevY = e.clientY;
      moved += Math.hypot(dx, dy);

      this.desiredSpherical.theta -= dx * 0.0042;
      this.desiredSpherical.phi = THREE.MathUtils.clamp(
        this.desiredSpherical.phi - dy * 0.0034,
        0.45,
        Math.PI * 0.56
      );
    });

    window.addEventListener("pointerup", (e) => {
      if (!isDown) return;
      isDown = false;
      if (moved < 6) {
        this._handleCanvasClick(e.clientX, e.clientY);
      }
    });

    el.addEventListener("wheel", (e) => {
      e.preventDefault();
      this.transition = null;
      this.desiredSpherical.radius = THREE.MathUtils.clamp(
        this.desiredSpherical.radius + e.deltaY * 0.0020,
        0.95,
        4.65
      );
    }, { passive: false });
  }

  goToPreset(presetId) {
    this.studioPovActive = false;
    const preset = CAMERA_PRESETS.find((c) => c.id === presetId) || CAMERA_PRESETS[0];
    const pArr = isPortrait() && preset.mobilePos ? preset.mobilePos : preset.pos;
    const lArr = isPortrait() && preset.mobileLook ? preset.mobileLook : preset.look;
    this.transition = {
      startPos: this.camera.position.clone(),
      startLook: this.camTarget.clone(),
      endPos: new THREE.Vector3(...pArr),
      endLook: new THREE.Vector3(...lArr),
      t: 0,
      duration: 0.95
    };
  }

  goToStudioPov() {
    this.studioPovActive = true;
    const pArr = isPortrait() ? STUDIO_POV_CAMERA.mobilePos : STUDIO_POV_CAMERA.pos;
    const lArr = isPortrait() ? STUDIO_POV_CAMERA.mobileLook : STUDIO_POV_CAMERA.look;
    this.transition = {
      startPos: this.camera.position.clone(),
      startLook: this.camTarget.clone(),
      endPos: new THREE.Vector3(...pArr),
      endLook: new THREE.Vector3(...lArr),
      t: 0,
      duration: 0.85
    };
  }

  updateMonitorScreen(drawFn) {
    if (!this.monitorCtx || !this.monitorTexture) return;
    drawFn(this.monitorCtx, this.monitorCanvas.width, this.monitorCanvas.height);
    this.monitorTexture.needsUpdate = true;
  }

  setAudioPlaybackState(isPlaying, level = 0) {
    this.audioPlaying = isPlaying;
    this.audioLevel = level;
  }

  _clampInsideRoom(vec) {
    vec.x = THREE.MathUtils.clamp(vec.x, -1.55, 1.55);
    vec.y = THREE.MathUtils.clamp(vec.y, 0.42, 2.58);
    vec.z = THREE.MathUtils.clamp(vec.z, -2.05, 3.42);
    return vec;
  }

  _initHotspots() {
    Object.values(STUDIO_ZONES).forEach((zone, idx) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "hotspot";
      btn.dataset.zone = zone.id;
      btn.setAttribute("aria-label", zone.badge);
      btn.setAttribute("aria-expanded", "false");
      btn.style.setProperty("--breath-delay", `${(idx * 0.48).toFixed(2)}s`);
      btn.innerHTML = `
        <span class="hotspot-dot" aria-hidden="true"></span>
        <span class="hotspot-eye" aria-hidden="true">
          <svg viewBox="0 0 24 16" width="17" height="12" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M1.5 8C4.4 3.4 8 1.5 12 1.5S19.6 3.4 22.5 8c-2.9 4.6-6.5 6.5-10.5 6.5S4.4 12.6 1.5 8Z"/>
            <circle cx="12" cy="8" r="2.7" fill="currentColor" stroke="none"/>
          </svg>
        </span>
        <span class="hotspot-label">${zone.badge}</span>
      `;
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        if (this.activeHotspotId === zone.id) {
          this.setActiveHotspot(null);
          if (this.onSelectZone) this.onSelectZone(null);
          return;
        }
        this.setActiveHotspot(zone.id);
        this.goToPreset(zone.preset);
        if (this.onSelectZone) this.onSelectZone(zone.id);
      });
      this.hotspotLayer.appendChild(btn);
      this.hotspotEls.push({ el: btn, pos: new THREE.Vector3(...zone.anchor), id: zone.id });
    });
  }

  setActiveHotspot(zoneId) {
    this.activeHotspotId = zoneId || null;
    for (const item of this.hotspotEls) {
      const isAct = item.id === this.activeHotspotId;
      item.el.classList.toggle("is-active", isAct);
      item.el.setAttribute("aria-expanded", isAct ? "true" : "false");
    }
  }

  setHotspotsVisible(visible) {
    this.hotspotsVisible = visible;
    this.hotspotLayer.style.display = visible ? "block" : "none";
  }

  _loadBlenderGLB() {
    const loader = new GLTFLoader();
    loader.load(
      "./assets/models/study_space.glb?v=20261225r18",
      (gltf) => {
        const root = gltf.scene;
        this.scene.add(root);

        const rigNames = [
          "QK_Root", "QK_Torso", "QK_Head", "QK_RightArm", "QK_RightForearm", "QK_RightHand",
          "QK_LeftArm", "QK_LeftForearm", "QK_Eye_L", "QK_Eye_R",
          "Pypy_Root", "Pypy_Body", "Pypy_Head", "Pypy_Skull", "Pypy_Tail",
          "Pypy_PawR", "Pypy_FootR", "Pypy_PawL", "Pypy_EarL", "Pypy_EarR",
          "Pypy_Tongue", "Pypy_Eye_L", "Pypy_Eye_R",
          "Husband_Root", "Husband_Torso", "Husband_Head",
          "Husband_RightArm", "Husband_RightForearm",
          "Husband_LeftArm", "Husband_LeftForearm",
          "Husband_Eye_L", "Husband_Eye_R"
        ];

        root.traverse((obj) => {
          if (rigNames.includes(obj.name)) {
            this.rig[obj.name] = {
              node: obj,
              restQuat: obj.quaternion.clone(),
              restPos: obj.position.clone(),
              restScale: obj.scale.clone()
            };
          }
          if (obj.isMesh) {
            if (obj.name === "StudioMonitorScreen") {
              this.monitorMesh = obj;
              this.monitorTexture = new THREE.CanvasTexture(this.monitorCanvas);
              this.monitorTexture.colorSpace = THREE.SRGBColorSpace;
              const liveMat = new THREE.MeshBasicMaterial({ map: this.monitorTexture });
              obj.material = liveMat;
            }
            if (obj.name.startsWith("InterfaceLED_") || obj.name.startsWith("SpeakerLED_")) {
              obj.material = obj.material.clone();
              this.interfaceLeds.push(obj.material);
            }
            const isRoomShell = ["Floor", "Ceiling", "BackWall", "LeftWall", "RightWall", "FrontWall"].includes(obj.name);
            obj.castShadow = !isRoomShell;
            obj.receiveShadow = true;
            if (!isRoomShell) {
              this.clickableMeshes.push(obj);
            }
          }
        });

        if (this.onLoaded) this.onLoaded();
      },
      undefined,
      (err) => {
        console.error("Failed to load study_space.glb:", err);
        if (this.onLoaded) this.onLoaded();
      }
    );
  }

  _applyRigDelta(name, rx = 0, ry = 0, rz = 0) {
    const item = this.rig[name];
    if (!item) return;
    const q = item.restQuat.clone();
    if (rx) q.multiply(new THREE.Quaternion().setFromAxisAngle(X_AXIS, rx));
    if (ry) q.multiply(new THREE.Quaternion().setFromAxisAngle(Y_AXIS, ry));
    if (rz) q.multiply(new THREE.Quaternion().setFromAxisAngle(Z_AXIS, rz));
    item.node.quaternion.copy(q);
  }

  setInteractionMode(mode, emitEmote = true) {
    this.interactMode = mode;
    if (emitEmote) {
      const symbol = mode === "music" ? "♪" : mode === "paw" ? "🐾" : "♥";
      this._spawnEmote(symbol);
    }
    if (this.onInteractModeChange) this.onInteractModeChange(mode);
  }

  _spawnEmote(symbol = "♥") {
    const worldPt = new THREE.Vector3(0.54, 0.78, 0.24);
    const ndc = worldPt.project(this.camera);
    if (ndc.z > 1) return;
    const x = (ndc.x * 0.5 + 0.5) * window.innerWidth + (Math.random() - 0.5) * 34;
    const y = (-ndc.y * 0.5 + 0.5) * window.innerHeight - 10;
    const span = document.createElement("span");
    span.className = "emote";
    span.textContent = symbol;
    span.style.left = `${x}px`;
    span.style.top = `${y}px`;
    this.emoteLayer.appendChild(span);
    setTimeout(() => span.remove(), 1700);
  }

  _handleCanvasClick(clientX, clientY) {
    if (this.studioPovActive) return;
    const mouse = new THREE.Vector2(
      (clientX / window.innerWidth) * 2 - 1,
      -(clientY / window.innerHeight) * 2 + 1
    );
    const raycaster = new THREE.Raycaster();
    raycaster.setFromCamera(mouse, this.camera);
    const hits = raycaster.intersectObjects(this.clickableMeshes, false);
    if (!hits.length) return;

    // Walk up hierarchy to classify clicked zone or avatar
    let cur = hits[0].object;
    let chain = "";
    while (cur) {
      chain += " " + (cur.name || "");
      cur = cur.parent;
    }

    if (chain.includes("QK_") || chain.includes("Pypy_") || chain.includes("Husband_")) {
      const modes = ["pet", "paw", "music", "cozy"];
      const next = modes[(modes.indexOf(this.interactMode) + 1) % modes.length];
      this.setInteractionMode(next, true);
      return;
    }
    if (
      chain.includes("StudioMonitor") ||
      chain.includes("AudioInterface") ||
      chain.includes("StudioMic") ||
      chain.includes("StudioSpeaker") ||
      chain.includes("Keyboard")
    ) {
      if (this.onOpenStudio) this.onOpenStudio();
      return;
    }
    if (chain.includes("Gallery")) {
      this.goToPreset("gallery");
    } else if (chain.includes("Laptop") || chain.includes("Desk") || chain.includes("Skadis")) {
      this.goToPreset("desk");
    } else if (chain.includes("Bass") || chain.includes("Fender") || chain.includes("Piano")) {
      this.goToPreset("music");
    } else if (chain.includes("Shelf") || chain.includes("Book") || chain.includes("Moon") || chain.includes("Rattan")) {
      this.goToPreset("shelf");
    }
  }

  _resetPawTransform() {
    const paw = this.rig.Pypy_PawR;
    if (paw) {
      paw.node.position.copy(paw.restPos);
      paw.node.scale.copy(paw.restScale);
    }
    const pypyRoot = this.rig.Pypy_Root;
    if (pypyRoot) {
      pypyRoot.node.position.copy(pypyRoot.restPos);
    }
  }

  /**
   * Closed-form 2-bone analytical World-Space IK so QK_RightHand touches targetWorld accurately!
   */
  _aimRightHandAtWorld(targetWorld) {
    const arm = this.rig.QK_RightArm?.node;
    const forearm = this.rig.QK_RightForearm?.node;
    const hand = this.rig.QK_RightHand?.node;
    if (!arm || !forearm || !hand || !arm.parent) return;

    arm.parent.updateWorldMatrix(true, false);
    const S = arm.getWorldPosition(new THREE.Vector3());

    const L1 = forearm.position.length();
    const L2 = hand.position.length();
    const dir1Local = forearm.position.clone().normalize();
    const dir2Local = hand.position.clone().normalize();

    const toTarget = targetWorld.clone().sub(S);
    const rawDist = toTarget.length();
    if (rawDist < 1e-4) return;

    const d = THREE.MathUtils.clamp(rawDist, Math.abs(L1 - L2) + 0.015, (L1 + L2) * 0.992);
    const forward = toTarget.normalize();

    // Natural right-elbow bend hint (outward right + slightly up + backward in torso space)
    const poleHint = new THREE.Vector3(0.55, 0.35, 0.75).transformDirection(arm.parent.matrixWorld);
    const bendDir = poleHint.sub(forward.clone().multiplyScalar(poleHint.dot(forward)));
    if (bendDir.lengthSq() < 1e-5) bendDir.set(0, 1, 0);
    bendDir.normalize();

    const cosAlpha = THREE.MathUtils.clamp((L1 * L1 + d * d - L2 * L2) / (2 * L1 * d), -1, 1);
    const sinAlpha = Math.sqrt(Math.max(0, 1 - cosAlpha * cosAlpha));

    const E = S.clone()
      .addScaledVector(forward, cosAlpha * L1)
      .addScaledVector(bendDir, sinAlpha * L1);
    const H = S.clone().addScaledVector(forward, d);

    // Orient upper arm S -> E
    const worldDir1 = E.clone().sub(S).normalize();
    const parentQuatInv = arm.parent.getWorldQuaternion(new THREE.Quaternion()).invert();
    const localDir1 = worldDir1.applyQuaternion(parentQuatInv).normalize();
    arm.quaternion.setFromUnitVectors(dir1Local, localDir1);
    arm.updateWorldMatrix(false, false);

    // Orient forearm E -> H
    const worldDir2 = H.sub(E).normalize();
    const armQuatInv = arm.getWorldQuaternion(new THREE.Quaternion()).invert();
    const localDir2 = worldDir2.applyQuaternion(armQuatInv).normalize();
    forearm.quaternion.setFromUnitVectors(dir2Local, localDir2);
  }

  /**
   * Aim a single limb pivot (`Pypy_PawR`) so its child tip (`Pypy_FootR`) reaches straight toward `targetWorld`!
   */
  _aimSingleLimbAtWorld(limbName, tipName, targetWorld) {
    const limbItem = this.rig[limbName];
    const tipItem = this.rig[tipName];
    if (!limbItem || !tipItem || !limbItem.node.parent) return;

    const limb = limbItem.node;
    const tip = tipItem.node;
    limb.parent.updateWorldMatrix(true, false);

    const originWorld = limb.getWorldPosition(new THREE.Vector3());
    const worldDir = targetWorld.clone().sub(originWorld);
    const dist = worldDir.length();
    if (dist < 1e-4) return;
    worldDir.normalize();

    const localRestDir = tip.position.clone().normalize();
    const parentQuatInv = limb.parent.getWorldQuaternion(new THREE.Quaternion()).invert();
    const localTargetDir = worldDir.applyQuaternion(parentQuatInv).normalize();
    limb.quaternion.setFromUnitVectors(localRestDir, localTargetDir);

    // Subtle natural extension if target is slightly beyond rest limb length
    const restLen = tip.position.length() * limb.parent.getWorldScale(new THREE.Vector3()).y;
    const stretch = THREE.MathUtils.clamp(dist / Math.max(restLen, 0.05), 1.0, 1.32);
    limb.scale.set(limbItem.restScale.x, limbItem.restScale.y * stretch, limbItem.restScale.z);
  }

  _updateAvatars(t) {
    if (!this.rig.QK_Torso) return;

    // Natural eye blink every ~4.2 seconds (offset for Husband so blinks feel organic)
    const blinkCycle = t % 4.2;
    const blinkScale = (blinkCycle > 3.95 && blinkCycle < 4.12) ? 0.14 : 1.0;
    ["QK_Eye_L", "QK_Eye_R", "Pypy_Eye_L", "Pypy_Eye_R"].forEach((ename) => {
      const e = this.rig[ename];
      if (e) e.node.scale.set(e.restScale.x, e.restScale.y * blinkScale, e.restScale.z);
    });
    const hBlinkCycle = (t + 1.8) % 4.7;
    const hBlinkScale = (hBlinkCycle > 4.46 && hBlinkCycle < 4.62) ? 0.14 : 1.0;
    ["Husband_Eye_L", "Husband_Eye_R"].forEach((ename) => {
      const e = this.rig[ename];
      if (e) e.node.scale.set(e.restScale.x, e.restScale.y * hBlinkScale, e.restScale.z);
    });

    const breath = Math.sin(t * 1.9) * 0.025;
    const hBreath = Math.sin(t * 1.65 + 0.8) * 0.022;
    const mode = this.interactMode;

    if (mode === "pet") {
      this._resetPawTransform();
      // Update Pypy first, then lock QK's hand gently onto the top of Pypy's head via 2-bone IK!
      const stroke = Math.sin(t * 3.8);
      this._applyRigDelta("Pypy_Body", -0.06 + stroke * 0.02, 0, 0);
      this._applyRigDelta("Pypy_Head", 0.14 + stroke * 0.04, stroke * 0.05, Math.sin(t * 1.9) * 0.08);
      this._applyRigDelta("Pypy_Tail", 0.08, Math.sin(t * 11.5) * 0.38, 0);
      this._applyRigDelta("Pypy_PawR", 0, 0, 0);
      this._applyRigDelta("Pypy_EarL", -0.14, 0, 0.10);
      this._applyRigDelta("Pypy_EarR", -0.14, 0, -0.10);

      this._applyRigDelta("QK_Torso", -0.26 + breath, 0.08, 0);
      this._applyRigDelta("QK_Head", -0.16 + stroke * 0.03, stroke * 0.03, 0.04);
      this._applyRigDelta("QK_LeftArm", 0.04, 0, 0);

      // Husband watches QK petting Pypy with a gentle warm nod
      this._applyRigDelta("Husband_Torso", -0.05 + hBreath, 0.04, 0);
      this._applyRigDelta("Husband_Head", -0.06 + Math.sin(t * 1.9) * 0.035, 0.05 + stroke * 0.025, 0.03);
      this._applyRigDelta("Husband_RightArm", 0.03, 0, 0);
      this._applyRigDelta("Husband_RightForearm", 0.04, 0, 0);
      this._applyRigDelta("Husband_LeftArm", 0.02, 0, 0);
      this._applyRigDelta("Husband_LeftForearm", 0.03, 0, 0);

      if (this.rig.Pypy_Root && this.rig.Pypy_Skull) {
        this.rig.Pypy_Root.node.updateWorldMatrix(true, true);
        const headTop = this.rig.Pypy_Skull.node.getWorldPosition(new THREE.Vector3());
        headTop.x += stroke * 0.026;
        headTop.y += 0.082;
        headTop.z += stroke * 0.022;
        this._aimRightHandAtWorld(headTop);
      }

      if (t - this.lastEmoteTime > 2.6) {
        this.lastEmoteTime = t;
        this._spawnEmote("♥");
      }
    } else if (mode === "paw") {
      this._resetPawTransform();
      // Exact world-space handshake point directly along Pypy's natural 0.19m right-foreleg reach (X=0.575, Y=0.345, Z=0.525),
      // 11cm in front of QK's right knee, clear on the camera side of Pypy's snout, and well within QK's 0.445m arm reach!
      const shake = Math.sin(t * 5.0);
      const handshakePoint = new THREE.Vector3(
        0.575,
        0.348 + shake * 0.024,
        0.525
      );

      this._applyRigDelta("Pypy_Body", 0.12 + Math.abs(shake) * 0.02, 0, 0);
      this._applyRigDelta("Pypy_Head", -0.08, -0.10, shake * 0.05);
      this._applyRigDelta("Pypy_Tail", 0.14, Math.sin(t * 13.0) * 0.44, 0);
      this._applyRigDelta("Pypy_EarL", 0.14, 0, -0.04);
      this._applyRigDelta("Pypy_EarR", 0.14, 0, 0.04);

      const paw = this.rig.Pypy_PawR;
      if (paw) {
        paw.node.position.set(paw.restPos.x, paw.restPos.y + 0.02, paw.restPos.z - 0.03);
      }
      this._aimSingleLimbAtWorld("Pypy_PawR", "Pypy_FootR", handshakePoint);

      // QK leans warmly forward & cradles Pypy's raised white paw directly in her right palm!
      this._applyRigDelta("QK_Torso", -0.38 + breath, 0.08, 0);
      this._applyRigDelta("QK_Head", -0.22 + shake * 0.025, 0.05, -0.04);
      this._applyRigDelta("QK_LeftArm", 0.05, 0, 0);

      // Husband leans slightly forward and gives a happy cheering wave toward Pypy!
      this._applyRigDelta("Husband_Torso", -0.09 + hBreath, 0.06, 0);
      this._applyRigDelta("Husband_Head", -0.05 + shake * 0.03, 0.08, -0.04);
      this._applyRigDelta("Husband_RightArm", -0.22, 0, -0.08);
      this._applyRigDelta("Husband_RightForearm", -0.20 + shake * 0.12, 0, 0.06);
      this._applyRigDelta("Husband_LeftArm", 0.04, 0, 0);
      this._applyRigDelta("Husband_LeftForearm", 0.04, 0, 0);

      if (this.rig.Pypy_Root && this.rig.Pypy_FootR) {
        this.rig.Pypy_Root.node.updateWorldMatrix(true, true);
        const exactPawPos = this.rig.Pypy_FootR.node.getWorldPosition(new THREE.Vector3());
        this._aimRightHandAtWorld(exactPawPos.add(new THREE.Vector3(0.005, -0.008, 0.0)));
      }

      if (t - this.lastEmoteTime > 2.8) {
        this.lastEmoteTime = t;
        this._spawnEmote("🐾");
      }
    } else if (mode === "music") {
      this._resetPawTransform();
      // Everyone sways joyfully to the music rhythm!
      const beat = Math.sin(t * 3.4);
      const halfBeat = Math.sin(t * 1.7);
      this._applyRigDelta("QK_Torso", breath, halfBeat * 0.06, beat * 0.06);
      this._applyRigDelta("QK_Head", Math.abs(beat) * -0.09, halfBeat * 0.10, beat * 0.10);
      this._applyRigDelta("QK_RightArm", 0.08 + beat * 0.08, 0, 0.05);
      this._applyRigDelta("QK_RightForearm", 0.15 + Math.cos(t * 3.4) * 0.12, 0, 0);

      this._applyRigDelta("Pypy_Body", 0, beat * 0.06, beat * 0.04);
      this._applyRigDelta("Pypy_Head", 0.06, halfBeat * 0.08, beat * 0.20);
      this._applyRigDelta("Pypy_PawR", 0, 0, 0);
      this._applyRigDelta("Pypy_Tail", 0.06, Math.sin(t * 6.8) * 0.30, 0);
      this._applyRigDelta("Pypy_EarL", Math.abs(beat) * 0.12, 0, 0);
      this._applyRigDelta("Pypy_EarR", Math.abs(beat) * 0.12, 0, 0);

      this._applyRigDelta("Husband_Torso", hBreath, -halfBeat * 0.05, -beat * 0.05);
      this._applyRigDelta("Husband_Head", Math.abs(beat) * -0.08, -halfBeat * 0.08, -beat * 0.09);
      this._applyRigDelta("Husband_RightArm", 0.08 + beat * 0.07, 0, 0);
      this._applyRigDelta("Husband_RightForearm", 0.10 + Math.cos(t * 3.4) * 0.10, 0, 0);
      this._applyRigDelta("Husband_LeftArm", 0.06 - beat * 0.06, 0, 0);
      this._applyRigDelta("Husband_LeftForearm", 0.08 - Math.cos(t * 3.4) * 0.08, 0, 0);

      if (t - this.lastEmoteTime > 2.4) {
        this.lastEmoteTime = t;
        this._spawnEmote(Math.random() > 0.5 ? "♪" : "♫");
      }
    } else {
      this._resetPawTransform();
      // Cozy quiet companionship
      this._applyRigDelta("QK_Torso", breath, 0, 0);
      this._applyRigDelta("QK_Head", Math.sin(t * 0.7) * 0.04, Math.sin(t * 0.45) * 0.09, 0);
      this._applyRigDelta("QK_RightArm", 0.03, 0, 0);
      this._applyRigDelta("QK_RightForearm", 0.04, 0, 0);

      this._applyRigDelta("Pypy_Body", breath * 0.8, 0, 0);
      this._applyRigDelta("Pypy_Head", 0.04 + Math.sin(t * 0.9) * 0.04, Math.cos(t * 0.55) * 0.08, Math.sin(t * 0.6) * 0.06);
      this._applyRigDelta("Pypy_PawR", 0, 0, 0);
      this._applyRigDelta("Pypy_Tail", 0, Math.sin(t * 4.0) * 0.18, 0);
      this._applyRigDelta("Pypy_EarL", Math.sin(t * 1.3) > 0.92 ? 0.14 : 0, 0, 0);
      this._applyRigDelta("Pypy_EarR", 0, 0, 0);

      this._applyRigDelta("Husband_Torso", hBreath, 0, 0);
      this._applyRigDelta("Husband_Head", Math.sin(t * 0.6 + 1.0) * 0.035, Math.sin(t * 0.4 + 0.5) * 0.09, 0);
      this._applyRigDelta("Husband_RightArm", 0.02, 0, 0);
      this._applyRigDelta("Husband_RightForearm", 0.03, 0, 0);
      this._applyRigDelta("Husband_LeftArm", 0.02, 0, 0);
      this._applyRigDelta("Husband_LeftForearm", 0.03, 0, 0);
    }
  }

  _updateCamera(dt) {
    if (this.transition) {
      this.transition.t += dt / this.transition.duration;
      const k = Math.min(1, this.transition.t);
      const ease = k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2;

      this.camPos.lerpVectors(this.transition.startPos, this.transition.endPos, ease);
      this.camTarget.lerpVectors(this.transition.startLook, this.transition.endLook, ease);
      this._clampInsideRoom(this.camPos);

      this.camera.position.copy(this.camPos);
      this.camera.lookAt(this.camTarget);

      if (k >= 1) {
        this.spherical.setFromVector3(this.camPos.clone().sub(this.camTarget));
        this.desiredSpherical.copy(this.spherical);
        this.desiredTarget.copy(this.camTarget);
        this.transition = null;
      }
    } else {
      this._resetPawTransform();
      this.spherical.theta += (this.desiredSpherical.theta - this.spherical.theta) * 0.12;
      this.spherical.phi += (this.desiredSpherical.phi - this.spherical.phi) * 0.12;
      this.spherical.radius += (this.desiredSpherical.radius - this.spherical.radius) * 0.12;
      this.camTarget.lerp(this.desiredTarget, 0.12);

      const offset = new THREE.Vector3().setFromSpherical(this.spherical);
      this.camPos.copy(this.camTarget).add(offset);
      this._clampInsideRoom(this.camPos);

      this.camera.position.copy(this.camPos);
      this.camera.lookAt(this.camTarget);
    }
  }

  _updateHotspotPositions() {
    if (!this.hotspotsVisible) return;
    const w = window.innerWidth;
    const h = window.innerHeight;
    for (const item of this.hotspotEls) {
      const p = item.pos.clone().project(this.camera);
      if (p.z > 1 || p.x < -1.15 || p.x > 1.15 || p.y < -1.15 || p.y > 1.15) {
        item.el.style.opacity = "0";
        item.el.style.pointerEvents = "none";
      } else {
      this._resetPawTransform();
        item.el.style.opacity = "1";
        item.el.style.pointerEvents = "auto";
        item.el.style.left = `${(p.x * 0.5 + 0.5) * w}px`;
        item.el.style.top = `${(-p.y * 0.5 + 0.5) * h}px`;
      }
    }
  }

  _animate() {
    requestAnimationFrame(this._animate);
    const dt = Math.min(this.clock.getDelta(), 0.05);
    const elapsed = this.clock.elapsedTime;

    if (this.dust) {
      this.dust.rotation.y = elapsed * 0.018;
      this.dust.position.y = Math.sin(elapsed * 0.4) * 0.04;
    }

    if (this.interfaceLeds.length) {
      const targetGlow = this.audioPlaying
        ? 1.1 + this.audioLevel * 2.4
        : 0.9 + Math.sin(elapsed * 2.2) * 0.15;
      for (const m of this.interfaceLeds) {
        if ("emissiveIntensity" in m) m.emissiveIntensity = targetGlow;
      }
    }

    this._updateAvatars(elapsed);
    this._updateCamera(dt);
    this._updateHotspotPositions();
    this.renderer.render(this.scene, this.camera);
  }
}
