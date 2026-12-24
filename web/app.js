(() => {
  // === DOM References ===
  const healthBadge = document.getElementById("healthBadge");
  const themeToggleBtn = document.getElementById("themeToggleBtn");
  const themeToggleText = document.getElementById("themeToggleText");
  const shutdownBtn = document.getElementById("shutdownBtn");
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
  const resetPosBtn = document.getElementById("resetPosBtn");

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
  const importedFileHint = document.getElementById("importedFileHint");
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
    videoUploadSeq: 0,
    videoUploadController: null,
    videoUploadPromise: null,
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
    lastSelectedTimelineFile: null,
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
      try {
        const res = await window.pywebview.api.save_text_file(filename, content);
        if (res && res.saved) {
          statusText.textContent = `已保存到：${res.path}`;
        } else if (res && res.error) {
          showError(res.error);
        }
      } catch (err) {
        showError(`导出保存失败：${err && err.message ? err.message : err}`);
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
  const FFMPEG_SOURCE_LABELS = {
    bundled: "内置便携 FFmpeg",
    project_bin: "项目本地 FFmpeg",
    env_override: "自定义路径 FFmpeg",
    system_path: "系统环境 FFmpeg",
  };

  async function refreshHealth() {
    try {
      const resp = await fetch("/api/health");
      const data = await safeReadJson(resp);
      if (data.status === "ok" && data.pipeline_ready) {
        const srcKey = data.ffmpeg && data.ffmpeg.source ? data.ffmpeg.source : "";
        const srcLabel = FFMPEG_SOURCE_LABELS[srcKey] || "FFmpeg";
        healthBadge.textContent = `本地环境就绪（${srcLabel}）`;
        healthBadge.className = "badge badge-ok";
      } else {
        healthBadge.textContent = "缺少 FFmpeg / FFprobe";
        healthBadge.className = "badge badge-warn";
      }
      if (shutdownBtn) {
        shutdownBtn.classList.toggle("hidden", !data.can_shutdown);
      }
    } catch (_err) {
      healthBadge.textContent = "无法连接本地服务";
      healthBadge.className = "badge badge-warn";
    }
  }

  if (shutdownBtn) {
    shutdownBtn.addEventListener("click", async () => {
      if (!window.confirm("确定要关闭本地后台服务并退出程序吗？正在进行的合成任务会被中断。")) return;
      shutdownBtn.disabled = true;
      try {
        const resp = await fetch("/api/shutdown", { method: "POST" });
        if (resp.ok) {
          clearPolling();
          healthBadge.textContent = "后台服务已关闭";
          healthBadge.className = "badge badge-warn";
          statusText.textContent = "本地服务已安全关闭，现在可以直接关闭此浏览器标签页。";
          renderBtn.disabled = true;
        } else {
          const data = await safeReadJson(resp);
          showError(formatApiError(data, "关闭服务失败"));
          shutdownBtn.disabled = false;
        }
      } catch (_err) {
        healthBadge.textContent = "后台服务已关闭";
        healthBadge.className = "badge badge-warn";
        statusText.textContent = "本地服务已关闭，现在可以关闭此浏览器标签页。";
      }
    });
  }

  async function loadPacks(preferredName = null) {
    try {
      const resp = await fetch("/api/packs");
      const data = await safeReadJson(resp);
      state.packs = Array.isArray(data.packs) ? data.packs : [];
      const dirText = data.packs_dir || "packs/";
      packsDirHint.textContent = `素材包目录：${dirText}`;
      packsDirHint.title = `${dirText}（把素材文件夹拖进去点刷新即可）`;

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
      const empty = document.createElement("span");
      empty.className = "hint";
      empty.textContent = "当前素材包为空";
      packCodesBox.appendChild(empty);
      return;
    }
    for (const code of pack.codes) {
      const filename = pack.code_to_filename[code] || "";
      const assetMeta = state.previewAssetMap.get(normCode(code));
      const tile = document.createElement("div");
      tile.className = "asset-tile";
      tile.title = filename ? `${code} (${filename})` : code;

      const thumbBox = document.createElement("div");
      thumbBox.className = "asset-thumb-box";
      if (assetMeta && assetMeta.url) {
        const img = document.createElement("img");
        img.src = assetMeta.url;
        img.alt = code;
        img.loading = "lazy";
        thumbBox.appendChild(img);
      }

      if (filename.toLowerCase().endsWith(".gif")) {
        const gifTag = document.createElement("span");
        gifTag.className = "asset-gif-tag";
        gifTag.textContent = "GIF";
        tile.appendChild(gifTag);
      }

      const label = document.createElement("span");
      label.className = "asset-tile-code";
      label.textContent = code;

      tile.append(thumbBox, label);
      packCodesBox.appendChild(tile);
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
    state.currentPreviewImgUrl = "";

    if (state.assetSource === "pack") {
      const pack = state.packs.find((p) => p.name === state.selectedPack);
      if (!pack) return;
      const rev = encodeURIComponent(pack.revision || String(Date.now()));
      for (const code of pack.codes) {
        const url = `/api/packs/${encodeURIComponent(pack.name)}/preview/${encodeURIComponent(code)}?v=${rev}`;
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
    if (state.videoUploadController) {
      try {
        state.videoUploadController.abort();
      } catch (_err) {}
    }
    const seq = ++state.videoUploadSeq;
    const controller = new AbortController();
    state.videoUploadController = controller;

    state.sourceFile = file;
    state.videoSessionId = null;
    state.lastRenderedPack = null;
    state.videoWidth = 0;
    state.videoHeight = 0;
    state.videoDurationMs = 0;

    if (state.localVideoUrl) URL.revokeObjectURL(state.localVideoUrl);
    state.localVideoUrl = URL.createObjectURL(file);

    sourceVideo.src = state.localVideoUrl;
    sourceVideo.playbackRate = state.playbackRate;
    stagePlaceholder.classList.add("hidden");
    videoMetaBadge.textContent = "读取视频信息…";
    videoCacheHint.textContent = "正在后台缓存源视频以便后续免重传换包…";

    // Upload in background to establish reusable video_id session (race-safe via seq + AbortController)
    state.videoUploading = true;
    const uploadTask = (async () => {
      try {
        const fd = new FormData();
        fd.append("video", file);
        const resp = await fetch("/api/videos", { method: "POST", body: fd, signal: controller.signal });
        const data = await safeReadJson(resp);
        if (seq !== state.videoUploadSeq) return;
        if (resp.ok && data.video_id) {
          state.videoSessionId = data.video_id;
          state.videoWidth = data.width || state.videoWidth;
          state.videoHeight = data.height || state.videoHeight;
          state.videoDurationMs = data.duration_ms || state.videoDurationMs;
          videoMetaBadge.textContent = `${state.videoWidth}×${state.videoHeight} · ${data.fps}fps · ${(state.videoDurationMs / 1000).toFixed(1)}s`;
          videoCacheHint.textContent = "源视频已就绪：切换素材包或改坐标可直接重新导出，无需重传";
          recalcViewportRect();
          renderTimelineTable();
          updateOverlayVisual();
          updateRenderButtonLabel();
        } else {
          videoCacheHint.textContent = "本地预览可用（合成时将随任务上传源视频）";
        }
      } catch (err) {
        if (seq !== state.videoUploadSeq || (err && err.name === "AbortError")) return;
        videoCacheHint.textContent = "本地预览可用（合成时将随任务上传源视频）";
      } finally {
        if (seq === state.videoUploadSeq) {
          state.videoUploading = false;
          state.videoUploadController = null;
          state.videoUploadPromise = null;
        }
      }
    })();
    state.videoUploadPromise = uploadTask;
    await uploadTask;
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

    const topPx = y * scale;
    stickerBox.style.left = `${x * scale}px`;
    stickerBox.style.top = `${topPx}px`;
    stickerBox.style.width = `${Math.max(18, drawW * scale)}px`;
    stickerBox.style.height = `${Math.max(18, drawH * scale)}px`;
    stickerBox.classList.toggle("hud-inside", topPx < 26);
    stickerHud.textContent = `X:${x} Y:${y} · ${dims.w}×${dims.h}px`;

    if (state.videoWidth > 0 && state.videoHeight > 0) {
      const nx = ((x / state.videoWidth) * 100).toFixed(1);
      const ny = ((y / state.videoHeight) * 100).toFixed(1);
      normCoordHint.textContent = `相对画面比例：(${nx}%, ${ny}%) · 原点左上角`;
    }
  }

  function findActiveTimelineEntry(tMs) {
    // Match backend overlap precedence: later-starting entry wins in overlapping ranges (B4-03).
    const resolved = getResolvedTimeline();
    for (let i = resolved.length - 1; i >= 0; i--) {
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
      let nextX = Math.round(dragState.startX + dxPx);
      let nextY = Math.round(dragState.startY + dyPx);
      if (state.videoWidth > 0 && state.videoHeight > 0) {
        const keepW = Math.min(dragState.startW, Math.max(16, Math.round(24 / scale)));
        const keepH = Math.min(dragState.startH, Math.max(16, Math.round(24 / scale)));
        nextX = Math.max(keepW - dragState.startW, Math.min(state.videoWidth - keepW, nextX));
        nextY = Math.max(keepH - dragState.startH, Math.min(state.videoHeight - keepH, nextY));
      }
      xInput.value = String(nextX);
      yInput.value = String(nextY);
    } else {
      const natW = Math.max(1, state.currentNaturalSize.width || 200);
      const natH = Math.max(1, state.currentNaturalSize.height || 200);
      const newW = Math.max(16, Math.round(dragState.startW + dxPx));
      const newH = Math.max(16, Math.round(dragState.startH + dyPx));
      const mode = scaleMode.value;
      if (mode === "ratio") {
        const relX = Math.abs(dxPx) / natW;
        const relY = Math.abs(dyPx) / natH;
        const nextRatio = relY > relX ? newH / natH : newW / natW;
        scaleRatio.value = Math.max(0.05, nextRatio).toFixed(2);
      } else if (mode === "width") {
        targetWidth.value = String(newW);
      } else if (mode === "height") {
        targetHeight.value = String(newH);
      } else {
        targetWidth.value = String(newW);
        targetHeight.value = String(newH);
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
  scaleMode.addEventListener("change", () => {
    syncScaleInputs();
    scaleMode.blur();
  });

  if (resetPosBtn) {
    resetPosBtn.addEventListener("click", () => {
      xInput.value = "40";
      yInput.value = "40";
      updateOverlayBoxGeometry();
      resetPosBtn.blur();
    });
  }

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

      const tdIdx = document.createElement("td");
      tdIdx.textContent = String(idx + 1);

      const tdStart = document.createElement("td");
      const startInput = document.createElement("input");
      startInput.type = "number";
      startInput.step = "0.05";
      startInput.min = "0";
      startInput.className = "row-start-input";
      startInput.value = formatSec(row.startMs);
      tdStart.appendChild(startInput);

      const tdEnd = document.createElement("td");
      const endWrap = document.createElement("div");
      endWrap.className = "end-cell";
      const endInput = document.createElement("input");
      endInput.type = "number";
      endInput.step = "0.05";
      endInput.min = "0";
      endInput.className = "row-end-input";
      endInput.value = row.endMs != null ? formatSec(row.endMs) : "";
      endInput.placeholder = row.computedEndMs != null ? formatSec(row.computedEndMs) : "片尾";
      endInput.title = row.endMs != null ? "固定结束时间（清空或点「自动」可恢复无缝衔接）" : "自动衔接至下一条（填秒数可固定结束时间）";
      endWrap.appendChild(endInput);
      if (row.endMs != null) {
        const autoBtn = document.createElement("button");
        autoBtn.type = "button";
        autoBtn.className = "end-auto-tag";
        autoBtn.textContent = "自动";
        autoBtn.title = "解除固定结束时间，恢复自动衔接";
        autoBtn.addEventListener("click", () => {
          const target = state.timeline.find((e) => e.id === row.id);
          if (target) {
            target.endMs = null;
            renderTimelineTable();
            updateOverlayVisual();
          }
          autoBtn.blur();
        });
        endWrap.appendChild(autoBtn);
      }
      tdEnd.appendChild(endWrap);

      const tdCode = document.createElement("td");
      const codeInput = document.createElement("input");
      codeInput.type = "text";
      codeInput.className = "row-code-input";
      codeInput.placeholder = "（清屏留白）";
      codeInput.value = row.code;
      tdCode.appendChild(codeInput);

      const tdActions = document.createElement("td");
      const jumpBtn = document.createElement("button");
      jumpBtn.type = "button";
      jumpBtn.className = "link-btn row-jump-btn";
      jumpBtn.textContent = "跳转";
      const delBtn = document.createElement("button");
      delBtn.type = "button";
      delBtn.className = "link-btn btn-danger-text row-del-btn";
      delBtn.style.marginLeft = "6px";
      delBtn.textContent = "删";
      tdActions.append(jumpBtn, delBtn);

      tr.append(tdIdx, tdStart, tdEnd, tdCode, tdActions);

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

      endInput.addEventListener("change", () => {
        const target = state.timeline.find((e) => e.id === row.id);
        if (!target) return;
        const raw = endInput.value.trim();
        if (!raw) {
          hideError();
          target.endMs = null;
        } else {
          const sec = parseFloat(raw);
          if (!Number.isFinite(sec) || sec * 1000 <= target.startMs) {
            showError("结束时间必须大于开始时间，已恢复原值。");
            renderTimelineTable();
            return;
          }
          hideError();
          target.endMs = Math.round(sec * 1000);
        }
        renderTimelineTable();
        updateOverlayVisual();
      });

      codeInput.addEventListener("change", () => {
        const target = state.timeline.find((e) => e.id === row.id);
        if (target) {
          const val = codeInput.value.trim();
          target.code = isClearToken(val) ? "" : val;
          codeInput.value = target.code;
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
    const totalDur =
      state.videoDurationMs ||
      (Number.isFinite(sourceVideo.duration) ? Math.round(sourceVideo.duration * 1000) : null);
    const lines = [];
    for (let i = 0; i < resolved.length; i++) {
      const ev = resolved[i];
      lines.push(`${formatLrcTag(ev.startMs)}${ev.code}`);
      // Preserve explicit gaps & early endings from dual-timestamp entries by emitting a clear-screen tag (B4-06).
      if (ev.code && ev.endMs != null) {
        const next = resolved[i + 1];
        const needsClearBeforeNext = next && ev.endMs < next.startMs;
        const needsClearAtTail = !next && (totalDur == null || ev.endMs < totalDur);
        if (needsClearBeforeNext || needsClearAtTail) {
          lines.push(`${formatLrcTag(ev.endMs)}`);
        }
      }
    }
    return lines.join("\n") + (lines.length ? "\n" : "");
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

  // Global keyboard shortcuts for Spacebar timing (ignore hold-key repeats & file inputs, B4-01)
  window.addEventListener("keydown", (e) => {
    const active = document.activeElement;
    const isTyping =
      active &&
      (active.tagName === "TEXTAREA" ||
        active.tagName === "SELECT" ||
        (active.tagName === "INPUT" &&
          !["checkbox", "range", "button", "submit", "file"].includes((active.type || "").toLowerCase())));
    if (isTyping) return;
    if (state.timelineMode !== "tap") return;

    if (e.code === "Space") {
      e.preventDefault();
      if (active && active.tagName === "BUTTON") {
        active.blur();
      }
      if (e.repeat) return;
      stampNextCode();
    } else if (e.code === "KeyC" && !e.ctrlKey && !e.metaKey && !e.altKey) {
      e.preventDefault();
      if (e.repeat) return;
      stampClearPoint();
    } else if (e.code === "Backspace" || ((e.ctrlKey || e.metaKey) && e.code === "KeyZ")) {
      e.preventDefault();
      if (e.repeat) return;
      undoLastStamp();
    }
  });

  // === Tab & Button Events ===
  videoInput.addEventListener("change", () => {
    const f = videoInput.files && videoInput.files[0];
    videoInput.blur();
    if (f) {
      videoInput.value = "";
      handleVideoSelected(f);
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
    packSelect.blur();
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
    assetsInput.blur();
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

  async function loadTimelineFileIntoTable(file) {
    hideError();
    if (!file) {
      showError("请先选择一个 .srt / .lrc / .txt 时间轴文件。");
      return;
    }
    const fd = new FormData();
    fd.append("srt", file);
    fd.append("preserve_clear_points", "1");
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
        endMs: ev.explicit_end ? ev.end_ms : null,
        code: ev.code,
        fromQueue: false,
      }));
      state.queueCursor = 0;
      updateTapHud();
      renderTimelineTable();
      updateMissingCheck();
      updateOverlayVisual();
      if (data.warnings && data.warnings.length > 0) {
        showWarnings([], data.warnings);
      } else {
        warningBox.classList.add("hidden");
      }
      if (importedFileHint) {
        importedFileHint.textContent = `已自动载入「${file.name}」（共 ${state.timeline.length} 条），下方时间表即为当前生效时间轴。`;
      }
      statusText.textContent = `已自动载入「${file.name}」（${state.timeline.length} 条），可直接微调或换包合成。`;
    } catch (err) {
      showError(`导入时间轴失败：${err.message}`);
    }
  }

  srtFileInput.addEventListener("change", async () => {
    const f = srtFileInput.files && srtFileInput.files[0];
    srtFileInput.blur();
    if (!f) return;
    state.lastSelectedTimelineFile = f;
    srtFileInput.value = "";
    await loadTimelineFileIntoTable(f);
  });

  importFileToTableBtn.addEventListener("click", async () => {
    const f = (srtFileInput.files && srtFileInput.files[0]) || state.lastSelectedTimelineFile;
    await loadTimelineFileIntoTable(f);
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

    if (state.timeline.length === 0) {
      showError("还没有时间轴内容：请先用空格打轴，或在「导入文件」里选择 .srt / .lrc 文件。");
      return;
    }

    if (state.assetSource === "pack" && !state.selectedPack) {
      showError("请先选择或新建一个素材包，或切换到「临时多选图」。");
      return;
    }

    renderBtn.disabled = true;
    previewBox.classList.add("hidden");
    previewVideo.removeAttribute("src");

    // Avoid duplicate full upload if background /api/videos caching is still running (B4-04).
    const submitUploadSeq = state.videoUploadSeq;
    if (state.videoUploading && state.videoUploadPromise) {
      statusText.textContent = "正在等待源视频缓存就绪，随后自动开始合成…";
      setProgress(1);
      await state.videoUploadPromise;
      if (submitUploadSeq !== state.videoUploadSeq) {
        renderBtn.disabled = false;
        statusText.textContent = "检测到源视频已切换，已取消上次提交，请确认新视频后重新点击合成。";
        return;
      }
    }

    const buildJobForm = (useCachedId) => {
      const fd = new FormData();
      if (useCachedId && state.videoSessionId) {
        fd.append("video_id", state.videoSessionId);
      } else {
        fd.append("video", state.sourceFile);
      }
      fd.append("srt_text", serializeTimelineForBackend());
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
      return fd;
    };

    const submitOnce = async (useCachedId) => {
      statusText.textContent =
        useCachedId && state.videoSessionId
          ? "正在快速提交合成任务（免重传原视频）…"
          : "正在上传视频并创建任务…";
      setProgress(2);
      const resp = await fetch("/api/jobs", { method: "POST", body: buildJobForm(useCachedId) });
      const data = await safeReadJson(resp);
      return { resp, data };
    };

    try {
      let { resp, data } = await submitOnce(Boolean(state.videoSessionId));
      // Transparently fall back to re-uploading sourceFile if server video session expired (B4-04).
      if (
        !resp.ok &&
        data &&
        data.error_code === "video_session_expired" &&
        state.sourceFile
      ) {
        state.videoSessionId = null;
        videoCacheHint.textContent = "原视频缓存已过期，正在自动重新上传…";
        ({ resp, data } = await submitOnce(false));
      }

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

  // === Theme Toggle & Monitor Drag-and-Drop ===
  function applyTheme(theme) {
    const isLight = theme === "light";
    if (isLight) {
      document.documentElement.setAttribute("data-theme", "light");
    } else {
      document.documentElement.removeAttribute("data-theme");
    }
    if (themeToggleText) {
      themeToggleText.textContent = isLight ? "深色" : "浅色";
    }
    try {
      localStorage.setItem("musec_ui_theme", isLight ? "light" : "dark");
    } catch (_err) {}
  }

  if (themeToggleBtn) {
    let savedTheme = "dark";
    try {
      savedTheme = localStorage.getItem("musec_ui_theme") || "dark";
    } catch (_err) {}
    applyTheme(savedTheme);
    themeToggleBtn.addEventListener("click", () => {
      const next = document.documentElement.getAttribute("data-theme") === "light" ? "dark" : "light";
      applyTheme(next);
      themeToggleBtn.blur();
    });
  }

  videoStage.addEventListener("dragover", (e) => {
    e.preventDefault();
    videoStage.classList.add("drag-over");
  });
  videoStage.addEventListener("dragleave", () => {
    videoStage.classList.remove("drag-over");
  });
  videoStage.addEventListener("drop", (e) => {
    e.preventDefault();
    videoStage.classList.remove("drag-over");
    const file = e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0];
    if (file && (!file.type || file.type.startsWith("video/"))) {
      handleVideoSelected(file);
    }
  });

  // === Boot ===
  syncScaleInputs();
  parseQueueText();
  refreshHealth();
  loadPacks();
})();
