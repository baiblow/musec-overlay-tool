(() => {
  // === DOM References ===
  const studioApp = document.getElementById("studioApp");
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
  const speedMenuBtn = document.getElementById("speedMenuBtn");
  const speedMenuLabel = document.getElementById("speedMenuLabel");
  const speedGroup = document.getElementById("speedGroup");
  const activePreviewTag = document.getElementById("activePreviewTag");
  const nextBeatOverlay = document.getElementById("nextBeatOverlay");
  const nextBeatCode = document.getElementById("nextBeatCode");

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

  const timelineDock = document.getElementById("timelineDock");
  const tlResizer = document.getElementById("tlResizer");
  const tapToolbarGroup = document.getElementById("tapToolbarGroup");
  const tlZoomGroup = document.getElementById("tlZoomGroup");
  const tlZoomOutBtn = document.getElementById("tlZoomOutBtn");
  const tlZoomFitBtn = document.getElementById("tlZoomFitBtn");
  const tlZoomInBtn = document.getElementById("tlZoomInBtn");
  const tlViewTabs = document.getElementById("tlViewTabs");
  const tlTrackView = document.getElementById("tlTrackView");
  const tlScroll = document.getElementById("tlScroll");
  const tlContent = document.getElementById("tlContent");
  const tlRuler = document.getElementById("tlRuler");
  const tlVideoBar = document.getElementById("tlVideoBar");
  const tlClips = document.getElementById("tlClips");
  const tlPlayhead = document.getElementById("tlPlayhead");
  const tlEmptyHint = document.getElementById("tlEmptyHint");
  const tlListView = document.getElementById("tlListView");

  const renderBtn = document.getElementById("renderBtn");
  const openResultBtn = document.getElementById("openResultBtn");
  const statusText = document.getElementById("statusText");
  const progressWrap = document.getElementById("progressWrap");
  const progressBar = document.getElementById("progressBar");
  const progressPct = document.getElementById("progressPct");
  const errorBox = document.getElementById("errorBox");
  const warningBox = document.getElementById("warningBox");
  const exportDialog = document.getElementById("exportDialog");
  const closeExportDialogBtn = document.getElementById("closeExportDialogBtn");
  const previewBox = document.getElementById("previewBox");
  const previewVideo = document.getElementById("previewVideo");
  const saveOutputBtn = document.getElementById("saveOutputBtn");
  const downloadLink = document.getElementById("downloadLink");

  // === Application State ===
  const CLEAR_TOKENS = new Set(["-", "空", "清屏", "clear", "none", "blank"]);
  const CLIP_PALETTE = [
    "rgba(79, 124, 255, 0.85)",
    "rgba(47, 184, 163, 0.85)",
    "rgba(201, 138, 43, 0.85)",
    "rgba(164, 107, 224, 0.85)",
    "rgba(212, 93, 121, 0.85)",
    "rgba(79, 163, 216, 0.85)",
    "rgba(127, 174, 69, 0.85)",
    "rgba(201, 105, 63, 0.85)",
  ];
  const TL_MIN_PX_PER_SEC = 20;
  const TL_MAX_PX_PER_SEC = 400;
  const TL_MIN_HEIGHT = 160;
  const TL_MAX_HEIGHT = 420;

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
    isRendering: false,

    // Visual timeline & workbench dock state (Spec: musec-ui-1)
    pxPerSec: 0, // 0 = auto-fit to track viewport width
    tlView: "track", // "track" | "list"
    timelineHeight: 200,
    playheadRaf: null,
    activeClipId: null,
    rulerScrubPointerId: null,
    resizerDrag: null,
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
    if (state.isRendering) {
      renderBtn.textContent = `合成中 ${clamped}%`;
    }
  }

  function openExportDialog() {
    if (!exportDialog) return;
    exportDialog.classList.remove("hidden");
  }

  function closeExportDialog() {
    if (!exportDialog) return;
    exportDialog.classList.add("hidden");
    if (previewVideo && !previewVideo.paused) {
      previewVideo.pause();
    }
  }

  function isExportDialogOpen() {
    return Boolean(exportDialog && !exportDialog.classList.contains("hidden"));
  }

  function closeSpeedMenu() {
    if (speedGroup) {
      speedGroup.classList.add("hidden");
    }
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
        const srcLabel = FFMPEG_SOURCE_LABELS[srcKey] || "FFmpeg 就绪";
        healthBadge.textContent = srcLabel;
        healthBadge.title = `本地环境就绪（${srcLabel}）`;
        healthBadge.className = "badge badge-ok";
      } else {
        healthBadge.textContent = "缺少 FFmpeg / FFprobe";
        healthBadge.title = "缺少 FFmpeg / FFprobe，暂时无法合成视频";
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
      packsDirHint.textContent = "packs 目录";
      packsDirHint.title = `${dirText}（把素材文件夹拖进去点刷新即可）`;

      packSelect.innerHTML = "";
      if (state.packs.length === 0) {
        const opt = document.createElement("option");
        opt.value = "";
        opt.textContent = "（暂无素材包）";
        packSelect.appendChild(opt);
        state.selectedPack = "";
      } else {
        for (const pack of state.packs) {
          const opt = document.createElement("option");
          opt.value = pack.name;
          opt.textContent = `${pack.name} (${pack.asset_count})`;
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
      renderTrackView();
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
    state.lastCompletedJobId = null;
    state.lastRenderedPack = null;
    state.videoWidth = 0;
    state.videoHeight = 0;
    state.videoDurationMs = 0;
    closeExportDialog();
    if (openResultBtn) openResultBtn.classList.add("hidden");
    updateRenderButtonLabel();

    if (state.localVideoUrl) URL.revokeObjectURL(state.localVideoUrl);
    state.localVideoUrl = URL.createObjectURL(file);

    sourceVideo.src = state.localVideoUrl;
    sourceVideo.playbackRate = state.playbackRate;
    stagePlaceholder.classList.add("hidden");
    videoStage.classList.add("has-video");
    videoMetaBadge.textContent = "读取视频信息…";
    videoCacheHint.textContent = "正在后台缓存源视频以便后续免重传换包…";
    updateTapHud();
    renderTrackView();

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
    videoStage.classList.add("has-video");
    recalcViewportRect();
    updateTimeUi();
    updateTapHud();
    renderTimelineTable();
    updateOverlayVisual();
    updatePlayheadPosition(false);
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
    highlightActiveTimelineRow();
    updatePlayheadPosition(false);
  });
  seekFwdBtn.addEventListener("click", () => {
    const dur = sourceVideo.duration || 0;
    sourceVideo.currentTime = Math.min(dur, sourceVideo.currentTime + 2);
    seekFwdBtn.blur();
    updateTimeUi();
    updateOverlayVisual();
    highlightActiveTimelineRow();
    updatePlayheadPosition(false);
  });

  seekSlider.addEventListener("input", () => {
    if (!Number.isFinite(sourceVideo.duration) || sourceVideo.duration <= 0) return;
    sourceVideo.currentTime = (Number(seekSlider.value) / 1000) * sourceVideo.duration;
    updateTimeUi();
    updateOverlayVisual();
    highlightActiveTimelineRow();
    updatePlayheadPosition(false);
  });

  sourceVideo.addEventListener("play", () => {
    playPauseBtn.textContent = "暂停";
    startPlayheadLoop();
  });
  sourceVideo.addEventListener("pause", () => {
    playPauseBtn.textContent = "播放";
    stopPlayheadLoop();
  });
  sourceVideo.addEventListener("ended", () => {
    playPauseBtn.textContent = "播放";
    stopPlayheadLoop();
  });
  sourceVideo.addEventListener("seeked", () => {
    updateTimeUi();
    updateOverlayVisual();
    highlightActiveTimelineRow();
    updatePlayheadPosition(false);
  });
  sourceVideo.addEventListener("timeupdate", () => {
    updateTimeUi();
    updateOverlayVisual();
    highlightActiveTimelineRow();
    updatePlayheadPosition(false);
  });

  function updateTimeUi() {
    const cur = sourceVideo.currentTime || 0;
    const dur = Number.isFinite(sourceVideo.duration) ? sourceVideo.duration : state.videoDurationMs / 1000;
    timeDisplay.textContent = `${formatClock(cur)} / ${formatClock(dur)}`;
    if (dur > 0) {
      seekSlider.value = String(Math.round((cur / dur) * 1000));
    }
  }

  if (speedMenuBtn) {
    speedMenuBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      speedGroup.classList.toggle("hidden");
      speedMenuBtn.blur();
    });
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
    if (speedMenuLabel) {
      speedMenuLabel.textContent = btn.textContent.trim();
    }
    closeSpeedMenu();
    btn.blur();
  });

  document.addEventListener("click", (e) => {
    if (speedGroup && !speedGroup.classList.contains("hidden") && !e.target.closest(".speed-menu")) {
      closeSpeedMenu();
    }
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

    if (tapToolbarGroup) {
      tapToolbarGroup.classList.toggle("is-muted", state.timelineMode !== "tap");
    }
    if (nextBeatOverlay && nextBeatCode) {
      const showNextBeat = state.timelineMode === "tap" && Boolean(sourceVideo.src) && len > 0 && cur < len;
      nextBeatOverlay.classList.toggle("hidden", !showNextBeat);
      if (showNextBeat) {
        nextBeatCode.textContent = state.queueCodes[cur];
      }
    }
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
    timelineBody.textContent = "";

    if (resolved.length === 0) {
      const emptyTr = document.createElement("tr");
      const emptyTd = document.createElement("td");
      emptyTd.colSpan = 5;
      emptyTd.className = "empty-row";
      emptyTd.textContent = "还没有时间点：填好编码清单后播放视频敲空格，或导入已有文件。";
      emptyTr.appendChild(emptyTd);
      timelineBody.appendChild(emptyTr);
      renderTrackView();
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
          renderTrackView();
          updateOverlayVisual();
        }
      });

      jumpBtn.addEventListener("click", () => {
        if (sourceVideo.src) {
          sourceVideo.currentTime = row.startMs / 1000;
          updateTimeUi();
          updateOverlayVisual();
          highlightActiveTimelineRow();
          updatePlayheadPosition(false);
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
    renderTrackView();
  }

  function highlightActiveTimelineRow() {
    const curMs = Math.round((sourceVideo.currentTime || 0) * 1000);
    const active = findActiveTimelineEntry(curMs);
    const activeId = active ? String(active.entry.id) : null;
    for (const tr of timelineBody.querySelectorAll("tr[data-entry-id]")) {
      tr.classList.toggle("active-row", tr.dataset.entryId === activeId);
    }
    state.activeClipId = activeId;
    syncActiveClipHighlight(activeId);
  }

  // === Visual Timeline Track View (Spec: musec-ui-1 §4) ===
  function getClipColor(code) {
    const key = normCode(code);
    let hash = 2166136261;
    for (let i = 0; i < key.length; i++) {
      hash ^= key.charCodeAt(i);
      hash = Math.imul(hash, 16777619);
    }
    return CLIP_PALETTE[Math.abs(hash) % CLIP_PALETTE.length];
  }

  function getTrackTotalDurationMs(resolvedArg = null) {
    const resolved = resolvedArg || getResolvedTimeline();
    const vidDur =
      state.videoDurationMs || (Number.isFinite(sourceVideo.duration) ? Math.round(sourceVideo.duration * 1000) : 0);
    let maxEntryEnd = 0;
    for (const ev of resolved) {
      const candidateEnd = ev.computedEndMs != null ? ev.computedEndMs : ev.startMs + 1000;
      if (candidateEnd > maxEntryEnd) maxEntryEnd = candidateEnd;
      if (ev.startMs + 500 > maxEntryEnd) maxEntryEnd = ev.startMs + 500;
    }
    if (vidDur > 0) {
      return Math.max(1000, vidDur, maxEntryEnd);
    }
    if (resolved.length > 0) {
      return Math.max(2000, maxEntryEnd + 2000);
    }
    return 10000;
  }

  function getEffectivePxPerSec(totalMs) {
    if (state.pxPerSec > 0) {
      return Math.max(TL_MIN_PX_PER_SEC, Math.min(TL_MAX_PX_PER_SEC, state.pxPerSec));
    }
    const scrollW = tlScroll ? tlScroll.clientWidth : 640;
    const usableW = Math.max(240, scrollW - 44);
    const totalSec = Math.max(1, totalMs / 1000);
    const fit = usableW / totalSec;
    return Math.max(2, Math.min(TL_MAX_PX_PER_SEC, fit));
  }

  function formatRulerTime(sec, showTenths) {
    const safe = Math.max(0, sec);
    const m = Math.floor(safe / 60);
    const rem = safe - m * 60;
    if (showTenths && Math.abs(rem - Math.round(rem)) > 0.01) {
      const sInt = Math.floor(rem);
      const tenths = Math.round((rem - sInt) * 10);
      return `${String(m).padStart(2, "0")}:${String(sInt).padStart(2, "0")}.${tenths}`;
    }
    const whole = Math.round(safe);
    const wm = Math.floor(whole / 60);
    const ws = whole % 60;
    return `${String(wm).padStart(2, "0")}:${String(ws).padStart(2, "0")}`;
  }

  function renderRuler(totalMs, pps) {
    if (!tlRuler) return;
    tlRuler.textContent = "";
    const steps = [
      { major: 0.5, minor: 0.1 },
      { major: 1, minor: 0.2 },
      { major: 2, minor: 0.5 },
      { major: 5, minor: 1 },
      { major: 10, minor: 2 },
      { major: 30, minor: 5 },
      { major: 60, minor: 10 },
    ];
    let chosen = steps[steps.length - 1];
    for (const s of steps) {
      if (s.major * pps >= 58) {
        chosen = s;
        break;
      }
    }
    const minorStep = chosen.minor;
    const ratio = Math.max(1, Math.round(chosen.major / minorStep));
    const totalSec = totalMs / 1000;
    const totalTicks = Math.floor(totalSec / minorStep + 1e-6);
    const frag = document.createDocumentFragment();
    const showTenths = chosen.major < 1;

    for (let k = 0; k <= totalTicks; k++) {
      const sec = k * minorStep;
      const isMajor = k % ratio === 0;
      const tick = document.createElement("div");
      tick.className = isMajor ? "tl-tick tl-tick-major" : "tl-tick";
      tick.style.left = `${(sec * pps).toFixed(2)}px`;
      if (isMajor) {
        const label = document.createElement("span");
        label.className = "tl-tick-label";
        label.textContent = formatRulerTime(sec, showTenths);
        tick.appendChild(label);
      }
      frag.appendChild(tick);
    }
    tlRuler.appendChild(frag);
  }

  function mergeIntervals(intervals) {
    if (intervals.length === 0) return [];
    const sorted = intervals
      .filter((iv) => iv[1] > iv[0])
      .sort((a, b) => a[0] - b[0] || a[1] - b[1]);
    if (sorted.length === 0) return [];
    const merged = [[sorted[0][0], sorted[0][1]]];
    for (let i = 1; i < sorted.length; i++) {
      const prev = merged[merged.length - 1];
      if (sorted[i][0] <= prev[1]) {
        if (sorted[i][1] > prev[1]) prev[1] = sorted[i][1];
      } else {
        merged.push([sorted[i][0], sorted[i][1]]);
      }
    }
    return merged;
  }

  function subtractIntervals(sourceList, blockers) {
    if (sourceList.length === 0 || blockers.length === 0) return sourceList;
    const result = [];
    for (const [s0, e0] of sourceList) {
      let cursor = s0;
      for (const [b0, b1] of blockers) {
        if (b1 <= cursor) continue;
        if (b0 >= e0) break;
        if (b0 > cursor) result.push([cursor, b0]);
        cursor = Math.max(cursor, b1);
        if (cursor >= e0) break;
      }
      if (cursor < e0) result.push([cursor, e0]);
    }
    return result;
  }

  function syncActiveClipHighlight(activeId) {
    if (!tlClips) return;
    for (const el of tlClips.querySelectorAll(".tl-clip")) {
      el.classList.toggle("is-active", el.dataset.entryId === activeId);
    }
  }

  function focusEntryInListView(entryId) {
    setTimelineView("list");
    const tr = timelineBody.querySelector(`tr[data-entry-id="${entryId}"]`);
    if (!tr) return;
    tr.scrollIntoView({ block: "nearest" });
    const codeInput = tr.querySelector(".row-code-input");
    if (codeInput) {
      codeInput.focus();
      codeInput.select();
    }
  }

  function renderTrackView() {
    if (!tlContent || !tlRuler || !tlClips) return;
    const resolved = getResolvedTimeline();
    const totalMs = getTrackTotalDurationMs(resolved);
    const pps = getEffectivePxPerSec(totalMs);
    const scrollW = tlScroll ? tlScroll.clientWidth : 640;
    const contentW = Math.max(scrollW, Math.ceil((totalMs / 1000) * pps) + 44);
    tlContent.style.width = `${contentW}px`;

    renderRuler(totalMs, pps);

    // Video track bar
    const vidDur =
      state.videoDurationMs || (Number.isFinite(sourceVideo.duration) ? Math.round(sourceVideo.duration * 1000) : 0);
    if (tlVideoBar) {
      if (sourceVideo.src && vidDur > 0) {
        tlVideoBar.classList.remove("hidden");
        tlVideoBar.style.width = `${Math.max(4, (vidDur / 1000) * pps).toFixed(2)}px`;
        const fname = state.sourceFile ? state.sourceFile.name : "源视频";
        tlVideoBar.textContent = `${fname} (${(vidDur / 1000).toFixed(1)}s)`;
      } else {
        tlVideoBar.classList.add("hidden");
        tlVideoBar.textContent = "";
      }
    }

    if (tlEmptyHint) {
      tlEmptyHint.classList.toggle("hidden", resolved.length > 0);
    }

    tlClips.textContent = "";
    if (resolved.length === 0) {
      updatePlayheadPosition(false);
      return;
    }

    const clipIntervals = [];
    const rawGapIntervals = [];
    const frag = document.createDocumentFragment();

    for (const ev of resolved) {
      const endMs = ev.computedEndMs != null ? ev.computedEndMs : totalMs;
      if (ev.code) {
        clipIntervals.push([ev.startMs, Math.max(ev.startMs, endMs)]);
      } else if (endMs > ev.startMs) {
        rawGapIntervals.push([ev.startMs, endMs]);
      }
    }

    const mergedClips = mergeIntervals(clipIntervals);
    for (let i = 0; i + 1 < mergedClips.length; i++) {
      if (mergedClips[i + 1][0] > mergedClips[i][1]) {
        rawGapIntervals.push([mergedClips[i][1], mergedClips[i + 1][0]]);
      }
    }
    const lastEv = resolved[resolved.length - 1];
    if (lastEv && lastEv.code && lastEv.endMs != null && lastEv.endMs < totalMs) {
      rawGapIntervals.push([lastEv.endMs, totalMs]);
    }

    const cleanGaps = subtractIntervals(mergeIntervals(rawGapIntervals), mergedClips);
    for (const [gStart, gEnd] of cleanGaps) {
      const widthPx = ((gEnd - gStart) / 1000) * pps;
      if (widthPx < 2) continue;
      const gapEl = document.createElement("div");
      gapEl.className = "tl-gap";
      gapEl.style.left = `${((gStart / 1000) * pps).toFixed(2)}px`;
      gapEl.style.width = `${widthPx.toFixed(2)}px`;
      gapEl.title = `清屏留白 · ${formatSec(gStart)}s → ${formatSec(gEnd)}s`;
      frag.appendChild(gapEl);
    }

    const curMs = Math.round((sourceVideo.currentTime || 0) * 1000);
    const active = findActiveTimelineEntry(curMs);
    const activeId = active ? String(active.entry.id) : null;
    state.activeClipId = activeId;

    for (const ev of resolved) {
      if (!ev.code) continue;
      const endMs = ev.computedEndMs != null ? ev.computedEndMs : totalMs;
      const leftPx = (ev.startMs / 1000) * pps;
      const widthPx = Math.max(4, ((Math.max(ev.startMs, endMs) - ev.startMs) / 1000) * pps);

      const assetMeta = state.previewAssetMap.get(normCode(ev.code)) || null;
      const isMissing = !assetMeta;

      const clipEl = document.createElement("div");
      clipEl.className = "tl-clip";
      clipEl.dataset.entryId = String(ev.id);
      clipEl.style.left = `${leftPx.toFixed(2)}px`;
      clipEl.style.width = `${widthPx.toFixed(2)}px`;
      clipEl.style.setProperty("--clip-color", getClipColor(ev.code));
      if (ev.endMs != null) clipEl.classList.add("has-fixed-end");
      if (isMissing) clipEl.classList.add("is-missing");
      if (String(ev.id) === activeId) clipEl.classList.add("is-active");

      const endText = ev.computedEndMs != null ? `${formatSec(ev.computedEndMs)}s` : "片尾";
      clipEl.title = `${ev.code} · ${formatSec(ev.startMs)}s → ${endText}${ev.endMs != null ? "（固定结束）" : ""}${isMissing ? "（缺图留空）" : ""}`;

      if (assetMeta && assetMeta.url && widthPx >= 36) {
        const img = document.createElement("img");
        img.src = assetMeta.url;
        img.alt = "";
        img.draggable = false;
        clipEl.appendChild(img);
      }

      const labelEl = document.createElement("span");
      labelEl.className = "tl-clip-label";
      labelEl.textContent = ev.code;
      clipEl.appendChild(labelEl);

      if (isMissing) {
        const flagEl = document.createElement("span");
        flagEl.className = "tl-clip-flag";
        flagEl.textContent = "!";
        clipEl.appendChild(flagEl);
      }

      clipEl.addEventListener("click", (e) => {
        e.stopPropagation();
        if (sourceVideo.src) {
          sourceVideo.currentTime = ev.startMs / 1000;
          updateTimeUi();
          updateOverlayVisual();
          updatePlayheadPosition(false);
        }
        const entryIdStr = String(ev.id);
        state.activeClipId = entryIdStr;
        syncActiveClipHighlight(entryIdStr);
        for (const tr of timelineBody.querySelectorAll("tr[data-entry-id]")) {
          tr.classList.toggle("active-row", tr.dataset.entryId === entryIdStr);
        }
      });

      clipEl.addEventListener("dblclick", (e) => {
        e.stopPropagation();
        focusEntryInListView(String(ev.id));
      });

      frag.appendChild(clipEl);
    }

    tlClips.appendChild(frag);
    updatePlayheadPosition(false);
  }

  function updatePlayheadPosition(autoScroll = false) {
    if (!tlPlayhead) return;
    if (!sourceVideo.src) {
      tlPlayhead.classList.add("hidden");
      return;
    }
    tlPlayhead.classList.remove("hidden");
    const totalMs = getTrackTotalDurationMs();
    const pps = getEffectivePxPerSec(totalMs);
    const curSec = sourceVideo.currentTime || 0;
    const xPx = Math.max(0, curSec * pps);
    tlPlayhead.style.transform = `translateX(${xPx.toFixed(2)}px)`;

    const active = findActiveTimelineEntry(Math.round(curSec * 1000));
    const activeId = active ? String(active.entry.id) : null;
    if (activeId !== state.activeClipId) {
      state.activeClipId = activeId;
      syncActiveClipHighlight(activeId);
      for (const tr of timelineBody.querySelectorAll("tr[data-entry-id]")) {
        tr.classList.toggle("active-row", tr.dataset.entryId === activeId);
      }
    }

    if (autoScroll && tlScroll && state.tlView === "track" && tlScroll.scrollWidth > tlScroll.clientWidth) {
      const viewLeft = tlScroll.scrollLeft;
      const viewRight = viewLeft + tlScroll.clientWidth;
      if (xPx > viewRight - 48) {
        tlScroll.scrollLeft = Math.max(0, xPx - tlScroll.clientWidth * 0.25);
      } else if (xPx < viewLeft) {
        tlScroll.scrollLeft = Math.max(0, xPx - 24);
      }
    }
  }

  function startPlayheadLoop() {
    if (state.playheadRaf !== null) {
      cancelAnimationFrame(state.playheadRaf);
      state.playheadRaf = null;
    }
    const tick = () => {
      if (sourceVideo.paused || sourceVideo.ended) {
        state.playheadRaf = null;
        return;
      }
      updateTimeUi();
      updateOverlayVisual();
      updatePlayheadPosition(true);
      state.playheadRaf = requestAnimationFrame(tick);
    };
    state.playheadRaf = requestAnimationFrame(tick);
  }

  function stopPlayheadLoop() {
    if (state.playheadRaf !== null) {
      cancelAnimationFrame(state.playheadRaf);
      state.playheadRaf = null;
    }
    updatePlayheadPosition(false);
  }

  function seekFromTrackClientX(clientX) {
    if (!tlContent || !sourceVideo.src) return;
    const dur = Number.isFinite(sourceVideo.duration) ? sourceVideo.duration : state.videoDurationMs / 1000;
    if (!dur || dur <= 0) return;
    const rect = tlContent.getBoundingClientRect();
    const xPx = Math.max(0, clientX - rect.left);
    const totalMs = getTrackTotalDurationMs();
    const pps = getEffectivePxPerSec(totalMs);
    sourceVideo.currentTime = Math.max(0, Math.min(dur, xPx / pps));
    updateTimeUi();
    updateOverlayVisual();
    highlightActiveTimelineRow();
    updatePlayheadPosition(false);
  }

  if (tlContent) {
    tlContent.addEventListener("pointerdown", (e) => {
      if (e.button !== 0 || e.target.closest(".tl-clip")) return;
      if (!sourceVideo.src) return;
      e.preventDefault();
      state.rulerScrubPointerId = e.pointerId;
      tlContent.setPointerCapture(e.pointerId);
      seekFromTrackClientX(e.clientX);
    });
    tlContent.addEventListener("pointermove", (e) => {
      if (state.rulerScrubPointerId !== e.pointerId) return;
      seekFromTrackClientX(e.clientX);
    });
    const endTrackScrub = (e) => {
      if (state.rulerScrubPointerId === e.pointerId) {
        try {
          tlContent.releasePointerCapture(e.pointerId);
        } catch (_err) {}
        state.rulerScrubPointerId = null;
      }
    };
    tlContent.addEventListener("pointerup", endTrackScrub);
    tlContent.addEventListener("pointercancel", endTrackScrub);
  }

  function zoomTimeline(factor, anchorClientX = null) {
    if (!tlScroll) return;
    const totalMs = getTrackTotalDurationMs();
    const prevPps = getEffectivePxPerSec(totalMs);
    const rect = tlScroll.getBoundingClientRect();
    const offsetInView = anchorClientX != null ? anchorClientX - rect.left : tlScroll.clientWidth / 2;
    const anchorSec = (tlScroll.scrollLeft + offsetInView) / prevPps;

    const nextPps = Math.max(TL_MIN_PX_PER_SEC, Math.min(TL_MAX_PX_PER_SEC, prevPps * factor));
    state.pxPerSec = nextPps;
    renderTrackView();
    tlScroll.scrollLeft = Math.max(0, anchorSec * nextPps - offsetInView);
  }

  if (tlZoomInBtn) {
    tlZoomInBtn.addEventListener("click", () => {
      zoomTimeline(1.3);
      tlZoomInBtn.blur();
    });
  }
  if (tlZoomOutBtn) {
    tlZoomOutBtn.addEventListener("click", () => {
      zoomTimeline(1 / 1.3);
      tlZoomOutBtn.blur();
    });
  }
  if (tlZoomFitBtn) {
    tlZoomFitBtn.addEventListener("click", () => {
      state.pxPerSec = 0;
      renderTrackView();
      if (tlScroll) tlScroll.scrollLeft = 0;
      tlZoomFitBtn.blur();
    });
  }
  if (tlScroll) {
    tlScroll.addEventListener(
      "wheel",
      (e) => {
        if (e.ctrlKey || e.metaKey) {
          e.preventDefault();
          zoomTimeline(e.deltaY < 0 ? 1.18 : 1 / 1.18, e.clientX);
        }
      },
      { passive: false }
    );
    if (typeof ResizeObserver !== "undefined") {
      new ResizeObserver(() => {
        if (state.tlView === "track") {
          renderTrackView();
        }
      }).observe(tlScroll);
    }
  }

  function setTimelineView(view, persist = true) {
    const next = view === "list" ? "list" : "track";
    state.tlView = next;
    if (tlViewTabs) {
      for (const b of tlViewTabs.querySelectorAll("button[data-view]")) {
        b.classList.toggle("active", b.dataset.view === next);
      }
    }
    if (tlTrackView) tlTrackView.classList.toggle("hidden", next !== "track");
    if (tlListView) tlListView.classList.toggle("hidden", next !== "list");
    if (tlZoomGroup) tlZoomGroup.classList.toggle("hidden", next !== "track");
    if (persist) {
      try {
        localStorage.setItem("musec_tl_view", next);
      } catch (_err) {}
    }
    if (next === "track") {
      renderTrackView();
      updatePlayheadPosition(false);
    } else {
      highlightActiveTimelineRow();
    }
  }

  if (tlViewTabs) {
    tlViewTabs.addEventListener("click", (e) => {
      const btn = e.target.closest("button[data-view]");
      if (!btn) return;
      setTimelineView(btn.dataset.view);
      btn.blur();
    });
  }

  function applyTimelineHeight(heightPx, persist = true) {
    const maxAllowed = Math.max(TL_MIN_HEIGHT, Math.min(TL_MAX_HEIGHT, window.innerHeight - 280));
    const clamped = Math.max(TL_MIN_HEIGHT, Math.min(maxAllowed, Math.round(heightPx)));
    state.timelineHeight = clamped;
    if (studioApp) {
      studioApp.style.setProperty("--timeline-h", `${clamped}px`);
    }
    if (persist) {
      try {
        localStorage.setItem("musec_tl_height", String(clamped));
      } catch (_err) {}
    }
    recalcViewportRect();
  }

  if (tlResizer && timelineDock) {
    tlResizer.addEventListener("pointerdown", (e) => {
      if (e.button !== 0) return;
      e.preventDefault();
      state.resizerDrag = {
        pointerId: e.pointerId,
        startY: e.clientY,
        startH: timelineDock.getBoundingClientRect().height,
      };
      tlResizer.classList.add("is-dragging");
      tlResizer.setPointerCapture(e.pointerId);
    });
    tlResizer.addEventListener("pointermove", (e) => {
      if (!state.resizerDrag || e.pointerId !== state.resizerDrag.pointerId) return;
      const dy = state.resizerDrag.startY - e.clientY;
      applyTimelineHeight(state.resizerDrag.startH + dy, false);
    });
    const endResizerDrag = (e) => {
      if (!state.resizerDrag || e.pointerId !== state.resizerDrag.pointerId) return;
      try {
        tlResizer.releasePointerCapture(e.pointerId);
      } catch (_err) {}
      tlResizer.classList.remove("is-dragging");
      state.resizerDrag = null;
      applyTimelineHeight(state.timelineHeight, true);
    };
    tlResizer.addEventListener("pointerup", endResizerDrag);
    tlResizer.addEventListener("pointercancel", endResizerDrag);
  }

  window.addEventListener("resize", () => {
    applyTimelineHeight(state.timelineHeight, false);
    if (state.tlView === "track") {
      renderTrackView();
    }
  });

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

  // Global keyboard shortcuts for Spacebar timing & dialog/popover Esc (ignore hold-key repeats & file inputs, B4-01)
  window.addEventListener("keydown", (e) => {
    if (e.code === "Escape") {
      if (isExportDialogOpen()) {
        closeExportDialog();
      }
      closeSpeedMenu();
      return;
    }
    if (isExportDialogOpen()) return;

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
    renderTrackView();
    updateOverlayVisual();
    updateRenderButtonLabel();
  });

  packSelect.addEventListener("change", async () => {
    state.selectedPack = packSelect.value;
    packSelect.blur();
    await rebuildPreviewAssetMap();
    renderPackChips();
    updateMissingCheck();
    renderTrackView();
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
    renderTrackView();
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
    updateTapHud();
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
        state.isRendering = false;
        renderBtn.disabled = false;
        updateRenderButtonLabel();
        showError(formatApiError(data, "查询任务进度失败"));
        return;
      }
      statusText.textContent = data.message || "正在合成…";
      setProgress(data.progress);
      showWarnings(data.missing_codes, data.warnings);

      if (data.status === "completed") {
        clearPolling();
        state.isRendering = false;
        renderBtn.disabled = false;
        state.lastCompletedJobId = jobId;
        state.lastRenderedPack = state.assetSource === "pack" ? state.selectedPack : null;
        updateRenderButtonLabel();
        if (data.output_url) {
          previewVideo.src = `${data.output_url}?t=${Date.now()}`;
          previewVideo.load();
          downloadLink.href = `${data.output_url}?download=1`;
          previewBox.classList.remove("hidden");
          if (openResultBtn) openResultBtn.classList.remove("hidden");
          openExportDialog();
        }
      } else if (data.status === "failed") {
        clearPolling();
        state.isRendering = false;
        renderBtn.disabled = false;
        updateRenderButtonLabel();
        showError(data.error || "视频合成失败");
      }
    } catch (err) {
      clearPolling();
      state.isRendering = false;
      renderBtn.disabled = false;
      updateRenderButtonLabel();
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

    state.isRendering = true;
    renderBtn.disabled = true;
    renderBtn.textContent = "合成中 0%";
    closeExportDialog();
    if (openResultBtn) openResultBtn.classList.add("hidden");
    previewBox.classList.add("hidden");
    previewVideo.removeAttribute("src");

    // Avoid duplicate full upload if background /api/videos caching is still running (B4-04).
    const submitUploadSeq = state.videoUploadSeq;
    if (state.videoUploading && state.videoUploadPromise) {
      statusText.textContent = "正在等待源视频缓存就绪，随后自动开始合成…";
      setProgress(1);
      await state.videoUploadPromise;
      if (submitUploadSeq !== state.videoUploadSeq) {
        state.isRendering = false;
        renderBtn.disabled = false;
        updateRenderButtonLabel();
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
        state.isRendering = false;
        renderBtn.disabled = false;
        updateRenderButtonLabel();
        statusText.textContent = "提交未通过检查";
        showError(formatApiError(data, "提交失败"));
        return;
      }
      statusText.textContent = `任务已启动（编号 ${data.job_id}），正在合成…`;
      await pollJob(data.job_id);
      if (state.isRendering) {
        state.pollTimer = setInterval(() => pollJob(data.job_id), 450);
      }
    } catch (err) {
      state.isRendering = false;
      renderBtn.disabled = false;
      updateRenderButtonLabel();
      statusText.textContent = "请求异常";
      showError(`提交任务失败：${err.message}`);
    }
  });

  if (openResultBtn) {
    openResultBtn.addEventListener("click", () => {
      openExportDialog();
      openResultBtn.blur();
    });
  }
  if (closeExportDialogBtn) {
    closeExportDialogBtn.addEventListener("click", () => {
      closeExportDialog();
      closeExportDialogBtn.blur();
    });
  }
  if (exportDialog) {
    exportDialog.addEventListener("click", (e) => {
      if (e.target === exportDialog) {
        closeExportDialog();
      }
    });
  }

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

  // === Restore Persisted Timeline View & Dock Height ===
  let savedTlView = "track";
  let savedTlHeight = 200;
  try {
    savedTlView = localStorage.getItem("musec_tl_view") || "track";
    const hVal = parseInt(localStorage.getItem("musec_tl_height") || "", 10);
    if (Number.isFinite(hVal) && hVal >= TL_MIN_HEIGHT && hVal <= TL_MAX_HEIGHT) {
      savedTlHeight = hVal;
    }
  } catch (_err) {}

  // === Boot ===
  applyTimelineHeight(savedTlHeight, false);
  setTimelineView(savedTlView, false);
  syncScaleInputs();
  parseQueueText();
  renderTimelineTable();
  refreshHealth();
  loadPacks();
})();
