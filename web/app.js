(() => {
  const TC = window.MusecTimelineCore;

  // === DOM References ===
  const studioApp = document.getElementById("studioApp");
  const appMenubar = document.getElementById("appMenubar");
  const windowControls = document.getElementById("windowControls");
  const windowResizeGrips = document.getElementById("windowResizeGrips");
  const winMinBtn = document.getElementById("winMinBtn");
  const winMaxBtn = document.getElementById("winMaxBtn");
  const winCloseBtn = document.getElementById("winCloseBtn");
  const shutdownMenuSep = document.getElementById("shutdownMenuSep");
  const menuViewOutputItem = document.getElementById("menuViewOutputItem");
  const menuUndoItem = document.getElementById("menuUndoItem");
  const menuSplitClipItem = document.getElementById("menuSplitClipItem");
  const menuTrimInItem = document.getElementById("menuTrimInItem");
  const menuTrimOutItem = document.getElementById("menuTrimOutItem");
  const menuDeleteClipItem = document.getElementById("menuDeleteClipItem");
  const menuResetEditItem = document.getElementById("menuResetEditItem");
  const menuAudioPopItem = document.getElementById("menuAudioPopItem");
  const menuToggleMuteItem = document.getElementById("menuToggleMuteItem");
  const checkAudioMuted = document.getElementById("checkAudioMuted");
  const menuResetVolumeItem = document.getElementById("menuResetVolumeItem");
  const checkThemeDark = document.getElementById("checkThemeDark");
  const checkThemeLight = document.getElementById("checkThemeLight");
  const checkViewTrack = document.getElementById("checkViewTrack");
  const checkViewList = document.getElementById("checkViewList");

  const studioTooltip = document.getElementById("studioTooltip");
  const studioTipTitle = document.getElementById("studioTipTitle");
  const studioTipKey = document.getElementById("studioTipKey");
  const studioTipDesc = document.getElementById("studioTipDesc");
  const studioTipArrow = document.getElementById("studioTipArrow");

  const helpDialog = document.getElementById("helpDialog");
  const helpDialogTitle = document.getElementById("helpDialogTitle");
  const helpDialogBody = document.getElementById("helpDialogBody");
  const closeHelpDialogBtn = document.getElementById("closeHelpDialogBtn");
  const okHelpDialogBtn = document.getElementById("okHelpDialogBtn");

  const unsavedCloseDialog = document.getElementById("unsavedCloseDialog");
  const unsavedCloseTitle = document.getElementById("unsavedCloseTitle");
  const unsavedCloseMessage = document.getElementById("unsavedCloseMessage");
  const saveAndExitBtn = document.getElementById("saveAndExitBtn");
  const discardAndExitBtn = document.getElementById("discardAndExitBtn");
  const cancelExitBtn = document.getElementById("cancelExitBtn");

  const leftPanelTabs = document.getElementById("leftPanelTabs");
  const leftAssetsPane = document.getElementById("leftAssetsPane");
  const leftSourcePane = document.getElementById("leftSourcePane");
  const assetsMissingDot = document.getElementById("assetsMissingDot");
  const inspectorPanel = document.getElementById("inspectorPanel");
  const inspectorToggleBtn = document.getElementById("inspectorToggleBtn");
  const inspectorSummaryText = document.getElementById("inspectorSummaryText");
  const sumVideo = document.getElementById("sumVideo");
  const sumTimeline = document.getElementById("sumTimeline");
  const sumAssets = document.getElementById("sumAssets");
  const sumMissing = document.getElementById("sumMissing");
  const healthBadge = document.getElementById("healthBadge");
  const recentVideosDrawer = document.getElementById("recentVideosDrawer");
  const recentVideosToggleBtn = document.getElementById("recentVideosToggleBtn");
  const recentVideosBody = document.getElementById("recentVideosBody");
  const recentVideosList = document.getElementById("recentVideosList");
  const recentVideosCount = document.getElementById("recentVideosCount");
  const clearRecentVideosBtn = document.getElementById("clearRecentVideosBtn");
  const recentVideosSubmenu = document.getElementById("recentVideosSubmenu");
  const stagePickVideoBtn = document.getElementById("stagePickVideoBtn");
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

  // New Asset Library DOM (no packs)
  const refreshAssetsBtn = document.getElementById("refreshAssetsBtn");
  const importFolderBtn = document.getElementById("importFolderBtn");
  const addAssetsBtn = document.getElementById("addAssetsBtn");
  const assetFolderInput = document.getElementById("assetFolderInput");
  const assetsInput = document.getElementById("assetsInput");
  const assetsSummary = document.getElementById("assetsSummary");
  const clearAssetsBtn = document.getElementById("clearAssetsBtn");
  const assetGrid = document.getElementById("assetGrid");
  const missingCheckBar = document.getElementById("missingCheckBar");

  const timelineModeTabs = document.getElementById("timelineModeTabs");
  const tapPanel = document.getElementById("tapPanel");
  const filePanel = document.getElementById("filePanel");
  const autoPitchPanel = document.getElementById("autoPitchPanel");
  const pitchRangePreset = document.getElementById("pitchRangePreset");
  const pitchAccidentalMode = document.getElementById("pitchAccidentalMode");
  const pitchSensitivityGroup = document.getElementById("pitchSensitivityGroup");
  const pitchMinNoteMs = document.getElementById("pitchMinNoteMs");
  const pitchMinSilenceMs = document.getElementById("pitchMinSilenceMs");
  const pitchRefA4Hz = document.getElementById("pitchRefA4Hz");
  const pitchSplitRepeated = document.getElementById("pitchSplitRepeated");
  const startAutoPitchBtn = document.getElementById("startAutoPitchBtn");
  const pitchProgressWrap = document.getElementById("pitchProgressWrap");
  const pitchProgressBar = document.getElementById("pitchProgressBar");
  const pitchProgressPct = document.getElementById("pitchProgressPct");
  const pitchStageText = document.getElementById("pitchStageText");
  const cancelAutoPitchBtn = document.getElementById("cancelAutoPitchBtn");
  const pitchResultBox = document.getElementById("pitchResultBox");
  const pitchResultSummary = document.getElementById("pitchResultSummary");
  const pitchQuickExportLrcBtn = document.getElementById("pitchQuickExportLrcBtn");
  const codeQueueInput = document.getElementById("codeQueueInput");
  const queueFileInput = document.getElementById("queueFileInput");
  const prevCodeDisplay = document.getElementById("prevCodeDisplay");
  const currCodeDisplay = document.getElementById("currCodeDisplay");
  const nextCodeDisplay = document.getElementById("nextCodeDisplay");
  const tapQueuePreview = document.getElementById("tapQueuePreview");
  const stampNextBtn = document.getElementById("stampNextBtn");
  const stampNextLabel = document.getElementById("stampNextLabel");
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
  const tapControlsWrap = document.getElementById("tapControlsWrap");
  const tapToolbarGroup = document.getElementById("tapToolbarGroup");
  const tlZoomGroup = document.getElementById("tlZoomGroup");
  const tlZoomOutBtn = document.getElementById("tlZoomOutBtn");
  const tlZoomFitBtn = document.getElementById("tlZoomFitBtn");
  const tlZoomInBtn = document.getElementById("tlZoomInBtn");
  const tlViewTabs = document.getElementById("tlViewTabs");
  const tlMoreMenu = document.getElementById("tlMoreMenu");
  const tlMoreBtn = document.getElementById("tlMoreBtn");
  const tlMorePop = document.getElementById("tlMorePop");
  const tlTrackView = document.getElementById("tlTrackView");
  const tlScroll = document.getElementById("tlScroll");
  const tlContent = document.getElementById("tlContent");
  const tlRuler = document.getElementById("tlRuler");
  const tlVideoBar = document.getElementById("tlVideoBar");
  const tlClips = document.getElementById("tlClips");
  const tlPlayhead = document.getElementById("tlPlayhead");
  const tlEmptyHint = document.getElementById("tlEmptyHint");
  const tlListView = document.getElementById("tlListView");
  const splitClipBtn = document.getElementById("splitClipBtn");
  const deleteClipBtn = document.getElementById("deleteClipBtn");
  const trimInBtn = document.getElementById("trimInBtn");
  const trimOutBtn = document.getElementById("trimOutBtn");
  const audioEditMenuBtn = document.getElementById("audioEditMenuBtn");
  const audioEditBtnLabel = document.getElementById("audioEditBtnLabel");
  const audioEditPop = document.getElementById("audioEditPop");
  const editAudioVolSlider = document.getElementById("editAudioVolSlider");
  const editAudioVolVal = document.getElementById("editAudioVolVal");
  const editAudioBoostHint = document.getElementById("editAudioBoostHint");
  const editAudioMuted = document.getElementById("editAudioMuted");
  const editFadeInSec = document.getElementById("editFadeInSec");
  const editFadeOutSec = document.getElementById("editFadeOutSec");
  const resetEditBtn = document.getElementById("resetEditBtn");

  const renderBtn = document.getElementById("renderBtn");
  const compactRenderBtn = document.getElementById("compactRenderBtn");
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

  // === Constants ===
  const CLEAR_TOKENS = new Set(["-", "空", "清屏", "clear", "none", "blank"]);
  const SUPPORTED_EXTS = new Set([".gif", ".png", ".webp", ".jpg", ".jpeg"]);
  const VIDEO_EXTS = new Set([".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v", ".ts", ".flv"]);
  const EXT_PRIORITY = { ".gif": 0, ".png": 1, ".webp": 2, ".jpg": 3, ".jpeg": 4 };
  const SKIP_DIR_NAMES = new Set(["__pycache__", "node_modules", "__macosx"]);
  const MAX_SCAN_FILES = 1000;
  const MAX_SCAN_DEPTH = 5;
  const MAX_UNDO_STEPS = 20;
  const SAVED_LAYOUT_KEY = "musec_saved_layout";
  const LAYOUT_META_PREFIX = "[gvmtct-layout:";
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
  const TL_MIN_HEIGHT = 160;
  const TL_MAX_HEIGHT = 420;
  const FFMPEG_SOURCE_LABELS = {
    bundled: "内置便携 FFmpeg",
    project_bin: "项目本地 FFmpeg",
    env_override: "自定义路径 FFmpeg",
    system_path: "系统环境 FFmpeg",
  };

  // === Application State ===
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

    // Asset library: controlled desktop folder session OR browser folder + manual override layer
    desktopFolderId: null,
    desktopFolderName: "",
    desktopFolderRevision: "",
    desktopFolderAssets: [], // [{ code, filename, rel_path, is_gif }]
    browserFolderName: "",
    browserDirHandle: null,
    browserFolderFiles: new Map(), // normCode -> { file, code, filename, relPath, isGif }
    extraAddedFiles: new Map(), // normCode -> { file, code, filename, isGif } (always overrides folder)
    excludedCodes: new Set(), // normCode manually removed from folder layer
    selectedPreviewCode: "", // normCode explicitly clicked in asset grid
    previewAssetMap: new Map(), // normCode -> { url, stillUrl, isGif, width, height, displayCode, relPath, origin }
    activeBlobUrls: [],
    currentPreviewImgUrl: "",
    currentNaturalSize: { width: 220, height: 180 },

    // Timeline mode defaults to "file" (manual tap & offline auto pitch as peer tabs)
    timelineMode: "file",
    pitchSensitivity: "standard",
    pitchTaskId: null,
    pitchTaskVideoId: null,
    pitchPollTimer: null,
    pitchPollSeq: 0,
    pitchDetecting: false,
    lastSelectedTimelineFile: null,
    preferredSaveFormat: "lrc", // "lrc" | "srt" (tracks imported/saved format)
    browserSaveHandle: null,
    queueCodes: [],
    queueCursor: 0,
    timeline: [],
    nextEntryId: 1,
    undoStack: [],

    // Non-destructive single-video EDL & audio waveform state (Spec 011)
    videoClips: [], // [{ id, sourceStartMs, sourceEndMs }]
    selectedVideoClipId: null,
    editAudio: {
      volume: 1.0,
      muted: false,
      fadeInMs: 0,
      fadeOutMs: 0,
    },
    waveformPeaks: [],
    waveformDurationMs: 0,
    waveformVideoId: null,
    isSeekingClipJump: false,
    clipJumpTimer: null,
    clipTrimDrag: null,

    // Extensible dirty tracking (decoupled from render cache invalidation)
    dirty: {
      timeline: false,
      layout: false,
      edit: false,
      output: false,
    },
    pendingExitAction: null, // "desktop" | "shutdown" | null

    viewportRect: { left: 0, top: 0, width: 0, height: 0, scale: 1 },
    pollTimer: null,
    pollSeq: 0,
    lastCompletedJobId: null,
    isRendering: false,

    pxPerSec: 0,
    tlView: "track",
    leftTab: "assets",
    inspectorOpen: false,
    timelineHeight: 200,
    playheadRaf: null,
    trackRenderRaf: null,
    rulerScrollRaf: null,
    trackDirty: false,
    lastTrackScrollWidth: 0,
    activeClipId: null,
    rulerScrubPointerId: null,
    resizerDrag: null,
    isScrubbingSlider: false,

    timelineVersion: 0,
    resolvedCache: null,
    resolvedCacheVersion: -1,
    resolvedCacheDur: -1,
    resolvedCacheLen: -1,
    trackLayout: {
      totalMs: 10000,
      pps: 100,
      contentW: 640,
      minorStep: 0.2,
      majorStep: 1,
      showTenths: false,
      tickWinMinPx: -1,
      tickWinMaxPx: -1,
    },
    lastTimeDisplayStr: "",
    lastOverlayActiveKey: "",
    lastFocusedBeforeModal: null,
    lastFocusedBeforeHelp: null,
    lastFocusedBeforeClose: null,
    openMenuId: null,
    healthData: null,
    desktopWired: false,
    windowMaximized: false,
    recentVideos: [],
    recentDrawerOpen: false,
    currentVideoName: "",
  };

  // === Helpers ===
  function normCode(code) {
    return String(code || "").trim().toLowerCase();
  }

  function fileExt(name) {
    const idx = String(name || "").lastIndexOf(".");
    return idx >= 0 ? String(name).slice(idx).toLowerCase() : "";
  }

  function fileStem(name) {
    return String(name || "").replace(/\.[^.]+$/, "");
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

  function clearSavedTimelineTarget() {
    state.browserSaveHandle = null;
    if (hasPywebviewApi() && typeof window.pywebview.api.reset_saved_timeline_path === "function") {
      try {
        window.pywebview.api.reset_saved_timeline_path();
      } catch (_err) {}
    }
  }

  function hasPywebviewApi() {
    return Boolean(window.pywebview && window.pywebview.api);
  }

  function syncRenderButtonPair(fullText, compactText, disabled) {
    if (renderBtn) {
      renderBtn.textContent = fullText;
      renderBtn.disabled = disabled;
    }
    if (compactRenderBtn) {
      compactRenderBtn.textContent = compactText;
      compactRenderBtn.disabled = disabled;
    }
  }

  function setProgress(pct) {
    const clamped = Math.max(0, Math.min(100, Number(pct) || 0));
    progressWrap.classList.remove("hidden");
    progressBar.style.width = `${clamped}%`;
    progressPct.textContent = `${clamped}%`;
    if (state.isRendering) {
      syncRenderButtonPair(`合成中 ${clamped}%`, `合成 ${clamped}%`, true);
    }
  }

  // === Layout Persistence & Dirty State Management ===
  function getCurrentLayoutSnapshot() {
    return {
      x: parseInt(xInput.value, 10) || 0,
      y: parseInt(yInput.value, 10) || 0,
      mode: scaleMode.value || "ratio",
      ratio: Number.isFinite(parseFloat(scaleRatio.value)) ? Math.max(0.05, parseFloat(scaleRatio.value)) : 1.0,
      w: Math.max(1, parseInt(targetWidth.value, 10) || 220),
      h: Math.max(1, parseInt(targetHeight.value, 10) || 220),
    };
  }

  function applyLayoutSnapshot(snap) {
    if (!snap || typeof snap !== "object") return;
    if (Number.isFinite(Number(snap.x))) xInput.value = String(Math.round(Number(snap.x)));
    if (Number.isFinite(Number(snap.y))) yInput.value = String(Math.round(Number(snap.y)));
    if (["ratio", "width", "height", "box"].includes(snap.mode)) {
      scaleMode.value = snap.mode;
    }
    if (Number.isFinite(Number(snap.ratio)) && Number(snap.ratio) >= 0.05) {
      scaleRatio.value = Number(snap.ratio).toFixed(2).replace(/\.00$/, ".0");
    }
    if (Number.isFinite(Number(snap.w)) && Number(snap.w) >= 1) {
      targetWidth.value = String(Math.round(Number(snap.w)));
    }
    if (Number.isFinite(Number(snap.h)) && Number(snap.h) >= 1) {
      targetHeight.value = String(Math.round(Number(snap.h)));
    }
    syncScaleInputs();
    syncStudioSelect(scaleMode);
  }

  function persistLayoutPreference() {
    try {
      localStorage.setItem(SAVED_LAYOUT_KEY, JSON.stringify(getCurrentLayoutSnapshot()));
    } catch (_err) {}
  }

  function restoreLayoutPreference() {
    try {
      const raw = localStorage.getItem(SAVED_LAYOUT_KEY);
      if (raw) {
        applyLayoutSnapshot(JSON.parse(raw));
      }
    } catch (_err) {}
  }

  function parseLayoutMetaFromText(text) {
    const lines = String(text || "").split(/\r?\n/);
    for (let i = 0; i < Math.min(lines.length, 20); i++) {
      const trimmed = lines[i].trim();
      if (trimmed.startsWith(LAYOUT_META_PREFIX) && trimmed.endsWith("]")) {
        const inner = trimmed.slice(LAYOUT_META_PREFIX.length, -1);
        const snap = {};
        for (const pair of inner.split(",")) {
          const [k, v] = pair.split("=");
          if (!k || v == null) continue;
          const key = k.trim();
          const val = v.trim();
          if (key === "mode" && ["ratio", "width", "height", "box"].includes(val)) {
            snap.mode = val;
          } else if (["x", "y", "ratio", "w", "h"].includes(key) && Number.isFinite(Number(val))) {
            snap[key] = Number(val);
          }
        }
        return Object.keys(snap).length > 0 ? snap : null;
      }
    }
    return null;
  }

  function formatLayoutMetaLine() {
    const s = getCurrentLayoutSnapshot();
    return `${LAYOUT_META_PREFIX}x=${s.x},y=${s.y},mode=${s.mode},ratio=${s.ratio},w=${s.w},h=${s.h}]`;
  }

  function hasAnyDirtyState() {
    return Boolean(
      state.dirty.timeline ||
        state.dirty.layout ||
        state.dirty.edit ||
        state.dirty.output ||
        state.isRendering
    );
  }

  function syncDirtyStateToDesktop() {
    if (hasPywebviewApi() && typeof window.pywebview.api.set_dirty_state === "function") {
      try {
        window.pywebview.api.set_dirty_state({
          timelineDirty: Boolean(state.dirty.timeline),
          layoutDirty: Boolean(state.dirty.layout),
          editDirty: Boolean(state.dirty.edit),
          unsavedOutput: Boolean(state.dirty.output),
          isRendering: Boolean(state.isRendering),
        });
      } catch (_err) {}
    }
  }

  function setDirtyFlag(field, value) {
    if (!(field in state.dirty)) return;
    const next = Boolean(value);
    if (state.dirty[field] !== next) {
      state.dirty[field] = next;
      syncDirtyStateToDesktop();
    }
  }

  // === Timeline Cache Invalidation vs Undo Stack ===
  function invalidateTimelineCache() {
    state.timelineVersion += 1;
    state.resolvedCache = null;
    state.lastOverlayActiveKey = "";
  }

  function syncUndoMenuState() {
    if (menuUndoItem) {
      menuUndoItem.disabled = state.undoStack.length === 0;
    }
  }

  function pushTimelineUndoSnapshot() {
    const snapshot = {
      timeline: state.timeline.map((e) => ({ ...e })),
      queueCursor: state.queueCursor,
      nextEntryId: state.nextEntryId,
      videoClips: state.videoClips.map((c) => ({ ...c })),
      selectedVideoClipId: state.selectedVideoClipId,
      editAudio: { ...state.editAudio },
    };
    state.undoStack.push(snapshot);
    if (state.undoStack.length > MAX_UNDO_STEPS) {
      state.undoStack.shift();
    }
    syncUndoMenuState();
  }

  function undoTimelineEdit() {
    if (state.undoStack.length === 0) return false;
    const prev = state.undoStack.pop();
    state.timeline = prev.timeline.map((e) => ({ ...e }));
    state.queueCursor = Math.min(prev.queueCursor, state.queueCodes.length);
    state.nextEntryId = Math.max(state.nextEntryId, prev.nextEntryId || 1);
    if (Array.isArray(prev.videoClips)) {
      state.videoClips = prev.videoClips.map((c) => ({ ...c }));
      state.selectedVideoClipId = prev.selectedVideoClipId || (state.videoClips[0] ? state.videoClips[0].id : null);
    }
    if (prev.editAudio) {
      state.editAudio = { ...prev.editAudio };
      syncAudioEditUi();
      applyPreviewAudioSettings();
    }
    invalidateTimelineCache();
    setDirtyFlag("timeline", true);
    setDirtyFlag("edit", hasEffectiveVideoEdits());
    updateEditToolbarUi();
    updateTapHud();
    renderTimelineTable();
    updateMissingCheck();
    updateOverlayVisual(true);
    updateTimeUi();
    updatePlayheadPosition(false);
    syncUndoMenuState();
    statusText.textContent = "已撤销上一步时间轴 / 剪辑修改。";
    return true;
  }

  // === Frameless Desktop Window Bridge ===
  function syncWindowMaxUi(maximized) {
    state.windowMaximized = Boolean(maximized);
    document.body.classList.toggle("is-window-maximized", state.windowMaximized);
    if (winMaxBtn) {
      const maxIcon = winMaxBtn.querySelector(".icon-win-max");
      const restoreIcon = winMaxBtn.querySelector(".icon-win-restore");
      if (maxIcon) maxIcon.classList.toggle("hidden", state.windowMaximized);
      if (restoreIcon) restoreIcon.classList.toggle("hidden", !state.windowMaximized);
      winMaxBtn.dataset.tipTitle = state.windowMaximized ? "向下还原" : "最大化";
      winMaxBtn.setAttribute("aria-label", state.windowMaximized ? "向下还原" : "最大化");
    }
  }

  window.__gvmtctSyncMaxState = (maximized) => {
    syncWindowMaxUi(maximized);
  };

  function isUnsavedDialogOpen() {
    return Boolean(unsavedCloseDialog && !unsavedCloseDialog.classList.contains("hidden"));
  }

  function openUnsavedCloseDialog(actionType) {
    if (!unsavedCloseDialog) return;
    closeAllMenus();
    closeSpeedMenu();
    closeTlMoreMenu();
    closeAudioEditPop();
    state.pendingExitAction = actionType;
    const prev = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    state.lastFocusedBeforeClose = prev && prev !== document.body && !prev.disabled ? prev : null;

    const reasons = [];
    if (state.isRendering) reasons.push("视频正在合成中，退出会立即中断导出任务。");
    if (state.dirty.timeline) reasons.push("• 当前有未保存的时间轴修改");
    if (state.dirty.layout) reasons.push("• 当前有未保存的贴图位置 / 缩放改动");
    if (state.dirty.edit) reasons.push("• 当前有未导出的视频剪辑 / 音频处理修改（需点击「开始合成视频」导出成品）");
    if (state.dirty.output) reasons.push("• 刚合成好的成品 MP4 尚未另存");

    const hasDirectlySaveable = Boolean(state.dirty.timeline || state.dirty.layout || state.dirty.output);
    const editOnlyDirty = Boolean(state.dirty.edit && !hasDirectlySaveable && !state.isRendering);

    if (unsavedCloseTitle) {
      unsavedCloseTitle.textContent = state.isRendering
        ? "正在合成视频，确认退出？"
        : editOnlyDirty
          ? "视频剪辑尚未导出，确认退出？"
          : "退出前是否保存？";
    }
    if (unsavedCloseMessage) {
      unsavedCloseMessage.textContent = reasons.join("\n") || "当前存在未保存的改动。";
    }
    if (saveAndExitBtn) {
      saveAndExitBtn.classList.toggle("hidden", Boolean(state.isRendering) || editOnlyDirty);
    }
    if (discardAndExitBtn) {
      discardAndExitBtn.textContent = state.isRendering
        ? "中断合成并退出"
        : editOnlyDirty
          ? "放弃剪辑并退出"
          : "不保存直接退出";
    }

    unsavedCloseDialog.classList.remove("hidden");
    const focusTarget = !state.isRendering && !editOnlyDirty && saveAndExitBtn ? saveAndExitBtn : cancelExitBtn;
    if (focusTarget) focusTarget.focus();
  }

  function closeUnsavedDialog() {
    if (!unsavedCloseDialog) return;
    const wasOpen = isUnsavedDialogOpen();
    unsavedCloseDialog.classList.add("hidden");
    state.pendingExitAction = null;
    if (wasOpen && state.lastFocusedBeforeClose && document.body.contains(state.lastFocusedBeforeClose)) {
      try {
        state.lastFocusedBeforeClose.focus();
      } catch (_err) {}
    }
    state.lastFocusedBeforeClose = null;
  }

  async function finalizeExitAction(actionType) {
    if (actionType === "desktop") {
      if (hasPywebviewApi() && typeof window.pywebview.api.window_close === "function") {
        await window.pywebview.api.window_close(true);
      }
      return;
    }
    if (actionType === "shutdown") {
      if (shutdownBtn) shutdownBtn.disabled = true;
      try {
        const resp = await fetch("/api/shutdown", { method: "POST" });
        if (resp.ok) {
          clearPolling();
          state.isRendering = false;
          state.dirty.timeline = false;
          state.dirty.layout = false;
          state.dirty.edit = false;
          state.dirty.output = false;
          if (healthBadge) healthBadge.textContent = "后台服务已关闭";
          statusText.textContent = "本地服务已安全关闭，现在可以直接关闭此浏览器标签页。";
          syncRenderButtonPair("服务已关闭", "已关闭", true);
        } else {
          const data = await safeReadJson(resp);
          showError(formatApiError(data, "关闭服务失败"));
          if (shutdownBtn) shutdownBtn.disabled = false;
        }
      } catch (_err) {
        statusText.textContent = "本地服务已关闭，现在可以直接关闭此浏览器标签页。";
      }
    }
  }

  function requestCloseFlow(actionType) {
    if (!hasAnyDirtyState()) {
      finalizeExitAction(actionType);
      return;
    }
    openUnsavedCloseDialog(actionType);
  }

  window.__gvmtctRequestClose = () => {
    requestCloseFlow("desktop");
  };

  function setupDesktopWindowChrome() {
    if (state.desktopWired || !hasPywebviewApi()) return;
    const api = window.pywebview.api;
    if (typeof api.window_minimize !== "function") return;
    state.desktopWired = true;
    document.body.classList.add("is-desktop-window");
    if (windowControls) windowControls.classList.remove("hidden");
    if (windowResizeGrips) windowResizeGrips.classList.remove("hidden");

    if (typeof api.window_is_maximized === "function") {
      Promise.resolve(api.window_is_maximized())
        .then((res) => {
          if (res && typeof res.maximized === "boolean") syncWindowMaxUi(res.maximized);
        })
        .catch(() => {});
    }
    syncDirtyStateToDesktop();
    syncDesktopWindowTheme(
      document.documentElement.getAttribute("data-theme") === "light" ? "light" : "dark"
    );

    for (const region of document.querySelectorAll(".topbar-drag-region")) {
      region.addEventListener("mousedown", (e) => {
        if (e.button !== 0 || e.detail !== 1) return;
        if (e.target.closest("button, input, select, .ps-menu-root")) return;
        const ratioX = Math.max(0.05, Math.min(0.95, e.clientX / Math.max(1, window.innerWidth)));
        if (typeof api.window_start_drag === "function") {
          api.window_start_drag(ratioX);
        }
      });
      region.addEventListener("dblclick", (e) => {
        if (e.button !== 0) return;
        if (e.target.closest("button, input, select, .ps-menu-root")) return;
        if (typeof api.window_toggle_maximize === "function") {
          Promise.resolve(api.window_toggle_maximize())
            .then((res) => {
              if (res && typeof res.maximized === "boolean") syncWindowMaxUi(res.maximized);
            })
            .catch(() => {});
        }
      });
    }

    if (winMinBtn) {
      winMinBtn.addEventListener("click", () => {
        winMinBtn.blur();
        api.window_minimize();
      });
    }
    if (winMaxBtn) {
      winMaxBtn.addEventListener("click", () => {
        winMaxBtn.blur();
        if (typeof api.window_toggle_maximize === "function") {
          Promise.resolve(api.window_toggle_maximize())
            .then((res) => {
              if (res && typeof res.maximized === "boolean") syncWindowMaxUi(res.maximized);
            })
            .catch(() => {});
        }
      });
    }
    if (winCloseBtn) {
      winCloseBtn.addEventListener("click", () => {
        winCloseBtn.blur();
        requestCloseFlow("desktop");
      });
    }
    if (windowResizeGrips) {
      for (const grip of windowResizeGrips.querySelectorAll(".win-grip[data-edge]")) {
        grip.addEventListener("mousedown", (e) => {
          if (e.button !== 0) return;
          e.preventDefault();
          if (typeof api.window_start_resize === "function") {
            api.window_start_resize(grip.dataset.edge);
          }
        });
      }
    }
  }

  window.addEventListener("pywebviewready", setupDesktopWindowChrome);
  window.addEventListener("beforeunload", (e) => {
    if (hasAnyDirtyState()) {
      e.preventDefault();
      e.returnValue = "";
    }
  });

  // === Dialog Helpers ===
  function getFocusableIn(container) {
    if (!container) return [];
    return Array.from(
      container.querySelectorAll(
        'button:not(:disabled), [href], video[controls], input:not(:disabled), [tabindex]:not([tabindex="-1"])'
      )
    ).filter((el) => el.offsetParent !== null);
  }

  function isExportDialogOpen() {
    return Boolean(exportDialog && !exportDialog.classList.contains("hidden"));
  }

  function isHelpDialogOpen() {
    return Boolean(helpDialog && !helpDialog.classList.contains("hidden"));
  }

  function openExportDialog() {
    if (!exportDialog) return;
    const prev = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    state.lastFocusedBeforeModal = prev && prev !== document.body && !prev.disabled ? prev : null;
    exportDialog.classList.remove("hidden");
    if (closeExportDialogBtn) closeExportDialogBtn.focus();
  }

  function closeExportDialog() {
    if (!exportDialog) return;
    const wasOpen = isExportDialogOpen();
    exportDialog.classList.add("hidden");
    if (previewVideo && !previewVideo.paused) previewVideo.pause();
    if (wasOpen) {
      const target =
        state.lastFocusedBeforeModal &&
        document.body.contains(state.lastFocusedBeforeModal) &&
        !state.lastFocusedBeforeModal.disabled &&
        state.lastFocusedBeforeModal.offsetParent !== null
          ? state.lastFocusedBeforeModal
          : openResultBtn && !openResultBtn.classList.contains("hidden")
            ? openResultBtn
            : renderBtn;
      if (target && typeof target.focus === "function") {
        try {
          target.focus();
        } catch (_err) {}
      }
    }
    state.lastFocusedBeforeModal = null;
  }

  // === Menus ===
  function closeAllMenus() {
    state.openMenuId = null;
    if (!appMenubar) return;
    for (const root of appMenubar.querySelectorAll(".ps-menu-root")) {
      root.classList.remove("is-open");
      const trig = root.querySelector(".ps-menu-trigger");
      if (trig) trig.setAttribute("aria-expanded", "false");
    }
  }

  function syncMenuStates() {
    const isLight = document.documentElement.getAttribute("data-theme") === "light";
    if (checkThemeDark) checkThemeDark.textContent = isLight ? "" : "✓";
    if (checkThemeLight) checkThemeLight.textContent = isLight ? "✓" : "";
    const darkItem = appMenubar && appMenubar.querySelector('[data-cmd="theme-dark"]');
    const lightItem = appMenubar && appMenubar.querySelector('[data-cmd="theme-light"]');
    if (darkItem) darkItem.setAttribute("aria-checked", isLight ? "false" : "true");
    if (lightItem) lightItem.setAttribute("aria-checked", isLight ? "true" : "false");

    const isList = state.tlView === "list";
    if (checkViewTrack) checkViewTrack.textContent = isList ? "" : "✓";
    if (checkViewList) checkViewList.textContent = isList ? "✓" : "";
    const trackItem = appMenubar && appMenubar.querySelector('[data-cmd="view-track"]');
    const listItem = appMenubar && appMenubar.querySelector('[data-cmd="view-list"]');
    if (trackItem) trackItem.setAttribute("aria-checked", isList ? "false" : "true");
    if (listItem) listItem.setAttribute("aria-checked", isList ? "true" : "false");

    if (menuViewOutputItem) {
      menuViewOutputItem.disabled = !state.lastCompletedJobId;
    }
    const hasVideo = Boolean(sourceVideo.src && getSourceVideoDurationMs() > 0 && state.videoClips.length > 0);
    const hasEdits = hasVideo && hasEffectiveVideoEdits();
    if (menuSplitClipItem) menuSplitClipItem.disabled = !hasVideo;
    if (menuTrimInItem) menuTrimInItem.disabled = !hasVideo;
    if (menuTrimOutItem) menuTrimOutItem.disabled = !hasVideo;
    if (menuDeleteClipItem) menuDeleteClipItem.disabled = !hasVideo || state.videoClips.length <= 1 || !state.selectedVideoClipId;
    if (menuResetEditItem) menuResetEditItem.disabled = !hasEdits;
    if (menuAudioPopItem) menuAudioPopItem.disabled = !hasVideo;
    if (menuToggleMuteItem) {
      menuToggleMuteItem.disabled = !hasVideo;
      menuToggleMuteItem.setAttribute("aria-checked", state.editAudio.muted ? "true" : "false");
    }
    if (checkAudioMuted) checkAudioMuted.textContent = state.editAudio.muted ? "✓" : "";
    if (menuResetVolumeItem) {
      menuResetVolumeItem.disabled = !hasVideo || (!state.editAudio.muted && Math.abs(state.editAudio.volume - 1.0) <= 1e-4);
    }
    syncUndoMenuState();
  }

  function openMenu(menuId) {
    if (!appMenubar) return;
    closeSpeedMenu();
    closeTlMoreMenu();
    closeAudioEditPop();
    syncMenuStates();
    state.openMenuId = menuId;
    for (const root of appMenubar.querySelectorAll(".ps-menu-root")) {
      const match = root.dataset.menu === menuId;
      root.classList.toggle("is-open", match);
      const trig = root.querySelector(".ps-menu-trigger");
      if (trig) trig.setAttribute("aria-expanded", match ? "true" : "false");
    }
  }

  function appendKvTable(container, rows) {
    const table = document.createElement("table");
    table.className = "help-kv-table";
    const tbody = document.createElement("tbody");
    for (const [k, v] of rows) {
      const tr = document.createElement("tr");
      const th = document.createElement("th");
      th.textContent = k;
      const td = document.createElement("td");
      td.textContent = v;
      tr.append(th, td);
      tbody.appendChild(tr);
    }
    table.appendChild(tbody);
    container.appendChild(table);
  }

  function appendStepsList(container, steps) {
    const ol = document.createElement("ol");
    ol.className = "help-steps";
    for (const [lead, body] of steps) {
      const li = document.createElement("li");
      const strong = document.createElement("strong");
      strong.textContent = lead;
      li.append(strong, document.createTextNode(body));
      ol.appendChild(li);
    }
    container.appendChild(ol);
  }

  function openHelpDialog(topic) {
    if (!helpDialog || !helpDialogTitle || !helpDialogBody) return;
    closeAllMenus();
    const prev = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    state.lastFocusedBeforeHelp = prev && prev !== document.body && !prev.disabled ? prev : null;
    helpDialogBody.textContent = "";

    const addPara = (text, lead = false) => {
      const p = document.createElement("p");
      if (lead) p.className = "help-lead";
      p.textContent = text;
      helpDialogBody.appendChild(p);
    };
    const addNote = (text) => {
      const div = document.createElement("div");
      div.className = "help-note";
      div.textContent = text;
      helpDialogBody.appendChild(div);
    };

    if (topic === "about") {
      helpDialogTitle.textContent = "关于 GVMTCT";
      const hero = document.createElement("div");
      hero.className = "about-hero";
      const img = document.createElement("img");
      img.src = "/static/logo.png";
      img.alt = "GVMTCT Logo";
      img.className = "about-logo";
      const meta = document.createElement("div");
      const title = document.createElement("div");
      title.className = "about-title";
      title.textContent = "GVMTCT";
      const sub = document.createElement("div");
      sub.className = "about-subtitle";
      sub.textContent = "General Video Material & Timeline Compositing Tool";
      meta.append(title, sub);
      hero.append(img, meta);
      helpDialogBody.appendChild(hero);
      addPara("本地离线视频贴图合成工作台。支持时间轴驱动静图与循环 GIF 透明叠加、非破坏性单视频剪辑、音轨波形与音量淡化及单音乐器离线听音。", true);
      appendKvTable(helpDialogBody, [
        ["软件名称", "GVMTCT"],
        ["渲染管线", "单条 RGBA 管道 + 单次 overlay"],
        ["音频处理", "波形抽样 / 0%–200% 音量 / 淡入淡出 / 离线 FFT-YIN 听音"],
        ["输出格式", "MP4 (libx264 / yuv420p / faststart)"],
        ["对齐基准", "左上角 (0, 0)"],
        ["运行模式", hasPywebviewApi() ? "桌面窗口 (pywebview)" : "浏览器模式"],
      ]);
    } else if (topic === "tutorial") {
      helpDialogTitle.textContent = "5 步实操教程";
      appendStepsList(helpDialogBody, [
        ["打开源视频：", "文件(F) → 打开源视频，或直接拖入画面。"],
        ["导入素材：", "左栏「素材库」导入图片文件夹，文件名即编码（不区分大小写）。"],
        ["剪辑与音频（可选）：", "按 S 分割、Delete 波纹删除、I / O 标记出入点；「音频」调节音量与淡入淡出。"],
        ["载入时间轴：", "左栏「时间轴来源」选择导入文件、自动听音或手动打轴。"],
        ["调整与导出：", "画面拖动贴图框定位置与大小，按 Ctrl+E 合成并保存 MP4。"],
      ]);
    } else if (topic === "editing-audio") {
      helpDialogTitle.textContent = "视频剪辑与音频处理";
      addPara("剪辑参数仅记录起止区间，不修改原视频文件，导出时一次编码。", true);
      appendStepsList(helpDialogBody, [
        ["波形定位：", "视频轨自动绘制音轨峰值波形，便于定位切点与停顿。"],
        ["分割与波纹删除：", "S 在播放头切开，Delete 删除选中段并自动前移后续片段与贴图。"],
        ["出入点与裁剪：", "I / O 裁去播放头前后画面，或直接拖动视频片段边缘微调。"],
        ["音量与淡化：", "支持 0%–200% 音量（超过 100% 导出时生效）、静音导出及 0–3s 首尾淡入淡出。"],
        ["纯剪辑导出：", "无时间轴与贴图时可直接导出剪辑成品。"],
      ]);
    } else if (topic === "auto-pitch") {
      helpDialogTitle.textContent = "离线自动听音指南";
      addPara("内置离线单音音高识别，输出标准时间轴与 .lrc。", true);
      appendStepsList(helpDialogBody, [
        ["适用范围：", "适用于单音乐器独奏（笛、箫、竖笛、口风琴、萨克斯、二胡、小提琴等）；不适用于和弦或带伴奏音频。"],
        ["剪辑联动：", "已删片段不参与识别，识别结果自动对齐剪后成片时间。"],
        ["音域与半音：", "默认按素材库推断音域并匹配文件名中的升降号及大小写。"],
        ["高级参数：", "可调最短音长、静音清屏阈值、基准音高（440 / 442 Hz）及同音重触发。"],
      ]);
    } else if (topic === "shortcuts") {
      helpDialogTitle.textContent = "功能与快捷键";
      appendKvTable(helpDialogBody, [
        ["Ctrl + S", "保存时间轴与排版"],
        ["Ctrl + Shift + S", "另存为 (.lrc / .srt)"],
        ["Ctrl + E", "导出 MP4"],
        ["Ctrl + Z", "撤销（最多 20 步）"],
        ["S / I / O / Delete", "分割 / 标记入点 / 标记出点 / 波纹删除"],
        ["Space", "播放 / 暂停（手动打轴模式下为打下一拍）"],
        ["C / Backspace", "手动打轴：插入清屏 / 撤回上一拍"],
        ["Tab / Enter / F2", "轨道片段：聚焦 / 跳转 / 编辑"],
        ["Ctrl + 滚轮", "缩放时间轴"],
        ["Alt + F / E / C / A / V / H", "打开顶部菜单"],
        ["Esc", "关闭弹窗或菜单"],
      ]);
    } else if (topic === "naming-spec") {
      helpDialogTitle.textContent = "编码匹配与命名规则";
      appendStepsList(helpDialogBody, [
        ["文件名即编码：", "图片主干名对应时间轴编码（如 A4.png → A4），不区分大小写。"],
        ["子目录扫描：", "自动递归最多 5 层、1000 张图片，跳过隐藏目录与软链。"],
        ["清屏词：", "留空或写 -、空、清屏、clear、none、blank 即隐藏贴图。"],
        ["缺图容错：", "未匹配编码在轨道标红并保持透明，不中断合成。"],
      ]);
    } else if (topic === "naming-priority") {
      helpDialogTitle.textContent = "同编码多格式优先级";
      appendKvTable(helpDialogBody, [
        ["目录层级", "浅层目录优先于深层子目录"],
        ["第 1 优先", ".gif（循环动图）"],
        ["第 2 优先", ".png"],
        ["第 3 优先", ".webp（动图仅取首帧）"],
        ["第 4–5 优先", ".jpg / .jpeg（按 EXIF 旋正）"],
      ]);
      addNote("手动添加的单张图片优先覆盖文件夹内同名编码。");
    } else if (topic === "sysinfo" || topic === "ffmpeg") {
      helpDialogTitle.textContent = topic === "ffmpeg" ? "FFmpeg 环境检测" : "系统信息";
      const h = state.healthData;
      const ff = h && h.ffmpeg ? h.ffmpeg : {};
      const fp = h && h.ffprobe ? h.ffprobe : {};
      const srcLabel = FFMPEG_SOURCE_LABELS[ff.source] || (ff.source || "未检测到");
      const probeSrc = (FFMPEG_SOURCE_LABELS[fp.source] || (fp.source || "未检测到")).replace("FFmpeg", "FFprobe");
      const modeLabel = h && h.mode === "packaged" ? "便携桌面版" : "本地开发模式";
      const currentVidName = state.sourceFile ? state.sourceFile.name : state.currentVideoName;
      appendKvTable(helpDialogBody, [
        ["软件名称", "GVMTCT"],
        ["运行形态", modeLabel],
        ["服务状态", h && h.status === "ok" ? "正常" : "异常"],
        ["合成管线", h && h.pipeline_ready ? "就绪" : "缺少 FFmpeg / FFprobe"],
        ["FFmpeg", ff.available ? `可用（${srcLabel}）` : "缺失"],
        ["FFprobe", fp.available ? `可用（${probeSrc}）` : "缺失"],
        ["工作目录", (h && h.work_root) || "—"],
        ["当前视频", currentVidName ? `${currentVidName} (${state.videoWidth}×${state.videoHeight})` : "未加载"],
        ["窗口视口", `${window.innerWidth} × ${window.innerHeight}`],
      ]);
      if (topic === "ffmpeg") {
        addNote(
          h && h.pipeline_ready
            ? "FFmpeg 与 FFprobe 已就绪。"
            : "缺少内置组件：请保持完整程序目录，勿单独移动 GVMTCT.exe。"
        );
      }
    } else if (topic === "terms") {
      helpDialogTitle.textContent = "贴图对齐与时间轴术语";
      appendKvTable(helpDialogBody, [
        ["左上角对齐 (0,0)", "X、Y 为贴图左上角相对视频左上角的像素坐标"],
        ["非破坏性剪辑", "不修改原视频，导出时按片段区间一次编码"],
        ["波纹删除", "删除片段后自动前移后续画面与贴图"],
        ["单时间戳 (.lrc/.txt)", "仅记起点，自动延续至下一条或片尾"],
        ["双时间戳 (.srt)", "显式指定起止时间，轨道右侧以白线标示"],
        ["清屏留白", "斜纹空档，该区间不显示贴图"],
        ["重叠裁决", "时间重叠时以后开始条目覆盖前者"],
      ]);
    } else {
      helpDialogTitle.textContent = "GVMTCT 使用指南";
      appendStepsList(helpDialogBody, [
        ["菜单栏：", "文件(F) 导入与导出；编辑(E) 撤销与打轴；剪辑(C) 分割与裁剪；音频(A) 听音与音量；视图(V) 主题与缩放；帮助(H) 文档与检测。"],
        ["工作流：", "导入视频与素材文件夹 → 按需剪辑调音 → 导入/听音/手动生成时间轴 → 拖动贴图定位并导出 MP4。"],
        ["换肤复用：", "源视频已缓存时，更换素材文件夹可直接重新导出。"],
      ]);
    }

    helpDialog.classList.remove("hidden");
    if (okHelpDialogBtn) okHelpDialogBtn.focus();
  }

  function closeHelpDialog() {
    if (!helpDialog) return;
    const wasOpen = isHelpDialogOpen();
    helpDialog.classList.add("hidden");
    if (wasOpen && state.lastFocusedBeforeHelp && document.body.contains(state.lastFocusedBeforeHelp)) {
      try {
        state.lastFocusedBeforeHelp.focus();
      } catch (_err) {}
    }
    state.lastFocusedBeforeHelp = null;
  }

  function executeMenuCommand(cmd) {
    closeAllMenus();
    if (cmd === "open-video") {
      triggerOpenVideo();
    } else if (cmd === "import-timeline") {
      setLeftTab("source");
      setTimelineMode("file");
      if (srtFileInput) srtFileInput.click();
    } else if (cmd === "import-queue") {
      setLeftTab("source");
      setTimelineMode("tap");
      if (queueFileInput) queueFileInput.click();
    } else if (cmd === "auto-pitch") {
      setLeftTab("source");
      setTimelineMode("auto");
    } else if (cmd === "import-folder") {
      setLeftTab("assets");
      triggerImportFolder();
    } else if (cmd === "add-assets") {
      setLeftTab("assets");
      if (assetsInput) assetsInput.click();
    } else if (cmd === "refresh-assets") {
      setLeftTab("assets");
      refreshAssetFolder();
    } else if (cmd === "save-project") {
      handleQuickSave(false);
    } else if (cmd === "save-project-as") {
      handleQuickSave(true);
    } else if (cmd === "export-lrc") {
      if (exportLrcBtn) exportLrcBtn.click();
    } else if (cmd === "export-srt") {
      if (exportSrtBtn) exportSrtBtn.click();
    } else if (cmd === "start-render") {
      triggerStartRender();
    } else if (cmd === "undo-timeline") {
      undoTimelineEdit();
    } else if (cmd === "stamp-next") {
      setTimelineMode("tap");
      stampNextCode();
    } else if (cmd === "stamp-clear") {
      setTimelineMode("tap");
      stampClearPoint();
    } else if (cmd === "undo-stamp") {
      undoLastStamp();
    } else if (cmd === "add-row") {
      if (addManualRowBtn) addManualRowBtn.click();
    } else if (cmd === "reset-queue") {
      if (resetQueuePtrBtn) resetQueuePtrBtn.click();
    } else if (cmd === "reset-pos") {
      if (resetPosBtn) resetPosBtn.click();
    } else if (cmd === "clear-timeline") {
      if (clearTimelineBtn) clearTimelineBtn.click();
    } else if (cmd === "split-clip") {
      splitAtPlayhead();
    } else if (cmd === "trim-in") {
      trimVideoInOut("in");
    } else if (cmd === "trim-out") {
      trimVideoInOut("out");
    } else if (cmd === "delete-clip") {
      deleteSelectedVideoClip();
    } else if (cmd === "reset-edit") {
      resetAllVideoEdits();
    } else if (cmd === "open-audio-pop") {
      if (audioEditPop && audioEditMenuBtn && !audioEditMenuBtn.disabled) {
        closeSpeedMenu();
        closeTlMoreMenu();
        audioEditPop.classList.remove("hidden");
        audioEditMenuBtn.setAttribute("aria-expanded", "true");
        if (editAudioVolSlider) editAudioVolSlider.focus();
      }
    } else if (cmd === "toggle-mute") {
      if (sourceVideo.src && state.videoClips.length > 0) {
        pushTimelineUndoSnapshot();
        state.editAudio.muted = !state.editAudio.muted;
        applyPreviewAudioSettings();
        setDirtyFlag("edit", hasEffectiveVideoEdits());
        updateEditToolbarUi();
        syncMenuStates();
        statusText.textContent = state.editAudio.muted ? "已开启静音导出" : "已取消静音导出";
      }
    } else if (cmd === "reset-volume") {
      if (sourceVideo.src && state.videoClips.length > 0) {
        pushTimelineUndoSnapshot();
        state.editAudio.volume = 1.0;
        state.editAudio.muted = false;
        applyPreviewAudioSettings();
        setDirtyFlag("edit", hasEffectiveVideoEdits());
        updateEditToolbarUi();
        syncMenuStates();
        statusText.textContent = "成片音量已恢复默认 100%。";
      }
    } else if (cmd === "theme-dark") {
      applyTheme("dark");
      syncMenuStates();
    } else if (cmd === "theme-light") {
      applyTheme("light");
      syncMenuStates();
    } else if (cmd === "view-track") {
      setTimelineView("track");
      syncMenuStates();
    } else if (cmd === "view-list") {
      setTimelineView("list");
      syncMenuStates();
    } else if (cmd === "zoom-in") {
      zoomTimeline(1.3);
    } else if (cmd === "zoom-out") {
      zoomTimeline(1 / 1.3);
    } else if (cmd === "zoom-fit") {
      if (tlZoomFitBtn) tlZoomFitBtn.click();
    } else if (cmd === "tab-assets") {
      setLeftTab("assets");
    } else if (cmd === "tab-source") {
      setLeftTab("source");
    } else if (cmd === "view-output") {
      if (state.lastCompletedJobId) openExportDialog();
    } else if (cmd === "recheck-env") {
      refreshHealth().then(() => openHelpDialog("ffmpeg"));
    }
  }

  function setLeftTab(tab, persist = true) {
    const next = tab === "source" ? "source" : "assets";
    state.leftTab = next;
    if (leftPanelTabs) {
      for (const b of leftPanelTabs.querySelectorAll("button[data-left-tab]")) {
        const active = b.dataset.leftTab === next;
        b.classList.toggle("active", active);
        b.setAttribute("aria-selected", active ? "true" : "false");
      }
    }
    if (leftAssetsPane) leftAssetsPane.classList.toggle("hidden", next !== "assets");
    if (leftSourcePane) leftSourcePane.classList.toggle("hidden", next !== "source");
    if (persist) {
      try {
        localStorage.setItem("musec_left_tab", next);
      } catch (_err) {}
    }
  }

  function setTimelineMode(mode) {
    const next = mode === "tap" ? "tap" : mode === "auto" ? "auto" : "file";
    state.timelineMode = next;
    if (timelineModeTabs) {
      for (const b of timelineModeTabs.querySelectorAll("button[data-mode]")) {
        b.classList.toggle("active", b.dataset.mode === next);
      }
    }
    if (tapPanel) tapPanel.classList.toggle("hidden", next !== "tap");
    if (filePanel) filePanel.classList.toggle("hidden", next !== "file");
    if (autoPitchPanel) autoPitchPanel.classList.toggle("hidden", next !== "auto");
    if (tapControlsWrap) tapControlsWrap.classList.toggle("hidden", next !== "tap");
    updateTapHud();
  }

  function setInspectorOpen(open, persist = true) {
    const next = Boolean(open);
    state.inspectorOpen = next;
    if (inspectorPanel) inspectorPanel.classList.toggle("is-open", next);
    if (inspectorToggleBtn) inspectorToggleBtn.setAttribute("aria-expanded", next ? "true" : "false");
    if (persist) {
      try {
        localStorage.setItem("musec_inspector_open", next ? "1" : "0");
      } catch (_err) {}
    }
    recalcViewportRect();
  }

  function syncPlayPauseButtonUi(isPlaying) {
    const playIcon = playPauseBtn.querySelector(".icon-play");
    const pauseIcon = playPauseBtn.querySelector(".icon-pause");
    if (playIcon) playIcon.classList.toggle("hidden", isPlaying);
    if (pauseIcon) pauseIcon.classList.toggle("hidden", !isPlaying);
    playPauseBtn.setAttribute("aria-label", isPlaying ? "暂停" : "播放");
    playPauseBtn.dataset.tipTitle = isPlaying ? "暂停" : "播放";
    if (videoStage) videoStage.classList.toggle("is-playing", isPlaying);
  }

  function getActiveFolderDisplayName() {
    if (state.desktopFolderId && state.desktopFolderName) return state.desktopFolderName;
    if (state.browserFolderName) return state.browserFolderName;
    return "";
  }

  function updateOutputSummary() {
    if (sumVideo) {
      if (state.videoWidth > 0 && state.videoHeight > 0 && state.videoDurationMs > 0) {
        sumVideo.textContent = `${state.videoWidth}×${state.videoHeight} · ${(state.videoDurationMs / 1000).toFixed(1)}s`;
      } else if (state.sourceFile) {
        sumVideo.textContent = state.sourceFile.name;
      } else if (state.currentVideoName) {
        sumVideo.textContent = state.currentVideoName;
      } else {
        sumVideo.textContent = "未加载";
      }
    }
    if (sumTimeline) {
      sumTimeline.textContent = `${state.timeline.length} 条`;
    }
    if (sumAssets) {
      const count = state.previewAssetMap.size;
      const folderName = getActiveFolderDisplayName();
      if (folderName) {
        sumAssets.textContent = `${folderName} (${count})`;
      } else if (count > 0) {
        sumAssets.textContent = `图片素材 (${count})`;
      } else {
        sumAssets.textContent = "未导入";
      }
    }
    if (sumMissing) {
      const needed = getReferencedCodesForCheck();
      if (needed.length === 0) {
        sumMissing.textContent = "待添加时间点";
        sumMissing.className = "";
      } else {
        const missing = needed.filter((c) => !state.previewAssetMap.has(normCode(c)));
        if (missing.length === 0) {
          sumMissing.textContent = `${needed.length} 个编码齐备`;
          sumMissing.className = "is-ok";
        } else {
          sumMissing.textContent = `缺 ${missing.length} 个`;
          sumMissing.className = "is-warn";
        }
      }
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

  // === Unified Save / Export Flows ===
  async function saveOutputVideo() {
    if (!state.lastCompletedJobId) return { saved: false, skipped: true };
    if (hasPywebviewApi() && typeof window.pywebview.api.save_job_output === "function") {
      try {
        const res = await window.pywebview.api.save_job_output(state.lastCompletedJobId);
        if (res && res.saved) {
          setDirtyFlag("output", false);
          statusText.textContent = `成品已保存到：${res.path}`;
          return { saved: true };
        }
        if (res && res.cancelled) return { saved: false, cancelled: true };
        if (res && res.error) showError(res.error);
        return { saved: false };
      } catch (err) {
        showError(`保存失败：${err.message}`);
        return { saved: false };
      }
    }
    downloadLink.click();
    setDirtyFlag("output", false);
    statusText.textContent = "已触发成品 MP4 下载。";
    return { saved: true };
  }

  function serializeTimelineAsLrc(includeLayoutMeta = true) {
    const totalDur = getEffectiveOutputDurationMs() || null;
    const effective = TC.resolveEffectiveTimeline(getResolvedTimeline(), totalDur);
    const lines = [];
    if (includeLayoutMeta) {
      lines.push(formatLayoutMetaLine());
    }
    let lastClearMs = -1;
    for (let i = 0; i < effective.length; i++) {
      const ev = effective[i];
      if (!ev.code) {
        if (ev.startMs !== lastClearMs) {
          lines.push(`${formatLrcTag(ev.startMs)}`);
          lastClearMs = ev.startMs;
        }
        continue;
      }
      lines.push(`${formatLrcTag(ev.startMs)}${ev.code}`);
      lastClearMs = -1;
      if (ev.computedEndMs != null) {
        const next = effective[i + 1];
        const needsClearBeforeNext = next && ev.computedEndMs < next.startMs;
        const needsClearAtTail = !next && (totalDur == null || ev.computedEndMs < totalDur);
        if (needsClearBeforeNext || needsClearAtTail) {
          lines.push(`${formatLrcTag(ev.computedEndMs)}`);
          lastClearMs = ev.computedEndMs;
        }
      }
    }
    return lines.join("\n") + (lines.length ? "\n" : "");
  }

  function serializeTimelineAsSrt() {
    const totalDur = getEffectiveOutputDurationMs() || null;
    const effective = TC.resolveEffectiveTimeline(getResolvedTimeline(), totalDur);
    const blocks = [];
    let num = 1;
    for (const ev of effective) {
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

  async function saveTimelineToFile({ forceDialog = false, preferredExt = null } = {}) {
    const ext = preferredExt || state.preferredSaveFormat || "lrc";
    const filename = `timeline.${ext}`;
    const lrcContent = serializeTimelineAsLrc(true);
    const srtContent = serializeTimelineAsSrt();

    // Desktop path: silent overwrite on Ctrl+S if already saved via dialog; choose content by final suffix
    if (hasPywebviewApi() && typeof window.pywebview.api.save_text_file === "function") {
      try {
        if (!forceDialog && typeof window.pywebview.api.save_text_to_saved_path === "function") {
          const quick = await window.pywebview.api.save_text_to_saved_path(lrcContent, srtContent);
          if (quick && quick.saved) {
            if (quick.format === "srt" || quick.format === "lrc") {
              state.preferredSaveFormat = quick.format;
            }
            persistLayoutPreference();
            setDirtyFlag("timeline", false);
            setDirtyFlag("layout", false);
            statusText.textContent = `已保存：${quick.path}`;
            return { saved: true };
          }
          if (quick && quick.error) {
            showError(quick.error);
            return { saved: false };
          }
        }
        const res = await window.pywebview.api.save_text_file(filename, lrcContent, srtContent);
        if (res && res.saved) {
          if (res.format === "srt" || res.format === "lrc") {
            state.preferredSaveFormat = res.format;
          }
          persistLayoutPreference();
          setDirtyFlag("timeline", false);
          setDirtyFlag("layout", false);
          statusText.textContent = `已保存到：${res.path}`;
          return { saved: true };
        }
        if (res && res.cancelled) return { saved: false, cancelled: true };
        if (res && res.error) showError(res.error);
        return { saved: false };
      } catch (err) {
        showError(`导出保存失败：${err && err.message ? err.message : err}`);
        return { saved: false };
      }
    }

    // Browser path: prefer File System Access API for in-place overwrite on subsequent Ctrl+S
    if (typeof window.showSaveFilePicker === "function") {
      try {
        let handle = forceDialog ? null : state.browserSaveHandle;
        if (!handle) {
          handle = await window.showSaveFilePicker({
            suggestedName: filename,
            types:
              ext === "srt"
                ? [
                    { description: "SRT 双时间戳时间轴", accept: { "text/plain": [".srt"] } },
                    { description: "LRC 单时间戳时间轴", accept: { "text/plain": [".lrc"] } },
                  ]
                : [
                    { description: "LRC 单时间戳时间轴", accept: { "text/plain": [".lrc"] } },
                    { description: "SRT 双时间戳时间轴", accept: { "text/plain": [".srt"] } },
                  ],
          });
          state.browserSaveHandle = handle;
        }
        const chosenExt = fileExt(handle.name) === ".srt" ? "srt" : "lrc";
        state.preferredSaveFormat = chosenExt;
        const content = chosenExt === "srt" ? srtContent : lrcContent;
        const writable = await handle.createWritable();
        await writable.write(content);
        await writable.close();
        persistLayoutPreference();
        setDirtyFlag("timeline", false);
        setDirtyFlag("layout", false);
        statusText.textContent = `已保存到：${handle.name}`;
        return { saved: true };
      } catch (err) {
        if (err && err.name === "AbortError") {
          return { saved: false, cancelled: true };
        }
        state.browserSaveHandle = null;
      }
    }

    // Fallback download
    const content = ext === "srt" ? srtContent : lrcContent;
    const blob = new Blob([content], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    persistLayoutPreference();
    setDirtyFlag("timeline", false);
    setDirtyFlag("layout", false);
    statusText.textContent = `已导出 ${filename}（排版已记住）。`;
    return { saved: true };
  }

  async function handleQuickSave(forceDialog = false) {
    hideError();
    if (!forceDialog) {
      // No timeline edits, only unsaved MP4 -> save MP4 directly
      if (!state.dirty.timeline && !state.dirty.layout && state.dirty.output) {
        return saveOutputVideo();
      }
      // Empty timeline with only layout edits -> save local layout preference without error
      if (state.timeline.length === 0 && state.dirty.layout) {
        persistLayoutPreference();
        setDirtyFlag("layout", false);
        statusText.textContent = "已保存贴图位置与缩放设置（下次打开自动恢复）。";
        return { saved: true };
      }
      if (state.timeline.length === 0 && !state.dirty.timeline) {
        persistLayoutPreference();
        setDirtyFlag("layout", false);
        statusText.textContent = "当前没有需要保存的时间轴改动。";
        return { saved: true };
      }
    }
    if (state.timeline.length === 0) {
      showError("时间表为空，暂时无法另存为时间轴文件。");
      return { saved: false };
    }
    return saveTimelineToFile({ forceDialog });
  }

  // === Health & Browser Shutdown ===
  function closeSpeedMenu() {
    if (speedGroup) speedGroup.classList.add("hidden");
    if (speedMenuBtn) speedMenuBtn.setAttribute("aria-expanded", "false");
  }

  function closeTlMoreMenu() {
    if (tlMorePop) tlMorePop.classList.remove("is-open");
    if (tlMoreBtn) tlMoreBtn.setAttribute("aria-expanded", "false");
  }

  async function refreshHealth() {
    try {
      const resp = await fetch("/api/health");
      const data = await safeReadJson(resp);
      state.healthData = data;
      if (data.status === "ok" && data.pipeline_ready) {
        const srcKey = data.ffmpeg && data.ffmpeg.source ? data.ffmpeg.source : "";
        const srcLabel = FFMPEG_SOURCE_LABELS[srcKey] || "FFmpeg 就绪";
        if (healthBadge) {
          healthBadge.textContent = srcLabel;
          healthBadge.title = `本地环境就绪（${srcLabel}）`;
          healthBadge.className = "hidden";
        }
      } else {
        if (healthBadge) healthBadge.textContent = "缺少 FFmpeg / FFprobe";
        showError("未检测到 FFmpeg / FFprobe，暂时无法合成视频（可在「帮助 → FFmpeg 环境检测」查看详情）。");
      }
      if (shutdownBtn) shutdownBtn.classList.toggle("hidden", !data.can_shutdown);
      if (shutdownMenuSep) shutdownMenuSep.classList.toggle("hidden", !data.can_shutdown);
    } catch (_err) {
      state.healthData = null;
      if (healthBadge) healthBadge.textContent = "无法连接本地服务";
    }
  }

  if (shutdownBtn) {
    shutdownBtn.addEventListener("click", () => {
      closeAllMenus();
      requestCloseFlow("shutdown");
    });
  }

  if (saveAndExitBtn) {
    saveAndExitBtn.addEventListener("click", async () => {
      const action = state.pendingExitAction;
      if (!action) return;
      saveAndExitBtn.disabled = true;
      try {
        if (state.dirty.timeline) {
          const r = state.timeline.length > 0
            ? await saveTimelineToFile({ forceDialog: false })
            : (persistLayoutPreference(), setDirtyFlag("timeline", false), setDirtyFlag("layout", false), { saved: true });
          if (!r || !r.saved) return;
        } else if (state.dirty.layout) {
          persistLayoutPreference();
          setDirtyFlag("layout", false);
        }
        if (state.dirty.output) {
          const r2 = await saveOutputVideo();
          if (!r2 || !r2.saved) return;
        }
        closeUnsavedDialog();
        await finalizeExitAction(action);
      } finally {
        saveAndExitBtn.disabled = false;
      }
    });
  }

  if (discardAndExitBtn) {
    discardAndExitBtn.addEventListener("click", async () => {
      const action = state.pendingExitAction;
      closeUnsavedDialog();
      if (action) await finalizeExitAction(action);
    });
  }

  if (cancelExitBtn) {
    cancelExitBtn.addEventListener("click", closeUnsavedDialog);
  }
  if (unsavedCloseDialog) {
    unsavedCloseDialog.addEventListener("click", (e) => {
      if (e.target === unsavedCloseDialog) closeUnsavedDialog();
    });
  }

  // === Asset Library: Unified Folder + Manual Override Workflow ===
  function loadImageSize(url) {
    return new Promise((resolve) => {
      const img = new Image();
      img.onload = () => resolve({ width: img.naturalWidth || 200, height: img.naturalHeight || 200 });
      img.onerror = () => resolve({ width: 200, height: 200 });
      img.src = url;
    });
  }

  function ensureStillThumbnail(assetEntry) {
    if (!assetEntry) return Promise.resolve("");
    if (assetEntry.stillUrl) return Promise.resolve(assetEntry.stillUrl);
    if (assetEntry.stillPromise) return assetEntry.stillPromise;
    assetEntry.stillPromise = new Promise((resolve) => {
      const img = new Image();
      img.onload = () => {
        try {
          const canvas = document.createElement("canvas");
          canvas.width = 44;
          canvas.height = 44;
          const ctx = canvas.getContext("2d");
          if (ctx && img.naturalWidth > 0 && img.naturalHeight > 0) {
            const scale = Math.min(44 / img.naturalWidth, 44 / img.naturalHeight);
            const dw = img.naturalWidth * scale;
            const dh = img.naturalHeight * scale;
            ctx.drawImage(img, (44 - dw) / 2, (44 - dh) / 2, dw, dh);
            assetEntry.stillUrl = canvas.toDataURL("image/png");
            resolve(assetEntry.stillUrl);
            return;
          }
        } catch (_err) {}
        assetEntry.stillUrl = assetEntry.url;
        resolve(assetEntry.url);
      };
      img.onerror = () => {
        assetEntry.stillUrl = assetEntry.url;
        resolve(assetEntry.url);
      };
      img.src = assetEntry.url;
    });
    return assetEntry.stillPromise;
  }

  function compareAssetRank(a, b) {
    if (a.depth !== b.depth) return a.depth - b.depth;
    if (a.extPrio !== b.extPrio) return a.extPrio - b.extPrio;
    return a.relFold < b.relFold ? -1 : a.relFold > b.relFold ? 1 : 0;
  }

  function selectWinningBrowserFiles(candidates) {
    const sorted = [...candidates].sort(compareAssetRank);
    const winners = new Map();
    const warnings = [];
    for (const item of sorted) {
      const key = normCode(item.code);
      if (!key) continue;
      if (!winners.has(key)) {
        winners.set(key, item);
      } else {
        const existing = winners.get(key);
        warnings.push(
          `素材编码「${existing.code}」存在多个同名文件（${existing.relPath} 与 ${item.relPath}），已优先采用 ${existing.relPath}。`
        );
      }
    }
    return { winners, warnings };
  }

  async function scanBrowserDirectoryHandle(dirHandle) {
    const candidates = [];
    let depthSkipped = false;
    const queue = [{ handle: dirHandle, depth: 0, prefix: "" }];
    while (queue.length > 0) {
      const { handle, depth, prefix } = queue.shift();
      for await (const [name, entry] of handle.entries()) {
        if (!name || name.startsWith(".")) continue;
        if (entry.kind === "directory") {
          if (SKIP_DIR_NAMES.has(name.toLowerCase())) continue;
          if (depth >= MAX_SCAN_DEPTH) {
            depthSkipped = true;
            continue;
          }
          queue.push({ handle: entry, depth: depth + 1, prefix: prefix ? `${prefix}/${name}` : name });
        } else if (entry.kind === "file") {
          const ext = fileExt(name);
          if (!SUPPORTED_EXTS.has(ext)) continue;
          const file = await entry.getFile();
          const relPath = prefix ? `${prefix}/${name}` : name;
          candidates.push({
            file,
            code: fileStem(name),
            filename: name,
            relPath,
            relFold: relPath.toLowerCase(),
            depth,
            extPrio: EXT_PRIORITY[ext] ?? 99,
            isGif: ext === ".gif" || file.type === "image/gif",
          });
        }
      }
    }
    candidates.sort(compareAssetRank);
    const warnings = [];
    if (depthSkipped) {
      warnings.push(`检测到超过最大子目录深度（${MAX_SCAN_DEPTH} 层）的文件夹，已跳过更深层内容。`);
    }
    let trimmed = candidates;
    if (candidates.length > MAX_SCAN_FILES) {
      warnings.push(`文件夹内图片超过上限 ${MAX_SCAN_FILES} 张，已仅加载前 ${MAX_SCAN_FILES} 张（浅层目录优先）。`);
      trimmed = candidates.slice(0, MAX_SCAN_FILES);
    }
    const res = selectWinningBrowserFiles(trimmed);
    return { winners: res.winners, warnings: [...warnings, ...res.warnings] };
  }

  function scanWebkitDirectoryFiles(fileList) {
    const candidates = [];
    let folderName = "";
    let depthSkipped = false;
    for (const file of Array.from(fileList || [])) {
      const relRaw = (file.webkitRelativePath || file.name).replace(/\\/g, "/");
      const parts = relRaw.split("/").filter(Boolean);
      if (parts.length > 1 && !folderName) {
        folderName = parts[0];
      }
      const subParts = parts.length > 1 ? parts.slice(1) : parts;
      if (subParts.some((seg) => seg.startsWith("."))) continue;
      if (subParts.slice(0, -1).some((seg) => SKIP_DIR_NAMES.has(seg.toLowerCase()))) continue;
      const depth = Math.max(0, subParts.length - 1);
      if (depth > MAX_SCAN_DEPTH) {
        depthSkipped = true;
        continue;
      }
      const ext = fileExt(file.name);
      if (!SUPPORTED_EXTS.has(ext)) continue;
      const relPath = subParts.join("/");
      candidates.push({
        file,
        code: fileStem(file.name),
        filename: file.name,
        relPath,
        relFold: relPath.toLowerCase(),
        depth,
        extPrio: EXT_PRIORITY[ext] ?? 99,
        isGif: ext === ".gif" || file.type === "image/gif",
      });
    }
    candidates.sort(compareAssetRank);
    const warnings = [];
    if (depthSkipped) {
      warnings.push(`检测到超过最大子目录深度（${MAX_SCAN_DEPTH} 层）的文件夹，已跳过更深层内容。`);
    }
    let trimmed = candidates;
    if (candidates.length > MAX_SCAN_FILES) {
      warnings.push(`文件夹内图片超过上限 ${MAX_SCAN_FILES} 张，已仅加载前 ${MAX_SCAN_FILES} 张（浅层目录优先）。`);
      trimmed = candidates.slice(0, MAX_SCAN_FILES);
    }
    const res = selectWinningBrowserFiles(trimmed);
    return { folderName: folderName || "已选文件夹", winners: res.winners, warnings: [...warnings, ...res.warnings] };
  }

  async function rebuildPreviewAssetMap() {
    for (const url of state.activeBlobUrls) URL.revokeObjectURL(url);
    state.activeBlobUrls = [];
    state.previewAssetMap.clear();
    state.currentPreviewImgUrl = "";
    state.lastOverlayActiveKey = "";

    // Layer 1: folder source (desktop session OR browser folder), skipping excludedCodes
    if (state.desktopFolderId) {
      const rev = encodeURIComponent(state.desktopFolderRevision || String(Date.now()));
      for (const item of state.desktopFolderAssets) {
        const key = normCode(item.code);
        if (!key || state.excludedCodes.has(key)) continue;
        const url = `/api/asset-folders/${encodeURIComponent(state.desktopFolderId)}/preview/${encodeURIComponent(item.code)}?v=${rev}`;
        state.previewAssetMap.set(key, {
          url,
          stillUrl: item.is_gif ? null : url,
          stillPromise: null,
          isGif: Boolean(item.is_gif),
          displayCode: item.code,
          filename: item.filename,
          relPath: item.rel_path || item.filename,
          width: null,
          height: null,
          origin: "desktop_folder",
        });
      }
    } else if (state.browserFolderFiles.size > 0) {
      for (const [key, item] of state.browserFolderFiles.entries()) {
        if (state.excludedCodes.has(key)) continue;
        const blobUrl = URL.createObjectURL(item.file);
        state.activeBlobUrls.push(blobUrl);
        state.previewAssetMap.set(key, {
          url: blobUrl,
          stillUrl: item.isGif ? null : blobUrl,
          stillPromise: null,
          isGif: item.isGif,
          displayCode: item.code,
          filename: item.filename,
          relPath: item.relPath || item.filename,
          width: null,
          height: null,
          origin: "browser_folder",
        });
      }
    }

    // Layer 2: manually added / overridden files (always wins over folder layer)
    for (const [key, item] of state.extraAddedFiles.entries()) {
      const blobUrl = URL.createObjectURL(item.file);
      state.activeBlobUrls.push(blobUrl);
      state.previewAssetMap.set(key, {
        url: blobUrl,
        stillUrl: item.isGif ? null : blobUrl,
        stillPromise: null,
        isGif: item.isGif,
        displayCode: item.code,
        filename: item.filename,
        relPath: item.filename,
        width: null,
        height: null,
        origin: "extra",
      });
    }

    if (state.selectedPreviewCode && !state.previewAssetMap.has(state.selectedPreviewCode)) {
      state.selectedPreviewCode = "";
    }

    const first = state.previewAssetMap.get(state.selectedPreviewCode) || state.previewAssetMap.values().next().value;
    if (first) {
      const sz = await loadImageSize(first.url);
      first.width = sz.width;
      first.height = sz.height;
      state.currentNaturalSize = sz;
    }

    renderAssetGrid();
    updateAssetSummaryBar();
    updateMissingCheck();
    scheduleTrackRender();
    updateOverlayVisual(true);
    updateOutputSummary();
  }

  function updateAssetSummaryBar() {
    if (!assetsSummary) return;
    const total = state.previewAssetMap.size;
    const folderName = getActiveFolderDisplayName();
    if (folderName) {
      const extraCount = state.extraAddedFiles.size;
      const suffix = extraCount > 0 ? `（含手动 +${extraCount}）` : "";
      assetsSummary.textContent = `📁 ${folderName} · ${total} 张${suffix}`;
      assetsSummary.title = `当前文件夹：${folderName}，共识别 ${total} 张可用图片${suffix}`;
    } else if (total > 0) {
      assetsSummary.textContent = `已添加 ${total} 张图片`;
      assetsSummary.title = `共 ${total} 张手动添加的图片`;
    } else {
      assetsSummary.textContent = "未导入素材";
      assetsSummary.removeAttribute("title");
    }
    if (clearAssetsBtn) {
      clearAssetsBtn.classList.toggle("hidden", total === 0 && !state.desktopFolderId && !state.browserDirHandle);
    }
  }

  function renderAssetGrid() {
    if (!assetGrid) return;
    assetGrid.textContent = "";
    if (state.previewAssetMap.size === 0) {
      const empty = document.createElement("div");
      empty.className = "asset-empty-hint";
      empty.textContent = "拖入图片，或导入素材文件夹";
      assetGrid.appendChild(empty);
      return;
    }
    const frag = document.createDocumentFragment();
    for (const [normKey, meta] of state.previewAssetMap.entries()) {
      const tile = document.createElement("div");
      tile.className = "asset-tile";
      if (state.selectedPreviewCode === normKey) tile.classList.add("is-selected");
      tile.dataset.code = meta.displayCode;
      tile.title = `${meta.displayCode}（${meta.relPath || meta.filename}）— 点击可在画面中预览`;

      const thumbBox = document.createElement("div");
      thumbBox.className = "asset-thumb-box";
      const img = document.createElement("img");
      img.src = meta.url;
      img.alt = meta.displayCode;
      img.loading = "lazy";
      img.decoding = "async";
      img.draggable = false;
      thumbBox.appendChild(img);

      if (meta.isGif) {
        const gifTag = document.createElement("span");
        gifTag.className = "asset-gif-tag";
        gifTag.textContent = "GIF";
        tile.appendChild(gifTag);
      }

      const removeBtn = document.createElement("button");
      removeBtn.type = "button";
      removeBtn.className = "asset-remove-btn";
      removeBtn.textContent = "×";
      removeBtn.title = `移除 ${meta.displayCode}`;
      removeBtn.setAttribute("aria-label", `移除 ${meta.displayCode}`);
      removeBtn.addEventListener("click", async (e) => {
        e.stopPropagation();
        await removeSingleAsset(normKey);
      });

      const label = document.createElement("span");
      label.className = "asset-tile-code";
      label.textContent = meta.displayCode;

      tile.addEventListener("click", () => {
        state.selectedPreviewCode = state.selectedPreviewCode === normKey ? "" : normKey;
        for (const el of assetGrid.querySelectorAll(".asset-tile")) {
          el.classList.toggle("is-selected", el.dataset.code && normCode(el.dataset.code) === state.selectedPreviewCode);
        }
        updateOverlayVisual(true);
      });

      tile.append(thumbBox, removeBtn, label);
      frag.appendChild(tile);
    }
    assetGrid.appendChild(frag);
  }

  async function removeSingleAsset(normKey) {
    const hadExtra = state.extraAddedFiles.delete(normKey);
    const inDesktopFolder = state.desktopFolderAssets.some((a) => normCode(a.code) === normKey);
    const inBrowserFolder = state.browserFolderFiles.has(normKey);
    if (inDesktopFolder || inBrowserFolder) {
      state.excludedCodes.add(normKey);
    }
    if (state.selectedPreviewCode === normKey) state.selectedPreviewCode = "";
    if (hadExtra || inDesktopFolder || inBrowserFolder) {
      await rebuildPreviewAssetMap();
      statusText.textContent = "已移除该张图片（合成时不会使用）。";
    }
  }

  async function applyDesktopFolderPayload(payload, isRefresh = false) {
    state.desktopFolderId = payload.folder_id;
    state.desktopFolderName = payload.folder_name || "素材文件夹";
    state.desktopFolderRevision = payload.revision || String(Date.now());
    state.desktopFolderAssets = Array.isArray(payload.assets) ? payload.assets : [];
    state.browserDirHandle = null;
    state.browserFolderFiles.clear();
    state.browserFolderName = "";
    if (!isRefresh) {
      state.excludedCodes.clear();
      state.extraAddedFiles.clear();
    }
    await rebuildPreviewAssetMap();
    if (payload.warnings && payload.warnings.length > 0) {
      showWarnings([], payload.warnings);
    }
    statusText.textContent = isRefresh
      ? `已刷新「${state.desktopFolderName}」，当前共 ${state.previewAssetMap.size} 张可用图片。`
      : `已导入文件夹「${state.desktopFolderName}」，自动识别 ${state.desktopFolderAssets.length} 张图片。`;
  }

  async function triggerImportFolder() {
    hideError();
    if (hasPywebviewApi() && typeof window.pywebview.api.pick_asset_folder === "function") {
      try {
        const res = await window.pywebview.api.pick_asset_folder();
        if (!res || res.cancelled) return;
        if (res.error) {
          showError(res.error);
          return;
        }
        await applyDesktopFolderPayload(res, false);
      } catch (err) {
        showError(`导入文件夹失败：${err && err.message ? err.message : err}`);
      }
      return;
    }

    if (typeof window.showDirectoryPicker === "function") {
      try {
        const dirHandle = await window.showDirectoryPicker({ mode: "read" });
        const scanned = await scanBrowserDirectoryHandle(dirHandle);
        state.desktopFolderId = null;
        state.desktopFolderAssets = [];
        state.desktopFolderName = "";
        state.desktopFolderRevision = "";
        state.browserDirHandle = dirHandle;
        state.browserFolderName = dirHandle.name || "已选文件夹";
        state.browserFolderFiles = scanned.winners;
        state.excludedCodes.clear();
        state.extraAddedFiles.clear();
        await rebuildPreviewAssetMap();
        if (scanned.warnings.length > 0) showWarnings([], scanned.warnings);
        statusText.textContent = `已导入文件夹「${state.browserFolderName}」，自动识别 ${scanned.winners.size} 张图片。`;
        return;
      } catch (err) {
        if (err && err.name === "AbortError") return;
      }
    }

    if (assetFolderInput) assetFolderInput.click();
  }

  async function refreshAssetFolder() {
    hideError();
    if (state.desktopFolderId) {
      try {
        const resp = await fetch(`/api/asset-folders/${encodeURIComponent(state.desktopFolderId)}/refresh`, {
          method: "POST",
        });
        const data = await safeReadJson(resp);
        if (!resp.ok) {
          showError(formatApiError(data, "刷新文件夹失败"));
          return;
        }
        await applyDesktopFolderPayload(data, true);
      } catch (err) {
        showError(`刷新文件夹失败：${err.message}`);
      }
      return;
    }
    if (state.browserDirHandle) {
      try {
        const scanned = await scanBrowserDirectoryHandle(state.browserDirHandle);
        state.browserFolderFiles = scanned.winners;
        await rebuildPreviewAssetMap();
        if (scanned.warnings.length > 0) showWarnings([], scanned.warnings);
        statusText.textContent = `已刷新「${state.browserFolderName}」，当前共 ${state.previewAssetMap.size} 张可用图片。`;
      } catch (err) {
        showError(`刷新文件夹失败（请重新点文件夹图标授权）：${err.message}`);
      }
      return;
    }
    statusText.textContent = "请先点击文件夹图标导入素材文件夹，刷新可同步新增或修改的图片。";
  }

  async function addExtraAssetFiles(fileList) {
    const files = Array.from(fileList || []).filter((f) => SUPPORTED_EXTS.has(fileExt(f.name)));
    if (files.length === 0) return;
    const replaced = [];
    for (const file of files) {
      const stem = fileStem(file.name);
      const key = normCode(stem);
      if (!key) continue;
      const existed = state.previewAssetMap.has(key);
      // Rule: manually added file overrides folder AND clears previous single-item exclusion
      state.excludedCodes.delete(key);
      state.extraAddedFiles.set(key, {
        file,
        code: stem,
        filename: file.name,
        isGif: fileExt(file.name) === ".gif" || file.type === "image/gif",
      });
      if (existed) replaced.push(stem);
    }
    await rebuildPreviewAssetMap();
    if (replaced.length > 0) {
      statusText.textContent = `已用新图片替换编码：${replaced.slice(0, 6).join("、")}${replaced.length > 6 ? "…" : ""}`;
    } else {
      statusText.textContent = `已追加 ${files.length} 张图片，当前共 ${state.previewAssetMap.size} 张。`;
    }
  }

  async function clearAllAssets() {
    state.desktopFolderId = null;
    state.desktopFolderName = "";
    state.desktopFolderRevision = "";
    state.desktopFolderAssets = [];
    state.browserDirHandle = null;
    state.browserFolderName = "";
    state.browserFolderFiles.clear();
    state.extraAddedFiles.clear();
    state.excludedCodes.clear();
    state.selectedPreviewCode = "";
    await rebuildPreviewAssetMap();
    statusText.textContent = "已清空当前图片素材列表。";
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
      if (assetsMissingDot) assetsMissingDot.classList.add("hidden");
      updateOutputSummary();
      return;
    }
    const missing = needed.filter((code) => !state.previewAssetMap.has(normCode(code)));
    missingCheckBar.classList.remove("hidden");
    if (assetsMissingDot) assetsMissingDot.classList.toggle("hidden", missing.length === 0);
    if (missing.length === 0) {
      missingCheckBar.className = "check-bar ok";
      missingCheckBar.textContent = `对照检查通过：当前所需的 ${needed.length} 个编码在素材里全部齐备！`;
    } else {
      missingCheckBar.className = "check-bar warn";
      missingCheckBar.textContent = `当前素材缺少以下 ${missing.length} 个编码（合成时将自动留空）：${missing.join("、")}`;
    }
    updateOutputSummary();
  }

  // === Recent Videos History Drawer & Zero-Copy Picker ===
  function formatShortDuration(ms) {
    const totalSec = Math.max(0, Math.round((Number(ms) || 0) / 1000));
    const m = Math.floor(totalSec / 60);
    const s = totalSec % 60;
    return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
  }

  function setRecentDrawerOpen(open, persist = true) {
    const next = Boolean(open);
    state.recentDrawerOpen = next;
    if (recentVideosDrawer) recentVideosDrawer.classList.toggle("is-open", next);
    if (recentVideosBody) recentVideosBody.classList.toggle("hidden", !next);
    if (recentVideosToggleBtn) recentVideosToggleBtn.setAttribute("aria-expanded", next ? "true" : "false");
    if (persist) {
      try {
        localStorage.setItem("musec_recent_videos_open", next ? "1" : "0");
      } catch (_err) {}
    }
  }

  function renderRecentVideosUi() {
    const list = Array.isArray(state.recentVideos) ? state.recentVideos : [];
    if (recentVideosCount) recentVideosCount.textContent = String(list.length);
    if (clearRecentVideosBtn) clearRecentVideosBtn.classList.toggle("hidden", list.length === 0);

    if (recentVideosList) {
      recentVideosList.textContent = "";
      if (list.length === 0) {
        const empty = document.createElement("div");
        empty.className = "recent-empty";
        empty.textContent = "打开过的视频会自动记在这里，下次一点即开。";
        recentVideosList.appendChild(empty);
      } else {
        const frag = document.createDocumentFragment();
        for (const item of list) {
          const isCurrent = Boolean(state.videoSessionId && state.videoSessionId === item.video_id);
          const row = document.createElement("div");
          row.className = "recent-video-item";
          if (isCurrent) row.classList.add("is-current");
          row.setAttribute("role", "button");
          row.tabIndex = 0;
          const kindLabel = item.source_kind === "external" ? "原文件书签" : "本地缓存";
          row.title = `${item.filename}（${item.width}×${item.height} · ${formatShortDuration(item.duration_ms)} · ${kindLabel}）`;

          const dot = document.createElement("span");
          dot.className = "recent-video-dot";

          const meta = document.createElement("div");
          meta.className = "recent-video-meta";
          const nameEl = document.createElement("span");
          nameEl.className = "recent-video-name";
          nameEl.textContent = item.filename;
          const subEl = document.createElement("span");
          subEl.className = "recent-video-sub";
          subEl.textContent = `${item.width}×${item.height} · ${formatShortDuration(item.duration_ms)}`;
          meta.append(nameEl, subEl);

          const delBtn = document.createElement("button");
          delBtn.type = "button";
          delBtn.className = "recent-video-remove";
          delBtn.textContent = "×";
          delBtn.title = "从历史记录移除（不删除原文件）";
          delBtn.setAttribute("aria-label", `移除 ${item.filename}`);
          delBtn.addEventListener("click", async (e) => {
            e.stopPropagation();
            await removeRecentVideo(item.video_id);
          });

          const onOpen = () => activateRecentVideo(item.video_id);
          row.addEventListener("click", onOpen);
          row.addEventListener("keydown", (e) => {
            if (e.key === "Enter" || e.key === " ") {
              e.preventDefault();
              onOpen();
            }
          });

          row.append(dot, meta, delBtn);
          frag.appendChild(row);
        }
        recentVideosList.appendChild(frag);
      }
    }

    if (recentVideosSubmenu) {
      recentVideosSubmenu.textContent = "";
      if (list.length === 0) {
        const empty = document.createElement("div");
        empty.className = "ps-menu-empty";
        empty.textContent = "暂无历史视频";
        recentVideosSubmenu.appendChild(empty);
      } else {
        for (const item of list) {
          const btn = document.createElement("button");
          btn.type = "button";
          btn.className = "ps-menu-item";
          btn.setAttribute("role", "menuitem");
          const check = document.createElement("span");
          check.className = "ps-item-check";
          check.setAttribute("aria-hidden", "true");
          check.textContent = state.videoSessionId === item.video_id ? "●" : "";
          const label = document.createElement("span");
          label.className = "ps-item-label";
          label.textContent = item.filename;
          const dur = document.createElement("span");
          dur.className = "ps-item-shortcut";
          dur.textContent = formatShortDuration(item.duration_ms);
          btn.append(check, label, dur);
          btn.addEventListener("click", (e) => {
            e.stopPropagation();
            closeAllMenus();
            activateRecentVideo(item.video_id);
          });
          recentVideosSubmenu.appendChild(btn);
        }
      }
    }
  }

  async function loadRecentVideos() {
    try {
      const resp = await fetch("/api/recent-videos");
      if (!resp.ok) return;
      const data = await safeReadJson(resp);
      state.recentVideos = Array.isArray(data.videos) ? data.videos : [];
      renderRecentVideosUi();
    } catch (_err) {}
  }

  function applyServerVideoSession(data) {
    cancelActivePitchTask({ silent: true, clearResult: true });
    if (state.videoUploadController) {
      try {
        state.videoUploadController.abort();
      } catch (_err) {}
      state.videoUploadController = null;
    }
    state.videoUploadSeq += 1;
    state.videoUploading = false;
    state.videoUploadPromise = null;
    state.sourceFile = null;
    if (state.localVideoUrl) {
      URL.revokeObjectURL(state.localVideoUrl);
      state.localVideoUrl = null;
    }
    state.videoSessionId = data.video_id;
    state.currentVideoName = data.filename || "";
    state.videoWidth = data.width || 0;
    state.videoHeight = data.height || 0;
    state.videoDurationMs = data.duration_ms || 0;
    state.lastCompletedJobId = null;
    state.pxPerSec = 0;
    resetVideoEditState(state.videoDurationMs);
    setDirtyFlag("output", false);
    invalidateTimelineCache();
    closeExportDialog();
    if (openResultBtn) openResultBtn.classList.add("hidden");

    sourceVideo.src = `${data.stream_url}?t=${Date.now()}`;
    sourceVideo.playbackRate = state.playbackRate;
    applyPreviewAudioSettings();
    fetchVideoWaveform(data.video_id);
    stagePlaceholder.classList.add("hidden");
    videoStage.classList.add("has-video");
    videoMetaBadge.textContent = `${state.videoWidth}×${state.videoHeight} · ${data.fps}fps · ${(state.videoDurationMs / 1000).toFixed(1)}s`;
    videoCacheHint.textContent =
      data.source_kind === "external"
        ? "已直连原视频（零拷贝不占 C 盘）：换图或调坐标直接重新导出"
        : "源视频已就绪：改选素材文件夹或调坐标可直接重新导出，无需重传";
    statusText.textContent = `已打开历史视频「${state.currentVideoName}」。`;
    if (Array.isArray(data.recent_videos)) {
      state.recentVideos = data.recent_videos;
    }
    renderRecentVideosUi();
    recalcViewportRect();
    renderTimelineTable();
    updateOverlayVisual(true);
    updateRenderButtonLabel();
    updateOutputSummary();
  }

  async function activateRecentVideo(videoId) {
    hideError();
    try {
      const resp = await fetch(`/api/recent-videos/${encodeURIComponent(videoId)}/activate`, {
        method: "POST",
      });
      const data = await safeReadJson(resp);
      if (!resp.ok) {
        if (Array.isArray(data.videos)) {
          state.recentVideos = data.videos;
          renderRecentVideosUi();
        }
        showError(formatApiError(data, "打开历史视频失败"));
        return false;
      }
      applyServerVideoSession(data);
      return true;
    } catch (err) {
      showError(`打开历史视频失败：${err.message}`);
      return false;
    }
  }

  async function removeRecentVideo(videoId) {
    try {
      const resp = await fetch(`/api/recent-videos/${encodeURIComponent(videoId)}`, {
        method: "DELETE",
      });
      const data = await safeReadJson(resp);
      if (resp.ok && Array.isArray(data.videos)) {
        state.recentVideos = data.videos;
        renderRecentVideosUi();
      }
    } catch (_err) {}
  }

  async function clearAllRecentVideos() {
    try {
      const qs = state.videoSessionId ? `?keep_video_id=${encodeURIComponent(state.videoSessionId)}` : "";
      const resp = await fetch(`/api/recent-videos${qs}`, { method: "DELETE" });
      const data = await safeReadJson(resp);
      if (resp.ok && Array.isArray(data.videos)) {
        state.recentVideos = data.videos;
        renderRecentVideosUi();
        statusText.textContent = state.videoSessionId
          ? "已清空其他历史记录（保留当前正在编辑的视频，不会删除原文件）。"
          : "已清空历史视频记录（不会删除原文件）。";
      }
    } catch (_err) {}
  }

  async function triggerOpenVideo() {
    hideError();
    if (hasPywebviewApi() && typeof window.pywebview.api.pick_video_file === "function") {
      try {
        const res = await window.pywebview.api.pick_video_file();
        if (!res || res.cancelled) return;
        if (res.error) {
          showError(res.error);
          return;
        }
        applyServerVideoSession(res);
      } catch (err) {
        showError(`打开视频失败：${err && err.message ? err.message : err}`);
      }
      return;
    }
    if (videoInput) videoInput.click();
  }

  // === Source Video Loading & Background Session Caching ===
  async function handleVideoSelected(file) {
    if (!file) return;
    cancelActivePitchTask({ silent: true, clearResult: true });
    if (state.videoUploadController) {
      try {
        state.videoUploadController.abort();
      } catch (_err) {}
    }
    const seq = ++state.videoUploadSeq;
    const controller = new AbortController();
    state.videoUploadController = controller;

    state.sourceFile = file;
    state.currentVideoName = file.name || "";
    state.videoSessionId = null;
    state.lastCompletedJobId = null;
    state.videoWidth = 0;
    state.videoHeight = 0;
    state.videoDurationMs = 0;
    state.pxPerSec = 0;
    resetVideoEditState(0);
    setDirtyFlag("output", false);
    invalidateTimelineCache();
    closeExportDialog();
    if (openResultBtn) openResultBtn.classList.add("hidden");
    updateRenderButtonLabel();
    updateOutputSummary();

    if (state.localVideoUrl) URL.revokeObjectURL(state.localVideoUrl);
    state.localVideoUrl = URL.createObjectURL(file);

    sourceVideo.src = state.localVideoUrl;
    sourceVideo.playbackRate = state.playbackRate;
    stagePlaceholder.classList.add("hidden");
    videoStage.classList.add("has-video");
    videoMetaBadge.textContent = "读取视频信息…";
    videoCacheHint.textContent = "正在后台缓存源视频以便后续免重传换图…";
    updateTapHud();
    scheduleTrackRender();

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
          if (state.videoClips.length === 0 && state.videoDurationMs > 0) {
            state.videoClips = TC.createDefaultClips(state.videoDurationMs);
            state.selectedVideoClipId = state.videoClips[0] ? state.videoClips[0].id : null;
          }
          fetchVideoWaveform(data.video_id);
          invalidateTimelineCache();
          videoMetaBadge.textContent = `${state.videoWidth}×${state.videoHeight} · ${data.fps}fps · ${(state.videoDurationMs / 1000).toFixed(1)}s`;
          videoCacheHint.textContent = "源视频已缓存，换图或调坐标免重传";
          if (Array.isArray(data.recent_videos)) {
            state.recentVideos = data.recent_videos;
          }
          renderRecentVideosUi();
          recalcViewportRect();
          renderTimelineTable();
          updateOverlayVisual(true);
          updateRenderButtonLabel();
          updateOutputSummary();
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
    if (state.videoClips.length === 0 && state.videoDurationMs > 0) {
      state.videoClips = TC.createDefaultClips(state.videoDurationMs);
      state.selectedVideoClipId = state.videoClips[0] ? state.videoClips[0].id : null;
    }
    applyPreviewAudioSettings();
    updateEditToolbarUi();
    invalidateTimelineCache();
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
    updateOverlayVisual(true);
    updatePlayheadPosition(false);
    updateOutputSummary();
  });

  // === Non-Destructive Single-Video EDL, Audio Controls & Waveform Helpers (Spec 011) ===
  function getSourceVideoDurationMs() {
    if (state.videoDurationMs > 0) return state.videoDurationMs;
    if (Number.isFinite(sourceVideo.duration) && sourceVideo.duration > 0) {
      return Math.round(sourceVideo.duration * 1000);
    }
    return 0;
  }

  function getEffectiveOutputDurationMs() {
    return TC.getOutputDurationMs(state.videoClips, getSourceVideoDurationMs());
  }

  function getCurrentOutputMs() {
    const srcMs = Math.round((sourceVideo.currentTime || 0) * 1000);
    if (state.videoClips.length === 0) return Math.max(0, srcMs);
    return TC.sourceToOutputMs(state.videoClips, srcMs);
  }

  function seekToOutputMs(outMs) {
    if (!sourceVideo.src) return;
    const totalOut = getEffectiveOutputDurationMs();
    const clampedOut = Math.max(0, Math.min(totalOut, Math.round(Number(outMs) || 0)));
    if (state.videoClips.length > 0) {
      const mapped = TC.outputToSourceMs(state.videoClips, clampedOut);
      if (mapped) {
        sourceVideo.currentTime = mapped.sourceMs / 1000;
        return;
      }
    }
    sourceVideo.currentTime = clampedOut / 1000;
  }

  function hasEffectiveVideoEdits() {
    return TC.isEditPlanModified(state.videoClips, state.editAudio, getSourceVideoDurationMs());
  }

  function buildCurrentEditPlanPayload() {
    if (!hasEffectiveVideoEdits() || state.videoClips.length === 0) return null;
    return {
      clips: state.videoClips.map((c) => ({
        clip_id: c.id,
        source_start_ms: Math.round(c.sourceStartMs),
        source_end_ms: Math.round(c.sourceEndMs),
      })),
      audio_volume: Number(state.editAudio.volume),
      audio_muted: Boolean(state.editAudio.muted),
      fade_in_ms: Math.round(state.editAudio.fadeInMs || 0),
      fade_out_ms: Math.round(state.editAudio.fadeOutMs || 0),
      seam_declick_ms: 8,
    };
  }

  function closeAudioEditPop() {
    if (audioEditPop) audioEditPop.classList.add("hidden");
    if (audioEditMenuBtn) audioEditMenuBtn.setAttribute("aria-expanded", "false");
  }

  function applyPreviewAudioSettings() {
    const vol = Number.isFinite(state.editAudio.volume) ? state.editAudio.volume : 1.0;
    sourceVideo.muted = Boolean(state.editAudio.muted) || vol <= 0;
    // HTML5 <video>.volume strictly accepts [0.0, 1.0]; clamp >100% boost safely for preview.
    sourceVideo.volume = Math.max(0, Math.min(1, vol));
  }

  function syncAudioEditUi() {
    const pct = Math.round((Number.isFinite(state.editAudio.volume) ? state.editAudio.volume : 1.0) * 100);
    if (editAudioVolSlider) editAudioVolSlider.value = String(pct);
    if (editAudioVolVal) editAudioVolVal.textContent = state.editAudio.muted ? "静音" : `${pct}%`;
    if (editAudioBoostHint) editAudioBoostHint.classList.toggle("hidden", state.editAudio.muted || pct <= 100);
    if (editAudioMuted) editAudioMuted.checked = Boolean(state.editAudio.muted);
    if (editFadeInSec) editFadeInSec.value = ((state.editAudio.fadeInMs || 0) / 1000).toFixed(1).replace(/\.0$/, "");
    if (editFadeOutSec) editFadeOutSec.value = ((state.editAudio.fadeOutMs || 0) / 1000).toFixed(1).replace(/\.0$/, "");
    const hasAudioFx =
      state.editAudio.muted ||
      Math.abs(state.editAudio.volume - 1.0) > 1e-4 ||
      state.editAudio.fadeInMs > 0 ||
      state.editAudio.fadeOutMs > 0;
    if (audioEditMenuBtn) audioEditMenuBtn.classList.toggle("is-active-edit", hasAudioFx);
    if (audioEditBtnLabel) {
      audioEditBtnLabel.textContent = state.editAudio.muted ? "静音" : pct !== 100 ? `${pct}%` : "音频";
    }
  }

  function updateEditToolbarUi() {
    const hasVideo = Boolean(sourceVideo.src && getSourceVideoDurationMs() > 0 && state.videoClips.length > 0);
    if (splitClipBtn) splitClipBtn.disabled = !hasVideo;
    if (trimInBtn) trimInBtn.disabled = !hasVideo;
    if (trimOutBtn) trimOutBtn.disabled = !hasVideo;
    if (audioEditMenuBtn) audioEditMenuBtn.disabled = !hasVideo;
    if (deleteClipBtn) deleteClipBtn.disabled = !hasVideo || state.videoClips.length <= 1 || !state.selectedVideoClipId;
    if (resetEditBtn) resetEditBtn.classList.toggle("hidden", !hasVideo || !hasEffectiveVideoEdits());
    syncAudioEditUi();
  }

  function resetVideoEditState(sourceDurationMs) {
    state.videoClips = sourceDurationMs > 0 ? TC.createDefaultClips(sourceDurationMs) : [];
    state.selectedVideoClipId = state.videoClips[0] ? state.videoClips[0].id : null;
    state.editAudio = { volume: 1.0, muted: false, fadeInMs: 0, fadeOutMs: 0 };
    state.waveformPeaks = [];
    state.waveformDurationMs = 0;
    state.waveformVideoId = null;
    state.isSeekingClipJump = false;
    if (state.clipJumpTimer) {
      clearTimeout(state.clipJumpTimer);
      state.clipJumpTimer = null;
    }
    setDirtyFlag("edit", false);
    closeAudioEditPop();
    applyPreviewAudioSettings();
    updateEditToolbarUi();
  }

  async function fetchVideoWaveform(videoId) {
    if (!videoId) return;
    try {
      const resp = await fetch(`/api/videos/${encodeURIComponent(videoId)}/waveform?bins=1000`);
      if (!resp.ok) return;
      const data = await safeReadJson(resp);
      if (videoId !== state.videoSessionId) return;
      state.waveformVideoId = videoId;
      state.waveformPeaks = data && data.has_audio && Array.isArray(data.peaks) ? data.peaks : [];
      state.waveformDurationMs = Number(data && data.duration_ms) || getSourceVideoDurationMs();
      scheduleTrackRender();
    } catch (_err) {}
  }

  function commitClipEdit(nextClips, { statusMessage = "", selectClipId = null, keepOutMs = null } = {}) {
    const oldClips = state.videoClips;
    const prevOutMs = keepOutMs != null ? keepOutMs : getCurrentOutputMs();
    pushTimelineUndoSnapshot();
    state.videoClips = nextClips.map((c) => ({ ...c }));
    if (state.timeline.length > 0) {
      state.timeline = TC.remapTimelineEventsForEdit(state.timeline, oldClips, state.videoClips);
      setDirtyFlag("timeline", true);
    }
    const stillExists = selectClipId && state.videoClips.some((c) => c.id === selectClipId);
    state.selectedVideoClipId = stillExists
      ? selectClipId
      : state.videoClips[0]
        ? state.videoClips[0].id
        : null;
    invalidateTimelineCache();
    setDirtyFlag("edit", hasEffectiveVideoEdits());
    updateEditToolbarUi();
    seekToOutputMs(Math.min(prevOutMs, getEffectiveOutputDurationMs()));
    updateTimeUi();
    renderTimelineTable();
    updateMissingCheck();
    updateOverlayVisual(true);
    updatePlayheadPosition(false);
    updateOutputSummary();
    if (statusMessage) statusText.textContent = statusMessage;
  }

  function splitAtPlayhead() {
    if (!sourceVideo.src || state.videoClips.length === 0) return;
    hideError();
    const outMs = getCurrentOutputMs();
    const res = TC.splitClipAtOutputMs(state.videoClips, outMs, TC.MIN_VIDEO_CLIP_MS);
    if (!res.ok) {
      statusText.textContent = res.reason || "当前位置无法分割。";
      return;
    }
    commitClipEdit(res.clips, {
      selectClipId: res.rightId,
      keepOutMs: outMs,
      statusMessage: `已分割（${formatSec(outMs)}s，共 ${res.clips.length} 段）`,
    });
  }

  function deleteSelectedVideoClip() {
    if (!sourceVideo.src || state.videoClips.length === 0) return;
    hideError();
    const res = TC.deleteClipRipple(state.videoClips, state.selectedVideoClipId);
    if (!res.ok) {
      statusText.textContent = res.reason || "至少保留 1 段有效视频。";
      return;
    }
    const nextIdx = Math.min(res.deletedIndex || 0, res.clips.length - 1);
    const nextSel = res.clips[nextIdx] ? res.clips[nextIdx].id : null;
    const ranges = TC.getClipOutputRanges(res.clips);
    const seamOutMs = ranges[nextIdx] ? ranges[nextIdx].outputStartMs : 0;
    commitClipEdit(res.clips, {
      selectClipId: nextSel,
      keepOutMs: seamOutMs,
      statusMessage: "已波纹删除选中片段",
    });
  }

  function trimVideoInOut(edge) {
    if (!sourceVideo.src || state.videoClips.length === 0) return;
    hideError();
    const outMs = getCurrentOutputMs();
    const res = TC.trimToInOutAtOutputMs(state.videoClips, edge, outMs, TC.MIN_VIDEO_CLIP_MS);
    if (!res.ok) {
      statusText.textContent = res.reason || "当前位置无法裁剪。";
      return;
    }
    const nextOut = edge === "in" ? 0 : TC.getOutputDurationMs(res.clips);
    commitClipEdit(res.clips, {
      selectClipId: res.clips[0] ? res.clips[0].id : null,
      keepOutMs: nextOut,
      statusMessage: edge === "in" ? "已标记入点" : "已标记出点",
    });
  }

  function resetAllVideoEdits() {
    const srcDur = getSourceVideoDurationMs();
    if (!srcDur) return;
    hideError();
    const fullClips = TC.createDefaultClips(srcDur);
    pushTimelineUndoSnapshot();
    const oldClips = state.videoClips;
    state.videoClips = fullClips;
    state.selectedVideoClipId = fullClips[0] ? fullClips[0].id : null;
    state.editAudio = { volume: 1.0, muted: false, fadeInMs: 0, fadeOutMs: 0 };
    if (state.timeline.length > 0) {
      state.timeline = TC.remapTimelineEventsForEdit(state.timeline, oldClips, state.videoClips);
      setDirtyFlag("timeline", true);
    }
    invalidateTimelineCache();
    setDirtyFlag("edit", false);
    applyPreviewAudioSettings();
    updateEditToolbarUi();
    seekToOutputMs(0);
    updateTimeUi();
    renderTimelineTable();
    updateMissingCheck();
    updateOverlayVisual(true);
    updatePlayheadPosition(false);
    updateOutputSummary();
    statusText.textContent = "已重置视频剪辑与音频";
  }

  function enforceEditedPlaybackStep() {
    if (sourceVideo.paused || sourceVideo.ended || state.isSeekingClipJump || state.videoClips.length === 0) {
      return;
    }
    const clips = state.videoClips;
    const srcMs = (sourceVideo.currentTime || 0) * 1000;
    const first = clips[0];
    if (srcMs < first.sourceStartMs - 20) {
      triggerClipJumpSeek(first.sourceStartMs);
      return;
    }
    for (let i = 0; i < clips.length; i++) {
      const c = clips[i];
      if (srcMs < c.sourceStartMs) {
        triggerClipJumpSeek(c.sourceStartMs);
        return;
      }
      if (srcMs <= c.sourceEndMs) {
        if (srcMs >= c.sourceEndMs - 35) {
          if (i + 1 < clips.length) {
            triggerClipJumpSeek(clips[i + 1].sourceStartMs);
          } else {
            sourceVideo.pause();
            sourceVideo.currentTime = c.sourceEndMs / 1000;
            syncPlayPauseButtonUi(false);
            updateTimeUi();
            updatePlayheadPosition(false);
          }
        }
        return;
      }
    }
    const last = clips[clips.length - 1];
    sourceVideo.pause();
    sourceVideo.currentTime = last.sourceEndMs / 1000;
    syncPlayPauseButtonUi(false);
    updateTimeUi();
    updatePlayheadPosition(false);
  }

  function triggerClipJumpSeek(targetSourceMs) {
    if (state.isSeekingClipJump) return;
    state.isSeekingClipJump = true;
    if (state.clipJumpTimer) clearTimeout(state.clipJumpTimer);
    sourceVideo.currentTime = Math.max(0, targetSourceMs / 1000);
    state.clipJumpTimer = setTimeout(() => {
      state.isSeekingClipJump = false;
      state.clipJumpTimer = null;
    }, 160);
  }

  function togglePlayPause() {
    if (!sourceVideo.src) return;
    if (sourceVideo.paused) {
      const outDur = getEffectiveOutputDurationMs();
      if (state.videoClips.length > 0 && (getCurrentOutputMs() >= outDur - 45 || sourceVideo.ended)) {
        seekToOutputMs(0);
      }
      sourceVideo.play().catch(() => {});
    } else {
      sourceVideo.pause();
    }
    playPauseBtn.blur();
  }

  playPauseBtn.addEventListener("click", togglePlayPause);
  seekBackBtn.addEventListener("click", () => {
    seekToOutputMs(Math.max(0, getCurrentOutputMs() - 2000));
    seekBackBtn.blur();
    updateTimeUi();
    updateOverlayVisual();
    highlightActiveTimelineRow();
    updatePlayheadPosition(false);
  });
  seekFwdBtn.addEventListener("click", () => {
    const durMs = getEffectiveOutputDurationMs();
    seekToOutputMs(Math.min(durMs, getCurrentOutputMs() + 2000));
    seekFwdBtn.blur();
    updateTimeUi();
    updateOverlayVisual();
    highlightActiveTimelineRow();
    updatePlayheadPosition(false);
  });

  seekSlider.addEventListener("pointerdown", () => {
    state.isScrubbingSlider = true;
  });
  window.addEventListener("pointerup", () => {
    if (state.isScrubbingSlider) {
      state.isScrubbingSlider = false;
      updateTimeUi();
    }
  });
  window.addEventListener("pointercancel", () => {
    state.isScrubbingSlider = false;
  });
  seekSlider.addEventListener("change", () => {
    state.isScrubbingSlider = false;
    updateTimeUi();
  });
  seekSlider.addEventListener("input", () => {
    const durMs = getEffectiveOutputDurationMs();
    if (durMs <= 0) return;
    seekToOutputMs((Number(seekSlider.value) / 1000) * durMs);
    updateTimeUi();
    updateOverlayVisual();
    highlightActiveTimelineRow();
    updatePlayheadPosition(false);
  });

  sourceVideo.addEventListener("play", () => {
    syncPlayPauseButtonUi(true);
    startPlayheadLoop();
  });
  sourceVideo.addEventListener("pause", () => {
    syncPlayPauseButtonUi(false);
    stopPlayheadLoop();
  });
  sourceVideo.addEventListener("ended", () => {
    syncPlayPauseButtonUi(false);
    stopPlayheadLoop();
  });
  sourceVideo.addEventListener("seeked", () => {
    state.isSeekingClipJump = false;
    if (state.clipJumpTimer) {
      clearTimeout(state.clipJumpTimer);
      state.clipJumpTimer = null;
    }
    updateTimeUi();
    updateOverlayVisual();
    highlightActiveTimelineRow();
    updatePlayheadPosition(false);
  });
  sourceVideo.addEventListener("timeupdate", () => {
    enforceEditedPlaybackStep();
    if (state.playheadRaf !== null) return;
    updateTimeUi();
    updateOverlayVisual();
    highlightActiveTimelineRow();
    updatePlayheadPosition(false);
  });

  function updateTimeUi() {
    const cur = getCurrentOutputMs() / 1000;
    const dur = getEffectiveOutputDurationMs() / 1000;
    const nextText = `${formatClock(cur)} / ${formatClock(dur)}`;
    if (nextText !== state.lastTimeDisplayStr) {
      state.lastTimeDisplayStr = nextText;
      timeDisplay.textContent = nextText;
    }
    if (dur > 0 && !state.isScrubbingSlider) {
      seekSlider.value = String(Math.round((cur / dur) * 1000));
    }
  }

  if (speedMenuBtn) {
    speedMenuBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      const willOpen = speedGroup.classList.contains("hidden");
      closeTlMoreMenu();
      speedGroup.classList.toggle("hidden", !willOpen);
      speedMenuBtn.setAttribute("aria-expanded", willOpen ? "true" : "false");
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
      const active = b === btn;
      b.classList.toggle("active", active);
      b.setAttribute("aria-checked", active ? "true" : "false");
    }
    if (speedMenuLabel) speedMenuLabel.textContent = btn.textContent.trim();
    closeSpeedMenu();
    btn.blur();
  });

  document.addEventListener("click", (e) => {
    if (speedGroup && !speedGroup.classList.contains("hidden") && !e.target.closest(".speed-menu")) {
      closeSpeedMenu();
    }
    if (tlMorePop && tlMorePop.classList.contains("is-open") && !e.target.closest("#tlMoreMenu")) {
      closeTlMoreMenu();
    }
    if (audioEditPop && !audioEditPop.classList.contains("hidden") && !e.target.closest("#audioEditMenu")) {
      closeAudioEditPop();
    }
    if (state.openMenuId && appMenubar && !appMenubar.contains(e.target)) {
      closeAllMenus();
    }
  });

  if (appMenubar) {
    appMenubar.addEventListener("click", (e) => {
      const trigger = e.target.closest(".ps-menu-trigger");
      if (trigger) {
        e.stopPropagation();
        const root = trigger.closest(".ps-menu-root");
        const menuId = root ? root.dataset.menu : null;
        if (state.openMenuId === menuId) {
          closeAllMenus();
        } else if (menuId) {
          openMenu(menuId);
        }
        return;
      }
      const item = e.target.closest(".ps-menu-item");
      if (!item || item.disabled || item.classList.contains("ps-submenu-trigger")) return;
      if (item.id === "shutdownBtn" || item.id === "themeToggleBtn") {
        closeAllMenus();
        return;
      }
      const helpTopic = item.dataset.help;
      if (helpTopic) {
        openHelpDialog(helpTopic);
        return;
      }
      const cmd = item.dataset.cmd;
      if (cmd) executeMenuCommand(cmd);
    });

    appMenubar.addEventListener("mouseover", (e) => {
      if (!state.openMenuId) return;
      const trigger = e.target.closest(".ps-menu-trigger");
      if (!trigger) return;
      const root = trigger.closest(".ps-menu-root");
      const menuId = root ? root.dataset.menu : null;
      if (menuId && menuId !== state.openMenuId) openMenu(menuId);
    });
  }

  if (closeHelpDialogBtn) closeHelpDialogBtn.addEventListener("click", closeHelpDialog);
  if (okHelpDialogBtn) okHelpDialogBtn.addEventListener("click", closeHelpDialog);
  if (helpDialog) {
    helpDialog.addEventListener("click", (e) => {
      if (e.target === helpDialog) closeHelpDialog();
    });
  }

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

    const leftPx = x * scale;
    const topPx = y * scale;
    const boxW = Math.max(18, drawW * scale);
    const boxH = Math.max(18, drawH * scale);
    const vpW = state.viewportRect.width || 0;
    const vpH = state.viewportRect.height || 0;
    const nearTop = topPx < 26;
    const clampInside = nearTop && vpH > 0 && topPx + boxH > vpH - 26;
    const alignRight = vpW > 0 && leftPx + 148 > vpW;

    stickerBox.style.left = `${leftPx}px`;
    stickerBox.style.top = `${topPx}px`;
    stickerBox.style.width = `${boxW}px`;
    stickerBox.style.height = `${boxH}px`;
    stickerBox.classList.toggle("hud-inside", nearTop);
    stickerBox.classList.toggle("hud-clamp-in", clampInside);
    stickerBox.classList.toggle("hud-align-right", alignRight);
    stickerHud.textContent = `X:${x} Y:${y} · ${dims.w}×${dims.h}`;

    if (inspectorSummaryText) {
      const mode = scaleMode.value;
      const scaleLabel =
        mode === "ratio"
          ? `${(parseFloat(scaleRatio.value) || 1).toFixed(2)}×`
          : mode === "width"
            ? `W${dims.w}`
            : mode === "height"
              ? `H${dims.h}`
              : `${dims.w}×${dims.h}`;
      inspectorSummaryText.textContent = `X:${x} · Y:${y} · ${scaleLabel}`;
    }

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

  function updateOverlayVisual(force = false) {
    const curMs = getCurrentOutputMs();
    const active = findActiveTimelineEntry(curMs);
    const activeKey = active ? `${active.entry.id}:${active.entry.code}` : `none:${state.selectedPreviewCode}`;
    if (!force && activeKey === state.lastOverlayActiveKey) return;
    state.lastOverlayActiveKey = activeKey;

    let assetEntry = null;
    let isLive = false;
    if (active && active.entry.code) {
      assetEntry = state.previewAssetMap.get(normCode(active.entry.code)) || null;
      isLive = true;
      activePreviewTag.textContent = assetEntry
        ? `当前预览：${active.entry.code}`
        : `当前时间点：${active.entry.code}（缺图留空）`;
    } else {
      assetEntry = state.previewAssetMap.get(state.selectedPreviewCode) || state.previewAssetMap.values().next().value || null;
      activePreviewTag.textContent =
        active && !active.entry.code
          ? "当前预览：清屏留白"
          : assetEntry
            ? `参考预览：${assetEntry.displayCode}`
            : "当前预览：参考定位框";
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

  let dragState = null;

  stickerBox.addEventListener("pointerdown", (e) => {
    if (!state.viewportRect.scale) return;
    e.preventDefault();
    const isResize = e.target === resizeHandle || resizeHandle.contains(e.target);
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
      moved: false,
    };
    stickerBox.classList.add("is-dragging");
    stickerBox.setPointerCapture(e.pointerId);
  });

  stickerBox.addEventListener("pointermove", (e) => {
    if (!dragState || e.pointerId !== dragState.pointerId) return;
    const { scale } = state.viewportRect;
    if (!scale) return;
    const dxPx = (e.clientX - dragState.startClientX) / scale;
    const dyPx = (e.clientY - dragState.startClientY) / scale;
    if (Math.abs(dxPx) >= 0.5 || Math.abs(dyPx) >= 0.5) dragState.moved = true;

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
      stickerBox.classList.remove("is-dragging");
      if (dragState.moved) {
        setDirtyFlag("layout", true);
      }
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
    el.addEventListener("input", () => {
      updateOverlayBoxGeometry();
      setDirtyFlag("layout", true);
    });
  }
  scaleMode.addEventListener("change", () => {
    syncScaleInputs();
    setDirtyFlag("layout", true);
    scaleMode.blur();
  });

  if (resetPosBtn) {
    resetPosBtn.addEventListener("click", () => {
      xInput.value = "40";
      yInput.value = "40";
      updateOverlayBoxGeometry();
      setDirtyFlag("layout", true);
      resetPosBtn.blur();
    });
  }

  // === Manual Tap Timing & Editable Timeline ===
  function parseQueueText() {
    const raw = codeQueueInput.value || "";
    const tokens = raw
      .split(/[\r\n,，\t ]+/)
      .map((t) => t.trim())
      .filter((t) => t.length > 0);
    state.queueCodes = tokens;
    if (state.queueCursor > tokens.length) state.queueCursor = tokens.length;
    updateTapHud();
    updateMissingCheck();
  }

  function updateTapHud() {
    const len = state.queueCodes.length;
    const cur = state.queueCursor;
    const hasQueue = len > 0;
    const nextToken = cur < len ? state.queueCodes[cur] : "";

    if (prevCodeDisplay) prevCodeDisplay.textContent = cur > 0 ? state.queueCodes[cur - 1] : "—";
    if (currCodeDisplay) currCodeDisplay.textContent = cur < len ? nextToken : "已打完";
    if (nextCodeDisplay) nextCodeDisplay.textContent = cur + 1 < len ? state.queueCodes[cur + 1] : "—";
    if (tapQueuePreview) tapQueuePreview.classList.toggle("hidden", !hasQueue);

    if (queueProgressText) {
      queueProgressText.textContent = hasQueue ? `进度 ${cur} / ${len}` : "进度 0 / 0";
    }
    if (resetQueuePtrBtn) {
      resetQueuePtrBtn.classList.toggle("hidden", !hasQueue || cur === 0);
    }
    if (stampNextLabel) {
      stampNextLabel.textContent = !hasQueue ? "打下一拍" : cur < len ? `打拍 · ${nextToken}` : "已打完";
    }

    if (tapControlsWrap) {
      tapControlsWrap.classList.toggle("hidden", state.timelineMode !== "tap");
    } else if (tapToolbarGroup) {
      tapToolbarGroup.classList.toggle("hidden", state.timelineMode !== "tap");
    }
    if (nextBeatOverlay && nextBeatCode) {
      const showNextBeat = state.timelineMode === "tap" && Boolean(sourceVideo.src) && hasQueue && cur < len;
      nextBeatOverlay.classList.toggle("hidden", !showNextBeat);
      if (showNextBeat) nextBeatCode.textContent = nextToken;
    }
  }

  function getResolvedTimeline() {
    const totalDur = getEffectiveOutputDurationMs() || null;
    const durKey = totalDur == null ? -1 : totalDur;
    if (
      state.resolvedCache &&
      state.resolvedCacheVersion === state.timelineVersion &&
      state.resolvedCacheDur === durKey &&
      state.resolvedCacheLen === state.timeline.length
    ) {
      return state.resolvedCache;
    }
    const resolved = TC.resolveTimeline(state.timeline, totalDur);
    state.resolvedCache = resolved;
    state.resolvedCacheVersion = state.timelineVersion;
    state.resolvedCacheDur = durKey;
    state.resolvedCacheLen = state.timeline.length;
    return resolved;
  }

  function stampNextCode() {
    if (!sourceVideo.src) {
      showError("请先选择源视频，再开始手动打轴。");
      return;
    }
    hideError();
    parseQueueText();
    if (state.queueCodes.length === 0) {
      setLeftTab("source");
      setTimelineMode("tap");
      codeQueueInput.focus();
      showError("请先在左侧「手动打轴」填入按顺序排好的编码清单。");
      return;
    }
    if (state.queueCursor >= state.queueCodes.length) {
      statusText.textContent = "清单里的编码已经全部打完啦！可以按 C 清屏收尾，或在下方表格微调。";
      return;
    }
    pushTimelineUndoSnapshot();
    const rawToken = state.queueCodes[state.queueCursor];
    const code = isClearToken(rawToken) ? "" : rawToken;
    const nowMs = getCurrentOutputMs();
    state.timeline.push({ id: state.nextEntryId++, startMs: nowMs, endMs: null, code, fromQueue: true });
    invalidateTimelineCache();
    setDirtyFlag("timeline", true);
    state.queueCursor += 1;
    updateTapHud();
    renderTimelineTable();
    updateMissingCheck();
    updateOverlayVisual(true);
  }

  function stampClearPoint() {
    if (!sourceVideo.src) {
      showError("请先选择源视频再打清屏时间点。");
      return;
    }
    hideError();
    pushTimelineUndoSnapshot();
    const nowMs = getCurrentOutputMs();
    state.timeline.push({ id: state.nextEntryId++, startMs: nowMs, endMs: null, code: "", fromQueue: false });
    invalidateTimelineCache();
    setDirtyFlag("timeline", true);
    renderTimelineTable();
    updateOutputSummary();
    updateOverlayVisual(true);
  }

  function undoLastStamp() {
    if (state.timeline.length === 0) return;
    pushTimelineUndoSnapshot();
    let maxIdx = 0;
    for (let i = 1; i < state.timeline.length; i++) {
      if (state.timeline[i].id > state.timeline[maxIdx].id) maxIdx = i;
    }
    const [removed] = state.timeline.splice(maxIdx, 1);
    invalidateTimelineCache();
    setDirtyFlag("timeline", true);
    if (removed.fromQueue && state.queueCursor > 0) state.queueCursor -= 1;
    if (rewindOnUndo.checked && sourceVideo.src) {
      seekToOutputMs(Math.max(0, removed.startMs - 1000));
      updateTimeUi();
    }
    updateTapHud();
    renderTimelineTable();
    updateMissingCheck();
    updateOverlayVisual(true);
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
      emptyTd.textContent = "暂无时间点";
      emptyTr.appendChild(emptyTd);
      timelineBody.appendChild(emptyTr);
      updateOutputSummary();
      scheduleTrackRender();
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
            pushTimelineUndoSnapshot();
            target.endMs = null;
            invalidateTimelineCache();
            setDirtyFlag("timeline", true);
            renderTimelineTable();
            updateOverlayVisual(true);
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
          pushTimelineUndoSnapshot();
          target.startMs = Math.round(sec * 1000);
          if (target.endMs != null && target.startMs >= target.endMs) target.endMs = null;
          invalidateTimelineCache();
          setDirtyFlag("timeline", true);
          renderTimelineTable();
          updateOverlayVisual(true);
        }
      });

      endInput.addEventListener("change", () => {
        const target = state.timeline.find((e) => e.id === row.id);
        if (!target) return;
        const raw = endInput.value.trim();
        if (!raw) {
          hideError();
          pushTimelineUndoSnapshot();
          target.endMs = null;
        } else {
          const sec = parseFloat(raw);
          if (!Number.isFinite(sec) || sec * 1000 <= target.startMs) {
            showError("结束时间必须大于开始时间，已恢复原值。");
            renderTimelineTable();
            return;
          }
          hideError();
          pushTimelineUndoSnapshot();
          target.endMs = Math.round(sec * 1000);
        }
        invalidateTimelineCache();
        setDirtyFlag("timeline", true);
        renderTimelineTable();
        updateOverlayVisual(true);
      });

      codeInput.addEventListener("change", () => {
        const target = state.timeline.find((e) => e.id === row.id);
        if (target) {
          pushTimelineUndoSnapshot();
          const val = codeInput.value.trim();
          target.code = isClearToken(val) ? "" : val;
          codeInput.value = target.code;
          invalidateTimelineCache();
          setDirtyFlag("timeline", true);
          updateMissingCheck();
          scheduleTrackRender();
          updateOverlayVisual(true);
        }
      });

      jumpBtn.addEventListener("click", () => {
        if (sourceVideo.src) {
          seekToOutputMs(row.startMs);
          updateTimeUi();
          updateOverlayVisual(true);
          highlightActiveTimelineRow();
          updatePlayheadPosition(false);
        }
        jumpBtn.blur();
      });

      delBtn.addEventListener("click", () => {
        pushTimelineUndoSnapshot();
        state.timeline = state.timeline.filter((e) => e.id !== row.id);
        invalidateTimelineCache();
        setDirtyFlag("timeline", true);
        renderTimelineTable();
        updateMissingCheck();
        updateOverlayVisual(true);
      });

      timelineBody.appendChild(tr);
    });

    highlightActiveTimelineRow();
    updateOutputSummary();
    scheduleTrackRender();
  }

  function highlightActiveTimelineRow() {
    const curMs = getCurrentOutputMs();
    const active = findActiveTimelineEntry(curMs);
    const activeId = active ? String(active.entry.id) : null;
    for (const tr of timelineBody.querySelectorAll("tr[data-entry-id]")) {
      tr.classList.toggle("active-row", tr.dataset.entryId === activeId);
    }
    state.activeClipId = activeId;
    syncActiveClipHighlight(activeId);
  }

  // === Visual Timeline Track View ===
  function getClipColor(code) {
    return CLIP_PALETTE[TC.clipColorIndex(code, CLIP_PALETTE.length)];
  }

  function getTrackTotalDurationMs(resolvedArg = null) {
    const resolved = resolvedArg || getResolvedTimeline();
    const vidDur = getEffectiveOutputDurationMs();
    return TC.getTrackTotalDurationMs(resolved, vidDur);
  }

  function getEffectivePxPerSec(totalMs) {
    const scrollW = tlScroll ? tlScroll.clientWidth : 640;
    return TC.getEffectivePxPerSec(state.pxPerSec, totalMs, scrollW);
  }

  function renderRuler(totalMs, pps) {
    if (!tlRuler) return;
    const chosen = TC.pickRulerStep(pps);
    const minorStep = chosen.minor;
    const ratio = Math.max(1, Math.round(chosen.major / minorStep));
    const showTenths = chosen.major < 1;
    const scrollLeft = tlScroll ? tlScroll.scrollLeft : 0;
    const viewW = tlScroll ? tlScroll.clientWidth : 640;
    const range = TC.computeVisibleTickRange(totalMs, pps, minorStep, scrollLeft, viewW);

    state.trackLayout.minorStep = minorStep;
    state.trackLayout.majorStep = chosen.major;
    state.trackLayout.showTenths = showTenths;
    state.trackLayout.tickWinMinPx = range.windowMinPx;
    state.trackLayout.tickWinMaxPx = range.windowMaxPx;

    tlRuler.textContent = "";
    const frag = document.createDocumentFragment();
    for (let k = range.startTick; k <= range.endTick; k++) {
      const sec = k * minorStep;
      const isMajor = k % ratio === 0;
      const tick = document.createElement("div");
      tick.className = isMajor ? "tl-tick tl-tick-major" : "tl-tick";
      tick.style.left = `${(sec * pps).toFixed(2)}px`;
      if (isMajor) {
        const label = document.createElement("span");
        label.className = "tl-tick-label";
        label.textContent = TC.formatRulerTime(sec, showTenths);
        tick.appendChild(label);
      }
      frag.appendChild(tick);
    }
    tlRuler.appendChild(frag);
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

  function scheduleTrackRender() {
    if (state.tlView !== "track") {
      state.trackDirty = true;
      return;
    }
    if (state.trackRenderRaf !== null) return;
    state.trackRenderRaf = requestAnimationFrame(() => {
      state.trackRenderRaf = null;
      renderTrackView();
    });
  }

  function renderTrackView() {
    if (!tlContent || !tlRuler || !tlClips) return;
    if (state.trackRenderRaf !== null) {
      cancelAnimationFrame(state.trackRenderRaf);
      state.trackRenderRaf = null;
    }
    state.trackDirty = false;

    const resolved = getResolvedTimeline();
    const totalMs = getTrackTotalDurationMs(resolved);
    const pps = getEffectivePxPerSec(totalMs);
    const scrollW = tlScroll ? tlScroll.clientWidth : 640;
    const contentW = Math.max(scrollW, Math.ceil((totalMs / 1000) * pps) + TC.TL_RIGHT_PAD_PX);
    state.lastTrackScrollWidth = scrollW;
    state.trackLayout.totalMs = totalMs;
    state.trackLayout.pps = pps;
    state.trackLayout.contentW = contentW;
    tlContent.style.width = `${contentW}px`;

    renderRuler(totalMs, pps);

    const srcDur = getSourceVideoDurationMs();
    const outDur = getEffectiveOutputDurationMs();
    if (tlVideoBar) {
      tlVideoBar.textContent = "";
      if (sourceVideo.src && outDur > 0 && state.videoClips.length > 0) {
        tlVideoBar.classList.remove("hidden");
        const ranges = TC.getClipOutputRanges(state.videoClips);
        const fname = state.sourceFile ? state.sourceFile.name : state.currentVideoName || "源视频";
        const isLightTheme = document.documentElement.getAttribute("data-theme") === "light";
        const waveFill = isLightTheme ? "rgba(47, 111, 228, 0.34)" : "rgba(61, 139, 255, 0.36)";
        const vFrag = document.createDocumentFragment();
        for (const r of ranges) {
          const leftPx = (r.outputStartMs / 1000) * pps;
          const widthPx = Math.max(8, (r.durationMs / 1000) * pps);
          const block = document.createElement("div");
          block.className = "tl-vclip";
          if (state.selectedVideoClipId === r.id) block.classList.add("is-selected");
          block.dataset.clipId = r.id;
          block.style.left = `${leftPx.toFixed(2)}px`;
          block.style.width = `${widthPx.toFixed(2)}px`;
          block.title = `${fname} · 源 ${formatSec(r.sourceStartMs)}s → ${formatSec(r.sourceEndMs)}s（时长 ${formatSec(r.durationMs)}s）`;

          if (state.waveformPeaks.length > 0 && state.waveformDurationMs > 0 && widthPx >= 12) {
            const canvas = document.createElement("canvas");
            canvas.className = "tl-vclip-wave";
            const cw = Math.max(16, Math.min(2048, Math.round(widthPx)));
            const ch = 28;
            canvas.width = cw;
            canvas.height = ch;
            const ctx = canvas.getContext("2d");
            if (ctx) {
              ctx.fillStyle = waveFill;
              const peaks = state.waveformPeaks;
              const totalBins = peaks.length;
              const wfDur = state.waveformDurationMs;
              const bStart = Math.max(0, Math.floor((r.sourceStartMs / wfDur) * totalBins));
              const bEnd = Math.min(totalBins, Math.ceil((r.sourceEndMs / wfDur) * totalBins));
              const span = Math.max(1, bEnd - bStart);
              const step = Math.max(1, Math.floor(cw / Math.min(cw, span)));
              for (let x = 0; x < cw; x += step) {
                const idx0 = bStart + Math.floor((x / cw) * span);
                const idx1 = Math.min(bEnd, Math.max(idx0 + 1, bStart + Math.ceil(((x + step) / cw) * span)));
                let pk = 0;
                for (let k = idx0; k < idx1; k++) {
                  if (peaks[k] > pk) pk = peaks[k];
                }
                const barH = Math.max(1, Math.round(pk * (ch - 4)));
                ctx.fillRect(x, Math.floor((ch - barH) / 2), Math.max(1, step - 1), barH);
              }
            }
            block.appendChild(canvas);
          }

          const lbl = document.createElement("span");
          lbl.className = "tl-vclip-label";
          lbl.textContent =
            ranges.length === 1
              ? `${fname} (${(r.durationMs / 1000).toFixed(1)}s)`
              : `#${ranges.indexOf(r) + 1} · ${formatSec(r.sourceStartMs)}–${formatSec(r.sourceEndMs)}s`;
          block.appendChild(lbl);

          const hStart = document.createElement("div");
          hStart.className = "tl-vclip-handle tl-vclip-handle-start";
          hStart.dataset.edge = "start";
          hStart.title = "拖动裁剪片段起点";
          const hEnd = document.createElement("div");
          hEnd.className = "tl-vclip-handle tl-vclip-handle-end";
          hEnd.dataset.edge = "end";
          hEnd.title = "拖动裁剪片段终点";
          block.appendChild(hStart);
          block.appendChild(hEnd);

          block.addEventListener("pointerdown", (e) => {
            if (e.button !== 0) return;
            e.stopPropagation();
            const handle = e.target.closest(".tl-vclip-handle");
            state.selectedVideoClipId = r.id;
            updateEditToolbarUi();
            if (!handle) {
              for (const el of tlVideoBar.querySelectorAll(".tl-vclip")) {
                el.classList.toggle("is-selected", el.dataset.clipId === r.id);
              }
              seekFromTrackClientX(e.clientX);
              return;
            }
            e.preventDefault();
            const edge = handle.dataset.edge;
            const startClips = state.videoClips.map((c) => ({ ...c }));
            const startTimeline = state.timeline.map((ev) => ({ ...ev }));
            pushTimelineUndoSnapshot();
            state.clipTrimDrag = {
              pointerId: e.pointerId,
              clipId: r.id,
              edge,
              startX: e.clientX,
              pps,
              startClips,
              startTimeline,
              srcDur,
            };
            handle.setPointerCapture(e.pointerId);
          });

          vFrag.appendChild(block);
        }
        tlVideoBar.appendChild(vFrag);
      } else {
        tlVideoBar.classList.add("hidden");
      }
    }

    if (tlEmptyHint) tlEmptyHint.classList.toggle("hidden", resolved.length > 0);

    tlClips.textContent = "";
    if (resolved.length === 0) {
      updatePlayheadPosition(false);
      return;
    }

    const frag = document.createDocumentFragment();
    const cleanGaps = TC.computeGapIntervals(resolved, totalMs);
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

    const curMs = getCurrentOutputMs();
    const active = findActiveTimelineEntry(curMs);
    const activeId = active ? String(active.entry.id) : null;
    state.activeClipId = activeId;

    const effectiveClips = TC.resolveEffectiveTimeline(resolved, totalMs);
    for (const ev of effectiveClips) {
      if (!ev.code) continue;
      const endMs = ev.computedEndMs != null ? ev.computedEndMs : totalMs;
      const leftPx = (ev.startMs / 1000) * pps;
      const widthPx = Math.max(4, ((Math.max(ev.startMs, endMs) - ev.startMs) / 1000) * pps);

      const assetKey = normCode(ev.code);
      const assetMeta = state.previewAssetMap.get(assetKey) || null;
      const isMissing = !assetMeta;

      const clipEl = document.createElement("div");
      clipEl.className = "tl-clip";
      clipEl.dataset.entryId = String(ev.id);
      clipEl.tabIndex = 0;
      clipEl.setAttribute("role", "button");
      clipEl.style.left = `${leftPx.toFixed(2)}px`;
      clipEl.style.width = `${widthPx.toFixed(2)}px`;
      clipEl.style.setProperty("--clip-color", getClipColor(ev.code));
      if (ev.endMs != null) clipEl.classList.add("has-fixed-end");
      if (isMissing) clipEl.classList.add("is-missing");
      if (String(ev.id) === activeId) clipEl.classList.add("is-active");

      const endText = ev.computedEndMs != null ? `${formatSec(ev.computedEndMs)}s` : "片尾";
      clipEl.setAttribute("aria-label", `${ev.code}，${formatSec(ev.startMs)} 到 ${endText}${isMissing ? "，缺图" : ""}`);
      clipEl.title = `${ev.code} · ${formatSec(ev.startMs)}s → ${endText}${ev.endMs != null ? "（固定结束）" : ""}${isMissing ? "（缺图留空）" : ""}`;

      if (assetMeta && assetMeta.url && widthPx >= 36) {
        const img = document.createElement("img");
        img.alt = "";
        img.draggable = false;
        if (assetMeta.stillUrl) {
          img.src = assetMeta.stillUrl;
        } else {
          ensureStillThumbnail(assetMeta).then((stillUrl) => {
            if (img.isConnected && state.previewAssetMap.get(assetKey) === assetMeta && stillUrl) {
              img.src = stillUrl;
            }
          });
        }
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
          seekToOutputMs(ev.startMs);
          updateTimeUi();
          updateOverlayVisual(true);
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

      clipEl.addEventListener("keydown", (e) => {
        if (e.key === "Enter") {
          e.preventDefault();
          e.stopPropagation();
          clipEl.click();
        } else if (e.key === "F2") {
          e.preventDefault();
          e.stopPropagation();
          focusEntryInListView(String(ev.id));
        }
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
    const pps = state.trackLayout.pps || getEffectivePxPerSec(getTrackTotalDurationMs());
    const curSec = getCurrentOutputMs() / 1000;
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
      enforceEditedPlaybackStep();
      updateTimeUi();
      updatePlayheadPosition(true);
      updateOverlayVisual(false);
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
    const durMs = getEffectiveOutputDurationMs();
    if (!durMs || durMs <= 0) return;
    const rect = tlContent.getBoundingClientRect();
    const xPx = Math.max(0, clientX - rect.left);
    const pps = state.trackLayout.pps || getEffectivePxPerSec(getTrackTotalDurationMs());
    seekToOutputMs(Math.max(0, Math.min(durMs, (xPx / pps) * 1000)));
    updateTimeUi();
    updateOverlayVisual();
    highlightActiveTimelineRow();
    updatePlayheadPosition(false);
  }

  if (tlContent) {
    tlContent.addEventListener("pointerdown", (e) => {
      if (e.button !== 0 || e.target.closest(".tl-clip, .tl-vclip")) return;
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
    const totalMs = state.trackLayout.totalMs || getTrackTotalDurationMs();
    const scrollW = tlScroll.clientWidth || 640;
    const res = TC.computeNextZoomPxPerSec(state.pxPerSec, factor, totalMs, scrollW);
    const rect = tlScroll.getBoundingClientRect();
    const offsetInView = anchorClientX != null ? anchorClientX - rect.left : scrollW / 2;
    const anchorSec = (tlScroll.scrollLeft + offsetInView) / res.prevPps;
    state.pxPerSec = res.statePxPerSec;
    renderTrackView();
    tlScroll.scrollLeft = res.statePxPerSec === 0 ? 0 : Math.max(0, anchorSec * res.effectivePps - offsetInView);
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
    tlScroll.addEventListener(
      "scroll",
      () => {
        if (state.tlView !== "track" || state.rulerScrollRaf !== null) return;
        state.rulerScrollRaf = requestAnimationFrame(() => {
          state.rulerScrollRaf = null;
          const viewL = tlScroll.scrollLeft;
          const viewR = viewL + tlScroll.clientWidth;
          const { tickWinMinPx, tickWinMaxPx, totalMs, pps, contentW } = state.trackLayout;
          const nearLeft = tickWinMinPx > 0 && viewL < tickWinMinPx + 240;
          const nearRight = tickWinMaxPx < contentW && viewR > tickWinMaxPx - 240;
          if (nearLeft || nearRight) renderRuler(totalMs, pps);
        });
      },
      { passive: true }
    );
    if (typeof ResizeObserver !== "undefined") {
      new ResizeObserver(() => {
        const w = tlScroll.clientWidth;
        if (w <= 0 || w === state.lastTrackScrollWidth) return;
        state.lastTrackScrollWidth = w;
        scheduleTrackRender();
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
      if (state.trackDirty || !tlClips || tlClips.childElementCount === 0) renderTrackView();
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

  if (tlMoreBtn && tlMorePop) {
    tlMoreBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      const willOpen = !tlMorePop.classList.contains("is-open");
      closeSpeedMenu();
      closeAudioEditPop();
      tlMorePop.classList.toggle("is-open", willOpen);
      tlMoreBtn.setAttribute("aria-expanded", willOpen ? "true" : "false");
      tlMoreBtn.blur();
    });
    tlMorePop.addEventListener("click", (e) => {
      if (e.target.closest("button")) closeTlMoreMenu();
    });
  }

  if (leftPanelTabs) {
    leftPanelTabs.addEventListener("click", (e) => {
      const btn = e.target.closest("button[data-left-tab]");
      if (!btn) return;
      setLeftTab(btn.dataset.leftTab);
      btn.blur();
    });
  }

  if (inspectorToggleBtn) {
    inspectorToggleBtn.addEventListener("click", () => {
      setInspectorOpen(!state.inspectorOpen);
      inspectorToggleBtn.blur();
    });
  }

  function applyTimelineHeight(heightPx, persist = true) {
    const maxAllowed = Math.max(TL_MIN_HEIGHT, Math.min(TL_MAX_HEIGHT, window.innerHeight - 280));
    const clamped = Math.max(TL_MIN_HEIGHT, Math.min(maxAllowed, Math.round(heightPx)));
    state.timelineHeight = clamped;
    if (studioApp) studioApp.style.setProperty("--timeline-h", `${clamped}px`);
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
    if (tlScroll) {
      const w = tlScroll.clientWidth;
      if (w > 0 && w !== state.lastTrackScrollWidth) {
        state.lastTrackScrollWidth = w;
        scheduleTrackRender();
      }
    }
  });

  // === Global Keyboard Shortcuts ===
  window.addEventListener("keydown", (e) => {
    const mod = e.ctrlKey || e.metaKey;

    // Global Ctrl+S / Ctrl+Shift+S / Ctrl+E (works inside inputs too)
    if (mod && !e.altKey && e.code === "KeyS") {
      e.preventDefault();
      if (e.repeat) return;
      handleQuickSave(Boolean(e.shiftKey));
      return;
    }
    if (mod && !e.altKey && !e.shiftKey && e.code === "KeyE") {
      e.preventDefault();
      if (e.repeat) return;
      triggerStartRender();
      return;
    }

    if (e.code === "Escape") {
      if (isUnsavedDialogOpen()) {
        closeUnsavedDialog();
        return;
      }
      if (isHelpDialogOpen()) {
        closeHelpDialog();
        return;
      }
      if (isExportDialogOpen()) {
        closeExportDialog();
        return;
      }
      closeAllMenus();
      closeSpeedMenu();
      closeTlMoreMenu();
      closeAudioEditPop();
      closeStudioSelect();
      return;
    }

    if (isUnsavedDialogOpen()) {
      if (e.key === "Tab") {
        const focusable = getFocusableIn(unsavedCloseDialog);
        if (focusable.length > 0) {
          const first = focusable[0];
          const last = focusable[focusable.length - 1];
          if (e.shiftKey && document.activeElement === first) {
            e.preventDefault();
            last.focus();
          } else if (!e.shiftKey && document.activeElement === last) {
            e.preventDefault();
            first.focus();
          } else if (!unsavedCloseDialog.contains(document.activeElement)) {
            e.preventDefault();
            first.focus();
          }
        }
      }
      return;
    }

    if (isHelpDialogOpen()) {
      if (e.key === "Tab") {
        const focusable = getFocusableIn(helpDialog);
        if (focusable.length > 0) {
          const first = focusable[0];
          const last = focusable[focusable.length - 1];
          if (e.shiftKey && document.activeElement === first) {
            e.preventDefault();
            last.focus();
          } else if (!e.shiftKey && document.activeElement === last) {
            e.preventDefault();
            first.focus();
          } else if (!helpDialog.contains(document.activeElement)) {
            e.preventDefault();
            first.focus();
          }
        }
      }
      return;
    }

    if (isExportDialogOpen()) {
      if (e.key === "Tab") {
        const focusable = getFocusableIn(exportDialog);
        if (focusable.length > 0) {
          const first = focusable[0];
          const last = focusable[focusable.length - 1];
          if (e.shiftKey && document.activeElement === first) {
            e.preventDefault();
            last.focus();
          } else if (!e.shiftKey && document.activeElement === last) {
            e.preventDefault();
            first.focus();
          } else if (!exportDialog.contains(document.activeElement)) {
            e.preventDefault();
            first.focus();
          }
        }
      }
      return;
    }

    if (e.altKey && !mod) {
      const altMap = { KeyF: "file", KeyE: "edit", KeyC: "clip", KeyA: "audio", KeyV: "view", KeyH: "help" };
      const targetMenu = altMap[e.code];
      if (targetMenu) {
        e.preventDefault();
        openMenu(targetMenu);
        return;
      }
    }

    const active = document.activeElement;
    const isTyping =
      active &&
      (active.tagName === "TEXTAREA" ||
        active.tagName === "SELECT" ||
        (active.tagName === "INPUT" &&
          !["checkbox", "range", "button", "submit", "file"].includes((active.type || "").toLowerCase())));
    if (isTyping) return;

    // Global Ctrl+Z timeline undo (works in both default file mode and manual tap mode)
    if (mod && !e.altKey && !e.shiftKey && e.code === "KeyZ") {
      e.preventDefault();
      if (e.repeat) return;
      undoTimelineEdit();
      return;
    }

    if (state.timelineMode !== "tap") {
      if (e.code === "Space") {
        e.preventDefault();
        if (active && active.tagName === "BUTTON") active.blur();
        if (e.repeat) return;
        togglePlayPause();
      } else if (!mod && !e.altKey && e.code === "KeyS" && sourceVideo.src) {
        e.preventDefault();
        if (e.repeat) return;
        splitAtPlayhead();
      } else if (!mod && !e.altKey && e.code === "KeyI" && sourceVideo.src) {
        e.preventDefault();
        if (e.repeat) return;
        trimVideoInOut("in");
      } else if (!mod && !e.altKey && e.code === "KeyO" && sourceVideo.src) {
        e.preventDefault();
        if (e.repeat) return;
        trimVideoInOut("out");
      } else if (!mod && !e.altKey && e.code === "Delete" && sourceVideo.src && state.videoClips.length > 1) {
        e.preventDefault();
        if (e.repeat) return;
        deleteSelectedVideoClip();
      }
      return;
    }

    if (e.code === "Space") {
      e.preventDefault();
      if (active && active.tagName === "BUTTON") active.blur();
      if (e.repeat) return;
      stampNextCode();
    } else if (e.code === "KeyC" && !mod && !e.altKey) {
      e.preventDefault();
      if (e.repeat) return;
      stampClearPoint();
    } else if (e.code === "Backspace") {
      e.preventDefault();
      if (e.repeat) return;
      undoLastStamp();
    }
  });

  // === Control Event Bindings ===
  videoInput.addEventListener("change", () => {
    const f = videoInput.files && videoInput.files[0];
    videoInput.blur();
    if (f) {
      videoInput.value = "";
      handleVideoSelected(f);
    }
  });

  if (stagePickVideoBtn) {
    stagePickVideoBtn.addEventListener("click", () => {
      stagePickVideoBtn.blur();
      triggerOpenVideo();
    });
  }
  if (recentVideosToggleBtn) {
    recentVideosToggleBtn.addEventListener("click", () => {
      setRecentDrawerOpen(!state.recentDrawerOpen);
      recentVideosToggleBtn.blur();
    });
  }
  if (clearRecentVideosBtn) {
    clearRecentVideosBtn.addEventListener("click", () => {
      clearRecentVideosBtn.blur();
      clearAllRecentVideos();
    });
  }

  if (refreshAssetsBtn) {
    refreshAssetsBtn.addEventListener("click", () => {
      refreshAssetsBtn.blur();
      refreshAssetFolder();
    });
  }
  if (importFolderBtn) {
    importFolderBtn.addEventListener("click", () => {
      importFolderBtn.blur();
      triggerImportFolder();
    });
  }
  if (addAssetsBtn) {
    addAssetsBtn.addEventListener("click", () => {
      addAssetsBtn.blur();
      if (assetsInput) assetsInput.click();
    });
  }
  if (clearAssetsBtn) {
    clearAssetsBtn.addEventListener("click", () => {
      clearAssetsBtn.blur();
      clearAllAssets();
    });
  }
  if (assetFolderInput) {
    assetFolderInput.addEventListener("change", async () => {
      const files = assetFolderInput.files;
      assetFolderInput.blur();
      if (!files || files.length === 0) return;
      const scanned = scanWebkitDirectoryFiles(files);
      assetFolderInput.value = "";
      state.desktopFolderId = null;
      state.desktopFolderAssets = [];
      state.desktopFolderName = "";
      state.desktopFolderRevision = "";
      state.browserDirHandle = null;
      state.browserFolderName = scanned.folderName;
      state.browserFolderFiles = scanned.winners;
      state.excludedCodes.clear();
      state.extraAddedFiles.clear();
      await rebuildPreviewAssetMap();
      if (scanned.warnings.length > 0) showWarnings([], scanned.warnings);
      statusText.textContent = `已导入文件夹「${state.browserFolderName}」，自动识别 ${scanned.winners.size} 张图片。`;
    });
  }
  if (assetsInput) {
    assetsInput.addEventListener("change", async () => {
      const files = Array.from(assetsInput.files || []);
      assetsInput.blur();
      assetsInput.value = "";
      await addExtraAssetFiles(files);
    });
  }
  if (leftAssetsPane) {
    leftAssetsPane.addEventListener("dragover", (e) => {
      e.preventDefault();
      leftAssetsPane.classList.add("drag-over");
    });
    leftAssetsPane.addEventListener("dragleave", (e) => {
      if (!leftAssetsPane.contains(e.relatedTarget)) {
        leftAssetsPane.classList.remove("drag-over");
      }
    });
    leftAssetsPane.addEventListener("drop", async (e) => {
      e.preventDefault();
      leftAssetsPane.classList.remove("drag-over");
      const files = e.dataTransfer && e.dataTransfer.files ? Array.from(e.dataTransfer.files) : [];
      if (files.length > 0) await addExtraAssetFiles(files);
    });
  }

  timelineModeTabs.addEventListener("click", (e) => {
    const btn = e.target.closest("button[data-mode]");
    if (!btn) return;
    setTimelineMode(btn.dataset.mode);
    setLeftTab("source");
    btn.blur();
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
    pushTimelineUndoSnapshot();
    const curMs = getCurrentOutputMs();
    state.timeline.push({ id: state.nextEntryId++, startMs: curMs, endMs: null, code: "", fromQueue: false });
    invalidateTimelineCache();
    setDirtyFlag("timeline", true);
    renderTimelineTable();
    updateOverlayVisual(true);
  });

  clearTimelineBtn.addEventListener("click", () => {
    if (state.timeline.length > 0) pushTimelineUndoSnapshot();
    state.timeline = [];
    clearSavedTimelineTarget();
    invalidateTimelineCache();
    setDirtyFlag("timeline", true);
    state.queueCursor = 0;
    updateTapHud();
    renderTimelineTable();
    updateMissingCheck();
    updateOverlayVisual(true);
  });

  exportLrcBtn.addEventListener("click", () => {
    if (state.timeline.length === 0) {
      showError("时间表为空，暂时无法导出 .lrc。");
      return;
    }
    hideError();
    saveTimelineToFile({ forceDialog: true, preferredExt: "lrc" });
  });

  exportSrtBtn.addEventListener("click", () => {
    const content = serializeTimelineAsSrt();
    if (!content.trim()) {
      showError("时间表里没有有效编码条目，无法导出 .srt。");
      return;
    }
    hideError();
    saveTimelineToFile({ forceDialog: true, preferredExt: "srt" });
  });

  async function loadTimelineFileIntoTable(file) {
    hideError();
    if (!file) {
      showError("请先选择一个 .srt / .lrc / .txt 时间轴文件。");
      return;
    }
    const rawText = await file.text().catch(() => "");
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
      if (state.timeline.length > 0) pushTimelineUndoSnapshot();
      state.timeline = (data.events || []).map((ev) => ({
        id: state.nextEntryId++,
        startMs: ev.start_ms,
        endMs: ev.explicit_end ? ev.end_ms : null,
        code: ev.code,
        fromQueue: false,
      }));
      const ext = fileExt(file.name);
      state.preferredSaveFormat = ext === ".srt" ? "srt" : "lrc";
      clearSavedTimelineTarget();
      const metaLayout = (data && data.layout_meta) || parseLayoutMetaFromText(rawText);
      if (metaLayout) {
        applyLayoutSnapshot(metaLayout);
        setDirtyFlag("layout", false);
      }
      invalidateTimelineCache();
      setDirtyFlag("timeline", false);
      state.queueCursor = 0;
      setLeftTab("source");
      updateTapHud();
      renderTimelineTable();
      updateMissingCheck();
      updateOverlayVisual(true);
      if (data.warnings && data.warnings.length > 0) {
        showWarnings([], data.warnings);
      } else {
        warningBox.classList.add("hidden");
      }
      if (importedFileHint) {
        importedFileHint.textContent = `已自动载入「${file.name}」（共 ${state.timeline.length} 条），空格键播放 / 暂停。`;
      }
      statusText.textContent = metaLayout
        ? `已载入「${file.name}」（${state.timeline.length} 条）并恢复了保存的贴图排版。`
        : `已自动载入「${file.name}」（${state.timeline.length} 条），可直接微调或合成导出。`;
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

  // === Offline Monophonic Auto Pitch Detection (Spec 010) ===
  function collectKnownAssetCodes() {
    const codes = [];
    for (const info of state.previewAssetMap.values()) {
      if (info && info.displayCode) codes.push(String(info.displayCode));
    }
    return codes;
  }

  function updatePitchProgressUi(active, pct = 0, stageText = "") {
    if (startAutoPitchBtn) {
      startAutoPitchBtn.disabled = Boolean(active);
      startAutoPitchBtn.textContent = active ? "正在离线听音识别…" : "自动识别并填入时间轴";
    }
    if (pitchProgressWrap) pitchProgressWrap.classList.toggle("hidden", !active);
    if (pitchProgressBar) {
      const clamped = Math.max(0, Math.min(100, Number(pct) || 0));
      pitchProgressBar.style.width = `${clamped}%`;
    }
    if (pitchProgressPct) {
      const clamped = Math.max(0, Math.min(100, Number(pct) || 0));
      pitchProgressPct.textContent = `${clamped}%`;
    }
    if (pitchStageText && stageText) {
      pitchStageText.textContent = stageText;
    }
  }

  function clearPitchPolling() {
    state.pitchPollSeq += 1;
    if (state.pitchPollTimer) {
      clearTimeout(state.pitchPollTimer);
      state.pitchPollTimer = null;
    }
  }

  function cancelActivePitchTask({ silent = false, clearResult = false } = {}) {
    clearPitchPolling();
    const prevTaskId = state.pitchTaskId;
    state.pitchTaskId = null;
    state.pitchTaskVideoId = null;
    state.pitchDetecting = false;
    updatePitchProgressUi(false, 0, "");
    if (clearResult && pitchResultBox) {
      pitchResultBox.classList.add("hidden");
    }
    if (prevTaskId) {
      fetch(`/api/pitch-tasks/${encodeURIComponent(prevTaskId)}/cancel`, { method: "POST" }).catch(() => {});
      if (!silent) {
        statusText.textContent = "已取消自动听音识别。";
      }
    }
  }

  async function ensureVideoSessionReadyForPitch(forceReupload = false) {
    if (state.videoUploading && state.videoUploadPromise) {
      updatePitchProgressUi(true, 2, "正在等待源视频上传就绪…");
      await state.videoUploadPromise;
    }
    if (!forceReupload && state.videoSessionId) {
      return state.videoSessionId;
    }
    if (state.sourceFile instanceof File) {
      updatePitchProgressUi(true, 3, "正在准备源视频会话…");
      const fd = new FormData();
      fd.append("video", state.sourceFile);
      const resp = await fetch("/api/videos", { method: "POST", body: fd });
      const data = await safeReadJson(resp);
      if (!resp.ok || !data.video_id) {
        throw new Error(formatApiError(data, "上传源视频失败"));
      }
      state.videoSessionId = data.video_id;
      state.videoWidth = data.width || state.videoWidth;
      state.videoHeight = data.height || state.videoHeight;
      state.videoDurationMs = data.duration_ms || state.videoDurationMs;
      if (Array.isArray(data.recent_videos)) {
        state.recentVideos = data.recent_videos;
        renderRecentVideosUi();
      }
      return state.videoSessionId;
    }
    return null;
  }

  function buildPitchRequestPayload() {
    const payload = {
      range_preset: (pitchRangePreset && pitchRangePreset.value) || "assets",
      accidental_mode: (pitchAccidentalMode && pitchAccidentalMode.value) || "auto",
      sensitivity: state.pitchSensitivity || "standard",
      min_silence_ms: Math.max(30, parseInt(pitchMinSilenceMs && pitchMinSilenceMs.value, 10) || 120),
      ref_a4_hz: parseFloat(pitchRefA4Hz && pitchRefA4Hz.value) || 440,
      split_repeated_notes: Boolean(pitchSplitRepeated && pitchSplitRepeated.checked),
      known_codes: collectKnownAssetCodes(),
    };
    const rawMinNote = pitchMinNoteMs && String(pitchMinNoteMs.value || "").trim();
    if (rawMinNote) {
      const parsedMin = parseInt(rawMinNote, 10);
      if (Number.isFinite(parsedMin) && parsedMin > 0) {
        payload.min_note_ms = parsedMin;
      }
    }
    const editPlan = buildCurrentEditPlanPayload();
    if (editPlan) {
      payload.edit_plan = editPlan;
    }
    return payload;
  }

  function applyPitchDetectionResult(data) {
    const events = Array.isArray(data.events) ? data.events : [];
    const stats = data.stats || {};
    const noteCount = Number(stats.note_count) || 0;
    const clearCount = Number(stats.clear_count) || 0;

    if (events.length > 0) {
      pushTimelineUndoSnapshot();
      state.timeline = events.map((ev) => ({
        id: state.nextEntryId++,
        startMs: Number(ev.start_ms) || 0,
        endMs: ev.explicit_end ? Number(ev.end_ms) : null,
        code: String(ev.code || ""),
        fromQueue: false,
      }));
      clearSavedTimelineTarget();
      state.preferredSaveFormat = "lrc";
      invalidateTimelineCache();
      setDirtyFlag("timeline", true);
      state.queueCursor = 0;
      updateTapHud();
      renderTimelineTable();
      updateMissingCheck();
      updateOverlayVisual(true);
      updateOutputSummary();
    }

    if (Array.isArray(data.warnings) && data.warnings.length > 0) {
      showWarnings([], data.warnings);
    } else {
      warningBox.classList.add("hidden");
    }

    const lines = [`共识别 ${noteCount} 个音符、${clearCount} 处静音清屏`];
    if (stats.detected_min_note && stats.detected_max_note) {
      lines.push(`音域：${stats.detected_min_note} – ${stats.detected_max_note}（${stats.range_used || ""}）`);
    }
    if (typeof stats.matched_ratio === "number") {
      lines.push(`素材库命中率：${Math.round(stats.matched_ratio * 100)}%`);
    }
    if (typeof stats.elapsed_ms === "number") {
      lines.push(`耗时：${(stats.elapsed_ms / 1000).toFixed(2)} 秒（可按 Ctrl+Z 撤销）`);
    }
    if (pitchResultSummary) pitchResultSummary.textContent = lines.join("\n");
    if (pitchResultBox) pitchResultBox.classList.remove("hidden");
    if (pitchQuickExportLrcBtn) pitchQuickExportLrcBtn.disabled = state.timeline.length === 0;

    statusText.textContent =
      events.length > 0
        ? `自动听音完成：已填入 ${noteCount} 个音符与 ${clearCount} 处清屏，可直接微调或导出 .lrc。`
        : "自动听音完成，但未识别到有效乐音。";
  }

  async function pollPitchTask(taskId, expectedVideoId, seq) {
    if (seq !== state.pitchPollSeq || state.pitchTaskId !== taskId) return;
    if (expectedVideoId !== state.videoSessionId) {
      cancelActivePitchTask({ silent: true, clearResult: true });
      return;
    }
    try {
      const resp = await fetch(`/api/pitch-tasks/${encodeURIComponent(taskId)}`);
      if (seq !== state.pitchPollSeq || state.pitchTaskId !== taskId) return;
      const data = await safeReadJson(resp);
      if (!resp.ok) {
        clearPitchPolling();
        state.pitchTaskId = null;
        state.pitchTaskVideoId = null;
        state.pitchDetecting = false;
        updatePitchProgressUi(false, 0, "");
        showError(formatApiError(data, "查询自动听音进度失败"));
        return;
      }
      if (data.video_id && data.video_id !== state.videoSessionId) {
        cancelActivePitchTask({ silent: true, clearResult: true });
        return;
      }

      updatePitchProgressUi(true, data.progress || 0, data.stage_text || "正在离线听音识别…");

      if (data.status === "completed") {
        clearPitchPolling();
        state.pitchTaskId = null;
        state.pitchTaskVideoId = null;
        state.pitchDetecting = false;
        updatePitchProgressUi(false, 100, "");
        applyPitchDetectionResult(data);
        return;
      }
      if (data.status === "cancelled") {
        clearPitchPolling();
        state.pitchTaskId = null;
        state.pitchTaskVideoId = null;
        state.pitchDetecting = false;
        updatePitchProgressUi(false, 0, "");
        statusText.textContent = "已取消自动听音识别。";
        return;
      }
      if (data.status === "failed") {
        clearPitchPolling();
        state.pitchTaskId = null;
        state.pitchTaskVideoId = null;
        state.pitchDetecting = false;
        updatePitchProgressUi(false, 0, "");
        showError(data.error || "自动听音识别失败。");
        return;
      }
    } catch (_err) {
      if (seq !== state.pitchPollSeq) return;
    }
    state.pitchPollTimer = setTimeout(() => pollPitchTask(taskId, expectedVideoId, seq), 250);
  }

  async function startAutoPitchDetection() {
    hideError();
    if (!state.videoSessionId && !state.sourceFile) {
      showError("请先通过「文件 → 打开源视频」或拖放选择一个带音轨的源视频。");
      return;
    }
    cancelActivePitchTask({ silent: true, clearResult: true });
    state.pitchDetecting = true;
    updatePitchProgressUi(true, 2, "正在准备自动听音…");

    try {
      let videoId = await ensureVideoSessionReadyForPitch(false);
      if (!videoId) {
        state.pitchDetecting = false;
        updatePitchProgressUi(false, 0, "");
        showError("源视频尚未就绪，请重新选择视频文件。");
        return;
      }

      const payload = buildPitchRequestPayload();
      const submitOnce = async (vid) => {
        const resp = await fetch(`/api/videos/${encodeURIComponent(vid)}/detect-pitch`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });
        const data = await safeReadJson(resp);
        return { resp, data };
      };

      let { resp, data } = await submitOnce(videoId);
      if (
        !resp.ok &&
        data &&
        data.error_code === "video_session_expired" &&
        state.sourceFile instanceof File
      ) {
        state.videoSessionId = null;
        videoId = await ensureVideoSessionReadyForPitch(true);
        if (videoId) {
          ({ resp, data } = await submitOnce(videoId));
        }
      }

      if (!resp.ok || !data.task_id) {
        state.pitchDetecting = false;
        updatePitchProgressUi(false, 0, "");
        showError(formatApiError(data, "启动自动听音识别失败"));
        return;
      }

      state.pitchTaskId = data.task_id;
      state.pitchTaskVideoId = videoId;
      const seq = ++state.pitchPollSeq;
      updatePitchProgressUi(true, 5, "已开始离线听音识别…");
      statusText.textContent = "正在离线分析源视频音轨并提取音符…";
      pollPitchTask(data.task_id, videoId, seq);
    } catch (err) {
      state.pitchDetecting = false;
      updatePitchProgressUi(false, 0, "");
      showError(`自动听音启动失败：${err && err.message ? err.message : err}`);
    }
  }

  if (pitchSensitivityGroup) {
    pitchSensitivityGroup.addEventListener("click", (e) => {
      const btn = e.target.closest("button[data-sens]");
      if (!btn) return;
      state.pitchSensitivity = btn.dataset.sens || "standard";
      for (const b of pitchSensitivityGroup.querySelectorAll("button[data-sens]")) {
        b.classList.toggle("active", b === btn);
      }
      btn.blur();
    });
  }
  if (startAutoPitchBtn) {
    startAutoPitchBtn.addEventListener("click", () => {
      startAutoPitchBtn.blur();
      startAutoPitchDetection();
    });
  }
  if (cancelAutoPitchBtn) {
    cancelAutoPitchBtn.addEventListener("click", () => {
      cancelAutoPitchBtn.blur();
      cancelActivePitchTask({ silent: false, clearResult: false });
    });
  }
  if (pitchQuickExportLrcBtn) {
    pitchQuickExportLrcBtn.addEventListener("click", () => {
      pitchQuickExportLrcBtn.blur();
      if (state.timeline.length === 0) {
        showError("当前还没有可导出的时间轴内容。");
        return;
      }
      saveTimelineToFile({ forceDialog: true, preferredExt: "lrc" });
    });
  }

  // === Render & One-Click Re-Export ===
  function updateRenderButtonLabel() {
    if (state.isRendering) return;
    if (state.videoSessionId && state.lastCompletedJobId) {
      syncRenderButtonPair("重新合成导出 MP4", "重新合成", false);
    } else {
      syncRenderButtonPair("开始合成视频", "开始合成", false);
    }
  }

  function clearPolling() {
    state.pollSeq += 1;
    if (state.pollTimer !== null) {
      clearTimeout(state.pollTimer);
      state.pollTimer = null;
    }
  }

  async function pollJob(jobId, pollSeq) {
    if (pollSeq !== state.pollSeq) return;
    try {
      const resp = await fetch(`/api/jobs/${encodeURIComponent(jobId)}`);
      if (pollSeq !== state.pollSeq) return;
      const data = await safeReadJson(resp);
      if (pollSeq !== state.pollSeq) return;
      if (!resp.ok) {
        clearPolling();
        state.isRendering = false;
        syncDirtyStateToDesktop();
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
        state.lastCompletedJobId = jobId;
        setDirtyFlag("edit", false);
        setDirtyFlag("output", true);
        syncDirtyStateToDesktop();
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
        syncDirtyStateToDesktop();
        updateRenderButtonLabel();
        showError(data.error || "视频合成失败");
      } else if (state.isRendering && pollSeq === state.pollSeq) {
        state.pollTimer = setTimeout(() => pollJob(jobId, pollSeq), 450);
      }
    } catch (err) {
      if (pollSeq !== state.pollSeq) return;
      clearPolling();
      state.isRendering = false;
      syncDirtyStateToDesktop();
      updateRenderButtonLabel();
      showError(`轮询进度出错：${err.message}`);
    }
  }

  async function triggerStartRender() {
    if (state.isRendering) return;
    clearPolling();
    hideError();
    warningBox.classList.add("hidden");

    if (!state.videoSessionId && !state.sourceFile) {
      showError("请先通过「文件 → 打开源视频」或拖放选择一个源视频。");
      return;
    }
    if (state.timeline.length === 0 && !hasEffectiveVideoEdits()) {
      showError("还没有时间轴或剪辑内容：请先导入/识别时间轴，或裁剪/调整视频音频后再导出。");
      return;
    }

    state.isRendering = true;
    syncDirtyStateToDesktop();
    syncRenderButtonPair("合成中 0%", "合成 0%", true);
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
        syncDirtyStateToDesktop();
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
      fd.append("srt_text", state.timeline.length > 0 ? serializeTimelineForBackend() : "");
      const editPlan = buildCurrentEditPlanPayload();
      if (editPlan) {
        fd.append("edit_plan", JSON.stringify(editPlan));
      }

      if (state.desktopFolderId) {
        fd.append("asset_folder_id", state.desktopFolderId);
        if (state.excludedCodes.size > 0) {
          fd.append("excluded_codes", JSON.stringify(Array.from(state.excludedCodes)));
        }
        for (const item of state.extraAddedFiles.values()) {
          fd.append("assets", item.file, item.filename);
        }
      } else {
        // Browser mode: upload only winning, non-excluded assets actually referenced by the timeline.
        const referencedNorm = new Set(
          state.timeline
            .map((ev) => (isClearToken(ev.code) ? "" : normCode(ev.code)))
            .filter(Boolean)
        );
        const merged = new Map();
        for (const [k, item] of state.browserFolderFiles.entries()) {
          if (!state.excludedCodes.has(k) && referencedNorm.has(k)) merged.set(k, item);
        }
        for (const [k, item] of state.extraAddedFiles.entries()) {
          if (referencedNorm.has(k)) merged.set(k, item);
        }
        for (const item of merged.values()) {
          fd.append("assets", item.file, item.filename);
        }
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
      if (!resp.ok && data && data.error_code === "video_session_expired" && state.sourceFile instanceof File) {
        state.videoSessionId = null;
        videoCacheHint.textContent = "原视频缓存已过期，正在自动重新上传…";
        ({ resp, data } = await submitOnce(false));
      }
      if (!resp.ok && data && data.error_code === "asset_folder_expired") {
        state.desktopFolderId = null;
        state.desktopFolderAssets = [];
        await rebuildPreviewAssetMap();
      }
      if (!resp.ok) {
        state.isRendering = false;
        syncDirtyStateToDesktop();
        updateRenderButtonLabel();
        statusText.textContent = "提交未通过检查";
        showError(formatApiError(data, "提交失败"));
        return;
      }
      statusText.textContent = `任务已启动（编号 ${data.job_id}），正在合成…`;
      const activePollSeq = ++state.pollSeq;
      await pollJob(data.job_id, activePollSeq);
    } catch (err) {
      state.isRendering = false;
      syncDirtyStateToDesktop();
      updateRenderButtonLabel();
      statusText.textContent = "请求异常";
      showError(`提交任务失败：${err.message}`);
    }
  }

  if (renderBtn) {
    renderBtn.addEventListener("click", () => {
      renderBtn.blur();
      triggerStartRender();
    });
  }
  if (compactRenderBtn) {
    compactRenderBtn.addEventListener("click", () => {
      compactRenderBtn.blur();
      triggerStartRender();
    });
  }

  // === Edit Toolbar & Audio Popover Event Wiring (Spec 011) ===
  if (splitClipBtn) {
    splitClipBtn.addEventListener("click", () => {
      splitClipBtn.blur();
      splitAtPlayhead();
    });
  }
  if (deleteClipBtn) {
    deleteClipBtn.addEventListener("click", () => {
      deleteClipBtn.blur();
      deleteSelectedVideoClip();
    });
  }
  if (trimInBtn) {
    trimInBtn.addEventListener("click", () => {
      trimInBtn.blur();
      trimVideoInOut("in");
    });
  }
  if (trimOutBtn) {
    trimOutBtn.addEventListener("click", () => {
      trimOutBtn.blur();
      trimVideoInOut("out");
    });
  }
  if (resetEditBtn) {
    resetEditBtn.addEventListener("click", () => {
      resetEditBtn.blur();
      resetAllVideoEdits();
    });
  }
  if (audioEditMenuBtn) {
    audioEditMenuBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      const willOpen = audioEditPop ? audioEditPop.classList.contains("hidden") : false;
      closeSpeedMenu();
      closeTlMoreMenu();
      if (audioEditPop) audioEditPop.classList.toggle("hidden", !willOpen);
      audioEditMenuBtn.setAttribute("aria-expanded", willOpen ? "true" : "false");
      audioEditMenuBtn.blur();
    });
  }
  if (editAudioVolSlider) {
    editAudioVolSlider.addEventListener("pointerdown", () => pushTimelineUndoSnapshot());
    editAudioVolSlider.addEventListener("input", () => {
      const pct = Math.max(0, Math.min(200, parseInt(editAudioVolSlider.value, 10) || 0));
      state.editAudio.volume = pct / 100;
      if (pct > 0 && state.editAudio.muted) state.editAudio.muted = false;
      applyPreviewAudioSettings();
      setDirtyFlag("edit", hasEffectiveVideoEdits());
      updateEditToolbarUi();
    });
  }
  if (editAudioMuted) {
    editAudioMuted.addEventListener("change", () => {
      pushTimelineUndoSnapshot();
      state.editAudio.muted = Boolean(editAudioMuted.checked);
      applyPreviewAudioSettings();
      setDirtyFlag("edit", hasEffectiveVideoEdits());
      updateEditToolbarUi();
    });
  }
  const handleFadeInput = (field, inputEl) => {
    if (!inputEl) return;
    inputEl.addEventListener("change", () => {
      pushTimelineUndoSnapshot();
      const sec = Math.max(0, Math.min(3, parseFloat(inputEl.value) || 0));
      state.editAudio[field] = Math.round(sec * 1000);
      setDirtyFlag("edit", hasEffectiveVideoEdits());
      updateEditToolbarUi();
    });
  };
  handleFadeInput("fadeInMs", editFadeInSec);
  handleFadeInput("fadeOutMs", editFadeOutSec);

  window.addEventListener("pointermove", (e) => {
    if (!state.clipTrimDrag || e.pointerId !== state.clipTrimDrag.pointerId) return;
    const d = state.clipTrimDrag;
    const deltaMs = Math.round(((e.clientX - d.startX) / Math.max(1, d.pps)) * 1000);
    const res = TC.trimClipEdge(d.startClips, d.clipId, d.edge, deltaMs, d.srcDur, TC.MIN_VIDEO_CLIP_MS);
    if (!res.ok) return;
    state.videoClips = res.clips;
    if (d.startTimeline.length > 0) {
      state.timeline = TC.remapTimelineEventsForEdit(d.startTimeline, d.startClips, state.videoClips);
    }
    invalidateTimelineCache();
    setDirtyFlag("edit", hasEffectiveVideoEdits());
    updateEditToolbarUi();
    updateTimeUi();
    scheduleTrackRender();
    updateOverlayVisual(true);
  });
  const endClipTrimDrag = (e) => {
    if (!state.clipTrimDrag || e.pointerId !== state.clipTrimDrag.pointerId) return;
    const d = state.clipTrimDrag;
    state.clipTrimDrag = null;
    if (d.startTimeline.length > 0) setDirtyFlag("timeline", true);
    renderTimelineTable();
    updateMissingCheck();
    updateOutputSummary();
    statusText.textContent = "已调整片段边界";
  };
  window.addEventListener("pointerup", endClipTrimDrag);
  window.addEventListener("pointercancel", endClipTrimDrag);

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
      if (e.target === exportDialog) closeExportDialog();
    });
  }
  if (saveOutputBtn) {
    saveOutputBtn.addEventListener("click", () => saveOutputVideo());
  }

  // === Theme Toggle & Monitor Drag-and-Drop ===
  function syncDesktopWindowTheme(theme) {
    if (hasPywebviewApi() && typeof window.pywebview.api.window_set_theme === "function") {
      try {
        window.pywebview.api.window_set_theme(theme === "light" ? "light" : "dark");
      } catch (_err) {}
    }
  }

  function applyTheme(theme) {
    const isLight = theme === "light";
    if (isLight) {
      document.documentElement.setAttribute("data-theme", "light");
    } else {
      document.documentElement.removeAttribute("data-theme");
    }
    if (themeToggleText) themeToggleText.textContent = isLight ? "深色" : "浅色";
    try {
      localStorage.setItem("musec_ui_theme", isLight ? "light" : "dark");
    } catch (_err) {}
    syncDesktopWindowTheme(isLight ? "light" : "dark");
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
      syncMenuStates();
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
    if (!file) return;
    const isVideoFile =
      (file.type && file.type.startsWith("video/")) || VIDEO_EXTS.has(fileExt(file.name));
    if (isVideoFile) {
      hideError();
      handleVideoSelected(file);
    } else {
      showError(`不支持将「${file.name}」作为源视频导入，请拖入 MP4 / MOV / MKV / WebM / AVI 等视频文件。`);
    }
  });

  // === Restore Persisted Workbench Preferences ===
  let savedTlView = "track";
  let savedTlHeight = 200;
  let savedLeftTab = "assets";
  let savedInspectorOpen = false;
  let savedRecentDrawerOpen = false;
  try {
    savedTlView = localStorage.getItem("musec_tl_view") || "track";
    savedLeftTab = localStorage.getItem("musec_left_tab") || "assets";
    savedInspectorOpen = localStorage.getItem("musec_inspector_open") === "1";
    savedRecentDrawerOpen = localStorage.getItem("musec_recent_videos_open") === "1";
    const hVal = parseInt(localStorage.getItem("musec_tl_height") || "", 10);
    if (Number.isFinite(hVal) && hVal >= TL_MIN_HEIGHT && hVal <= TL_MAX_HEIGHT) savedTlHeight = hVal;
  } catch (_err) {}

  // === Studio Rich Tooltip Engine (Premiere / Figma / CapCut style) ===
  function setupStudioTooltips() {
    if (!studioTooltip || !studioTipTitle || !studioTipKey || !studioTipDesc || !studioTipArrow) return;

    let activeEl = null;
    let showTimer = null;
    let hideTimer = null;
    let lastShownAt = 0;

    const clearTimers = () => {
      if (showTimer) {
        clearTimeout(showTimer);
        showTimer = null;
      }
      if (hideTimer) {
        clearTimeout(hideTimer);
        hideTimer = null;
      }
    };

    const hideTip = (immediate = false) => {
      clearTimers();
      activeEl = null;
      studioTooltip.classList.remove("is-visible");
      studioTooltip.setAttribute("aria-hidden", "true");
      if (immediate) {
        studioTooltip.classList.add("hidden");
      } else {
        hideTimer = setTimeout(() => {
          if (!activeEl) studioTooltip.classList.add("hidden");
        }, 120);
      }
    };

    const positionAndShow = (el) => {
      if (!el || !document.body.contains(el)) return;
      const tipTitle = el.dataset.tipTitle || "";
      if (!tipTitle) return;
      const tipKey = el.dataset.tipKey || "";
      const tipDesc = el.dataset.tipDesc || "";

      studioTipTitle.textContent = tipTitle;
      if (tipKey) {
        studioTipKey.textContent = tipKey;
        studioTipKey.classList.remove("hidden");
      } else {
        studioTipKey.classList.add("hidden");
      }
      if (tipDesc) {
        studioTipDesc.textContent = tipDesc;
        studioTipDesc.classList.remove("hidden");
      } else {
        studioTipDesc.classList.add("hidden");
      }

      studioTooltip.classList.remove("hidden", "is-below", "is-visible");
      studioTooltip.style.left = "0px";
      studioTooltip.style.top = "0px";

      const rect = el.getBoundingClientRect();
      if (rect.width === 0 && rect.height === 0) {
        studioTooltip.classList.add("hidden");
        return;
      }
      const tipRect = studioTooltip.getBoundingClientRect();
      const vw = window.innerWidth;
      const vh = window.innerHeight;
      const gap = 9;
      const margin = 8;

      const placeBelow = rect.top < tipRect.height + gap + 12 && vh - rect.bottom > tipRect.height + gap;
      studioTooltip.classList.toggle("is-below", placeBelow);

      const centerX = rect.left + rect.width / 2;
      let left = Math.round(centerX - tipRect.width / 2);
      left = Math.max(margin, Math.min(vw - tipRect.width - margin, left));
      const top = placeBelow
        ? Math.min(vh - tipRect.height - margin, Math.round(rect.bottom + gap))
        : Math.max(margin, Math.round(rect.top - tipRect.height - gap));

      studioTooltip.style.left = `${left}px`;
      studioTooltip.style.top = `${top}px`;

      const arrowLeft = Math.max(10, Math.min(tipRect.width - 18, Math.round(centerX - left - 3.5)));
      studioTipArrow.style.left = `${arrowLeft}px`;
      studioTooltip.setAttribute("aria-hidden", "false");

      requestAnimationFrame(() => {
        if (activeEl === el) {
          studioTooltip.classList.add("is-visible");
          lastShownAt = Date.now();
        }
      });
    };

    const resolveTipTarget = (e) => {
      if (e.target instanceof Element) {
        const direct = e.target.closest("[data-tip-title]");
        if (direct) return direct;
        // Support disabled toolbar/transport buttons whose pointer events fall through to parent container
        if (
          e.target.closest(".tl-toolbar, .transport-bar, .pane-head-actions, .win-controls") &&
          typeof document.elementFromPoint === "function"
        ) {
          const hit = document.elementFromPoint(e.clientX, e.clientY);
          if (hit instanceof Element) {
            return hit.closest("[data-tip-title]");
          }
        }
      }
      return null;
    };

    document.addEventListener(
      "pointermove",
      (e) => {
        if (e.buttons !== 0) {
          if (activeEl) hideTip(true);
          return;
        }
        const target = resolveTipTarget(e);
        if (target === activeEl) return;
        if (!target) {
          if (activeEl) hideTip(false);
          return;
        }
        clearTimers();
        activeEl = target;
        const isWarm = Date.now() - lastShownAt < 260;
        showTimer = setTimeout(() => {
          if (activeEl === target) positionAndShow(target);
        }, isWarm ? 55 : 280);
      },
      { passive: true }
    );

    document.addEventListener("pointerdown", () => hideTip(true), true);
    document.addEventListener("keydown", () => hideTip(true), true);
    document.addEventListener("scroll", () => hideTip(true), true);
    window.addEventListener("blur", () => hideTip(true));
    document.documentElement.addEventListener("mouseleave", () => hideTip(true));
  }

  // === Unified Studio Custom Select Engine (replaces jarring native OS <select> popup) ===
  const studioSelectRegistry = new Map();
  let activeStudioSelect = null;
  let studioSelectPopEl = null;

  function ensureStudioSelectPop() {
    if (studioSelectPopEl) return studioSelectPopEl;
    const pop = document.createElement("div");
    pop.id = "studioSelectPop";
    pop.className = "studio-select-pop hidden";
    pop.setAttribute("role", "listbox");
    document.body.appendChild(pop);
    studioSelectPopEl = pop;
    return pop;
  }

  function closeStudioSelect({ restoreFocus = false } = {}) {
    if (!activeStudioSelect) return;
    const prev = activeStudioSelect;
    activeStudioSelect = null;
    prev.trigger.classList.remove("is-open");
    prev.trigger.setAttribute("aria-expanded", "false");
    if (studioSelectPopEl) {
      studioSelectPopEl.classList.add("hidden");
      studioSelectPopEl.textContent = "";
    }
    if (restoreFocus && document.body.contains(prev.trigger)) {
      prev.trigger.focus();
    }
  }

  function syncStudioSelect(nativeSelect) {
    const entry = nativeSelect ? studioSelectRegistry.get(nativeSelect) : null;
    if (!entry) return;
    const selectedOpt = nativeSelect.options[nativeSelect.selectedIndex] || nativeSelect.options[0];
    entry.label.textContent = selectedOpt ? selectedOpt.textContent : "";
    entry.trigger.disabled = Boolean(nativeSelect.disabled);
  }

  function openStudioSelect(entry) {
    if (!entry || entry.select.disabled) return;
    if (activeStudioSelect === entry) {
      closeStudioSelect();
      return;
    }
    closeAllMenus();
    closeSpeedMenu();
    closeTlMoreMenu();
    closeAudioEditPop();
    closeStudioSelect();

    const pop = ensureStudioSelectPop();
    pop.textContent = "";
    activeStudioSelect = entry;
    entry.trigger.classList.add("is-open");
    entry.trigger.setAttribute("aria-expanded", "true");

    const options = Array.from(entry.select.options);
    let focusedIdx = Math.max(0, entry.select.selectedIndex);
    const optButtons = [];

    const setFocused = (idx) => {
      if (optButtons.length === 0) return;
      focusedIdx = ((idx % optButtons.length) + optButtons.length) % optButtons.length;
      optButtons.forEach((b, i) => b.classList.toggle("is-focused", i === focusedIdx));
      if (optButtons[focusedIdx]) {
        optButtons[focusedIdx].scrollIntoView({ block: "nearest" });
      }
    };

    const chooseIndex = (idx) => {
      const opt = options[idx];
      if (!opt) return;
      const changed = entry.select.value !== opt.value;
      entry.select.value = opt.value;
      syncStudioSelect(entry.select);
      closeStudioSelect({ restoreFocus: false });
      entry.trigger.blur();
      if (changed) {
        entry.select.dispatchEvent(new Event("change", { bubbles: true }));
      }
    };

    options.forEach((opt, idx) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "studio-select-opt";
      btn.setAttribute("role", "option");
      const isSelected = idx === entry.select.selectedIndex;
      btn.setAttribute("aria-selected", isSelected ? "true" : "false");
      if (isSelected) btn.classList.add("is-selected");
      if (idx === focusedIdx) btn.classList.add("is-focused");

      const check = document.createElement("span");
      check.className = "studio-select-check";
      check.textContent = isSelected ? "✓" : "";
      check.setAttribute("aria-hidden", "true");

      const text = document.createElement("span");
      text.className = "studio-select-opt-text";
      text.textContent = opt.textContent || "";

      btn.append(check, text);
      btn.addEventListener("pointerenter", () => setFocused(idx));
      btn.addEventListener("mousedown", (e) => {
        e.preventDefault();
        chooseIndex(idx);
      });
      optButtons.push(btn);
      pop.appendChild(btn);
    });

    entry._onKeyNav = (e) => {
      if (e.code === "ArrowDown") {
        e.preventDefault();
        e.stopPropagation();
        setFocused(focusedIdx + 1);
      } else if (e.code === "ArrowUp") {
        e.preventDefault();
        e.stopPropagation();
        setFocused(focusedIdx - 1);
      } else if (e.code === "Enter" || e.code === "Space") {
        e.preventDefault();
        e.stopPropagation();
        chooseIndex(focusedIdx);
      } else if (e.code === "Escape") {
        e.preventDefault();
        e.stopPropagation();
        closeStudioSelect({ restoreFocus: true });
      } else if (e.code === "Tab") {
        closeStudioSelect();
      }
    };

    pop.classList.remove("hidden");
    const rect = entry.trigger.getBoundingClientRect();
    const minW = Math.max(Math.round(rect.width), 140);
    pop.style.minWidth = `${minW}px`;
    pop.style.maxWidth = `${Math.min(300, window.innerWidth - 16)}px`;
    pop.style.left = "0px";
    pop.style.top = "0px";

    const popRect = pop.getBoundingClientRect();
    const vw = window.innerWidth;
    const vh = window.innerHeight;
    const gap = 4;
    const margin = 8;

    let left = Math.round(rect.left);
    if (left + popRect.width > vw - margin) {
      left = Math.max(margin, Math.round(rect.right - popRect.width));
    }
    const spaceBelow = vh - rect.bottom - margin;
    const spaceAbove = rect.top - margin;
    const openUp = spaceBelow < popRect.height + gap && spaceAbove > spaceBelow;
    const top = openUp
      ? Math.max(margin, Math.round(rect.top - popRect.height - gap))
      : Math.min(vh - popRect.height - margin, Math.round(rect.bottom + gap));

    pop.style.left = `${left}px`;
    pop.style.top = `${top}px`;
  }

  function setupStudioSelects() {
    const selects = Array.from(document.querySelectorAll("select"));
    for (const nativeSelect of selects) {
      if (studioSelectRegistry.has(nativeSelect)) continue;
      const wrapper = document.createElement("div");
      wrapper.className = "studio-select";

      const trigger = document.createElement("button");
      trigger.type = "button";
      trigger.className = "studio-select-trigger";
      trigger.setAttribute("aria-haspopup", "listbox");
      trigger.setAttribute("aria-expanded", "false");

      const label = document.createElement("span");
      label.className = "studio-select-label";

      const chevron = document.createElementNS("http://www.w3.org/2000/svg", "svg");
      chevron.setAttribute("viewBox", "0 0 12 12");
      chevron.setAttribute("width", "12");
      chevron.setAttribute("height", "12");
      chevron.setAttribute("fill", "none");
      chevron.setAttribute("stroke", "currentColor");
      chevron.setAttribute("stroke-width", "1.6");
      chevron.setAttribute("stroke-linecap", "round");
      chevron.setAttribute("stroke-linejoin", "round");
      chevron.setAttribute("aria-hidden", "true");
      chevron.classList.add("studio-select-chevron");
      const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
      path.setAttribute("d", "M2.75 4.5L6 7.75 9.25 4.5");
      chevron.appendChild(path);

      trigger.append(label, chevron);

      nativeSelect.parentNode.insertBefore(wrapper, nativeSelect);
      nativeSelect.classList.add("studio-select-native");
      nativeSelect.tabIndex = -1;
      wrapper.append(nativeSelect, trigger);

      const entry = { select: nativeSelect, wrapper, trigger, label, _onKeyNav: null };
      studioSelectRegistry.set(nativeSelect, entry);
      syncStudioSelect(nativeSelect);

      trigger.addEventListener("mousedown", (e) => {
        if (e.button !== 0) return;
        e.preventDefault();
        trigger.focus();
        openStudioSelect(entry);
      });
      trigger.addEventListener("keydown", (e) => {
        if (activeStudioSelect === entry && entry._onKeyNav) {
          entry._onKeyNav(e);
          return;
        }
        if (e.code === "ArrowDown" || e.code === "ArrowUp" || e.code === "Enter" || e.code === "Space") {
          e.preventDefault();
          e.stopPropagation();
          openStudioSelect(entry);
        }
      });
      nativeSelect.addEventListener("focus", () => trigger.focus());
      nativeSelect.addEventListener("change", () => syncStudioSelect(nativeSelect));
    }

    document.addEventListener("pointerdown", (e) => {
      if (!activeStudioSelect) return;
      const t = e.target;
      if (t instanceof Node) {
        if (activeStudioSelect.wrapper.contains(t)) return;
        if (studioSelectPopEl && studioSelectPopEl.contains(t)) return;
      }
      closeStudioSelect();
    });
    window.addEventListener("resize", () => closeStudioSelect());
    window.addEventListener("blur", () => closeStudioSelect());
    document.addEventListener(
      "scroll",
      (e) => {
        if (!activeStudioSelect) return;
        if (studioSelectPopEl && e.target === studioSelectPopEl) return;
        closeStudioSelect();
      },
      true
    );
  }

  // === Boot ===
  setupStudioTooltips();
  setupStudioSelects();
  restoreLayoutPreference();
  setDirtyFlag("layout", false);
  setLeftTab(savedLeftTab, false);
  setRecentDrawerOpen(savedRecentDrawerOpen, false);
  setTimelineMode("file");
  setInspectorOpen(savedInspectorOpen, false);
  applyTimelineHeight(savedTlHeight, false);
  setTimelineView(savedTlView, false);
  syncScaleInputs();
  parseQueueText();
  renderAssetGrid();
  updateAssetSummaryBar();
  renderRecentVideosUi();
  renderTimelineTable();
  updateOutputSummary();
  setupDesktopWindowChrome();
  refreshHealth();
  loadRecentVideos();
})();
