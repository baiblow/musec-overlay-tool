(() => {
  // === DOM References ===
  const healthBadge = document.getElementById("healthBadge");
  const videoInput = document.getElementById("videoInput");
  const videoMetaBadge = document.getElementById("videoMetaBadge");
  const videoCacheHint = document.getElementById("videoCacheHint");
  const videoStage = document.getElementById("videoStage");
  const sourceVideo = document.getElementById("sourceVideo");
  const stagePlaceholder = document.getElementById("stagePlaceholder");
  const overlayViewport = document.getElementById("overlayViewport");
  const stickerBox = document.getElementById("stickerBox");
  const stickerPreviewImg = document.getElementById("stickerPreviewImg");
  const stickerFallbackLabel = document.getElementById("stickerFallbackLabel");
  const stickerHud = document.getElementById("stickerHud");
  const resizeHandle = document.getElementById("resizeHandle");

  const playPauseBtn = document.getElementById("playPauseBtn");
  const seekBackBtn = document.getElementById("seekBackBtn");
  const seekFwdBtn = document.getElementById("seekFwdBtn");
  const seekSlider = document.getElementById("seekSlider");
  const timeDisplay = document.getElementById("timeDisplay");
  const speedGroup = document.getElementById("speedGroup");
  const activePreviewTag = document.getElementById("activePreviewTag");

  const xInput = document.getElementById("xInput");
  const yInput = document.getElementById("yInput");
  const scaleMode = document.getElementById("scaleMode");
  const scaleRatio = document.getElementById("scaleRatio");
  const targetWidth = document.getElementById("targetWidth");
  const targetHeight = document.getElementById("targetHeight");
  const ratioGroup = document.getElementById("ratioGroup");
  const widthGroup = document.getElementById("widthGroup");
  const heightGroup = document.getElementById("heightGroup");
  const normCoordHint = document.getElementById("normCoordHint");

  const assetSourceTabs = document.getElementById("assetSourceTabs");
  const packPanel = document.getElementById("packPanel");
  const uploadAssetPanel = document.getElementById("uploadAssetPanel");
  const packSelect = document.getElementById("packSelect");
  const refreshPacksBtn = document.getElementById("refreshPacksBtn");
  const openPacksDirBtn = document.getElementById("openPacksDirBtn");
  const toggleNewPackBtn = document.getElementById("toggleNewPackBtn");
  const packsDirHint = document.getElementById("packsDirHint");
  const newPackBox = document.getElementById("newPackBox");
  const newPackName = document.getElementById("newPackName");
  const newPackFiles = document.getElementById("newPackFiles");
  const createPackBtn = document.getElementById("createPackBtn");
  const cancelNewPackBtn = document.getElementById("cancelNewPackBtn");
  const packCodesBox = document.getElementById("packCodesBox");
  const assetsInput = document.getElementById("assetsInput");
  const assetsSummary = document.getElementById("assetsSummary");
  const missingCheckBar = document.getElementById("missingCheckBar");

  const timelineModeTabs = document.getElementById("timelineModeTabs");
  const tapPanel = document.getElementById("tapPanel");
  const filePanel = document.getElementById("filePanel");
  const codeQueueInput = document.getElementById("codeQueueInput");
  const queueFileInput = document.getElementById("queueFileInput");
  const prevCodeDisplay = document.getElementById("prevCodeDisplay");
  const currCodeDisplay = document.getElementById("currCodeDisplay");
  const nextCodeDisplay = document.getElementById("nextCodeDisplay");
  const stampNextBtn = document.getElementById("stampNextBtn");
  const stampClearBtn = document.getElementById("stampClearBtn");
  const undoStampBtn = document.getElementById("undoStampBtn");
  const queueProgressText = document.getElementById("queueProgressText");
  const rewindOnUndo = document.getElementById("rewindOnUndo");
  const resetQueuePtrBtn = document.getElementById("resetQueuePtrBtn");
  const srtFileInput = document.getElementById("srtFileInput");
  const importFileToTableBtn = document.getElementById("importFileToTableBtn");
  const timelineCount = document.getElementById("timelineCount");
  const timelineBody = document.getElementById("timelineBody");
  const addManualRowBtn = document.getElementById("addManualRowBtn");
  const exportLrcBtn = document.getElementById("exportLrcBtn");
  const exportSrtBtn = document.getElementById("exportSrtBtn");
  const clearTimelineBtn = document.getElementById("clearTimelineBtn");

  const renderBtn = document.getElementById("renderBtn");
  const statusText = document.getElementById("statusText");
  const progressWrap = document.getElementById("progressWrap");
  const progressBar = document.getElementById("progressBar");
  const progressPct = document.getElementById("progressPct");
  const errorBox = document.getElementById("errorBox");
  const warningBox = document.getElementById("warningBox");
  const previewBox = document.getElementById("previewBox");
  const previewVideo = document.getElementById("previewVideo");
  const saveOutputBtn = document.getElementById("saveOutputBtn");
  const downloadLink = document.getElementById("downloadLink");

  // === Application State ===
  const CLEAR_TOKENS = new Set(["-", "空", "清屏", "clear", "none", "blank"]);

  const state = {
    sourceFile: null,
    localVideoUrl: null,
    videoSessionId: null,
    videoUploading: false,
    videoWidth: 0,
    videoHeight: 0,
    videoDurationMs: 0,
    playbackRate: 1.0,

    assetSource: "pack", // "pack" | "upload"
    packs: [],
    selectedPack: "",
    // normCode -> { url, width, height, displayCode }
    previewAssetMap: new Map(),
    uploadedFiles: [],
    uploadedBlobUrls: [],
    currentPreviewImgUrl: "",
    currentNaturalSize: { width: 220, height: 180 },

    timelineMode: "tap", // "tap" | "file"
    queueCodes: [],
    queueCursor: 0,
    // Each entry: { id, startMs, endMs: number | null, code: string, fromQueue: boolean }
    timeline: [],
    nextEntryId: 1,

    // Rendered video rect inside videoStage (for exact 1:1 coordinate mapping)
    viewportRect: { left: 0, top: 0, width: 0, height: 0, scale: 1 },

    pollTimer: null,
    lastCompletedJobId: null,
    lastRenderedPack: null,
  };

  // === Helpers ===
  function normCode(code) {
    return String(code || "").trim().toLowerCase();
  }

  function isClearToken(raw) {
    const trimmed = String(raw || "").trim();
    return !trimmed || CLEAR_TOKENS.has(trimmed.toLowerCase());
  }

  function formatSec(ms) {
    const safe = Math.max(0, Number(ms) || 0);
    return (safe / 1000).toFixed(2);
  }

  function formatClock(sec) {
    const safe = Math.max(0, Number(sec) || 0);
    const m = Math.floor(safe / 60);
    const s = Math.floor(safe % 60);
    const cs = Math.floor((safe - Math.floor(safe)) * 100);
    return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}.${String(cs).padStart(2, "0")}`;
  }

  function formatLrcTag(ms) {
    const safe = Math.max(0, Math.round(ms));
    const m = Math.floor(safe / 60000);
    const rem = safe % 60000;
    const s = Math.floor(rem / 1000);
    const mm = rem % 1000;
    return `[${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}.${String(mm).padStart(3, "0")}]`;
  }

  function formatSrtTime(ms) {
    const safe = Math.max(0, Math.round(ms));
    const h = Math.floor(safe / 3600000);
    const rem1 = safe % 3600000;
    const m = Math.floor(rem1 / 60000);
    const rem2 = rem1 % 60000;
    const s = Math.floor(rem2 / 1000);
    const mm = rem2 % 1000;
    return `${String(h).padStart(2, "0")}:${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")},${String(mm).padStart(3, "0")}`;
  }

  function formatApiError(data, fallback) {
    if (!data) return fallback;
    if (typeof data.detail === "string" && data.detail.trim()) return data.detail;
    if (Array.isArray(data.detail) && data.detail.length > 0) {
      return data.detail.map((item) => (item && item.msg ? String(item.msg) : JSON.stringify(item))).join("；");
    }
    return fallback;
  }

  async function safeReadJson(resp) {
    const text = await resp.text();
    try {
      return JSON.parse(text);
    } catch (_err) {
      return { detail: text || `服务器返回异常状态码 ${resp.status}` };
    }
  }

  function showError(msg) {
    errorBox.textContent = msg;
    errorBox.classList.remove("hidden");
  }

  function hideError() {
    errorBox.classList.add("hidden");
  }

  function setProgress(pct) {
    const clamped = Math.max(0, Math.min(100, Number(pct) || 0));
    progressWrap.classList.remove("hidden");
    progressBar.style.width = `${clamped}%`;
    progressPct.textContent = `${clamped}%`;
  }

  function showWarnings(missingCodes, warnings) {
    const lines = [];
    if (Array.isArray(missingCodes) && missingCodes.length > 0) {
      lines.push(`以下素材编码未找到对应图片（已自动留空）：${missingCodes.join("、")}`);
    }
    if (Array.isArray(warnings) && warnings.length > 0) {
      for (const item of warnings) lines.push(`• ${item}`);
    }
    if (lines.length > 0) {
      warningBox.textContent = lines.join("\n");
      warningBox.classList.remove("hidden");
    } else {
      warningBox.classList.add("hidden");
    }
  }

  function hasPywebviewApi() {
    return Boolean(window.pywebview && window.pywebview.api);
  }

  async function saveTextDownload(filename, content) {
    if (hasPywebviewApi() && typeof window.pywebview.api.save_text_file === "function") {
      const res = await window.pywebview.api.save_text_file(filename, content);
      if (res && res.saved) {
        statusText.textContent = `已保存到：${res.path}`;
      }
      return;
    }
    const blob = new Blob([content], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  // === Health & Packs ===
  async function refreshHealth() {
    try {
      const resp = await fetch("/api/health");
      const data = await safeReadJson(resp);
      if (data.status === "ok" && data.pipeline_ready) {
        healthBadge.textContent = `本地环境就绪（内置 FFmpeg）`;
        healthBadge.className = "badge badge-ok";
      } else {
        healthBadge.textContent = "缺少 FFmpeg / FFprobe";
        healthBadge.className = "badge badge-warn";
      }
    } catch (_err) {
      healthBadge.textContent = "无法连接本地服务";
      healthBadge.className = "badge badge-warn";
    }
  }

  async function loadPacks(preferredName = null) {
    try {
      const resp = await fetch("/api/packs");
      const data = await safeReadJson(resp);
      state.packs = Array.isArray(data.packs) ? data.packs : [];
      packsDirHint.textContent = `素材包位置：${data.packs_dir || "packs/"}（把素材文件夹拖进去点刷新即可）`;

      packSelect.innerHTML = "";
      if (state.packs.length === 0) {
        const opt = document.createElement("option");
        opt.value = "";
        opt.textContent = "（暂无素材包，可点「+ 新建包」或打开目录放入文件夹）";
        packSelect.appendChild(opt);
        state.selectedPack = "";
      } else {
        for (const pack of state.packs) {
          const opt = document.createElement("option");
          opt.value = pack.name;
          opt.textContent = `${pack.name}（${pack.asset_count} 个素材）`;
          packSelect.appendChild(opt);
        }
        const target =
          preferredName && state.packs.some((p) => p.name === preferredName)
            ? preferredName
            : state.packs.some((p) => p.name === state.selectedPack)
              ? state.selectedPack
              : state.packs[0].name;
        packSelect.value = target;
        state.selectedPack = target;
      }

      await rebuildPreviewAssetMap();
      renderPackChips();
      updateMissingCheck();
      updateOverlayVisual();
      updateRenderButtonLabel();
    } catch (err) {
      packsDirHint.textContent = `读取素材包失败：${err.message}`;
    }
  }

  function renderPackChips() {
    packCodesBox.innerHTML = "";
    const pack = state.packs.find((p) => p.name === state.selectedPack);
    if (!pack || !pack.codes || pack.codes.length === 0) {
      packCodesBox.innerHTML = `<span class="hint">当前素材包为空</span>`;
      return;
    }
    for (const code of pack.codes) {
      const chip = document.createElement("span");
      chip.className = "code-pill";
      chip.textContent = `${code} (${pack.code_to_filename[code] || ""})`;
      packCodesBox.appendChild(chip);
    }
  }

  function loadImageSize(url) {
    return new Promise((resolve) => {
      const img = new Image();
      img.onload = () => resolve({ width: img.naturalWidth || 200, height: img.naturalHeight || 200 });
      img.onerror = () => resolve({ width: 200, height: 200 });
      img.src = url;
    });
  }

  async function rebuildPreviewAssetMap() {
    for (const url of state.uploadedBlobUrls) URL.revokeObjectURL(url);
    state.uploadedBlobUrls = [];
    state.previewAssetMap.clear();

    if (state.assetSource === "pack") {
      const pack = state.packs.find((p) => p.name === state.selectedPack);
      if (!pack) return;
      for (const code of pack.codes) {
        const url = `/api/packs/${encodeURIComponent(pack.name)}/preview/${encodeURIComponent(code)}`;
        state.previewAssetMap.set(normCode(code), {
          url,
          displayCode: code,
          width: null,
          height: null,
        });
      }
      // Pre-probe first sticker natural size so the drag box aspect ratio matches right away
      const first = state.previewAssetMap.values().next().value;
      if (first) {
        const sz = await loadImageSize(first.url);
        first.width = sz.width;
        first.height = sz.height;
        state.currentNaturalSize = sz;
      }
    } else {
      for (const file of state.uploadedFiles) {
        const stem = file.name.replace(/\.[^.]+$/, "");
        if (!stem) continue;
        const blobUrl = URL.createObjectURL(file);
        state.uploadedBlobUrls.push(blobUrl);
        state.previewAssetMap.set(normCode(stem), {
          url: blobUrl,
          displayCode: stem,
          width: null,
          height: null,
        });
      }
      const first = state.previewAssetMap.values().next().value;
      if (first) {
        const sz = await loadImageSize(first.url);
        first.width = sz.width;
        first.height = sz.height;
        state.currentNaturalSize = sz;
      }
    }
  }

  function getReferencedCodesForCheck() {
    const codes = [];
    const seen = new Set();
    const pushCode = (raw) => {
      if (isClearToken(raw)) return;
      const trimmed = String(raw).trim();
      const key = normCode(trimmed);
      if (!seen.has(key)) {
        seen.add(key);
        codes.push(trimmed);
      }
    };
    if (state.timeline.length > 0) {
      for (const row of state.timeline) pushCode(row.code);
    } else if (state.queueCodes.length > 0) {
      for (const c of state.queueCodes) pushCode(c);
    }
    return codes;
  }

  function updateMissingCheck() {
    const needed = getReferencedCodesForCheck();
    if (needed.length === 0) {
      missingCheckBar.classList.add("hidden");
      return;
    }
    const missing = needed.filter((code) => !state.previewAssetMap.has(normCode(code)));
    missingCheckBar.classList.remove("hidden");
    if (missing.length === 0) {
      missingCheckBar.className = "check-bar ok";
      missingCheckBar.textContent = `对照检查通过：当前所需的 ${needed.length} 个编码在素材里全部齐备！`;
    } else {
      missingCheckBar.className = "check-bar warn";
      missingCheckBar.textContent = `当前素材缺少以下 ${missing.length} 个编码（合成时将自动留空）：${missing.join("、")}`;
    }
  }

  // === Source Video Loading & Background Session Caching ===
  async function handleVideoSelected(file) {
    if (!file) return;
    state.sourceFile = file;
    state.videoSessionId = null;
    state.lastRenderedPack = null;

    if (state.localVideoUrl) URL.revokeObjectURL(state.localVideoUrl);
    state.localVideoUrl = URL.createObjectURL(file);

    sourceVideo.src = state.localVideoUrl;
    sourceVideo.playbackRate = state.playbackRate;
    stagePlaceholder.classList.add("hidden");
    videoMetaBadge.textContent = "读取视频信息…";
    videoCacheHint.textContent = "正在后台缓存源视频以便后续免重传换包…";

    // Upload in background to establish reusable video_id session
    state.videoUploading = true;
    try {
      const fd = new FormData();
      fd.append("video", file);
      const resp = await fetch("/api/videos", { method: "POST", body: fd });
      const data = await safeReadJson(resp);
      if (resp.ok && data.video_id) {
        state.videoSessionId = data.video_id;
        state.videoWidth = data.width || state.videoWidth;
        state.videoHeight = data.height || state.videoHeight;
        state.videoDurationMs = data.duration_ms || state.videoDurationMs;
        videoMetaBadge.textContent = `${data.width}×${data.height} · ${data.fps}fps · ${(data.duration_ms / 1000).toFixed(1)}s`;
        videoCacheHint.textContent = "源视频已就绪：切换素材包或改坐标可直接重新导出，无需重传";
        recalcViewportRect();
        renderTimelineTable();
        updateOverlayVisual();
        updateRenderButtonLabel();
      } else {
        videoCacheHint.textContent = "本地预览可用（合成时将随任务上传源视频）";
      }
    } catch (_err) {
      videoCacheHint.textContent = "本地预览可用（合成时将随任务上传源视频）";
    } finally {
      state.videoUploading = false;
    }
  }

  sourceVideo.addEventListener("loadedmetadata", () => {
    if (!state.videoWidth && sourceVideo.videoWidth) state.videoWidth = sourceVideo.videoWidth;
    if (!state.videoHeight && sourceVideo.videoHeight) state.videoHeight = sourceVideo.videoHeight;
    if (!state.videoDurationMs && Number.isFinite(sourceVideo.duration)) {
      state.videoDurationMs = Math.round(sourceVideo.duration * 1000);
    }
    videoMetaBadge.textContent = `${state.videoWidth}×${state.videoHeight} · ${(state.videoDurationMs / 1000).toFixed(1)}s`;
    playPauseBtn.disabled = false;
    seekBackBtn.disabled = false;
    seekFwdBtn.disabled = false;
    seekSlider.disabled = false;
    overlayViewport.classList.remove("hidden");
    recalcViewportRect();
    updateTimeUi();
    renderTimelineTable();
    updateOverlayVisual();
  });

  function togglePlayPause() {
    if (!sourceVideo.src) return;
    if (sourceVideo.paused) {
      sourceVideo.play().catch(() => {});
    } else {
      sourceVideo.pause();
    }
    playPauseBtn.blur();
  }

  playPauseBtn.addEventListener("click", togglePlayPause);
  seekBackBtn.addEventListener("click", () => {
    sourceVideo.currentTime = Math.max(0, sourceVideo.currentTime - 2);
    seekBackBtn.blur();
    updateTimeUi();
    updateOverlayVisual();
  });
  seekFwdBtn.addEventListener("click", () => {
    const dur = sourceVideo.duration || 0;
    sourceVideo.currentTime = Math.min(dur, sourceVideo.currentTime + 2);
    seekFwdBtn.blur();
    updateTimeUi();
    updateOverlayVisual();
  });

  seekSlider.addEventListener("input", () => {
    if (!Number.isFinite(sourceVideo.duration) || sourceVideo.duration <= 0) return;
    sourceVideo.currentTime = (Number(seekSlider.value) / 1000) * sourceVideo.duration;
    updateTimeUi();
    updateOverlayVisual();
  });

  sourceVideo.addEventListener("play", () => {
    playPauseBtn.textContent = "暂停";
  });
  sourceVideo.addEventListener("pause", () => {
    playPauseBtn.textContent = "播放";
  });
  sourceVideo.addEventListener("timeupdate", () => {
    updateTimeUi();
    updateOverlayVisual();
    highlightActiveTimelineRow();
  });

  function updateTimeUi() {
    const cur = sourceVideo.currentTime || 0;
    const dur = Number.isFinite(sourceVideo.duration) ? sourceVideo.duration : state.videoDurationMs / 1000;
    timeDisplay.textContent = `${formatClock(cur)} / ${formatClock(dur)}`;
    if (dur > 0) {
      seekSlider.value = String(Math.round((cur / dur) * 1000));
    }
  }

  speedGroup.addEventListener("click", (e) => {
    const btn = e.target.closest("button[data-rate]");
    if (!btn) return;
    const rate = parseFloat(btn.dataset.rate);
    state.playbackRate = rate;
    sourceVideo.playbackRate = rate;
    for (const b of speedGroup.querySelectorAll("button")) {
      b.classList.toggle("active", b === btn);
    }
    btn.blur();
  });

  // === Visual Canvas Mapping, Drag & Aspect-Preserving Resize ===
  function recalcViewportRect() {
    const stageW = videoStage.clientWidth;
    const stageH = videoStage.clientHeight;
    const vidW = state.videoWidth || sourceVideo.videoWidth || 0;
    const vidH = state.videoHeight || sourceVideo.videoHeight || 0;
    if (!stageW || !stageH || !vidW || !vidH) return;

    const scale = Math.min(stageW / vidW, stageH / vidH);
    const renderW = vidW * scale;
    const renderH = vidH * scale;
    const left = (stageW - renderW) / 2;
    const top = (stageH - renderH) / 2;

    state.viewportRect = { left, top, width: renderW, height: renderH, scale };
    overlayViewport.style.left = `${left}px`;
    overlayViewport.style.top = `${top}px`;
    overlayViewport.style.width = `${renderW}px`;
    overlayViewport.style.height = `${renderH}px`;
    updateOverlayBoxGeometry();
  }

  if (typeof ResizeObserver !== "undefined") {
    new ResizeObserver(() => recalcViewportRect()).observe(videoStage);
  }
  window.addEventListener("resize", recalcViewportRect);

  function computeLayoutBoxPixels(natW, natH) {
    const w0 = Math.max(1, natW || 200);
    const h0 = Math.max(1, natH || 200);
    const mode = scaleMode.value;
    if (mode === "ratio") {
      const r = Math.max(0.05, parseFloat(scaleRatio.value) || 1.0);
      return { w: Math.max(1, Math.round(w0 * r)), h: Math.max(1, Math.round(h0 * r)) };
    }
    if (mode === "width") {
      const tw = Math.max(1, parseInt(targetWidth.value, 10) || w0);
      return { w: tw, h: Math.max(1, Math.round(h0 * (tw / w0))) };
    }
    if (mode === "height") {
      const th = Math.max(1, parseInt(targetHeight.value, 10) || h0);
      return { w: Math.max(1, Math.round(w0 * (th / h0))), h: th };
    }
    // box mode
    const bw = Math.max(1, parseInt(targetWidth.value, 10) || w0);
    const bh = Math.max(1, parseInt(targetHeight.value, 10) || h0);
    const factor = Math.min(bw / w0, bh / h0);
    return { w: Math.max(1, Math.round(w0 * factor)), h: Math.max(1, Math.round(h0 * factor)), boxW: bw, boxH: bh };
  }

  function updateOverlayBoxGeometry() {
    const { scale } = state.viewportRect;
    if (!scale) return;

    const x = parseInt(xInput.value, 10) || 0;
    const y = parseInt(yInput.value, 10) || 0;
    const dims = computeLayoutBoxPixels(state.currentNaturalSize.width, state.currentNaturalSize.height);
    const drawW = dims.boxW || dims.w;
    const drawH = dims.boxH || dims.h;

    stickerBox.style.left = `${x * scale}px`;
    stickerBox.style.top = `${y * scale}px`;
    stickerBox.style.width = `${Math.max(18, drawW * scale)}px`;
    stickerBox.style.height = `${Math.max(18, drawH * scale)}px`;
    stickerHud.textContent = `X:${x} Y:${y} · ${dims.w}×${dims.h}px`;

    if (state.videoWidth > 0 && state.videoHeight > 0) {
      const nx = ((x / state.videoWidth) * 100).toFixed(1);
      const ny = ((y / state.videoHeight) * 100).toFixed(1);
      normCoordHint.textContent = `相对画面比例：(${nx}%, ${ny}%) · 原点左上角`;
    }
  }

  function findActiveTimelineEntry(tMs) {
    const resolved = getResolvedTimeline();
    for (let i = 0; i < resolved.length; i++) {
      const ev = resolved[i];
      const end = ev.computedEndMs == null ? Infinity : ev.computedEndMs;
      if (ev.startMs <= tMs && tMs < end) {
        return { entry: ev, index: i };
      }
    }
    return null;
  }

  function updateOverlayVisual() {
    const curMs = Math.round((sourceVideo.currentTime || 0) * 1000);
    const active = findActiveTimelineEntry(curMs);

    let assetEntry = null;
    let isLive = false;
    if (active && active.entry.code) {
      assetEntry = state.previewAssetMap.get(normCode(active.entry.code)) || null;
      isLive = true;
      activePreviewTag.textContent = assetEntry
        ? `当前预览：${active.entry.code}`
        : `当前时间点：${active.entry.code}（缺图留空）`;
    } else {
      // Show a translucent reference of the first available sticker so the user can always drag/scale easily.
      assetEntry = state.previewAssetMap.values().next().value || null;
      activePreviewTag.textContent = active && !active.entry.code ? "当前预览：清屏留白" : "当前预览：参考定位框";
    }

    stickerBox.classList.toggle("is-live", isLive && Boolean(assetEntry));
    stickerBox.classList.toggle("is-ghost", !isLive && Boolean(assetEntry));

    if (assetEntry) {
      if (state.currentPreviewImgUrl !== assetEntry.url) {
        state.currentPreviewImgUrl = assetEntry.url;
        stickerPreviewImg.src = assetEntry.url;
        if (assetEntry.width && assetEntry.height) {
          state.currentNaturalSize = { width: assetEntry.width, height: assetEntry.height };
        } else {
          loadImageSize(assetEntry.url).then((sz) => {
            assetEntry.width = sz.width;
            assetEntry.height = sz.height;
            if (state.currentPreviewImgUrl === assetEntry.url) {
              state.currentNaturalSize = sz;
              updateOverlayBoxGeometry();
            }
          });
        }
      }
      stickerPreviewImg.classList.remove("hidden");
      stickerFallbackLabel.classList.add("hidden");
    } else {
      state.currentPreviewImgUrl = "";
      stickerPreviewImg.classList.add("hidden");
      stickerFallbackLabel.classList.remove("hidden");
      stickerFallbackLabel.textContent = isLive && active ? `${active.entry.code} (缺图)` : "拖动定位贴图框";
    }

    updateOverlayBoxGeometry();
  }

  // Pointer drag & resize handlers
  let dragState = null;

  stickerBox.addEventListener("pointerdown", (e) => {
    if (!state.viewportRect.scale) return;
    e.preventDefault();
    const isResize = e.target === resizeHandle;
    const dims = computeLayoutBoxPixels(state.currentNaturalSize.width, state.currentNaturalSize.height);
    dragState = {
      type: isResize ? "resize" : "move",
      pointerId: e.pointerId,
      startClientX: e.clientX,
      startClientY: e.clientY,
      startX: parseInt(xInput.value, 10) || 0,
      startY: parseInt(yInput.value, 10) || 0,
      startW: dims.boxW || dims.w,
      startH: dims.boxH || dims.h,
    };
    stickerBox.setPointerCapture(e.pointerId);
  });

  stickerBox.addEventListener("pointermove", (e) => {
    if (!dragState || e.pointerId !== dragState.pointerId) return;
    const { scale } = state.viewportRect;
    if (!scale) return;
    const dxPx = (e.clientX - dragState.startClientX) / scale;
    const dyPx = (e.clientY - dragState.startClientY) / scale;

    if (dragState.type === "move") {
      xInput.value = String(Math.round(dragState.startX + dxPx));
      yInput.value = String(Math.round(dragState.startY + dyPx));
    } else {
      const natW = Math.max(1, state.currentNaturalSize.width || 200);
      const natH = Math.max(1, state.currentNaturalSize.height || 200);
      const newW = Math.max(16, Math.round(dragState.startW + dxPx));
      const mode = scaleMode.value;
      if (mode === "ratio") {
        scaleRatio.value = Math.max(0.05, newW / natW).toFixed(2);
      } else if (mode === "width") {
        targetWidth.value = String(newW);
      } else if (mode === "height") {
        targetHeight.value = String(Math.max(16, Math.round((newW * natH) / natW)));
      } else {
        targetWidth.value = String(newW);
        targetHeight.value = String(Math.max(16, Math.round(dragState.startH + dyPx)));
      }
    }
    updateOverlayBoxGeometry();
  });

  function endDrag(e) {
    if (dragState && e.pointerId === dragState.pointerId) {
      try {
        stickerBox.releasePointerCapture(e.pointerId);
      } catch (_err) {}
      dragState = null;
    }
  }
  stickerBox.addEventListener("pointerup", endDrag);
  stickerBox.addEventListener("pointercancel", endDrag);

  function syncScaleInputs() {
    const mode = scaleMode.value;
    const showRatio = mode === "ratio";
    const showWidth = mode === "width" || mode === "box";
    const showHeight = mode === "height" || mode === "box";
    ratioGroup.classList.toggle("hidden", !showRatio);
    widthGroup.classList.toggle("hidden", !showWidth);
    heightGroup.classList.toggle("hidden", !showHeight);
    updateOverlayBoxGeometry();
  }

  for (const el of [xInput, yInput, scaleRatio, targetWidth, targetHeight]) {
    el.addEventListener("input", updateOverlayBoxGeometry);
  }
  scaleMode.addEventListener("change", syncScaleInputs);

  // === Spacebar Single-Key Timing & Editable Timeline ===
  function parseQueueText() {
    const raw = codeQueueInput.value || "";
    const tokens = raw
      .split(/[\r\n,，\t ]+/)
      .map((t) => t.trim())
      .filter((t) => t.length > 0);
    state.queueCodes = tokens;
    if (state.queueCursor > tokens.length) {
      state.queueCursor = tokens.length;
    }
    updateTapHud();
    updateMissingCheck();
  }

  function updateTapHud() {
    const len = state.queueCodes.length;
    const cur = state.queueCursor;
    prevCodeDisplay.textContent = cur > 0 ? state.queueCodes[cur - 1] : "—";
    currCodeDisplay.textContent = cur < len ? state.queueCodes[cur] : len > 0 ? "已全部打完" : "请先填清单";
    nextCodeDisplay.textContent = cur + 1 < len ? state.queueCodes[cur + 1] : "—";
    queueProgressText.textContent = `清单进度：${cur} / ${len}`;
  }

  function getResolvedTimeline() {
    const sorted = [...state.timeline].sort((a, b) => a.startMs - b.startMs || a.id - b.id);
    const totalDur = state.videoDurationMs || (Number.isFinite(sourceVideo.duration) ? Math.round(sourceVideo.duration * 1000) : null);
    return sorted.map((item, idx) => {
      let computedEndMs = item.endMs;
      if (computedEndMs == null) {
        if (idx + 1 < sorted.length) {
          computedEndMs = sorted[idx + 1].startMs;
        } else {
          computedEndMs = totalDur;
        }
      }
      return { ...item, computedEndMs };
    });
  }

  function stampNextCode() {
    if (!sourceVideo.src) {
      showError("请先选择源视频，再开始敲空格打轴。");
      return;
    }
    hideError();
    parseQueueText();
    if (state.queueCodes.length === 0) {
      showError("请先在上方输入框填入按顺序排好的编码清单。");
      return;
    }
    if (state.queueCursor >= state.queueCodes.length) {
      statusText.textContent = "清单里的编码已经全部打完啦！可以按 C 清屏收尾，或在下方表格微调。";
      return;
    }
    const rawToken = state.queueCodes[state.queueCursor];
    const code = isClearToken(rawToken) ? "" : rawToken;
    const nowMs = Math.round((sourceVideo.currentTime || 0) * 1000);
    state.timeline.push({
      id: state.nextEntryId++,
      startMs: nowMs,
      endMs: null,
      code,
      fromQueue: true,
    });
    state.queueCursor += 1;
    updateTapHud();
    renderTimelineTable();
    updateMissingCheck();
    updateOverlayVisual();
  }

  function stampClearPoint() {
    if (!sourceVideo.src) {
      showError("请先选择源视频再打清屏时间点。");
      return;
    }
    hideError();
    const nowMs = Math.round((sourceVideo.currentTime || 0) * 1000);
    state.timeline.push({
      id: state.nextEntryId++,
      startMs: nowMs,
      endMs: null,
      code: "",
      fromQueue: false,
    });
    renderTimelineTable();
    updateOverlayVisual();
  }

  function undoLastStamp() {
    if (state.timeline.length === 0) return;
    // Remove the most recently added entry (highest id)
    let maxIdx = 0;
    for (let i = 1; i < state.timeline.length; i++) {
      if (state.timeline[i].id > state.timeline[maxIdx].id) maxIdx = i;
    }
    const [removed] = state.timeline.splice(maxIdx, 1);
    if (removed.fromQueue && state.queueCursor > 0) {
      state.queueCursor -= 1;
    }
    if (rewindOnUndo.checked && sourceVideo.src) {
      sourceVideo.currentTime = Math.max(0, removed.startMs / 1000 - 1.0);
      updateTimeUi();
    }
    updateTapHud();
    renderTimelineTable();
    updateMissingCheck();
    updateOverlayVisual();
  }

  function renderTimelineTable() {
    const resolved = getResolvedTimeline();
    timelineCount.textContent = String(resolved.length);
    timelineBody.innerHTML = "";

    if (resolved.length === 0) {
      timelineBody.innerHTML = `<tr><td colspan="5" class="empty-row">还没有时间点：填好编码清单后播放视频敲空格，或导入已有文件。</td></tr>`;
      return;
    }

    resolved.forEach((row, idx) => {
      const tr = document.createElement("tr");
      tr.dataset.entryId = String(row.id);

      const endText =
        row.computedEndMs != null
          ? `${formatSec(row.computedEndMs)}s${row.endMs == null ? "" : "*"}`
          : "片尾";

      tr.innerHTML = `
        <td>${idx + 1}</td>
        <td><input type="number" step="0.05" min="0" value="${formatSec(row.startMs)}" class="row-start-input" /></td>
        <td class="muted">${endText}</td>
        <td><input type="text" value="${row.code.replace(/"/g, "&quot;")}" placeholder="（清屏留白）" class="row-code-input" /></td>
        <td>
          <button type="button" class="link-btn row-jump-btn">跳转</button>
          <button type="button" class="link-btn btn-danger-text row-del-btn" style="margin-left:6px;">删</button>
        </td>
      `;

      const startInput = tr.querySelector(".row-start-input");
      const codeInput = tr.querySelector(".row-code-input");
      const jumpBtn = tr.querySelector(".row-jump-btn");
      const delBtn = tr.querySelector(".row-del-btn");

      startInput.addEventListener("change", () => {
        const sec = parseFloat(startInput.value);
        if (!Number.isFinite(sec) || sec < 0) return;
        const target = state.timeline.find((e) => e.id === row.id);
        if (target) {
          target.startMs = Math.round(sec * 1000);
          if (target.endMs != null && target.startMs >= target.endMs) {
            target.endMs = null;
          }
          renderTimelineTable();
          updateOverlayVisual();
        }
      });

      codeInput.addEventListener("change", () => {
        const target = state.timeline.find((e) => e.id === row.id);
        if (target) {
          const val = codeInput.value.trim();
          target.code = isClearToken(val) ? "" : val;
          updateMissingCheck();
          updateOverlayVisual();
        }
      });

      jumpBtn.addEventListener("click", () => {
        if (sourceVideo.src) {
          sourceVideo.currentTime = row.startMs / 1000;
          updateTimeUi();
          updateOverlayVisual();
        }
        jumpBtn.blur();
      });

      delBtn.addEventListener("click", () => {
        state.timeline = state.timeline.filter((e) => e.id !== row.id);
        renderTimelineTable();
        updateMissingCheck();
        updateOverlayVisual();
      });

      timelineBody.appendChild(tr);
    });

    highlightActiveTimelineRow();
  }

  function highlightActiveTimelineRow() {
    const curMs = Math.round((sourceVideo.currentTime || 0) * 1000);
    const active = findActiveTimelineEntry(curMs);
    const activeId = active ? String(active.entry.id) : null;
    for (const tr of timelineBody.querySelectorAll("tr[data-entry-id]")) {
      tr.classList.toggle("active-row", tr.dataset.entryId === activeId);
    }
  }

  function serializeTimelineAsLrc() {
    const resolved = getResolvedTimeline();
    return resolved.map((ev) => `${formatLrcTag(ev.startMs)}${ev.code}`).join("\n") + "\n";
  }

  function serializeTimelineAsSrt() {
    const resolved = getResolvedTimeline();
    const blocks = [];
    let num = 1;
    for (const ev of resolved) {
      if (!ev.code) continue;
      const endMs = ev.computedEndMs != null ? ev.computedEndMs : ev.startMs + 1000;
      if (endMs <= ev.startMs) continue;
      blocks.push(`${num}\n${formatSrtTime(ev.startMs)} --> ${formatSrtTime(endMs)}\n${ev.code}`);
      num += 1;
    }
    return blocks.join("\n\n") + (blocks.length ? "\n" : "");
  }

  function serializeTimelineForBackend() {
    const resolved = getResolvedTimeline();
    const lines = [];
    for (const ev of resolved) {
      if (ev.endMs != null && ev.endMs > ev.startMs) {
        lines.push(`${formatSrtTime(ev.startMs)} --> ${formatSrtTime(ev.endMs)}\n${ev.code}\n`);
      } else {
        lines.push(`${formatLrcTag(ev.startMs)}${ev.code}`);
      }
    }
    return lines.join("\n") + "\n";
  }

  // Global keyboard shortcuts for Spacebar timing
  window.addEventListener("keydown", (e) => {
    const active = document.activeElement;
    const isTyping =
      active &&
      (active.tagName === "TEXTAREA" ||
        active.tagName === "SELECT" ||
        (active.tagName === "INPUT" &&
          !["checkbox", "range", "button", "submit"].includes((active.type || "").toLowerCase())));
    if (isTyping) return;
    if (state.timelineMode !== "tap") return;

    if (e.code === "Space") {
      e.preventDefault();
      stampNextCode();
    } else if (e.code === "KeyC" && !e.ctrlKey && !e.metaKey && !e.altKey) {
      e.preventDefault();
      stampClearPoint();
    } else if (e.code === "Backspace" || ((e.ctrlKey || e.metaKey) && e.code === "KeyZ")) {
      e.preventDefault();
      undoLastStamp();
    }
  });

  // === Tab & Button Events ===
  videoInput.addEventListener("change", () => {
    if (videoInput.files && videoInput.files[0]) {
      handleVideoSelected(videoInput.files[0]);
    }
  });

  assetSourceTabs.addEventListener("click", async (e) => {
    const btn = e.target.closest("button[data-source]");
    if (!btn) return;
    state.assetSource = btn.dataset.source;
    for (const b of assetSourceTabs.querySelectorAll("button")) {
      b.classList.toggle("active", b === btn);
    }
    packPanel.classList.toggle("hidden", state.assetSource !== "pack");
    uploadAssetPanel.classList.toggle("hidden", state.assetSource !== "upload");
    await rebuildPreviewAssetMap();
    updateMissingCheck();
    updateOverlayVisual();
    updateRenderButtonLabel();
  });

  packSelect.addEventListener("change", async () => {
    state.selectedPack = packSelect.value;
    await rebuildPreviewAssetMap();
    renderPackChips();
    updateMissingCheck();
    updateOverlayVisual();
    updateRenderButtonLabel();
  });

  refreshPacksBtn.addEventListener("click", () => loadPacks(state.selectedPack));

  openPacksDirBtn.addEventListener("click", async () => {
    try {
      await fetch("/api/packs/open-folder", { method: "POST" });
    } catch (_err) {}
  });

  toggleNewPackBtn.addEventListener("click", () => newPackBox.classList.toggle("hidden"));
  cancelNewPackBtn.addEventListener("click", () => newPackBox.classList.add("hidden"));

  createPackBtn.addEventListener("click", async () => {
    hideError();
    const name = newPackName.value.trim();
    const files = Array.from(newPackFiles.files || []);
    if (!name) {
      showError("请填写新素材包名称。");
      return;
    }
    if (files.length === 0) {
      showError("请至少选择 1 张图片或 GIF 加入新素材包。");
      return;
    }
    const fd = new FormData();
    fd.append("pack_name", name);
    for (const f of files) fd.append("files", f);
    createPackBtn.disabled = true;
    try {
      const resp = await fetch("/api/packs", { method: "POST", body: fd });
      const data = await safeReadJson(resp);
      if (!resp.ok) {
        showError(formatApiError(data, "新建素材包失败"));
        return;
      }
      newPackName.value = "";
      newPackFiles.value = "";
      newPackBox.classList.add("hidden");
      await loadPacks(data.pack.name);
      statusText.textContent = `已新建并切换到素材包「${data.pack.name}」。`;
    } catch (err) {
      showError(`保存素材包失败：${err.message}`);
    } finally {
      createPackBtn.disabled = false;
    }
  });

  assetsInput.addEventListener("change", async () => {
    state.uploadedFiles = Array.from(assetsInput.files || []);
    if (state.uploadedFiles.length === 0) {
      assetsSummary.textContent = "未选择图片；提交时所有时间段将自动留空。";
    } else {
      const names = state.uploadedFiles.slice(0, 6).map((f) => f.name).join("、");
      const tail = state.uploadedFiles.length > 6 ? ` 等共 ${state.uploadedFiles.length} 个` : `（共 ${state.uploadedFiles.length} 个）`;
      assetsSummary.textContent = `已选：${names}${tail}`;
    }
    await rebuildPreviewAssetMap();
    updateMissingCheck();
    updateOverlayVisual();
  });

  timelineModeTabs.addEventListener("click", (e) => {
    const btn = e.target.closest("button[data-mode]");
    if (!btn) return;
    state.timelineMode = btn.dataset.mode;
    for (const b of timelineModeTabs.querySelectorAll("button")) {
      b.classList.toggle("active", b === btn);
    }
    tapPanel.classList.toggle("hidden", state.timelineMode !== "tap");
    filePanel.classList.toggle("hidden", state.timelineMode !== "file");
  });

  codeQueueInput.addEventListener("input", parseQueueText);
  queueFileInput.addEventListener("change", async () => {
    const f = queueFileInput.files && queueFileInput.files[0];
    if (!f) return;
    codeQueueInput.value = await f.text();
    state.queueCursor = 0;
    parseQueueText();
    queueFileInput.value = "";
  });

  stampNextBtn.addEventListener("click", () => {
    stampNextCode();
    stampNextBtn.blur();
  });
  stampClearBtn.addEventListener("click", () => {
    stampClearPoint();
    stampClearBtn.blur();
  });
  undoStampBtn.addEventListener("click", () => {
    undoLastStamp();
    undoStampBtn.blur();
  });
  resetQueuePtrBtn.addEventListener("click", () => {
    state.queueCursor = 0;
    updateTapHud();
  });

  addManualRowBtn.addEventListener("click", () => {
    const curMs = Math.round((sourceVideo.currentTime || 0) * 1000);
    state.timeline.push({ id: state.nextEntryId++, startMs: curMs, endMs: null, code: "", fromQueue: false });
    renderTimelineTable();
    updateOverlayVisual();
  });

  clearTimelineBtn.addEventListener("click", () => {
    state.timeline = [];
    state.queueCursor = 0;
    updateTapHud();
    renderTimelineTable();
    updateMissingCheck();
    updateOverlayVisual();
  });

  exportLrcBtn.addEventListener("click", () => {
    if (state.timeline.length === 0) {
      showError("时间表为空，暂时无法导出 .lrc。");
      return;
    }
    hideError();
    saveTextDownload("timeline.lrc", serializeTimelineAsLrc());
  });

  exportSrtBtn.addEventListener("click", () => {
    const content = serializeTimelineAsSrt();
    if (!content.trim()) {
      showError("时间表里没有有效编码条目，无法导出 .srt。");
      return;
    }
    hideError();
    saveTextDownload("timeline.srt", content);
  });

  importFileToTableBtn.addEventListener("click", async () => {
    hideError();
    const f = srtFileInput.files && srtFileInput.files[0];
    if (!f) {
      showError("请先选择一个 .srt / .lrc / .txt 时间轴文件。");
      return;
    }
    const fd = new FormData();
    fd.append("srt", f);
    if (state.videoDurationMs > 0) fd.append("default_end_ms", String(state.videoDurationMs));
    try {
      const resp = await fetch("/api/timeline/parse", { method: "POST", body: fd });
      const data = await safeReadJson(resp);
      if (!resp.ok) {
        showError(formatApiError(data, "解析时间轴文件失败"));
        return;
      }
      state.timeline = (data.events || []).map((ev) => ({
        id: state.nextEntryId++,
        startMs: ev.start_ms,
        endMs: ev.end_ms,
        code: ev.code,
        fromQueue: false,
      }));
      // Switch to editable view & update previews
      renderTimelineTable();
      updateMissingCheck();
      updateOverlayVisual();
      if (data.warnings && data.warnings.length > 0) {
        showWarnings([], data.warnings);
      }
      statusText.textContent = `已导入 ${state.timeline.length} 条时间轴记录，可直接微调或换包合成。`;
    } catch (err) {
      showError(`导入时间轴失败：${err.message}`);
    }
  });

  // === Render & One-Click Re-Export ===
  function updateRenderButtonLabel() {
    if (
      state.videoSessionId &&
      state.lastCompletedJobId &&
      state.assetSource === "pack" &&
      state.selectedPack &&
      state.lastRenderedPack &&
      state.selectedPack !== state.lastRenderedPack
    ) {
      renderBtn.textContent = `换包「${state.selectedPack}」一键重新导出`;
    } else if (state.videoSessionId && state.lastCompletedJobId) {
      renderBtn.textContent = "重新合成导出 MP4";
    } else {
      renderBtn.textContent = "开始合成视频";
    }
  }

  function clearPolling() {
    if (state.pollTimer !== null) {
      clearInterval(state.pollTimer);
      state.pollTimer = null;
    }
  }

  async function pollJob(jobId) {
    try {
      const resp = await fetch(`/api/jobs/${encodeURIComponent(jobId)}`);
      const data = await safeReadJson(resp);
      if (!resp.ok) {
        clearPolling();
        renderBtn.disabled = false;
        showError(formatApiError(data, "查询任务进度失败"));
        return;
      }
      statusText.textContent = data.message || "正在合成…";
      setProgress(data.progress);
      showWarnings(data.missing_codes, data.warnings);

      if (data.status === "completed") {
        clearPolling();
        renderBtn.disabled = false;
        state.lastCompletedJobId = jobId;
        state.lastRenderedPack = state.assetSource === "pack" ? state.selectedPack : null;
        updateRenderButtonLabel();
        if (data.output_url) {
          previewVideo.src = `${data.output_url}?t=${Date.now()}`;
          previewVideo.load();
          downloadLink.href = `${data.output_url}?download=1`;
          previewBox.classList.remove("hidden");
        }
      } else if (data.status === "failed") {
        clearPolling();
        renderBtn.disabled = false;
        showError(data.error || "视频合成失败");
      }
    } catch (err) {
      clearPolling();
      renderBtn.disabled = false;
      showError(`轮询进度出错：${err.message}`);
    }
  }

  renderBtn.addEventListener("click", async () => {
    clearPolling();
    hideError();
    warningBox.classList.add("hidden");

    if (!state.videoSessionId && !state.sourceFile) {
      showError("请先在左上角选择一个源视频文件。");
      return;
    }

    const useFileDirectly =
      state.timelineMode === "file" && state.timeline.length === 0 && srtFileInput.files && srtFileInput.files[0];
    if (!useFileDirectly && state.timeline.length === 0) {
      showError("还没有时间轴内容：请先用空格打轴，或在「导入文件」里选择 .srt / .lrc 文件。");
      return;
    }

    if (state.assetSource === "pack" && !state.selectedPack) {
      showError("请先选择或新建一个素材包，或切换到「临时多选图」。");
      return;
    }

    const fd = new FormData();
    if (state.videoSessionId) {
      fd.append("video_id", state.videoSessionId);
    } else {
      fd.append("video", state.sourceFile);
    }

    if (useFileDirectly) {
      fd.append("srt", srtFileInput.files[0]);
    } else {
      fd.append("srt_text", serializeTimelineForBackend());
    }

    if (state.assetSource === "pack") {
      fd.append("pack_name", state.selectedPack);
    } else {
      for (const f of state.uploadedFiles) fd.append("assets", f);
    }

    fd.append("x", String(parseInt(xInput.value, 10) || 0));
    fd.append("y", String(parseInt(yInput.value, 10) || 0));
    fd.append("scale_mode", scaleMode.value);
    fd.append("scale_ratio", scaleRatio.value || "1.0");
    if (targetWidth.value) fd.append("target_width", targetWidth.value);
    if (targetHeight.value) fd.append("target_height", targetHeight.value);

    renderBtn.disabled = true;
    previewBox.classList.add("hidden");
    previewVideo.removeAttribute("src");
    statusText.textContent = state.videoSessionId ? "正在快速提交合成任务（免重传原视频）…" : "正在上传视频并创建任务…";
    setProgress(2);

    try {
      const resp = await fetch("/api/jobs", { method: "POST", body: fd });
      const data = await safeReadJson(resp);
      if (!resp.ok) {
        renderBtn.disabled = false;
        statusText.textContent = "提交未通过检查";
        showError(formatApiError(data, "提交失败"));
        return;
      }
      statusText.textContent = `任务已启动（编号 ${data.job_id}），正在合成…`;
      await pollJob(data.job_id);
      if (renderBtn.disabled) {
        state.pollTimer = setInterval(() => pollJob(data.job_id), 450);
      }
    } catch (err) {
      renderBtn.disabled = false;
      statusText.textContent = "请求异常";
      showError(`提交任务失败：${err.message}`);
    }
  });

  saveOutputBtn.addEventListener("click", async () => {
    if (!state.lastCompletedJobId) return;
    if (hasPywebviewApi() && typeof window.pywebview.api.save_job_output === "function") {
      try {
        const res = await window.pywebview.api.save_job_output(state.lastCompletedJobId);
        if (res && res.saved) {
          statusText.textContent = `成品已保存到：${res.path}`;
        } else if (res && res.error) {
          showError(res.error);
        }
      } catch (err) {
        showError(`保存失败：${err.message}`);
      }
      return;
    }
    downloadLink.click();
  });

  // === Boot ===
  syncScaleInputs();
  parseQueueText();
  refreshHealth();
  loadPacks();
})();
