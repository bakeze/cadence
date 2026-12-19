(() => {
  "use strict";

  /* =========================================================================
     Constants
     ========================================================================= */

  const DEFAULT_STYLE = {
    font: "Cadence Lilita One",
    size: 86,
    color: "#FFFFFF",
    outline: 7,
    outline_color: "#000000",
    shadow: 3,
    background: 0,
    bg_color: "#000000",
    position: "bottom",
    position_x: 50,
    position_y: 75,
    margin_v: 170,
    caption_animation: "pop",
    bold: false,
    italic: false,
    uppercase: true,
    letter_spacing: 0,
    word_highlight: true,
    highlight_mode: "box",
    highlight_color: "#ED3D5B",
    highlight_text_color: "#FFFFFF",
    max_words: 3,
    glow: 0,
    max_width: 86,
    emphasis_color: "#F186AC",
    emphasis_scale: 128,
    script_font: "Cadence Playfair",
  };

  const ANIMATIONS = [
    { id: "none", label: "Aucune" },
    { id: "pop", label: "Pop" },
    { id: "bounce", label: "Rebond" },
    { id: "fade", label: "Fondu" },
    { id: "slide", label: "Glissé" },
    { id: "shake", label: "Secousse" },
  ];

  const SPEEDS = [0.5, 0.75, 1, 1.25, 1.5, 2];
  const ZOOMS = [1, 1.5, 2, 3, 4, 6, 8];

  const LANGUAGES = {
    auto: "Détection automatique",
    fr: "Français",
    en: "Anglais",
    es: "Espagnol",
    de: "Allemand",
    it: "Italien",
    pt: "Portugais",
    nl: "Néerlandais",
    ar: "Arabe",
    zh: "Chinois",
    ja: "Japonais",
    ko: "Coréen",
    ru: "Russe",
    hi: "Hindi",
    tr: "Turc",
    pl: "Polonais",
  };

  const FONTS = [
    { name: "Cadence Lilita One", label: "Lilita One", kind: "Display · signature" },
    { name: "Cadence Anton", label: "Anton", kind: "Display · condensé" },
    { name: "Cadence Bangers", label: "Bangers", kind: "Display · comic" },
    { name: "Cadence Luckiest Guy", label: "Luckiest Guy", kind: "Display · cartoon" },
    { name: "Cadence Archivo Black", label: "Archivo Black", kind: "Display · bloc" },
    { name: "Cadence Poppins", label: "Poppins", kind: "Géométrique · extra bold" },
    { name: "Cadence Montserrat", label: "Montserrat", kind: "Sans · extra bold" },
    { name: "Cadence Permanent Marker", label: "Permanent Marker", kind: "Manuscrit · marqueur" },
    { name: "Cadence Bebas Neue", label: "Bebas Neue", kind: "Condensée · titres" },
    { name: "Cadence Inter", label: "Inter", kind: "Grotesque · sous-titres" },
    { name: "Cadence Playfair", label: "Playfair italique", kind: "Serif · accent" },
    { name: "Segoe UI", label: "Segoe UI", kind: "Sans moderne" },
    { name: "Arial", label: "Arial", kind: "Sans classique" },
    { name: "Bahnschrift", label: "Bahnschrift", kind: "Sans condensé" },
    { name: "Impact", label: "Impact", kind: "Titre percutant" },
    { name: "Arial Black", label: "Arial Black", kind: "Titre très épais" },
    { name: "Trebuchet MS", label: "Trebuchet", kind: "Sans chaleureux" },
    { name: "Verdana", label: "Verdana", kind: "Sans lisible" },
    { name: "Calibri", label: "Calibri", kind: "Sans doux" },
    { name: "Georgia", label: "Georgia", kind: "Serif éditorial" },
    { name: "Palatino Linotype", label: "Palatino", kind: "Serif classique" },
    { name: "Courier New", label: "Courier", kind: "Mono créatif" },
    { name: "Consolas", label: "Consolas", kind: "Mono technique" },
  ];

  // anciens projets : les polices livrées ont été renommées
  const FONT_ALIASES = {
    "Lilita One": "Cadence Lilita One",
    Anton: "Cadence Anton",
    Bangers: "Cadence Bangers",
    "Luckiest Guy": "Cadence Luckiest Guy",
    "Archivo Black": "Cadence Archivo Black",
    Poppins: "Cadence Poppins",
    Montserrat: "Cadence Montserrat",
    "Permanent Marker": "Cadence Permanent Marker",
    "Bebas Neue": "Cadence Bebas Neue",
    Inter: "Cadence Inter",
    Playfair: "Cadence Playfair",
  };

  const fontLabel = (name) => FONTS.find((font) => font.name === name)?.label || name;

  // rapport entre la boîte de ligne de libass et le cadratin : sert à donner à la
  // surbrillance de l'aperçu exactement la taille qu'elle aura dans l'export
  const FONT_SCALES = {};

  const PRESETS = [
    {
      id: "creator",
      name: "Creator",
      sample: "Creator",
      style: {
        ...DEFAULT_STYLE,
        font: "Cadence Inter",
        size: 32,
        color: "#FFFFFF",
        outline: 0,
        outline_color: "#000000",
        shadow: 2,
        background: 0,
        uppercase: false,
        bold: false,
        letter_spacing: -1.5,
        margin_v: 377,
        max_width: 58,
        max_words: 20,
        highlight_mode: "none",
        caption_animation: "none",
        emphasis_color: "#F186AC",
        emphasis_scale: 136,
        script_font: "Cadence Playfair",
      },
    },
    {
      id: "autosubtitles",
      name: "AutoSubtitles",
      sample: "AUTOSUB",
      style: {
        ...DEFAULT_STYLE,
      },
    },
    {
      id: "bangers",
      name: "Bangers",
      sample: "BANGERS",
      style: {
        ...DEFAULT_STYLE,
        font: "Cadence Bangers",
        size: 96,
        color: "#FFDD00",
        outline: 8,
        outline_color: "#000000",
        shadow: 5,
        italic: true,
        uppercase: true,
        highlight_mode: "color",
        highlight_color: "#FFFFFF",
        caption_animation: "pop",
      },
    },
    {
      id: "street",
      name: "Street",
      sample: "STREET",
      style: {
        ...DEFAULT_STYLE,
        font: "Cadence Anton",
        size: 124,
        color: "#FFFFFF",
        outline: 8,
        outline_color: "#000000",
        shadow: 6,
        uppercase: true,
        highlight_mode: "color",
        highlight_color: "#FFDD00",
        caption_animation: "pop",
      },
    },
    {
      id: "beast",
      name: "Beast",
      sample: "BEAST",
      style: {
        ...DEFAULT_STYLE,
        font: "Cadence Luckiest Guy",
        size: 88,
        color: "#FFDD00",
        outline: 7,
        outline_color: "#000000",
        shadow: 3,
        italic: true,
        uppercase: true,
        highlight_mode: "color",
        highlight_color: "#FFFFFF",
        caption_animation: "bounce",
      },
    },
    {
      id: "clean",
      name: "Clean",
      sample: "Clean",
      style: {
        ...DEFAULT_STYLE,
        font: "Cadence Poppins",
        size: 74,
        color: "#FFFFFF",
        outline: 0,
        shadow: 4,
        uppercase: false,
        highlight_mode: "none",
        caption_animation: "pop",
        max_words: 4,
      },
    },
    {
      id: "highlight",
      name: "Highlight",
      sample: "Highlight",
      style: {
        ...DEFAULT_STYLE,
        font: "Cadence Montserrat",
        size: 76,
        color: "#FFFFFF",
        outline: 0,
        shadow: 2,
        uppercase: false,
        highlight_mode: "box",
        highlight_color: "#FF6B35",
        highlight_text_color: "#FFFFFF",
        caption_animation: "none",
      },
    },
    {
      id: "fire",
      name: "Fire",
      sample: "FIRE",
      card: "#1E1704",
      style: {
        ...DEFAULT_STYLE,
        font: "Cadence Anton",
        size: 122,
        color: "#EF4444",
        outline: 6,
        outline_color: "#190300",
        shadow: 4,
        uppercase: true,
        highlight_mode: "color",
        highlight_color: "#FFB02E",
        caption_animation: "shake",
      },
    },
    {
      id: "neon",
      name: "Neon",
      sample: "NEON",
      card: "#001F18",
      style: {
        ...DEFAULT_STYLE,
        font: "Cadence Poppins",
        size: 80,
        color: "#00FFCC",
        outline: 0,
        shadow: 0,
        glow: 3,
        uppercase: true,
        highlight_mode: "color",
        highlight_color: "#FFFFFF",
        caption_animation: "fade",
      },
    },
    {
      id: "hype",
      name: "Hype",
      sample: "HYPE",
      style: {
        ...DEFAULT_STYLE,
        font: "Cadence Archivo Black",
        size: 84,
        color: "#FFFFFF",
        outline: 5,
        outline_color: "#000000",
        shadow: 0,
        uppercase: true,
        highlight_mode: "box",
        highlight_color: "#F43F5E",
        highlight_text_color: "#FFFFFF",
        caption_animation: "bounce",
      },
    },
    {
      id: "corporate",
      name: "Corporate",
      sample: "Corporate",
      card: "#07132E",
      style: {
        ...DEFAULT_STYLE,
        font: "Cadence Montserrat",
        size: 68,
        color: "#FFFFFF",
        outline: 0,
        shadow: 0,
        uppercase: false,
        highlight_mode: "box",
        highlight_color: "#2563EB",
        highlight_text_color: "#FFFFFF",
        caption_animation: "fade",
        max_words: 5,
      },
    },
    {
      id: "karaoke",
      name: "Karaoke",
      sample: "Karaoke",
      style: {
        ...DEFAULT_STYLE,
        font: "Cadence Montserrat",
        size: 74,
        color: "#FACC15",
        outline: 0,
        shadow: 0,
        background: 92,
        bg_color: "#000000",
        uppercase: false,
        highlight_mode: "color",
        highlight_color: "#FFFFFF",
        caption_animation: "none",
        max_words: 5,
      },
    },
    {
      id: "marker",
      name: "Marker",
      sample: "Marker",
      style: {
        ...DEFAULT_STYLE,
        font: "Cadence Permanent Marker",
        size: 78,
        color: "#FFFFFF",
        outline: 5,
        outline_color: "#000000",
        shadow: 3,
        uppercase: false,
        highlight_mode: "box",
        highlight_color: "#FFDD00",
        highlight_text_color: "#111111",
        caption_animation: "shake",
      },
    },
    {
      id: "impact",
      name: "Impact",
      sample: "IMPACT",
      style: {
        ...DEFAULT_STYLE,
        font: "Cadence Bebas Neue",
        size: 168,
        color: "#FFFFFF",
        outline: 6,
        outline_color: "#000000",
        shadow: 4,
        uppercase: true,
        letter_spacing: 1,
        highlight_mode: "box",
        highlight_color: "#FFDD00",
        highlight_text_color: "#111111",
        caption_animation: "pop",
      },
    },
  ];

  const EFFECTS = [
    { id: "none", label: "Original", css: "none" },
    {
      id: "bw",
      label: "Noir & blanc",
      css: "grayscale(1) contrast(1.06) brightness(0.99)",
    },
    {
      id: "sepia",
      label: "Sépia",
      css: "sepia(0.72) saturate(0.84) contrast(1.04)",
    },
    {
      id: "cinema",
      label: "Cinéma",
      css: "contrast(1.13) saturate(1.15) brightness(0.98)",
    },
    {
      id: "cool",
      label: "Froid",
      css: "saturate(1.06) contrast(1.02) hue-rotate(-7deg)",
    },
    {
      id: "warm",
      label: "Chaud",
      css: "sepia(0.22) saturate(1.2) contrast(1.04) brightness(1.01)",
    },
  ];

  const SWATCHES = [
    "#FFFFFF",
    "#FFDD00",
    "#FACC15",
    "#FF6B35",
    "#ED3D5B",
    "#F43F5E",
    "#00FFCC",
    "#2563EB",
    "#A855F7",
    "#000000",
  ];

  const MODEL_LABELS = {
    base: { name: "Rapide", meta: "Base" },
    small: { name: "Précis", meta: "Small" },
  };

  /* =========================================================================
     State & helpers
     ========================================================================= */

  const state = {
    health: null,
    projects: [],
    project: null,
    cues: [],
    style: { ...DEFAULT_STYLE },
    effect: "none",
    quality: "balanced",
    model: localStorage.getItem("cadence.model") || "base",
    language: localStorage.getItem("cadence.language") || "auto",
    activeCueId: null,
    activeWordIndex: null,
    activePanel: "styles",
    zoom: 1,
    speed: 1,
    history: [],
    historyIndex: -1,
    preset: "clean",
    overlayVisible: true,
    search: "",
    duration: 0,
    currentTime: 0,
    scrubbing: false,
    ticking: false,
    transcribing: false,
    transcribeTimer: null,
    transcribeJob: null,
    exportTimer: null,
    exportJob: null,
    exportActive: false,
    showExportSuccess: false,
    lastExport: null,
    uploading: false,
    uploadXHR: null,
    saving: false,
    saveQueued: false,
    saveError: false,
    saveTimer: null,
    dirty: false,
    saveStatusTimer: null,
    openingProject: false,
  };

  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));

  const icon = (name, cls = "ic") =>
    `<svg class="${cls}" aria-hidden="true"><use href="#i-${name}"></use></svg>`;

  const clamp = (value, min, max) => Math.min(max, Math.max(min, value));

  const uid = () =>
    `c${Date.now().toString(36)}${Math.random().toString(36).slice(2, 7)}`;

  function formatDuration(seconds, forceHours = false) {
    const value = Number.isFinite(seconds) ? Math.max(0, seconds) : 0;
    const hours = Math.floor(value / 3600);
    const minutes = Math.floor((value % 3600) / 60);
    const secs = Math.floor(value % 60);
    if (hours > 0 || forceHours) {
      return `${hours}:${String(minutes).padStart(2, "0")}:${String(secs).padStart(2, "0")}`;
    }
    return `${minutes}:${String(secs).padStart(2, "0")}`;
  }

  function formatPreciseTime(seconds) {
    const value = Number.isFinite(seconds) ? Math.max(0, seconds) : 0;
    const minutes = Math.floor(value / 60);
    const secs = Math.floor(value % 60);
    const tenth = Math.floor((value % 1) * 10);
    return `${minutes}:${String(secs).padStart(2, "0")}.${tenth}`;
  }

  function formatTick(seconds, span) {
    const value = Number.isFinite(seconds) ? Math.max(0, seconds) : 0;
    const minutes = Math.floor(value / 60);
    const secs = value % 60;
    if (span <= 12) {
      return `${minutes}:${secs.toFixed(1).padStart(4, "0")}`;
    }
    return `${minutes}:${String(Math.floor(secs)).padStart(2, "0")}`;
  }

  function formatCueTime(seconds) {
    const value = Number.isFinite(seconds) ? Math.max(0, seconds) : 0;
    const hours = Math.floor(value / 3600);
    const minutes = Math.floor((value % 3600) / 60);
    const secs = Math.floor(value % 60);
    const millis = Math.round((value - Math.floor(value)) * 1000);
    const safeMillis = millis >= 1000 ? 999 : millis;
    if (hours > 0) {
      return `${String(hours).padStart(2, "0")}:${String(minutes).padStart(2, "0")}:${String(secs).padStart(2, "0")}.${String(safeMillis).padStart(3, "0")}`;
    }
    return `${String(minutes).padStart(2, "0")}:${String(secs).padStart(2, "0")}.${String(safeMillis).padStart(3, "0")}`;
  }

  function parseCueTime(raw) {
    if (typeof raw !== "string") return null;
    const text = raw.trim().replace(",", ".");
    if (!/^\d{1,3}(:\d{1,2}){0,2}(\.\d{1,3})?$/.test(text)) return null;
    const parts = text.split(":");
    let seconds = 0;
    if (parts.length === 3) {
      seconds = Number(parts[0]) * 3600 + Number(parts[1]) * 60 + parseFloat(parts[2]);
    } else if (parts.length === 2) {
      seconds = Number(parts[0]) * 60 + parseFloat(parts[1]);
    } else {
      seconds = parseFloat(parts[0]);
    }
    return Number.isFinite(seconds) ? Math.max(0, seconds) : null;
  }

  function formatBytes(bytes) {
    if (!Number.isFinite(bytes) || bytes <= 0) return "—";
    if (bytes >= 1024 * 1024 * 1024) {
      return `${(bytes / (1024 * 1024 * 1024)).toFixed(2)} Go`;
    }
    if (bytes >= 1024 * 1024) {
      return `${(bytes / (1024 * 1024)).toFixed(1)} Mo`;
    }
    return `${Math.round(bytes / 1024)} Ko`;
  }

  function formatDate(iso) {
    if (!iso) return "";
    const date = new Date(iso);
    if (Number.isNaN(date.getTime())) return "";
    return date.toLocaleDateString("fr-FR", { day: "2-digit", month: "short" });
  }

  function hexToRgba(hex, alpha) {
    const value = String(hex || "#000000").replace("#", "");
    const full = value.length === 3 ? value.split("").map((char) => char + char).join("") : value;
    const number = parseInt(full, 16);
    if (Number.isNaN(number)) return `rgba(0,0,0,${alpha})`;
    const red = (number >> 16) & 255;
    const green = (number >> 8) & 255;
    const blue = number & 255;
    return `rgba(${red}, ${green}, ${blue}, ${alpha})`;
  }

  function normalizeStyle(raw) {
    const style = { ...DEFAULT_STYLE, ...(raw || {}) };
    if (FONT_ALIASES[style.font]) style.font = FONT_ALIASES[style.font];
    style.size = clamp(Number(style.size) || DEFAULT_STYLE.size, 24, 280);
    style.outline = clamp(Number(style.outline) || 0, 0, 10);
    style.shadow = clamp(Number(style.shadow) || 0, 0, 10);
    style.background = clamp(Number(style.background) || 0, 0, 95);
    style.margin_v = clamp(Number(style.margin_v) || 0, 0, 800);
    style.emphasis_scale = clamp(Number(style.emphasis_scale) || 128, 100, 220);
    style.max_width = clamp(Number(style.max_width) || 86, 30, 100);
    if (!FONTS.some((font) => font.name === style.script_font)) style.script_font = DEFAULT_STYLE.script_font;
    style.max_words = Math.round(clamp(Number(style.max_words) || 3, 1, 20));
    style.glow = clamp(Number(style.glow) || 0, 0, 20);
    if (!["box", "color", "none"].includes(style.highlight_mode)) style.highlight_mode = "box";
    style.position_x = clamp(Number(style.position_x) || 0, 0, 100);
    style.position_y = clamp(Number(style.position_y) || 0, 0, 100);
    style.letter_spacing = clamp(Number(style.letter_spacing) || 0, -20, 40);
    if (!ANIMATIONS.some((item) => item.id === style.caption_animation)) style.caption_animation = "none";
    if (!FONTS.some((font) => font.name === style.font)) style.font = DEFAULT_STYLE.font;
    return style;
  }

  function styleMatchesPreset(style, presetStyle) {
    const numeric = ["size", "outline", "shadow", "background", "margin_v", "letter_spacing", "position_x", "position_y", "max_words", "glow", "emphasis_scale", "max_width"];
    const keys = [
      "font",
      "color",
      "outline_color",
      "bg_color",
      "position",
      "caption_animation",
      "bold",
      "italic",
      "uppercase",
      "word_highlight",
      "highlight_color",
      "highlight_mode",
      "highlight_text_color",
      "emphasis_color",
      "script_font",
      ...numeric,
    ];
    return keys.every((key) => {
      if (numeric.includes(key)) {
        return Math.abs(Number(style[key]) - Number(presetStyle[key])) < 0.01;
      }
      return style[key] === presetStyle[key];
    });
  }

  function detectPreset(style) {
    const preset = PRESETS.find((item) => styleMatchesPreset(style, item.style));
    return preset ? preset.id : null;
  }

  function api(path, options = {}) {
    const config = { method: "GET", ...options };
    if (config.body && !(config.body instanceof FormData)) {
      config.body = JSON.stringify(config.body);
      config.headers = { "Content-Type": "application/json", ...(config.headers || {}) };
    }
    return fetch(path, config).then(async (response) => {
      let data = null;
      try {
        data = await response.json();
      } catch {
        data = null;
      }
      if (!response.ok) {
        const error = new Error(data?.error || `Erreur ${response.status}`);
        error.status = response.status;
        throw error;
      }
      return data;
    });
  }

  function toast(message, type = "success", duration = 4200) {
    const element = document.createElement("div");
    element.className = `toast ${type === "error" ? "error" : ""}`;
    element.innerHTML = `<span class="toast-icon">${icon(type === "error" ? "alert" : "check")}</span><p></p>`;
    $("p", element).textContent = message;
    els.toasts.appendChild(element);
    const remove = () => {
      element.classList.add("leaving");
      setTimeout(() => element.remove(), 220);
    };
    setTimeout(remove, duration);
  }

  /* =========================================================================
     DOM cache
     ========================================================================= */

  const els = {
    topbar: $(".topbar"),
    brandBtn: $("#brandBtn"),
    newProjectBtn: $("#newProjectBtn"),
    exportBtn: $("#exportBtn"),
    enginePill: $("#enginePill"),
    engineLabel: $("#engineLabel"),
    projectCrumb: $("#projectCrumb"),
    saveStatus: $("#saveStatus"),
    homeView: $("#homeView"),
    studioView: $("#studioView"),
    dropzone: $("#dropzone"),
    recentSection: $("#recentSection"),
    recentGrid: $("#recentGrid"),
    fileInput: $("#fileInput"),
    srtInput: $("#srtInput"),

    projectTitle: $("#projectTitle"),
    changeVideoBtn: $("#changeVideoBtn"),
    mediaThumb: $("#mediaThumb"),
    mediaResolution: $("#mediaResolution"),
    posterPlay: $("#posterPlay"),
    mediaName: $("#mediaName"),
    mediaDetails: $("#mediaDetails"),
    statDuration: $("#statDuration"),
    statResolution: $("#statResolution"),
    statCues: $("#statCues"),

    languageSelect: $("#languageSelect"),
    modelToggle: $("#modelToggle"),
    generateBtn: $("#aiGenerateBtn"),
    topGenerateBtn: $("#generateBtn"),
    transcribeBadge: $("#transcribeBadge"),
    transcribeJob: $("#transcribeJob"),
    transcribeMessage: $("#transcribeMessage"),
    transcribePercent: $("#transcribePercent"),
    transcribeProgressFill: $("#transcribeProgressFill"),
    transcribeError: $("#transcribeError"),
    transcribeErrorText: $("#transcribeErrorText"),
    transcribeMeta: $("#transcribeMeta"),

    stageShell: $("#stageShell"),
    stage: $("#stage"),
    video: $("#video"),
    stagePoster: $("#stagePoster"),
    subtitleLayer: $("#subtitleLayer"),
    subtitleText: $("#subtitleText"),
    bigPlay: $("#bigPlay"),
    videoLoader: $("#videoLoader"),
    playBtn: $("#playBtn"),
    muteBtn: $("#muteBtn"),
    volumeBar: $("#volumeBar"),
    fullscreenBtn: $("#fullscreenBtn"),
    currentTime: $("#currentTime"),
    totalTime: $("#totalTime"),
    seekBar: $("#seekBar"),
    toggleSubsBtn: $("#toggleSubsBtn"),
    stageEffectChip: $("#stageEffectChip"),

    timeline: $("#timeline"),
    timelineCues: $("#timelineCues"),
    timelineTicks: $("#timelineTicks"),
    timelineCount: $("#timelineCount"),
    waveformImg: $("#waveformImg"),
    playhead: $("#playhead"),

    cueList: $("#cueList"),
    cueEmpty: $("#cueEmpty"),
    cueCountBadge: $("#cueCountBadge"),
    cueSearchWrap: $("#cueSearchWrap"),
    cueSearch: $("#cueSearch"),
    addCueBtn: $("#addCueBtn"),
    importSrtBtn: $("#importSrtBtn"),
    downloadSrtBtn: $("#downloadSrtBtn"),
    emptyGenerateBtn: $("#emptyGenerateBtn"),
    emptyAddBtn: $("#emptyAddBtn"),

    dock: $("#dock"),
    dockRail: $("#dockRail"),
    dockTitle: $("#dockTitle"),
    dockMeta: $("#dockMeta"),
    dockBody: $(".dock-body"),
    subtitleSelection: $("#subtitleSelection"),
    overlaySizeDown: $("#overlaySizeDown"),
    overlaySizeUp: $("#overlaySizeUp"),
    overlaySizeValue: $("#overlaySizeValue"),
    overlayFontButton: $("#overlayFontButton"),
    overlayFontMenu: $("#overlayFontMenu"),
    overlayColorButton: $("#overlayColorButton"),
    overlayPinButton: $("#overlayPinButton"),
    overlayStylesButton: $("#overlayStylesButton"),
    overlayAnimateButton: $("#overlayAnimateButton"),
    overlayMoreButton: $("#overlayMoreButton"),
    presetGrid: $("#presetGrid"),
    presetState: $("#presetState"),
    fontSelect: $("#fontSelect"),
    fontKind: $("#fontKind"),
    fontPreview: $("#fontPreview"),
    sizeRange: $("#sizeRange"),
    sizeOutput: $("#sizeOutput"),
    colorInput: $("#colorInput"),
    colorFill: $("#colorFill"),
    colorHex: $("#colorHex"),
    wordHighlightInput: $("#wordHighlightInput"),
    highlightColorInput: $("#highlightColorInput"),
    highlightColorFill: $("#highlightColorFill"),
    textSwatches: $("#textSwatches"),
    outlineRange: $("#outlineRange"),
    outlineOutput: $("#outlineOutput"),
    outlineColorInput: $("#outlineColorInput"),
    outlineColorFill: $("#outlineColorFill"),
    shadowRange: $("#shadowRange"),
    shadowOutput: $("#shadowOutput"),
    backgroundRange: $("#backgroundRange"),
    backgroundOutput: $("#backgroundOutput"),
    bgColorInput: $("#bgColorInput"),
    bgColorFill: $("#bgColorFill"),
    positionSeg: $("#positionSeg"),
    animationGrid: $("#animationGrid"),
    animationState: $("#animationState"),
    maxWordsRange: $("#maxWordsRange"),
    maxWordsOutput: $("#maxWordsOutput"),
    maxWidthRange: $("#maxWidthRange"),
    maxWidthOutput: $("#maxWidthOutput"),
    highlightModeSeg: $("#highlightModeSeg"),
    highlightTextInput: $("#highlightTextInput"),
    highlightTextFill: $("#highlightTextFill"),
    emphasisColorInput: $("#emphasisColorInput"),
    emphasisColorFill: $("#emphasisColorFill"),
    glowRange: $("#glowRange"),
    glowOutput: $("#glowOutput"),
    undoBtn: $("#undoBtn"),
    redoBtn: $("#redoBtn"),
    prevCueBtn: $("#prevCueBtn"),
    nextCueBtn: $("#nextCueBtn"),
    speedBtn: $("#speedBtn"),
    shortcutsBtn: $("#shortcutsBtn"),
    zoomInBtn: $("#zoomInBtn"),
    zoomOutBtn: $("#zoomOutBtn"),
    helpBtn: $("#helpBtn"),
    timelineWrap: $(".timeline-wrap"),
    marginRange: $("#marginRange"),
    marginOutput: $("#marginOutput"),
    boldBtn: $("#boldBtn"),
    italicBtn: $("#italicBtn"),
    uppercaseBtn: $("#uppercaseBtn"),
    spacingRange: $("#spacingRange"),
    spacingOutput: $("#spacingOutput"),
    effectGrid: $("#effectGrid"),
    qualityToggle: $("#qualityToggle"),
    summaryResolution: $("#summaryResolution"),
    summaryEffect: $("#summaryEffect"),
    summaryCues: $("#summaryCues"),
    summaryDuration: $("#summaryDuration"),
    exportPanelBtn: $("#exportPanelBtn"),

    toasts: $("#toasts"),
    exportDialog: $("#exportDialog"),
    closeExportBtn: $("#closeExportBtn"),
    exportSetup: $("#exportSetup"),
    exportPreview: $(".export-preview"),
    exportThumb: $("#exportThumb"),
    exportSubtitlePreview: $("#exportSubtitlePreview"),
    exportResolution: $("#exportResolution"),
    exportEffect: $("#exportEffect"),
    exportCueCount: $("#exportCueCount"),
    exportDuration: $("#exportDuration"),
    exportQualityToggle: $("#exportQualityToggle"),
    exportNoCues: $("#exportNoCues"),
    lastExportRow: $("#lastExportRow"),
    lastExportName: $("#lastExportName"),
    lastExportLink: $("#lastExportLink"),
    exportProgress: $("#exportProgress"),
    exportRing: $("#exportRing"),
    exportPercent: $("#exportPercent"),
    exportMessage: $("#exportMessage"),
    exportProgressFill: $("#exportProgressFill"),
    exportProgressNote: $("#exportProgressNote"),
    exportSuccess: $("#exportSuccess"),
    exportSuccessMeta: $("#exportSuccessMeta"),
    downloadExportBtn: $("#downloadExportBtn"),
    exportAgainBtn: $("#exportAgainBtn"),
    exportActions: $("#exportActions"),
    cancelExportBtn: $("#cancelExportBtn"),
    startExportBtn: $("#startExportBtn"),

    confirmDialog: $("#confirmDialog"),
    confirmTitle: $("#confirmTitle"),
    confirmText: $("#confirmText"),
    confirmCancelBtn: $("#confirmCancelBtn"),
    confirmOkBtn: $("#confirmOkBtn"),

    importOverlay: $("#importOverlay"),
    importName: $("#importName"),
    importMessage: $("#importMessage"),
    importProgressFill: $("#importProgressFill"),
    importPercent: $("#importPercent"),
    importCancelBtn: $("#importCancelBtn"),
    dragOverlay: $("#dragOverlay"),
  };

  /* =========================================================================
     Initialisation
     ========================================================================= */

  let dragDepth = 0;
  let confirmResolve = null;

  function init() {
    populateSelects();
    renderPresets();
    renderAnimations();
    bindStudioChrome();
    renderEffects();
    renderSwatches();
    bindPlayerEvents();
    bindSubtitleDragEvents();
    bindInspectorEvents();
    bindEditorEvents();
    bindUploadEvents();
    bindModalEvents();
    paintAllRanges();
    updateVolumeUI();
    loadHealth();
    loadRecent();
    handleRoute();
  }

  function populateSelects() {
    const languageSelect = els.languageSelect;
    languageSelect.innerHTML = "";
    Object.entries(LANGUAGES).forEach(([code, label]) => {
      const option = document.createElement("option");
      option.value = code;
      option.textContent = label;
      languageSelect.appendChild(option);
    });
    if (LANGUAGES[state.language]) languageSelect.value = state.language;

    const fontSelect = els.fontSelect;
    fontSelect.innerHTML = "";
    FONTS.forEach((font) => {
      const option = document.createElement("option");
      option.value = font.name;
      option.textContent = font.label || font.name;
      fontSelect.appendChild(option);
    });
    fontSelect.value = state.style.font;
  }

  async function loadHealth() {
    try {
      const health = await api("/api/health");
      state.health = health;
      if (health.languages) {
        els.languageSelect.innerHTML = "";
        Object.entries(health.languages).forEach(([code, label]) => {
          const option = document.createElement("option");
          option.value = code;
          option.textContent = label;
          els.languageSelect.appendChild(option);
        });
        els.languageSelect.value = LANGUAGES[state.language] ? state.language : "auto";
      }
      if (Array.isArray(health.fonts)) {
        FONTS.length = 0;
        health.fonts.forEach((font) => {
          FONTS.push({ name: font.name, label: font.label || font.name, kind: font.kind || "" });
          if (font.scale) FONT_SCALES[font.name] = font.scale;
        });
        renderOverlayFontMenu();
        els.fontSelect.innerHTML = "";
        health.fonts.forEach((font) => {
          const option = document.createElement("option");
          option.value = font.name;
          option.textContent = font.label || font.name;
          els.fontSelect.appendChild(option);
        });
      }
      const models = health.models || {};
      if (models.base && !models.base.available && models.small?.available) {
        state.model = "small";
      }
      if (!models[state.model]?.available) {
        const firstAvailable = Object.keys(models).find((key) => models[key]?.available);
        if (firstAvailable) state.model = firstAvailable;
      }
      syncModelButtons();
      applyHealthState();
      if (state.project) {
        renderTranscriptionInfo();
        updateTranscriptionAvailability();
      }
    } catch (error) {
      els.enginePill.classList.add("error");
      els.engineLabel.textContent = "Serveur indisponible";
      els.enginePill.title = error.message;
      els.transcribeBadge.textContent = "Hors ligne";
    }
  }

  function applyHealthState() {
    if (!state.health) return;
    const ffmpegOk = Boolean(state.health.ffmpeg);
    const whisperOk = Boolean(state.health.whisper);
    els.enginePill.classList.toggle("error", !ffmpegOk || !whisperOk);
    if (!ffmpegOk) {
      els.engineLabel.textContent = "FFmpeg manquant";
      els.enginePill.title = "FFmpeg est requis pour lire et exporter les vidéos.";
    } else if (!whisperOk) {
      els.engineLabel.textContent = "Transcription indisponible";
      els.enginePill.title = "Le moteur Whisper n’est pas installé. L’édition manuelle reste disponible.";
    } else {
      els.engineLabel.textContent = "Moteur prêt";
      els.enginePill.title = "FFmpeg et Whisper sont disponibles localement.";
    }
    if (!whisperOk) {
      els.transcribeBadge.textContent = "Manuel";
      els.transcribeBadge.classList.remove("accent");
    }
    const models = state.health.models || {};
    $$("[data-model]", els.modelToggle).forEach((button) => {
      const model = models[button.dataset.model];
      const available = Boolean(model?.available);
      button.classList.toggle("unavailable", !available);
      button.title = available
        ? "Modèle disponible localement"
        : "Le modèle sera téléchargé au premier usage.";
      const meta = $("span", button);
      if (meta) {
        meta.textContent = available
          ? MODEL_LABELS[button.dataset.model]?.meta || ""
          : "À télécharger";
      }
    });
  }

  function syncModelButtons() {
    $$("[data-model]", els.modelToggle).forEach((button) => {
      button.classList.toggle("active", button.dataset.model === state.model);
    });
  }

  /* =========================================================================
     Routing & project lifecycle
     ========================================================================= */

  async function handleRoute() {
    const projectId = new URLSearchParams(window.location.search).get("p");
    if (projectId) {
      await openProject(projectId, { push: false, silent: true });
    } else {
      showHome({ push: false });
    }
  }

  async function loadRecent() {
    try {
      const data = await api("/api/projects");
      state.projects = data.projects || [];
      renderRecent();
    } catch {
      els.recentSection.hidden = true;
    }
  }

  function renderRecent() {
    if (!state.projects.length) {
      els.recentSection.hidden = true;
      els.recentGrid.innerHTML = "";
      return;
    }
    els.recentSection.hidden = false;
    els.recentGrid.innerHTML = "";
    state.projects.slice(0, 8).forEach((project) => {
      const card = document.createElement("article");
      card.className = "recent-card";

      const main = document.createElement("button");
      main.type = "button";
      main.className = "recent-main";
      main.dataset.id = project.id;
      main.setAttribute("aria-label", `Ouvrir ${project.name}`);

      const thumb = document.createElement("div");
      thumb.className = "recent-thumb";
      if (project.has_thumbnail) {
        const img = document.createElement("img");
        img.src = project.thumbnail_url;
        img.alt = "";
        img.loading = "lazy";
        img.addEventListener("error", () => img.remove());
        thumb.appendChild(img);
      }
      const play = document.createElement("span");
      play.className = "recent-play";
      play.innerHTML = icon("play");
      thumb.appendChild(play);

      if (project.duration) {
        const duration = document.createElement("span");
        duration.className = "recent-duration";
        duration.textContent = formatDuration(project.duration);
        thumb.appendChild(duration);
      }

      const info = document.createElement("div");
      info.className = "recent-info";
      const name = document.createElement("h3");
      name.className = "recent-name";
      name.textContent = project.name;
      const meta = document.createElement("p");
      meta.className = "recent-meta";
      const cueText = `${project.cue_count || 0} sous-titre${(project.cue_count || 0) > 1 ? "s" : ""}`;
      const dateText = formatDate(project.updated_at);
      meta.textContent = [cueText, dateText].filter(Boolean).join(" · ");
      info.append(name, meta);

      main.append(thumb, info);
      main.addEventListener("click", () => openProject(project.id));

      const remove = document.createElement("button");
      remove.type = "button";
      remove.className = "recent-delete";
      remove.title = "Supprimer ce projet";
      remove.setAttribute("aria-label", `Supprimer ${project.name}`);
      remove.innerHTML = icon("trash");
      remove.addEventListener("click", async (event) => {
        event.stopPropagation();
        const confirmed = await confirmAction({
          title: "Supprimer ce projet ?",
          text: `« ${project.name} » et ses fichiers locaux seront définitivement supprimés.`,
          confirmLabel: "Supprimer",
          danger: true,
        });
        if (!confirmed) return;
        try {
          await api(`/api/projects/${project.id}`, { method: "DELETE" });
          state.projects = state.projects.filter((item) => item.id !== project.id);
          renderRecent();
          toast("Projet supprimé.");
        } catch (error) {
          toast(error.message, "error");
        }
      });

      card.append(main, remove);
      els.recentGrid.appendChild(card);
    });
  }

  function showHome({ push = true } = {}) {
    if (state.dirty) flushSave();
    stopTranscribePoll();
    stopExportPoll();
    clearTimeout(state.saveTimer);
    state.project = null;
    state.cues = [];
    state.activeCueId = null;
    state.duration = 0;
    state.saveError = false;
    state.currentTime = 0;
    state.exportActive = false;
    state.showExportSuccess = false;
    state.transcribing = false;
    els.video.pause();
    els.video.removeAttribute("src");
    els.video.load();
    els.stagePoster.removeAttribute("src");
    els.stagePoster.classList.add("hidden");
    els.subtitleLayer.hidden = true;
    els.homeView.hidden = false;
    els.studioView.hidden = true;
    document.body.classList.remove("studio-mode");
    document.body.classList.add("home-mode");
    els.projectCrumb.textContent = "Nouveau projet";
    els.exportBtn.disabled = true;
    els.saveStatus.hidden = true;
    document.title = "Cadence — Studio de sous-titres";
    if (push) {
      history.pushState({}, "", window.location.pathname);
    }
    loadRecent();
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  async function openProject(projectId, { push = true, silent = false } = {}) {
    if (!projectId) return;
    if (state.openingProject) return;
    if (state.project?.id === projectId) return;
    state.openingProject = true;
    try {
      if (state.dirty && !(await ensureSaved())) {
        toast("Les modifications en cours n’ont pas pu être enregistrées.", "error");
        return;
      }
      const data = await api(`/api/projects/${projectId}`);
      const project = data.project;
      stopTranscribePoll();
      stopExportPoll();
      state.project = project;
      state.cues = (project.cues || []).map((cue) => ({ ...cue }));
      state.style = normalizeStyle(project.style);
      state.effect = project.effect || "none";
      state.quality = project.quality || "balanced";
      state.preset = detectPreset(state.style);
      state.activeCueId = null;
      state.activePanel = "styles";
      state.zoom = 1;
      resetHistory();
      state.overlayVisible = true;
      state.search = "";
      els.cueSearch.value = "";
      state.duration = Number(project.duration) || 0;
      state.currentTime = 0;
      state.transcribing = false;
      state.transcribeJob = null;
      state.exportJob = null;
      state.exportActive = false;
      state.showExportSuccess = false;
      state.lastExport = (project.exports || [])[0] || null;
      state.dirty = false;
      state.saveError = false;

      els.homeView.hidden = true;
      els.studioView.hidden = false;
      document.body.classList.add("studio-mode");
      document.body.classList.remove("home-mode");
      window.scrollTo({ top: 0, left: 0, behavior: "auto" });
      if (els.dockBody) els.dockBody.scrollTop = 0;
      els.projectCrumb.textContent = project.name;
      els.projectTitle.textContent = project.name;
      els.exportBtn.disabled = false;
      els.saveStatus.hidden = true;
      els.exportBtn.disabled = false;
      document.title = `${project.name} — Cadence`;
      setPanel("styles");
      setOverlayVisibility(true, false);

      els.mediaThumb.removeAttribute("src");
      if (project.has_thumbnail) {
        els.mediaThumb.src = project.thumbnail_url;
        els.mediaThumb.alt = `Aperçu de ${project.name}`;
        els.stagePoster.src = project.thumbnail_url;
        els.stagePoster.alt = "";
        els.stagePoster.classList.remove("hidden");
      } else {
        els.stagePoster.removeAttribute("src");
        els.stagePoster.classList.add("hidden");
      }
      els.mediaName.textContent = project.original_name || `${project.name}.mp4`;
      els.mediaDetails.textContent = `${project.width || "—"} × ${project.height || "—"} · ${Math.round(project.fps || 30)} fps`;
      els.mediaResolution.textContent = `${project.height || "—"}p`;
      els.statDuration.textContent = formatDuration(project.duration);
      els.statResolution.textContent = `${project.width || "—"} × ${project.height || "—"}`;
      els.waveformImg.removeAttribute("src");
      if (project.has_waveform) {
        els.waveformImg.src = project.waveform_url;
      }
      els.downloadSrtBtn.href = project.srt_url || "#";

      const loaderText = $("span:last-child", els.videoLoader);
      if (loaderText) loaderText.textContent = "Chargement de la vidéo…";
      els.videoLoader.classList.remove("hidden");
      els.totalTime.textContent = formatDuration(project.duration);
      els.currentTime.textContent = "0:00";
      els.seekBar.max = String(project.duration || 0);
      els.seekBar.value = "0";
      els.video.src = project.video_url;
      els.video.load();
      els.video.currentTime = 0;

      renderPresets();
      renderEffects();
      syncStyleControls();
      renderTranscriptionInfo();
      renderCueList();
      renderTimeline();
      updateCounts();
      updateStageEffect();
      updateExportSummary();
      updateTranscriptionAvailability();
      syncQualityButtons();
      fitStage();

      if (push) {
        const url = `${window.location.pathname}?p=${encodeURIComponent(project.id)}`;
        if (`${window.location.pathname}${window.location.search}` !== url) {
          history.pushState({}, "", url);
        }
      }
      requestAnimationFrame(fitStage);
    } catch (error) {
      if (!silent) toast(error.message, "error");
      showHome({ push: false });
      history.replaceState({}, "", window.location.pathname);
    } finally {
      state.openingProject = false;
    }
  }

  /* =========================================================================
     Upload & drag/drop
     ========================================================================= */

  function isVideoFile(file) {
    if (!file) return false;
    return /\.(mp4|mov|mkv|webm|avi|m4v|mpeg|mpg)$/i.test(file.name);
  }

  function bindUploadEvents() {
    const openPicker = () => {
      if (state.uploading) return;
      els.fileInput.value = "";
      els.fileInput.click();
    };

    els.dropzone.addEventListener("click", openPicker);
    els.dropzone.addEventListener("keydown", (event) => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        openPicker();
      }
    });

    els.dropzone.addEventListener("dragover", (event) => {
      event.preventDefault();
      event.stopPropagation();
      els.dropzone.classList.add("dragover");
    });
    els.dropzone.addEventListener("dragleave", () => {
      els.dropzone.classList.remove("dragover");
    });
    els.dropzone.addEventListener("drop", (event) => {
      event.preventDefault();
      event.stopPropagation();
      els.dropzone.classList.remove("dragover");
      hideDragOverlay();
      const file = event.dataTransfer?.files?.[0];
      if (file) uploadVideo(file);
    });

    els.fileInput.addEventListener("change", () => {
      const file = els.fileInput.files?.[0];
      if (file) uploadVideo(file);
      els.fileInput.value = "";
    });

    els.changeVideoBtn.addEventListener("click", openPicker);
    els.importCancelBtn.addEventListener("click", () => {
      if (state.uploadXHR) state.uploadXHR.abort();
    });

    document.addEventListener("dragenter", (event) => {
      if (!event.dataTransfer?.types?.includes("Files")) return;
      if (state.uploading || els.importOverlay.hidden === false) return;
      event.preventDefault();
      dragDepth += 1;
      showDragOverlay();
    });
    document.addEventListener("dragover", (event) => {
      if (event.dataTransfer?.types?.includes("Files")) {
        event.preventDefault();
      }
    });
    document.addEventListener("dragleave", (event) => {
      if (!event.dataTransfer?.types?.includes("Files")) return;
      dragDepth = Math.max(0, dragDepth - 1);
      if (dragDepth === 0) hideDragOverlay();
    });
    document.addEventListener("drop", (event) => {
      if (!event.dataTransfer?.files?.length) return;
      event.preventDefault();
      dragDepth = 0;
      hideDragOverlay();
      const file = event.dataTransfer.files[0];
      if (file) uploadVideo(file);
    });
    window.addEventListener("blur", () => {
      dragDepth = 0;
      hideDragOverlay();
    });
  }

  function showDragOverlay() {
    if (state.uploading) return;
    els.dragOverlay.hidden = false;
  }

  function hideDragOverlay() {
    els.dragOverlay.hidden = true;
  }

  function uploadVideo(file) {
    if (state.uploading) return;
    if (!isVideoFile(file)) {
      toast("Format non pris en charge. Choisissez un fichier MP4, MOV, MKV, WEBM ou AVI.", "error");
      return;
    }
    const maxBytes = state.health?.limits?.max_upload || 4 * 1024 * 1024 * 1024;
    if (file.size > maxBytes) {
      toast(`Cette vidéo dépasse la limite de ${formatBytes(maxBytes)}.`, "error");
      return;
    }

    state.uploading = true;
    els.importOverlay.hidden = false;
    els.importName.textContent = file.name;
    els.importMessage.textContent = "Transfert du fichier…";
    setImportProgress(0);
    els.importCancelBtn.hidden = false;

    const xhr = new XMLHttpRequest();
    state.uploadXHR = xhr;
    xhr.open("POST", "/api/projects");
    xhr.responseType = "json";

    xhr.upload.addEventListener("progress", (event) => {
      if (!event.lengthComputable) return;
      const percent = Math.min(90, Math.round((event.loaded / event.total) * 90));
      setImportProgress(percent);
      if (percent > 40) els.importMessage.textContent = "Transfert de la vidéo…";
    });
    xhr.upload.addEventListener("load", () => {
      setImportProgress(93);
      els.importMessage.textContent = "Analyse de la vidéo et création de l’aperçu…";
    });
    xhr.addEventListener("load", async () => {
      state.uploading = false;
      state.uploadXHR = null;
      const response = xhr.response;
      if (xhr.status >= 200 && xhr.status < 300 && response?.project) {
        setImportProgress(100);
        els.importMessage.textContent = "Projet prêt.";
        setTimeout(async () => {
          els.importOverlay.hidden = true;
          await openProject(response.project.id, { push: true });
          toast("Vidéo importée. À vous de jouer.");
          loadRecent();
        }, 380);
      } else {
        els.importOverlay.hidden = true;
        toast(response?.error || "L’import de la vidéo a échoué.", "error", 6500);
      }
    });
    xhr.addEventListener("error", () => {
      state.uploading = false;
      state.uploadXHR = null;
      els.importOverlay.hidden = true;
      toast("Impossible de contacter le moteur local. Vérifiez que Cadence est lancé.", "error");
    });
    xhr.addEventListener("abort", () => {
      state.uploading = false;
      state.uploadXHR = null;
      els.importOverlay.hidden = true;
      toast("Import annulé.");
    });

    const formData = new FormData();
    formData.append("video", file);
    xhr.send(formData);
  }

  function setImportProgress(percent) {
    const safe = clamp(percent, 0, 100);
    els.importProgressFill.style.width = `${safe}%`;
    els.importPercent.textContent = `${Math.round(safe)} %`;
  }

  /* =========================================================================
     Player
     ========================================================================= */

  function bindPlayerEvents() {
    els.playBtn.addEventListener("click", togglePlay);
    els.bigPlay.addEventListener("click", togglePlay);
    els.posterPlay.addEventListener("click", () => {
      hideStagePoster();
      els.video.currentTime = 0;
      els.video.play().catch(() => {});
    });

    els.stage.addEventListener("click", (event) => {
      if (event.target.closest(".subtitle-selection, .big-play, button, input")) return;
      togglePlay();
    });

    els.seekBar.addEventListener("input", () => {
      const time = Number(els.seekBar.value) || 0;
      seekTo(time);
    });
    els.seekBar.addEventListener("pointerdown", () => {
      state.scrubbing = true;
    });
    window.addEventListener("pointerup", () => {
      state.scrubbing = false;
    });

    els.fullscreenBtn.addEventListener("click", toggleFullscreen);
    els.muteBtn.addEventListener("click", toggleMute);
    els.volumeBar.addEventListener("input", () => {
      const value = Number(els.volumeBar.value);
      els.video.volume = value;
      els.video.muted = value === 0;
      updateVolumeUI();
    });

    els.video.addEventListener("loadedmetadata", () => {
      state.duration = Number(els.video.duration) || state.project?.duration || 0;
      els.seekBar.max = String(state.duration || 0);
      els.totalTime.textContent = formatDuration(state.duration);
      els.videoLoader.classList.add("hidden");
      fitStage();
      updatePlayback();
    });
    els.video.addEventListener("canplay", () => {
      els.videoLoader.classList.add("hidden");
    });
    els.video.addEventListener("play", () => {
      hideStagePoster();
      updatePlayIcons(true);
      els.bigPlay.classList.add("hidden");
      startTick();
    });
    els.video.addEventListener("seeking", hideStagePoster);
    els.video.addEventListener("pause", () => {
      updatePlayIcons(false);
      if (!els.video.ended) els.bigPlay.classList.remove("hidden");
    });
    els.video.addEventListener("ended", () => {
      updatePlayIcons(false);
      els.bigPlay.classList.remove("hidden");
    });
    els.video.addEventListener("timeupdate", updatePlayback);
    els.video.addEventListener("seeked", updatePlayback);
    els.video.addEventListener("volumechange", updateVolumeUI);
    els.video.addEventListener("error", () => {
      els.videoLoader.classList.remove("hidden");
      const label = $("span:last-child", els.videoLoader);
      if (label) label.textContent = "Impossible de lire cette vidéo.";
      toast("La lecture de cette vidéo a échoué. Le fichier est peut-être endommagé.", "error");
    });

    els.toggleSubsBtn.addEventListener("click", () => {
      setOverlayVisibility(!state.overlayVisible, true);
    });

    document.addEventListener("fullscreenchange", () => {
      const isFullscreen = Boolean(document.fullscreenElement);
      els.fullscreenBtn.innerHTML = `${icon(isFullscreen ? "minimize" : "maximize")}<span>${isFullscreen ? "Quitter" : "Plein écran"}</span>`;
      els.fullscreenBtn.setAttribute("aria-label", isFullscreen ? "Quitter le plein écran" : "Plein écran");
      requestAnimationFrame(fitStage);
    });

    window.addEventListener("resize", () => {
      fitStage();
    });

    document.addEventListener("keydown", (event) => {
      const target = event.target;
      const inField = target.closest?.("input, textarea, select, button, [contenteditable='true']");
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "e") {
        event.preventDefault();
        openExportModal();
        return;
      }
      if (!state.project || els.exportDialog.open || els.confirmDialog.open) return;
      if (event.code === "Space" && !inField) {
        event.preventDefault();
        togglePlay();
        return;
      }
      if (!inField && (event.key === "ArrowLeft" || event.key === "ArrowRight")) {
        event.preventDefault();
        const delta = event.key === "ArrowLeft" ? -5 : 5;
        seekTo(els.video.currentTime + delta);
        return;
      }
      if (event.key.toLowerCase() === "n" && !inField) {
        event.preventDefault();
        addCue();
      }
      if (event.key === "Escape" && !els.importOverlay.hidden && state.uploadXHR) {
        state.uploadXHR.abort();
      }
    });
  }

  function startTick() {
    if (state.ticking) return;
    state.ticking = true;
    const tick = () => {
      updatePlayback();
      if (!els.video.paused && !els.video.ended) {
        requestAnimationFrame(tick);
      } else {
        state.ticking = false;
      }
    };
    requestAnimationFrame(tick);
  }

  function bindSubtitleDragEvents() {
    const text = els.subtitleText;
    const toolbar = $("#subtitleFloatingToolbar");
    let drag = null;
    let resize = null;

    toolbar.addEventListener("pointerdown", (event) => event.stopPropagation());
    toolbar.addEventListener("click", (event) => event.stopPropagation());

    const updateOverlayTools = () => {
      els.overlaySizeValue.textContent = String(Math.round(state.style.size));
      setOverlayFontLabel(state.style.font);
      els.overlayColorButton.querySelector("span").style.background = state.style.color;
      els.overlayPinButton.title = state.style.position === "free" ? "Replacer le texte en bas" : "Déplacer le texte librement";
      els.subtitleSelection.classList.toggle("selected", Boolean(state.activeCueId && state.overlayVisible));
    };

    const commitOverlayStyle = () => {
      state.preset = null;
      syncStyleControls();
      applyOverlayStyle();
      scheduleSave();
      updateExportPreviewStyle();
      updateOverlayTools();
    };

    [els.overlaySizeDown, els.overlaySizeUp].forEach((button) => button.addEventListener("click", () => {
      state.style.size = clamp(state.style.size + (button === els.overlaySizeUp ? 4 : -4), 24, 280);
      commitOverlayStyle();
    }));
    els.overlayFontButton.addEventListener("click", (event) => {
      event.stopPropagation();
      toggleOverlayFontMenu(!els.overlayFontButton.classList.contains("open"));
    });
    els.overlayFontMenu.addEventListener("click", (event) => {
      const option = event.target.closest("[data-font]");
      if (!option) return;
      state.style.font = option.dataset.font;
      toggleOverlayFontMenu(false);
      commitOverlayStyle();
    });
    els.overlayColorButton.addEventListener("click", () => els.colorInput.click());
    els.overlayPinButton.addEventListener("click", () => {
      if (state.style.position === "free") state.style.position = "bottom";
      else {
        const rect = els.subtitleText.getBoundingClientRect();
        const stage = els.stage.getBoundingClientRect();
        if (rect.width && stage.width) {
          state.style.position_x = clamp(((rect.left + rect.width / 2 - stage.left) / stage.width) * 100, 0, 100);
          state.style.position_y = clamp(((rect.top + rect.height / 2 - stage.top) / stage.height) * 100, 0, 100);
        }
        state.style.position = "free";
      }
      commitOverlayStyle();
    });
    els.overlayStylesButton.addEventListener("click", () => {
      setPanel("styles");
      els.presetGrid.querySelector(".preset-card")?.focus({ preventScroll: true });
    });
    els.overlayAnimateButton.addEventListener("click", () => setPanel("animate"));
    els.overlayMoreButton.addEventListener("click", () => setPanel("font"));

    els.subtitleSelection.addEventListener("pointerdown", (event) => {
      const handle = event.target.closest(".subtitle-resize-handle");
      if (!handle || event.button !== 0) return;
      event.preventDefault();
      event.stopPropagation();
      resize = { pointerId: event.pointerId, y: event.clientY, size: state.style.size, height: els.stage.getBoundingClientRect().height };
      handle.setPointerCapture(event.pointerId);
    });
    els.subtitleSelection.addEventListener("pointermove", (event) => {
      if (!resize || resize.pointerId !== event.pointerId) return;
      state.style.size = clamp(Math.round(resize.size + ((event.clientY - resize.y) / Math.max(1, resize.height)) * 1080), 24, 280);
      syncStyleControls();
      applyOverlayStyle();
      updateOverlayTools();
    });
    const finishResize = (event) => {
      if (!resize || resize.pointerId !== event.pointerId) return;
      resize = null;
      commitOverlayStyle();
    };
    els.subtitleSelection.addEventListener("pointerup", finishResize);
    els.subtitleSelection.addEventListener("pointercancel", finishResize);

    text.addEventListener("pointerdown", (event) => {
      if (event.button !== 0 || !state.project || !event.target.closest(".subtitle-word")) return;
      event.preventDefault();
      event.stopPropagation();
      const stageRect = els.stage.getBoundingClientRect();
      const textRect = text.getBoundingClientRect();
      if (!stageRect.width || !stageRect.height || !textRect.width || !textRect.height) return;
      const centerX = textRect.left + textRect.width / 2;
      const centerY = textRect.top + textRect.height / 2;
      state.style.position_x = clamp(((centerX - stageRect.left) / stageRect.width) * 100, 0, 100);
      state.style.position_y = clamp(((centerY - stageRect.top) / stageRect.height) * 100, 0, 100);
      state.style.position = "free";
      els.subtitleSelection.classList.add("selected");
      state.preset = null;
      drag = {
        pointerId: event.pointerId,
        offsetX: event.clientX - centerX,
        offsetY: event.clientY - centerY,
        stageRect,
      };
      text.setPointerCapture(event.pointerId);
      syncStyleControls();
      applyOverlayStyle();
    });

    text.addEventListener("pointermove", (event) => {
      if (!drag || drag.pointerId !== event.pointerId) return;
      event.preventDefault();
      state.style.position_x = clamp(
        ((event.clientX - drag.offsetX - drag.stageRect.left) / drag.stageRect.width) * 100,
        4,
        96,
      );
      state.style.position_y = clamp(
        ((event.clientY - drag.offsetY - drag.stageRect.top) / drag.stageRect.height) * 100,
        6,
        94,
      );
      applyOverlayStyle();
    });

    const finishDrag = (event) => {
      if (!drag || drag.pointerId !== event.pointerId) return;
      drag = null;
      if (text.hasPointerCapture(event.pointerId)) text.releasePointerCapture(event.pointerId);
      scheduleSave();
      updateExportSummary();
      updateOverlayTools();
    };
    text.addEventListener("pointerup", finishDrag);
    text.addEventListener("pointercancel", finishDrag);
    text.addEventListener("click", (event) => {
      event.preventDefault();
      event.stopPropagation();
    });
    text.addEventListener("dblclick", (event) => {
      event.preventDefault();
      event.stopPropagation();
      const cue = state.cues.find((item) => item.id === state.activeCueId);
      if (!cue) return;
      let row = $$(".cue-row", els.cueList).find((item) => item.dataset.id === cue.id);
      if (!row && state.search) {
        state.search = "";
        els.cueSearch.value = "";
        renderCueList();
        row = $$(".cue-row", els.cueList).find((item) => item.dataset.id === cue.id);
      }
      const editor = row && $(".cue-text", row);
      if (editor) {
        editor.focus();
        editor.select();
        toast("Modifie le texte dans la liste : l’aperçu suit chaque frappe.", "success", 3200);
      }
    });
    updateOverlayTools();
  }

  function togglePlay() {
    if (!state.project) return;
    if (els.video.paused) {
      hideStagePoster();
      if (els.video.ended) els.video.currentTime = 0;
      els.video.play().catch(() => {
        toast("La lecture a été bloquée par le navigateur.", "error");
      });
    } else {
      els.video.pause();
    }
  }

  function seekTo(seconds) {
    if (!state.project) return;
    hideStagePoster();
    const duration = state.duration || els.video.duration || 0;
    const target = clamp(Number(seconds) || 0, 0, duration || 0);
    if (duration) els.video.currentTime = target;
    updatePlayback();
  }

  function hideStagePoster() {
    els.stagePoster.classList.add("hidden");
  }

  function updatePlayIcons(isPlaying) {
    els.playBtn.innerHTML = icon(isPlaying ? "pause" : "play");
    els.playBtn.setAttribute("aria-label", isPlaying ? "Pause" : "Lecture");
    els.bigPlay.innerHTML = icon("play");
    if (isPlaying) els.bigPlay.classList.add("hidden");
  }

  function updatePlayback() {
    if (!state.project) return;
    const duration = state.duration || els.video.duration || 0;
    const current = Number(els.video.currentTime) || 0;
    state.currentTime = current;
    state.duration = duration || state.duration;

    els.currentTime.textContent = formatPreciseTime(current);
    els.totalTime.textContent = formatPreciseTime(duration);
    if (!state.scrubbing) {
      els.seekBar.max = String(duration || 0);
      els.seekBar.value = String(current);
    }
    const percent = duration > 0 ? (current / duration) * 100 : 0;
    els.seekBar.style.setProperty("--progress", `${clamp(percent, 0, 100)}%`);
    updateTimelineView(current, duration);
    updateActiveCue(current);
  }

  function updateActiveCue(current) {
    const cue = findCueAt(current);
    const nextId = cue?.id || null;
    const cueChanged = nextId !== state.activeCueId;
    if (cueChanged) {
      if (state.activeCueId) {
        const previousRow = $(`.cue-row[data-id="${state.activeCueId}"]`, els.cueList);
        if (previousRow) previousRow.classList.remove("active");
        const previousBlock = $(`.timeline-cue[data-id="${state.activeCueId}"]`, els.timelineCues);
        if (previousBlock) previousBlock.classList.remove("active");
      }
      state.activeCueId = nextId;
      if (nextId) {
        const row = $(`.cue-row[data-id="${nextId}"]`, els.cueList);
        if (row) row.classList.add("active");
        const block = $(`.timeline-cue[data-id="${nextId}"]`, els.timelineCues);
        if (block) block.classList.add("active");
      }
    }
    const wordIndex = cue ? activeWordIndex(cue, current) : null;
    if (cue && (cueChanged || wordIndex !== state.activeWordIndex)) {
      renderSubtitleCue(cue, wordIndex, current);
      applyOverlayStyle();
    }
    state.activeWordIndex = wordIndex;
    const visible = Boolean(cue) && state.overlayVisible;
    els.subtitleLayer.hidden = !visible;
    els.subtitleSelection.classList.toggle("selected", visible);
  }

  function cueWords(cue) {
    const text = String(cue.text || "");
    const tokens = text.match(/\S+/g) || [];
    if (!tokens.length) return [];
    const saved = Array.isArray(cue.words) ? cue.words : [];
    if (saved.length === tokens.length) {
      return saved.map((word, index) => ({
        text: tokens[index],
        start: Number(word.start),
        end: Number(word.end),
      }));
    }
    const start = Number(cue.start) || 0;
    const end = Math.max(start + 0.01, Number(cue.end) || start + 1);
    const weights = tokens.map((token) => Math.max(1, token.length));
    const total = weights.reduce((sum, weight) => sum + weight, 0);
    let cursor = start;
    return tokens.map((token, index) => {
      const wordEnd = index === tokens.length - 1 ? end : cursor + ((end - start) * weights[index]) / total;
      const item = { text: token, start: cursor, end: wordEnd };
      cursor = wordEnd;
      return item;
    });
  }

  function activeWordIndex(cue, current) {
    return cueWords(cue).findIndex((word) => current >= word.start && current < word.end);
  }

  // *mot* = couleur d'accent, **mot** = agrandi, _mot_ = serif italique
  const EMPHASIS_MARKERS = [["**", "big"], ["*", "accent"], ["_", "script"]];
  const CLOSING_MARKER = /(\*\*|\*|_)([^\p{L}\p{N}]*)$/u;

  function splitEmphasisMarkers(token) {
    let opened = "";
    for (const [marker, name] of EMPHASIS_MARKERS) {
      if (token.startsWith(marker) && token.length > marker.length) {
        opened = name;
        token = token.slice(marker.length);
        break;
      }
    }
    let closed = "";
    const match = token.match(CLOSING_MARKER);
    if (match) {
      const entry = EMPHASIS_MARKERS.find(([marker]) => marker === match[1]);
      if (entry) {
        closed = entry[1];
        token = token.slice(0, match.index) + match[2];
      }
    }
    return { opened, token, closed };
  }

  function parseCaptionTokens(text) {
    let active = "";
    return (String(text || "").match(/\S+/g) || []).map((raw) => {
      const { opened, token, closed } = splitEmphasisMarkers(raw);
      const kind = opened || active;
      if (opened && !closed) active = opened;
      else if (closed) active = "";
      return { text: token, kind };
    });
  }

  function renderSubtitleCue(cue, activeIndex, current) {
    const fragment = document.createDocumentFragment();
    const parsed = parseCaptionTokens(cue.text);
    const tokens = parsed.map((item) => item.text);
    const timings = cueWords(cue);
    let visibleEnd = activeIndex >= 0 ? activeIndex + 1 : 0;
    if (activeIndex < 0) {
      timings.forEach((word, index) => {
        if (word.end <= current) visibleEnd = index + 1;
      });
    }
    const maxWords = Math.max(1, Number(state.style.max_words) || 3);
    const visibleStart = Math.max(0, visibleEnd - maxWords);
    const mode = state.style.word_highlight ? state.style.highlight_mode || "box" : "none";
    for (let wordIndex = visibleStart; wordIndex < visibleEnd; wordIndex += 1) {
      if (wordIndex > visibleStart) fragment.appendChild(document.createTextNode(" "));
      const word = document.createElement("span");
      word.className = "subtitle-word";
      word.textContent = state.style.uppercase ? tokens[wordIndex].toUpperCase() : tokens[wordIndex];
      const kind = parsed[wordIndex].kind;
      if (kind === "accent") word.classList.add("emph-accent");
      if (kind === "script") {
        word.classList.add("emph-script");
        word.style.fontFamily = `"${state.style.script_font}", serif`;
      }
      if (kind === "big") {
        word.classList.add("emph-big");
        word.style.fontSize = `${(Number(state.style.emphasis_scale) || 128) / 100}em`;
      }
      if (wordIndex === activeIndex && mode !== "none") {
        word.classList.add("is-active", mode === "box" ? "highlight-box" : "highlight-color");
      }
      if (wordIndex === activeIndex && state.style.caption_animation !== "none") {
        word.classList.add(`animate-${state.style.caption_animation}`);
      }
      fragment.appendChild(word);
    }
    els.subtitleText.replaceChildren(fragment);
  }

  function findCueAt(time) {
    const cues = state.cues;
    let low = 0;
    let high = cues.length - 1;
    while (low <= high) {
      const mid = Math.floor((low + high) / 2);
      const cue = cues[mid];
      if (time < cue.start) high = mid - 1;
      else if (time >= cue.end) low = mid + 1;
      else return cue;
    }
    return null;
  }

  function setOverlayVisibility(visible, announce = false) {
    state.overlayVisible = visible;
    els.toggleSubsBtn.classList.toggle("active", visible);
    els.toggleSubsBtn.setAttribute("aria-pressed", String(visible));
    els.toggleSubsBtn.innerHTML = `${icon(visible ? "eye" : "eye-off")}<span>Sous-titres</span>`;
    if (!visible) {
      els.subtitleLayer.hidden = true;
    } else {
      updateActiveCue(state.currentTime);
    }
    if (announce) {
      toast(visible ? "Sous-titres affichés dans l’aperçu." : "Sous-titres masqués dans l’aperçu.");
    }
  }

  function toggleFullscreen() {
    if (!document.fullscreenElement) {
      els.stage.requestFullscreen?.().catch(() => {
        toast("Le plein écran n’est pas disponible dans ce navigateur.", "error");
      });
    } else {
      document.exitFullscreen?.();
    }
  }

  function toggleMute() {
    els.video.muted = !els.video.muted;
    updateVolumeUI();
  }

  function updateVolumeUI() {
    const volume = els.video.muted ? 0 : els.video.volume;
    els.volumeBar.value = String(volume);
    els.volumeBar.style.setProperty("--vol", `${volume * 100}%`);
    els.muteBtn.innerHTML = icon(volume === 0 ? "volume-off" : "volume");
    els.muteBtn.setAttribute("aria-label", volume === 0 ? "Activer le son" : "Couper le son");
  }

  /* =========================================================================
     Subtitle overlay & stage sizing
     ========================================================================= */

  function applyOverlayStyle() {
    const style = state.style;
    if (!style) return;
    const height = els.stage.clientHeight || 480;
    const scale = height / 1080;
    const text = els.subtitleText;
    const layer = els.subtitleLayer;

    layer.classList.remove("position-top", "position-center", "position-bottom", "position-free");
    layer.classList.add(`position-${style.position}`);
    if (style.position === "free") {
      layer.style.inset = "auto";
      layer.style.left = `${style.position_x}%`;
      layer.style.top = `${style.position_y}%`;
      layer.style.right = "auto";
      layer.style.bottom = "auto";
      layer.style.width = "max-content";
      layer.style.padding = "0";
      layer.style.paddingTop = "0";
      layer.style.paddingBottom = "0";
      layer.style.transform = "translate(-50%, -50%)";
    } else {
      layer.style.inset = "";
      layer.style.left = "";
      layer.style.top = "";
      layer.style.right = "";
      layer.style.bottom = "";
      layer.style.width = "";
      layer.style.padding = `0 ${(100 - (style.max_width || 86)) / 2}%`;
      layer.style.transform = "";
      layer.style.paddingTop = style.position === "top" ? `${style.margin_v * scale}px` : "0px";
      layer.style.paddingBottom = style.position === "bottom" ? `${style.margin_v * scale}px` : "0px";
    }

    text.style.fontFamily = `"${style.font}", "Segoe UI", sans-serif`;
    text.style.fontSize = `${Math.max(9, style.size * scale)}px`;
    text.style.fontWeight = style.bold ? "700" : "400";
    text.style.fontStyle = style.italic ? "italic" : "normal";
    text.style.textTransform = style.uppercase ? "uppercase" : "none";
    text.style.letterSpacing = `${style.letter_spacing * scale}px`;
    text.style.color = style.color;
    text.style.setProperty("--subtitle-highlight", style.highlight_color);
    text.style.setProperty("--subtitle-highlight-text", style.highlight_text_color || "#FFFFFF");
    text.style.setProperty("--subtitle-emphasis", style.emphasis_color || "#F186AC");
    const cssSize = Math.max(9, style.size * scale);
    const boxHeight = Math.max(1.17, FONT_SCALES[style.font] || 1.17) * cssSize;
    text.style.setProperty("--subtitle-box-x", `${cssSize * 0.1}px`);
    text.style.setProperty("--subtitle-box-y", `${Math.max(0, (boxHeight - 1.17 * cssSize) / 2)}px`);
    text.style.lineHeight = "1.17";

    // libass décale l'ombre en diagonale, sans flou, à 41 % d'opacité
    const shadowDistance = style.shadow * scale;
    const assShadow = shadowDistance
      ? `${shadowDistance.toFixed(2)}px ${shadowDistance.toFixed(2)}px 0 rgba(0, 0, 0, 0.41)`
      : "none";

    if (style.background > 0) {
      text.style.background = hexToRgba(style.bg_color, style.background / 100);
      text.style.padding = `${Math.max(2, 8 * scale)}px ${Math.max(5, 15 * scale)}px`;
      text.style.borderRadius = `${Math.max(1, 5 * scale)}px`;
      text.style.webkitTextStroke = "0px transparent";
      text.style.textShadow = "none";
      text.style.boxShadow = assShadow === "none" ? "none" : assShadow;
    } else {
      text.style.background = "transparent";
      text.style.padding = "0";
      text.style.borderRadius = "0";
      text.style.boxShadow = "none";
      if (style.outline > 0) {
        // le contour CSS est centre sur le trace, celui de libass est entierement
        // exterieur : il faut donc demander le double pour la meme epaisseur visible
        text.style.webkitTextStroke = `${(style.outline * 2 * scale).toFixed(2)}px ${style.outline_color}`;
      } else {
        text.style.webkitTextStroke = "0px transparent";
      }
      const shadowCss = assShadow === "none" ? "" : assShadow;
      const glow = Number(style.glow) || 0;
      const glowCss = glow > 0
        ? `0 0 ${Math.max(4, glow * 1.6 * scale * 10)}px ${style.color}, 0 0 ${Math.max(8, glow * 3.2 * scale * 10)}px ${style.color}`
        : "";
      const layers = [shadowCss, glowCss].filter(Boolean).join(", ");
      text.style.textShadow = layers || "none";
    }
  }

  function fitStage() {
    if (!state.project || !els.stageShell) return;
    if (document.fullscreenElement === els.stage) {
      applyOverlayStyle();
      return;
    }
    const available = els.stageShell.clientWidth;
    const availableHeight = els.stageShell.clientHeight;
    if (!available) return;
    const ratio =
      els.video.videoWidth && els.video.videoHeight
        ? els.video.videoWidth / els.video.videoHeight
        : (state.project.width || 1920) / (state.project.height || 1080);
    const safeRatio = ratio > 0 && Number.isFinite(ratio) ? ratio : 16 / 9;
    const maxHeight = availableHeight
      ? availableHeight
      : window.innerWidth <= 780
        ? window.innerHeight * 0.49
        : Math.min(window.innerHeight * 0.56, 650);
    const width = Math.min(available, maxHeight * safeRatio);
    els.stage.style.width = `${width}px`;
    els.stage.style.height = `${width / safeRatio}px`;
    applyOverlayStyle();
  }

  /* =========================================================================
     Cues & timeline
     ========================================================================= */

  function renderCuesCounts() {
    const count = state.cues.length;
    const label = `${count} sous-titre${count > 1 ? "s" : ""}`;
    els.cueCountBadge.textContent = String(count);
    els.statCues.textContent = String(count);
    els.timelineCount.textContent = label;
    els.summaryCues.textContent = label;
    const downloadDisabled = count === 0;
    els.downloadSrtBtn.classList.toggle("is-disabled", downloadDisabled);
    els.downloadSrtBtn.setAttribute("aria-disabled", String(downloadDisabled));
    els.downloadSrtBtn.href = state.project?.srt_url || "#";
  }

  function updateCounts() {
    renderCuesCounts();
    if (els.cueSearchWrap) {
      els.cueSearchWrap.hidden = state.cues.length < 4;
    }
    if (state.project) {
      state.project.cue_count = state.cues.length;
    }
    updateExportSummary();
    renderTranscriptionInfo();
    updateTranscriptionAvailability();
  }

  function renderCueList() {
    const list = els.cueList;
    list.innerHTML = "";
    const hasCues = state.cues.length > 0;
    els.cueEmpty.hidden = hasCues;
    list.hidden = !hasCues;
    if (els.cueSearchWrap) els.cueSearchWrap.hidden = state.cues.length < 4;

    if (!hasCues) {
      updateCounts();
      return;
    }

    const query = state.search.trim().toLowerCase();
    const items = state.cues
      .map((cue, index) => ({ cue, index }))
      .filter(({ cue }) => !query || cue.text.toLowerCase().includes(query));

    if (!items.length) {
      const empty = document.createElement("div");
      empty.className = "cue-empty";
      empty.style.padding = "27px 20px";
      empty.innerHTML = `<h3>Aucun résultat</h3><p>Essayez un autre mot-clé.</p>`;
      list.appendChild(empty);
      updateCounts();
      return;
    }

    const fragment = document.createDocumentFragment();
    items.forEach(({ cue, index }) => {
      const row = document.createElement("article");
      row.className = "cue-row";
      if (cue.id === state.activeCueId) row.classList.add("active");
      row.dataset.id = cue.id;
      row.innerHTML = `
        <div class="cue-rail">
          <button class="cue-index" type="button" title="Lire depuis ce sous-titre">${String(index + 1).padStart(2, "0")}</button>
          <span class="cue-rail-line"></span>
        </div>
        <div class="cue-body">
          <div class="cue-top">
            <button class="cue-time" type="button" title="Aller à ${formatCueTime(cue.start)}">
              ${icon("play")}<span>${formatCueTime(cue.start)}</span>
            </button>
            <div class="cue-actions">
              <button class="cue-action" type="button" data-act="duplicate" title="Dupliquer">${icon("copy")}</button>
              <button class="cue-action danger" type="button" data-act="delete" title="Supprimer">${icon("trash")}</button>
            </div>
          </div>
          <textarea class="cue-text" rows="1" spellcheck="true" aria-label="Texte du sous-titre">${escapeText(cue.text)}</textarea>
          <div class="cue-times">
            <input class="cue-time-field" data-field="start" value="${formatCueTime(cue.start)}" aria-label="Début" inputmode="decimal">
            <span class="cue-time-sep">→</span>
            <input class="cue-time-field" data-field="end" value="${formatCueTime(cue.end)}" aria-label="Fin" inputmode="decimal">
            <span class="cue-time-sep">·</span>
            <span class="cue-time-sep">${formatDuration(cue.end - cue.start, false)}</span>
          </div>
        </div>
      `;
      fragment.appendChild(row);
    });
    list.appendChild(fragment);
    $$(".cue-text", list).forEach(autoGrow);
    updateCounts();
  }

  function escapeText(text) {
    return String(text || "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;");
  }

  function autoGrow(textarea) {
    textarea.style.height = "auto";
    textarea.style.height = `${Math.max(25, textarea.scrollHeight)}px`;
  }

  function timelineWindow(current, duration) {
    const total = duration || state.duration || 0;
    const zoom = Math.max(1, state.zoom || 1);
    if (!total || zoom === 1) return { start: 0, end: total || 1, span: total || 1 };
    const span = total / zoom;
    let start = (current ?? state.currentTime) - span / 2;
    start = clamp(start, 0, Math.max(0, total - span));
    return { start, end: start + span, span };
  }

  function renderTimeline() {
    els.timelineCues.innerHTML = "";
    const duration = state.duration || state.project?.duration || 0;
    state.cues.forEach((cue) => {
      const block = document.createElement("div");
      block.className = "timeline-cue";
      block.dataset.id = cue.id;
      block.dataset.start = String(cue.start);
      block.dataset.end = String(cue.end);
      block.textContent = cue.text.replace(/\n/g, " ").trim();
      block.title = `${formatCueTime(cue.start)} → ${formatCueTime(cue.end)}\n${cue.text}`;
      if (cue.id === state.activeCueId) block.classList.add("active");
      block.addEventListener("pointerdown", (event) => {
        event.stopPropagation();
        seekTo(cue.start);
      });
      els.timelineCues.appendChild(block);
    });
    updateTimelineView(state.currentTime, duration);
    updatePlayback();
  }

  function updateTimelineView(current, duration) {
    const total = duration || state.duration || state.project?.duration || 0;
    const view = timelineWindow(current, total);
    const span = view.span || 1;

    $$(".timeline-cue", els.timelineCues).forEach((block) => {
      const start = Number(block.dataset.start) || 0;
      const end = Number(block.dataset.end) || 0;
      const left = ((start - view.start) / span) * 100;
      const width = ((end - start) / span) * 100;
      if (left > 100 || left + width < 0) {
        block.style.display = "none";
        return;
      }
      block.style.display = "";
      const visibleLeft = clamp(left, 0, 100);
      block.style.left = `${visibleLeft}%`;
      block.style.width = `${clamp(width - (visibleLeft - left), 0.4, 100 - visibleLeft)}%`;
    });

    const percent = span > 0 ? ((current - view.start) / span) * 100 : 0;
    els.playhead.style.left = `${clamp(percent, 0, 100)}%`;

    const ticks = els.timelineTicks;
    const wanted = 8;
    if (ticks.childElementCount !== wanted) {
      ticks.innerHTML = "";
      for (let index = 0; index < wanted; index += 1) ticks.appendChild(document.createElement("span"));
    }
    Array.from(ticks.children).forEach((tick, index) => {
      tick.textContent = formatTick(view.start + (span * index) / wanted, span);
    });
  }

  function setZoom(next) {
    const index = ZOOMS.indexOf(state.zoom);
    const target = ZOOMS[clamp(index + next, 0, ZOOMS.length - 1)];
    if (target === state.zoom) return;
    state.zoom = target;
    updateTimelineView(state.currentTime, state.duration);
    toast(target === 1 ? "Timeline complète." : `Zoom timeline ×${target}`, "success", 1600);
  }

  function bindEditorEvents() {
    els.addCueBtn.addEventListener("click", addCue);
    els.emptyAddBtn.addEventListener("click", addCue);
    els.emptyGenerateBtn.addEventListener("click", generateSubtitles);
    els.generateBtn.addEventListener("click", generateSubtitles);

    els.cueList.addEventListener("click", (event) => {
      const row = event.target.closest(".cue-row");
      if (!row) return;
      const cue = state.cues.find((item) => item.id === row.dataset.id);
      if (!cue) return;
      const action = event.target.closest("[data-act]")?.dataset.act;
      if (action === "delete") {
        deleteCue(cue.id);
        return;
      }
      if (action === "duplicate") {
        duplicateCue(cue.id);
        return;
      }
      if (event.target.closest(".cue-index, .cue-time")) {
        seekTo(cue.start);
      }
    });

    els.cueList.addEventListener("input", (event) => {
      const textarea = event.target.closest(".cue-text");
      if (!textarea) return;
      const row = textarea.closest(".cue-row");
      const cue = state.cues.find((item) => item.id === row.dataset.id);
      if (!cue) return;
      cue.text = textarea.value;
      cue.words = [];
      autoGrow(textarea);
      if (cue.id === state.activeCueId) {
        state.activeWordIndex = undefined;
        updateActiveCue(state.currentTime);
      }
      const block = $(`.timeline-cue[data-id="${cue.id}"]`, els.timelineCues);
      if (block) block.textContent = cue.text.replace(/\n/g, " ").trim();
      updateExportSummary();
      scheduleSave();
    });

    els.cueList.addEventListener("change", (event) => {
      const field = event.target.closest(".cue-time-field");
      if (!field) return;
      const row = field.closest(".cue-row");
      const cue = state.cues.find((item) => item.id === row.dataset.id);
      if (!cue) return;
      const value = parseCueTime(field.value);
      if (value === null) {
        field.value = formatCueTime(cue[field.dataset.field]);
        toast("Format de temps invalide. Utilisez mm:ss.mmm.", "error", 3200);
        return;
      }
      const duration = state.duration || state.project?.duration || 0;
      if (field.dataset.field === "start") {
        cue.start = clamp(value, 0, Math.max(0, duration - 0.2));
        if (cue.end <= cue.start + 0.2) cue.end = clamp(cue.start + 0.4, 0, duration || cue.start + 0.4);
      } else {
        cue.end = clamp(value, cue.start + 0.2, duration || Math.max(value, cue.start + 0.2));
      }
      state.cues.sort((a, b) => a.start - b.start || a.end - b.end);
      renderCueList();
      renderTimeline();
      scheduleSave();
      seekTo(cue.start);
    });

    els.cueList.addEventListener("keydown", (event) => {
      if (!event.target.classList.contains("cue-text")) return;
      if (event.key === "Escape") event.target.blur();
    });

    els.cueSearch.addEventListener("input", () => {
      state.search = els.cueSearch.value;
      renderCueList();
    });

    els.downloadSrtBtn.addEventListener("click", async (event) => {
      event.preventDefault();
      if (!state.cues.length) {
        toast("Il n’y a aucun sous-titre à télécharger pour le moment.", "error");
        return;
      }
      if (!(await ensureSaved())) {
        toast("Le fichier SRT n’a pas pu être préparé.", "error");
        return;
      }
      window.location.href = state.project.srt_url;
    });

    els.importSrtBtn.addEventListener("click", () => {
      els.srtInput.value = "";
      els.srtInput.click();
    });
    els.srtInput.addEventListener("change", importSrt);

    els.timeline.addEventListener("pointerdown", (event) => {
      if (event.button !== 0) return;
      if (event.target.closest(".timeline-cue")) return;
      const rect = els.timeline.getBoundingClientRect();
      const seekFromEvent = (clientX) => {
        const ratio = clamp((clientX - rect.left) / rect.width, 0, 1);
        seekTo(ratio * (state.duration || 0));
      };
      state.scrubbing = true;
      seekFromEvent(event.clientX);
      els.timeline.setPointerCapture(event.pointerId);
      const move = (moveEvent) => seekFromEvent(moveEvent.clientX);
      const up = () => {
        state.scrubbing = false;
        els.timeline.removeEventListener("pointermove", move);
        els.timeline.removeEventListener("pointerup", up);
        els.timeline.removeEventListener("pointercancel", up);
      };
      els.timeline.addEventListener("pointermove", move);
      els.timeline.addEventListener("pointerup", up);
      els.timeline.addEventListener("pointercancel", up);
    });
  }

  function addCue() {
    if (!state.project) return;
    const total = state.duration || state.project.duration || 10;
    let start = clamp(state.currentTime || 0, 0, Math.max(0, total - 0.4));
    if (start > total - 2.5) start = Math.max(0, total - 2.5);
    let end = Math.min(total || start + 2.5, start + 2.5);
    if (end <= start + 0.3) end = start + 0.4;
    const cue = {
      id: uid(),
      start: Math.round(start * 1000) / 1000,
      end: Math.round(end * 1000) / 1000,
      text: "Nouveau sous-titre",
    };
    state.cues.push(cue);
    state.cues.sort((a, b) => a.start - b.start);
    renderCueList();
    renderTimeline();
    seekTo(cue.start);
    scheduleSave();
    requestAnimationFrame(() => {
      const row = $(`.cue-row[data-id="${cue.id}"]`, els.cueList);
      const textarea = row ? $(".cue-text", row) : null;
      if (textarea) {
        textarea.focus();
        textarea.select();
        textarea.scrollIntoView({ block: "nearest", behavior: "smooth" });
      }
    });
  }

  function deleteCue(id) {
    state.cues = state.cues.filter((cue) => cue.id !== id);
    if (state.activeCueId === id) state.activeCueId = null;
    renderCueList();
    renderTimeline();
    scheduleSave();
  }

  function duplicateCue(id) {
    const cue = state.cues.find((item) => item.id === id);
    if (!cue) return;
    const total = state.duration || state.project?.duration || 0;
    const length = Math.max(0.4, cue.end - cue.start);
    let start = cue.end + 0.03;
    if (total > 0 && start + length > total) {
      start = Math.max(0, cue.start - length - 0.03);
    }
    const copy = {
      id: uid(),
      start: roundTime(start),
      end: roundTime(Math.min(total || start + length, start + length)),
      text: cue.text,
    };
    state.cues.push(copy);
    state.cues.sort((a, b) => a.start - b.start);
    renderCueList();
    renderTimeline();
    scheduleSave();
  }

  function roundTime(value) {
    return Math.round(value * 1000) / 1000;
  }

  async function importSrt() {
    const file = els.srtInput.files?.[0];
    if (!file) return;
    if (state.cues.length) {
      const confirmed = await confirmAction({
        title: "Remplacer les sous-titres ?",
        text: `Le fichier « ${file.name} » remplacera les ${state.cues.length} sous-titres actuels.`,
        confirmLabel: "Remplacer",
        danger: true,
      });
      if (!confirmed) return;
    }
    const formData = new FormData();
    formData.append("file", file);
    try {
      const data = await api(`/api/projects/${state.project.id}/subtitles/import`, {
        method: "POST",
        body: formData,
      });
      state.cues = (data.project?.cues || []).map((cue) => ({ ...cue }));
      state.activeCueId = null;
      if (state.project && data.project) {
        state.project.detected_language = data.project.detected_language || null;
        state.project.language_probability = data.project.language_probability || null;
      }
      renderCueList();
      renderTimeline();
      updateCounts();
      toast(`${state.cues.length} sous-titres importés.`);
      scheduleSave();
    } catch (error) {
      toast(error.message, "error");
    } finally {
      els.srtInput.value = "";
    }
  }

  /* =========================================================================
     Transcription
     ========================================================================= */

  function renderTranscriptionInfo() {
    if (!state.project) return;
    if (!state.transcribing) {
      els.generateBtn.innerHTML = `${icon("sparkles")}<span>${state.cues.length ? "Régénérer les sous-titres" : "Générer les sous-titres"}</span>`;
    }
    if (!state.project.has_audio) {
      els.transcribeMeta.textContent =
        "Aucune piste audio détectée. Importez un SRT ou écrivez vos sous-titres.";
      return;
    }
    if (state.cues.length > 0) {
      const language = languageLabel(state.project.detected_language);
      const parts = [`${state.cues.length} sous-titre${state.cues.length > 1 ? "s" : ""}`];
      if (language) parts.push(`Langue : ${language}`);
      els.transcribeMeta.textContent = parts.join(" · ");
    } else {
      els.transcribeMeta.textContent = "Modèle local · aucune donnée envoyée.";
    }
  }

  function languageLabel(code) {
    if (!code) return "";
    if (state.health?.languages?.[code]) return state.health.languages[code];
    return LANGUAGES[code] || code;
  }

  function updateTranscriptionAvailability() {
    if (!state.project) return;
    const blocked = !state.project.has_audio || !state.health?.whisper || state.transcribing;
    els.generateBtn.disabled = blocked;
    els.topGenerateBtn.disabled = blocked;
    els.emptyGenerateBtn.disabled = blocked;
    let title = "";
    if (!state.project.has_audio) title = "Cette vidéo ne contient aucune piste audio.";
    else if (!state.health?.whisper) title = "Le moteur de transcription n’est pas installé.";
    else if (state.transcribing) title = "Transcription en cours…";
    els.generateBtn.title = title;
    els.emptyGenerateBtn.title = title;
  }

  async function generateSubtitles() {
    if (!state.project || state.transcribing) return;
    if (!state.project.has_audio) {
      toast("Cette vidéo ne contient aucune piste audio.", "error");
      return;
    }
    if (!state.health?.whisper) {
      toast("Le moteur de transcription n’est pas disponible. Consultez le README.", "error");
      return;
    }
    if (state.cues.length) {
      const confirmed = await confirmAction({
        title: "Régénérer les sous-titres ?",
        text: `Les ${state.cues.length} sous-titres actuels seront remplacés par une nouvelle transcription.`,
        confirmLabel: "Régénérer",
        danger: true,
      });
      if (!confirmed) return;
    }

    state.transcribing = true;
    state.transcribeJob = null;
    els.transcribeError.hidden = true;
    els.transcribeJob.hidden = false;
    setTranscribeBusy(true);
    updateTranscribeProgress({
      status: "queued",
      progress: 0,
      message: "Préparation de la transcription…",
    });

    try {
      const data = await api(`/api/projects/${state.project.id}/transcribe`, {
        method: "POST",
        body: {
          language: els.languageSelect.value || "auto",
          model: state.model,
        },
      });
      state.transcribeJob = data.job;
      pollTranscription(data.job.id);
    } catch (error) {
      state.transcribing = false;
      setTranscribeBusy(false);
      els.transcribeJob.hidden = true;
      showTranscribeError(error.message);
    }
  }

  function setTranscribeBusy(busy) {
    state.transcribing = busy;
    if (busy) {
      els.generateBtn.disabled = true;
      els.topGenerateBtn.disabled = true;
      els.generateBtn.innerHTML = `<span class="spinner"></span><span>Transcription en cours…</span>`;
    } else {
      els.generateBtn.innerHTML = `${icon("sparkles")}<span>${state.cues.length ? "Régénérer les sous-titres" : "Générer les sous-titres"}</span>`;
    }
    els.languageSelect.disabled = busy;
    $$("[data-model]", els.modelToggle).forEach((button) => {
      button.disabled = busy;
    });
    updateTranscriptionAvailability();
  }

  function updateTranscribeProgress(job) {
    const progress = clamp(Number(job.progress) || 0, 0, 100);
    els.transcribeJob.hidden = false;
    els.transcribeMessage.textContent = job.message || "Transcription en cours…";
    els.transcribePercent.textContent = `${Math.round(progress)} %`;
    els.transcribeProgressFill.style.width = `${progress}%`;
  }

  function showTranscribeError(message) {
    els.transcribeError.hidden = false;
    els.transcribeErrorText.textContent = message;
  }

  function pollTranscription(jobId) {
    stopTranscribePoll();
    const run = async () => {
      try {
        const data = await api(`/api/jobs/${jobId}`);
        const job = data.job;
        if (!state.project || job.project_id !== state.project.id) return;
        state.transcribeJob = job;
        updateTranscribeProgress(job);
        if (job.status === "done") {
          applyTranscription(job);
          return;
        }
        if (job.status === "error") {
          state.transcribing = false;
          setTranscribeBusy(false);
          els.transcribeJob.hidden = true;
          showTranscribeError(job.error || "La transcription a échoué.");
          toast(job.error || "La transcription a échoué.", "error", 6500);
          return;
        }
        state.transcribeTimer = setTimeout(run, 850);
      } catch (error) {
        state.transcribeTimer = setTimeout(run, 1600);
      }
    };
    run();
  }

  function stopTranscribePoll() {
    clearTimeout(state.transcribeTimer);
    state.transcribeTimer = null;
  }

  function applyTranscription(job) {
    const result = job.result || {};
    state.cues = (result.cues || []).map((cue) => ({ ...cue }));
    state.activeCueId = null;
    if (state.project) {
      state.project.detected_language = result.language || null;
      state.project.cue_count = state.cues.length;
    }
    state.transcribing = false;
    setTranscribeBusy(false);
    updateTranscribeProgress({
      progress: 100,
      message: `${state.cues.length} sous-titres générés`,
    });
    els.transcribeProgressFill.style.width = "100%";
    renderCueList();
    renderTimeline();
    updateCounts();
    scheduleSave();
    const language = languageLabel(result.language);
    const detail = language ? ` en ${language}` : "";
    toast(`${state.cues.length} sous-titres générés${detail}.`);
    setTimeout(() => {
      if (!state.transcribing) els.transcribeJob.hidden = true;
    }, 2200);
  }

  /* =========================================================================
     Style inspector
     ========================================================================= */

  function renderPresets() {
    els.presetGrid.innerHTML = "";
    PRESETS.forEach((preset) => {
      const card = document.createElement("button");
      card.type = "button";
      card.className = "preset-card";
      card.dataset.preset = preset.id;
      card.title = `Appliquer le style ${preset.name}`;
      if (preset.card) card.style.background = preset.card;

      const style = preset.style;
      const sample = document.createElement("span");
      sample.className = "preset-sample";
      sample.textContent = style.uppercase
        ? (preset.sample || preset.name).toUpperCase()
        : preset.sample || preset.name;
      sample.style.fontFamily = `"${style.font}", sans-serif`;
      sample.style.color = style.color;
      sample.style.fontWeight = style.bold ? "700" : "400";
      sample.style.fontStyle = style.italic ? "italic" : "normal";
      sample.style.letterSpacing = `${Math.max(0, style.letter_spacing) * 0.4}px`;

      if (style.background > 0) {
        sample.style.background = hexToRgba(style.bg_color, style.background / 100);
        sample.style.padding = "3px 8px";
        sample.style.borderRadius = "4px";
      } else if (style.highlight_mode === "box") {
        sample.style.background = style.highlight_color;
        sample.style.color = style.highlight_text_color || "#FFFFFF";
        sample.style.padding = "2px 7px";
        sample.style.borderRadius = "5px";
      }
      if (style.outline > 0) {
        sample.style.webkitTextStroke = `${Math.max(0.6, style.outline * 0.22)}px ${style.outline_color}`;
        sample.style.paintOrder = "stroke fill";
      }
      const layers = [];
      if (style.shadow > 0) layers.push(`${(style.shadow * 0.22).toFixed(2)}px ${(style.shadow * 0.22).toFixed(2)}px 0 rgba(0,0,0,.41)`);
      if (style.glow > 0) layers.push(`0 0 ${style.glow * 1.6}px ${style.color}, 0 0 ${style.glow * 3}px ${style.color}`);
      sample.style.textShadow = layers.join(", ") || "none";

      const name = document.createElement("span");
      name.className = "preset-name";
      name.textContent = preset.name;
      card.append(sample, name);
      card.addEventListener("click", () => {
        state.style = normalizeStyle({ ...preset.style });
        state.preset = preset.id;
        state.activeWordIndex = undefined;
        syncStyleControls();
        applyOverlayStyle();
        updateActiveCue(state.currentTime);
        scheduleSave();
        updateExportPreviewStyle();
      });
      els.presetGrid.appendChild(card);
    });
    updatePresetActive();
  }

  function renderAnimations() {
    if (!els.animationGrid) return;
    els.animationGrid.innerHTML = "";
    ANIMATIONS.forEach((animation) => {
      const card = document.createElement("button");
      card.type = "button";
      card.className = "animation-card";
      card.dataset.animation = animation.id;
      const demo = document.createElement("span");
      demo.className = "animation-demo";
      demo.textContent = "Mot";
      const label = document.createElement("span");
      label.textContent = animation.label;
      card.append(demo, label);
      card.addEventListener("click", () => {
        state.style.caption_animation = animation.id;
        state.preset = detectPreset(state.style);
        state.activeWordIndex = undefined;
        syncStyleControls();
        updateActiveCue(state.currentTime);
        scheduleSave();
      });
      els.animationGrid.appendChild(card);
    });
  }

  function updatePresetActive() {
    $$(".preset-card", els.presetGrid).forEach((card) => {
      card.classList.toggle("active", card.dataset.preset === state.preset);
    });
    if (state.preset) {
      const preset = PRESETS.find((item) => item.id === state.preset);
      els.presetState.textContent = preset ? preset.name : "Personnalisé";
    } else {
      els.presetState.textContent = "Personnalisé";
    }
  }

  function renderSwatches() {
    els.textSwatches.innerHTML = "";
    SWATCHES.forEach((color) => {
      const swatch = document.createElement("button");
      swatch.type = "button";
      swatch.className = "swatch";
      swatch.style.background = color;
      swatch.title = color;
      swatch.dataset.color = color;
      swatch.setAttribute("aria-label", `Couleur ${color}`);
      swatch.addEventListener("click", () => {
        state.style.color = color;
        state.preset = null;
        syncStyleControls();
        applyOverlayStyle();
        scheduleSave();
        updateExportPreviewStyle();
      });
      els.textSwatches.appendChild(swatch);
    });
  }

  function bindInspectorEvents() {
    els.dockRail.addEventListener("click", (event) => {
      const button = event.target.closest("[data-panel]");
      if (button) setPanel(button.dataset.panel);
    });

    els.fontSelect.addEventListener("change", () => {
      state.style.font = els.fontSelect.value;
      state.preset = null;
      syncStyleControls();
      applyOverlayStyle();
      scheduleSave();
      updateExportPreviewStyle();
    });

    bindRange(els.sizeRange, (value) => {
      state.style.size = Number(value);
      state.preset = null;
      syncStyleControls();
      applyOverlayStyle();
      scheduleSave();
      updateExportPreviewStyle();
    });

    els.colorInput.addEventListener("input", () => {
      state.style.color = els.colorInput.value.toUpperCase();
      state.preset = null;
      syncStyleControls();
      applyOverlayStyle();
      scheduleSave();
      updateExportPreviewStyle();
    });

    els.wordHighlightInput.addEventListener("change", () => {
      state.style.word_highlight = els.wordHighlightInput.checked;
      state.preset = null;
      state.activeWordIndex = undefined;
      syncStyleControls();
      updateActiveCue(state.currentTime);
      scheduleSave();
      updateExportPreviewStyle();
    });

    els.highlightColorInput.addEventListener("input", () => {
      state.style.highlight_color = els.highlightColorInput.value.toUpperCase();
      state.preset = null;
      syncStyleControls();
      applyOverlayStyle();
      scheduleSave();
      updateExportPreviewStyle();
    });

    els.outlineColorInput.addEventListener("input", () => {
      state.style.outline_color = els.outlineColorInput.value.toUpperCase();
      state.preset = null;
      syncStyleControls();
      applyOverlayStyle();
      scheduleSave();
      updateExportPreviewStyle();
    });

    els.bgColorInput.addEventListener("input", () => {
      state.style.bg_color = els.bgColorInput.value.toUpperCase();
      state.preset = null;
      syncStyleControls();
      applyOverlayStyle();
      scheduleSave();
      updateExportPreviewStyle();
    });

    bindRange(els.outlineRange, (value) => {
      state.style.outline = Number(value);
      state.preset = null;
      syncStyleControls();
      applyOverlayStyle();
      scheduleSave();
      updateExportPreviewStyle();
    });
    bindRange(els.shadowRange, (value) => {
      state.style.shadow = Number(value);
      state.preset = null;
      syncStyleControls();
      applyOverlayStyle();
      scheduleSave();
      updateExportPreviewStyle();
    });
    bindRange(els.backgroundRange, (value) => {
      state.style.background = Number(value);
      state.preset = null;
      syncStyleControls();
      applyOverlayStyle();
      scheduleSave();
      updateExportPreviewStyle();
    });
    bindRange(els.marginRange, (value) => {
      state.style.margin_v = Number(value);
      state.preset = null;
      syncStyleControls();
      applyOverlayStyle();
      scheduleSave();
      updateExportPreviewStyle();
    });
    bindRange(els.spacingRange, (value) => {
      state.style.letter_spacing = Number(value);
      state.preset = null;
      syncStyleControls();
      applyOverlayStyle();
      scheduleSave();
      updateExportPreviewStyle();
    });

    els.positionSeg.addEventListener("click", (event) => {
      const button = event.target.closest("[data-position]");
      if (!button) return;
      if (button.dataset.position === "free" && state.style.position !== "free") {
        const stageRect = els.stage.getBoundingClientRect();
        const textRect = els.subtitleText.getBoundingClientRect();
        if (stageRect.width && textRect.width) {
          state.style.position_x = clamp(
            ((textRect.left + textRect.width / 2 - stageRect.left) / stageRect.width) * 100,
            0,
            100,
          );
          state.style.position_y = clamp(
            ((textRect.top + textRect.height / 2 - stageRect.top) / stageRect.height) * 100,
            0,
            100,
          );
        } else {
          state.style.position_x = 50;
          state.style.position_y = state.style.position === "top"
            ? (state.style.margin_v / 1080) * 100
            : state.style.position === "center"
              ? 50
              : 100 - (state.style.margin_v / 1080) * 100;
        }
      }
      state.style.position = button.dataset.position;
      state.preset = null;
      syncStyleControls();
      applyOverlayStyle();
      scheduleSave();
      updateExportPreviewStyle();
    });

    els.highlightModeSeg.addEventListener("click", (event) => {
      const button = event.target.closest("[data-mode]");
      if (!button) return;
      state.style.highlight_mode = button.dataset.mode;
      state.preset = detectPreset(state.style);
      state.activeWordIndex = undefined;
      syncStyleControls();
      updateActiveCue(state.currentTime);
      applyOverlayStyle();
      scheduleSave();
    });

    els.emphasisColorInput.addEventListener("input", () => {
      state.style.emphasis_color = els.emphasisColorInput.value.toUpperCase();
      state.preset = detectPreset(state.style);
      state.activeWordIndex = undefined;
      syncStyleControls();
      applyOverlayStyle();
      updateActiveCue(state.currentTime);
      scheduleSave();
    });

    els.highlightTextInput.addEventListener("input", () => {
      state.style.highlight_text_color = els.highlightTextInput.value.toUpperCase();
      state.preset = detectPreset(state.style);
      syncStyleControls();
      applyOverlayStyle();
      scheduleSave();
    });

    bindRange(els.maxWidthRange, (value) => {
      state.style.max_width = Number(value);
      state.preset = detectPreset(state.style);
      syncStyleControls();
      applyOverlayStyle();
      scheduleSave();
    });

    bindRange(els.maxWordsRange, (value) => {
      state.style.max_words = Number(value);
      state.preset = detectPreset(state.style);
      state.activeWordIndex = undefined;
      syncStyleControls();
      updateActiveCue(state.currentTime);
      scheduleSave();
    });

    bindRange(els.glowRange, (value) => {
      state.style.glow = Number(value);
      state.preset = detectPreset(state.style);
      syncStyleControls();
      applyOverlayStyle();
      scheduleSave();
      updateExportPreviewStyle();
    });


    els.boldBtn.addEventListener("click", () => {
      state.style.bold = !state.style.bold;
      state.preset = null;
      syncStyleControls();
      applyOverlayStyle();
      scheduleSave();
      updateExportPreviewStyle();
    });
    els.italicBtn.addEventListener("click", () => {
      state.style.italic = !state.style.italic;
      state.preset = null;
      syncStyleControls();
      applyOverlayStyle();
      scheduleSave();
      updateExportPreviewStyle();
    });
    els.uppercaseBtn.addEventListener("click", () => {
      state.style.uppercase = !state.style.uppercase;
      state.preset = null;
      syncStyleControls();
      applyOverlayStyle();
      scheduleSave();
      updateExportPreviewStyle();
    });

    els.modelToggle.addEventListener("click", (event) => {
      const button = event.target.closest("[data-model]");
      if (!button || button.disabled) return;
      state.model = button.dataset.model;
      localStorage.setItem("cadence.model", state.model);
      syncModelButtons();
    });

    els.languageSelect.addEventListener("change", () => {
      state.language = els.languageSelect.value;
      localStorage.setItem("cadence.language", state.language);
    });

    els.qualityToggle.addEventListener("click", (event) => {
      const button = event.target.closest("[data-quality]");
      if (!button) return;
      state.quality = button.dataset.quality;
      syncQualityButtons();
      updateExportSummary();
      scheduleSave();
    });

    els.exportQualityToggle.addEventListener("click", (event) => {
      const button = event.target.closest("[data-quality]");
      if (!button) return;
      state.quality = button.dataset.quality;
      syncQualityButtons();
      updateExportSummary();
      scheduleSave();
    });

    els.exportPanelBtn.addEventListener("click", openExportModal);
  }

  function bindRange(element, callback) {
    element.addEventListener("input", () => {
      paintRange(element);
      callback(element.value);
    });
  }

  const PANEL_TITLES = {
    subtitles: "Sous-titres",
    styles: "Styles",
    ai: "IA · Transcription",
    animate: "Animer",
    font: "Police",
    layout: "Mise en page",
    background: "Fond & image",
    canvas: "Export",
  };

  function setPanel(panel) {
    const target = PANEL_TITLES[panel] ? panel : "styles";
    state.activePanel = target;
    $$(".dock-panel", els.dock).forEach((section) => {
      section.hidden = section.dataset.panel !== target;
    });
    $$("button", els.dockRail).forEach((button) => {
      button.classList.toggle("active", button.dataset.panel === target);
    });
    els.dockTitle.textContent = PANEL_TITLES[target];
    if (els.dockBody) els.dockBody.scrollTop = 0;
    if (target === "subtitles") {
      // les textarea mesurées alors que le panneau était masqué valent 0 px
      requestAnimationFrame(() => $$(".cue-text", els.cueList).forEach(autoGrow));
    }
  }

  function syncStyleControls() {
    const style = state.style;
    els.fontSelect.value = style.font;
    const fontMeta = FONTS.find((font) => font.name === style.font);
    els.fontKind.textContent = fontMeta ? fontMeta.kind : "Police personnalisée";
    els.fontPreview.style.fontFamily = `"${style.font}", sans-serif`;
    els.fontPreview.textContent = "Aa";

    els.sizeRange.value = String(style.size);
    els.sizeOutput.textContent = `${Math.round(style.size)} px`;
    els.overlaySizeValue.textContent = String(Math.round(style.size));
    setOverlayFontLabel(style.font);
    els.colorInput.value = style.color.toLowerCase();
    els.colorFill.style.background = style.color;
    els.overlayColorButton.querySelector("span").style.background = style.color;
    els.colorHex.textContent = style.color;
    els.wordHighlightInput.checked = Boolean(style.word_highlight);
    els.highlightColorInput.value = style.highlight_color.toLowerCase();
    els.highlightColorFill.style.background = style.highlight_color;
    els.outlineRange.value = String(style.outline);
    els.outlineOutput.textContent = style.background > 0 ? "Fond actif" : `${style.outline} px`;
    els.outlineColorInput.value = style.outline_color.toLowerCase();
    els.outlineColorFill.style.background = style.outline_color;
    els.shadowRange.value = String(style.shadow);
    els.shadowOutput.textContent = `${style.shadow} px`;
    els.backgroundRange.value = String(style.background);
    els.backgroundOutput.textContent = style.background > 0 ? `${style.background} %` : "Aucun";
    els.bgColorInput.value = style.bg_color.toLowerCase();
    els.bgColorFill.style.background = style.bg_color;
    els.marginRange.value = String(style.margin_v);
    els.marginOutput.textContent = ["center", "free"].includes(style.position) ? "—" : `${style.margin_v} px`;
    els.highlightTextInput.value = (style.highlight_text_color || "#FFFFFF").toLowerCase();
    els.highlightTextFill.style.background = style.highlight_text_color || "#FFFFFF";
    els.maxWidthRange.value = String(style.max_width);
    els.maxWidthOutput.textContent = `${style.max_width} %`;
    els.maxWordsRange.value = String(style.max_words);
    els.maxWordsOutput.textContent = String(style.max_words);
    els.emphasisColorInput.value = (style.emphasis_color || "#F186AC").toLowerCase();
    els.emphasisColorFill.style.background = style.emphasis_color || "#F186AC";
    els.glowRange.value = String(style.glow);
    els.glowOutput.textContent = style.glow > 0 ? String(style.glow) : "0";
    $$("[data-mode]", els.highlightModeSeg).forEach((button) => {
      button.classList.toggle("active", button.dataset.mode === (style.highlight_mode || "box"));
    });
    $$(".animation-card", els.animationGrid).forEach((card) => {
      card.classList.toggle("active", card.dataset.animation === style.caption_animation);
    });
    if (els.animationState) {
      els.animationState.textContent =
        ANIMATIONS.find((item) => item.id === style.caption_animation)?.label || "Aucune";
    }
    els.spacingRange.value = String(style.letter_spacing);
    els.spacingOutput.textContent = String(style.letter_spacing);
    els.boldBtn.classList.toggle("active", style.bold);
    els.italicBtn.classList.toggle("active", style.italic);
    els.uppercaseBtn.classList.toggle("active", style.uppercase);
    els.highlightModeSeg.style.opacity = style.word_highlight ? "1" : "0.45";
    els.boldBtn.setAttribute("aria-pressed", String(style.bold));
    els.italicBtn.setAttribute("aria-pressed", String(style.italic));
    els.uppercaseBtn.setAttribute("aria-pressed", String(style.uppercase));

    $$("[data-position]", els.positionSeg).forEach((button) => {
      button.classList.toggle("active", button.dataset.position === style.position);
    });
    $$(".swatch", els.textSwatches).forEach((swatch) => {
      swatch.classList.toggle("active", swatch.dataset.color === style.color);
    });

    els.outlineRange.disabled = style.background > 0;
    els.outlineColorInput.disabled = style.background > 0;
    els.marginRange.disabled = ["center", "free"].includes(style.position);
    els.marginRange.style.opacity = ["center", "free"].includes(style.position) ? "0.4" : "1";

    paintAllRanges();
    updatePresetActive();
    updateExportPreviewStyle();
  }

  function paintAllRanges() {
    [
      els.sizeRange,
      els.outlineRange,
      els.shadowRange,
      els.backgroundRange,
      els.marginRange,
      els.spacingRange,
      els.maxWordsRange,
      els.maxWidthRange,
      els.glowRange,
    ].forEach(paintRange);
  }

  function paintRange(element) {
    if (!element) return;
    const min = Number(element.min) || 0;
    const max = Number(element.max) || 100;
    const value = Number(element.value) || 0;
    const percent = max > min ? ((value - min) / (max - min)) * 100 : 0;
    element.style.setProperty("--fill", `${clamp(percent, 0, 100)}%`);
    element.style.setProperty("--progress", `${clamp(percent, 0, 100)}%`);
  }

  function updateStageEffect() {
    const effect = EFFECTS.find((item) => item.id === state.effect) || EFFECTS[0];
    els.video.style.filter = effect.css;
    els.stagePoster.style.filter = effect.css;
    els.stageEffectChip.textContent = effect.label;
    $$(".effect-card", els.effectGrid).forEach((card) => {
      card.classList.toggle("active", card.dataset.effect === state.effect);
    });
  }

  function renderEffects() {
    els.effectGrid.innerHTML = "";
    const thumbnail = state.project?.has_thumbnail ? state.project.thumbnail_url : "";
    EFFECTS.forEach((effect) => {
      const card = document.createElement("button");
      card.type = "button";
      card.className = "effect-card";
      card.dataset.effect = effect.id;
      card.title = effect.label;
      const thumb = document.createElement("span");
      thumb.className = "effect-thumb";
      if (thumbnail) {
        const img = document.createElement("img");
        img.src = thumbnail;
        img.alt = "";
        img.loading = "lazy";
        img.style.filter = effect.css;
        thumb.appendChild(img);
      } else {
        thumb.style.filter = effect.css;
      }
      const check = document.createElement("span");
      check.className = "effect-check";
      check.innerHTML = icon("check");
      const label = document.createElement("span");
      label.className = "effect-label";
      label.textContent = effect.label;
      thumb.appendChild(check);
      card.append(thumb, label);
      card.addEventListener("click", () => {
        state.effect = effect.id;
        updateStageEffect();
        updateExportSummary();
        scheduleSave();
      });
      els.effectGrid.appendChild(card);
    });
    updateStageEffect();
  }

  function syncQualityButtons() {
    $$("[data-quality]").forEach((button) => {
      button.classList.toggle("active", button.dataset.quality === state.quality);
    });
  }

  function updateExportSummary() {
    const project = state.project;
    if (!project) return;
    els.summaryResolution.textContent = `${project.width || "—"} × ${project.height || "—"}`;
    els.summaryEffect.textContent = EFFECTS.find((item) => item.id === state.effect)?.label || "Original";
    els.summaryCues.textContent = `${state.cues.length} sous-titre${state.cues.length > 1 ? "s" : ""}`;
    els.summaryDuration.textContent = formatDuration(state.duration || project.duration);
    syncQualityButtons();
    updateExportPreviewStyle();
  }

  /* =========================================================================
     Persistence
     ========================================================================= */

  function updateSaveStatus() {
    clearTimeout(state.saveStatusTimer);
    if (!state.project) {
      els.saveStatus.hidden = true;
      return;
    }
    if (state.dirty) {
      els.saveStatus.hidden = false;
      els.saveStatus.classList.add("saving");
      els.saveStatus.innerHTML = `<span></span>Modifications…`;
    } else {
      els.saveStatus.hidden = false;
      els.saveStatus.classList.remove("saving");
      els.saveStatus.innerHTML = `<span></span>Enregistré`;
      state.saveStatusTimer = setTimeout(() => {
        if (!state.dirty) els.saveStatus.hidden = true;
      }, 1800);
    }
  }

  function scheduleSave() {
    scheduleHistory();
    if (!state.project) return;
    state.dirty = true;
    state.saveError = false;
    updateSaveStatus();
    clearTimeout(state.saveTimer);
    state.saveTimer = setTimeout(flushSave, 720);
  }

  async function flushSave() {
    if (!state.project) return;
    if (state.saving) {
      state.saveQueued = true;
      return;
    }
    state.saving = true;
    state.saveQueued = false;
    clearTimeout(state.saveTimer);
    const projectId = state.project.id;
    try {
      await api(`/api/projects/${projectId}`, {
        method: "PATCH",
        body: {
          cues: state.cues,
          style: state.style,
          effect: state.effect,
          quality: state.quality,
        },
      });
      if (state.project?.id === projectId) {
        state.dirty = false;
        state.saveError = false;
        updateSaveStatus();
      }
    } catch (error) {
      state.saveError = true;
      toast(`Sauvegarde impossible : ${error.message}`, "error");
      els.saveStatus.hidden = false;
      els.saveStatus.classList.remove("saving");
      els.saveStatus.innerHTML = `<span></span>Non enregistré`;
    } finally {
      state.saving = false;
      if (state.saveQueued && state.dirty && !state.saveError) flushSave();
    }
  }

  async function ensureSaved() {
    if (!state.project || !state.dirty) return !state.saveError;
    clearTimeout(state.saveTimer);
    const started = Date.now();
    while ((state.dirty || state.saving) && !state.saveError && Date.now() - started < 6000) {
      if (!state.saving) await flushSave();
      else await new Promise((resolve) => setTimeout(resolve, 60));
    }
    return !state.dirty && !state.saveError;
  }

  window.addEventListener("beforeunload", (event) => {
    if (state.dirty) {
      event.preventDefault();
      event.returnValue = "";
    }
  });

  /* =========================================================================
     Export
     ========================================================================= */

  function bindModalEvents() {
    els.exportBtn.addEventListener("click", openExportModal);
    els.closeExportBtn.addEventListener("click", closeExportModal);
    els.cancelExportBtn.addEventListener("click", closeExportModal);
    els.startExportBtn.addEventListener("click", startExport);
    els.exportAgainBtn.addEventListener("click", () => {
      state.showExportSuccess = false;
      setExportView("setup");
      populateExportModal();
    });

    els.exportDialog.addEventListener("click", (event) => {
      if (event.target === els.exportDialog) closeExportModal();
    });
    els.confirmDialog.addEventListener("click", (event) => {
      if (event.target === els.confirmDialog) {
        closeConfirm(false);
      }
    });
    els.confirmCancelBtn.addEventListener("click", () => closeConfirm(false));
    els.confirmOkBtn.addEventListener("click", () => closeConfirm(true));
    els.confirmDialog.addEventListener("cancel", (event) => {
      event.preventDefault();
      closeConfirm(false);
    });

    els.newProjectBtn.addEventListener("click", () => {
      showHome({ push: true });
    });
    els.brandBtn.addEventListener("click", () => {
      showHome({ push: true });
    });
  }

  function openExportModal() {
    if (!state.project) {
      toast("Importez d’abord une vidéo.", "error");
      return;
    }
    if (state.exportActive) {
      setExportView("progress");
      if (state.exportJob) updateExportProgress(state.exportJob);
    } else if (state.showExportSuccess && state.lastExport) {
      setExportView("success");
      showExportSuccess(state.lastExport);
    } else {
      setExportView("setup");
      populateExportModal();
    }
    if (!els.exportDialog.open) els.exportDialog.showModal();
  }

  function closeExportModal() {
    if (state.exportActive) {
      toast("Le rendu continue en arrière-plan. Vous pourrez télécharger la vidéo à la fin.", "success", 5000);
    }
    if (els.exportDialog.open) els.exportDialog.close();
    state.showExportSuccess = false;
  }

  function setExportView(view) {
    els.exportSetup.hidden = view !== "setup";
    els.exportProgress.hidden = view !== "progress";
    els.exportSuccess.hidden = view !== "success";
    els.exportActions.hidden = view !== "setup";
    if (view === "setup") {
      els.startExportBtn.disabled = false;
      els.startExportBtn.innerHTML = `${icon("download")}Exporter la vidéo`;
    }
  }

  function populateExportModal() {
    if (!state.project) return;
    const project = state.project;
    if (project.has_thumbnail) {
      els.exportThumb.src = project.thumbnail_url;
      els.exportThumb.hidden = false;
    } else {
      els.exportThumb.hidden = true;
    }
    const previewCue = state.cues.find((cue) => cue.text.trim());
    els.exportSubtitlePreview.textContent =
      (previewCue?.text.replace(/\s+/g, " ") || "Votre style, en mouvement.").slice(0, 68);
    els.exportThumb.style.filter =
      EFFECTS.find((item) => item.id === state.effect)?.css || "none";
    els.exportResolution.textContent = `${project.width || "—"} × ${project.height || "—"}`;
    els.exportEffect.textContent =
      EFFECTS.find((item) => item.id === state.effect)?.label || "Original";
    els.exportCueCount.textContent = `${state.cues.length}`;
    els.exportDuration.textContent = formatDuration(state.duration || project.duration);
    els.exportNoCues.hidden = state.cues.length > 0;
    syncQualityButtons();
    updateExportPreviewStyle();
    updateLastExportRow();
  }

  function updateExportPreviewStyle() {
    if (!els.exportSubtitlePreview) return;
    const style = state.style;
    const preview = els.exportSubtitlePreview;
    const sample = "Votre style, en mouvement.";
    const fragment = document.createDocumentFragment();
    let wordIndex = 0;
    for (const part of sample.match(/\s+|\S+/g) || []) {
      if (/^\s+$/.test(part)) {
        fragment.appendChild(document.createTextNode(part));
        continue;
      }
      const word = document.createElement("span");
      word.textContent = style.uppercase ? part.toUpperCase() : part;
      if (style.word_highlight && wordIndex === 1) word.className = "preview-word-active";
      fragment.appendChild(word);
      wordIndex += 1;
    }
    preview.replaceChildren(fragment);
    preview.style.fontFamily = `"${style.font}", sans-serif`;
    preview.style.color = style.color;
    preview.style.setProperty("--subtitle-highlight", style.highlight_color);
    preview.style.fontWeight = style.bold ? "700" : "400";
    preview.style.fontStyle = style.italic ? "italic" : "normal";
    preview.style.textTransform = style.uppercase ? "uppercase" : "none";
    preview.style.letterSpacing = `${Math.max(0, style.letter_spacing) * 0.35}px`;
    if (style.background > 0) {
      preview.style.background = hexToRgba(style.bg_color, style.background / 100);
      preview.style.padding = "4px 8px";
      preview.style.borderRadius = "4px";
      preview.style.webkitTextStroke = "0";
      preview.style.boxShadow = "none";
    } else {
      preview.style.background = "transparent";
      preview.style.padding = "0";
      preview.style.webkitTextStroke = style.outline
        ? `${Math.max(0.3, style.outline * 0.22)}px ${style.outline_color}`
        : "0";
      preview.style.boxShadow = shadowForPreview(style);
    }
  }

  function shadowForPreview(style) {
    const offset = style.shadow * 0.22;
    return style.shadow ? `${offset.toFixed(2)}px ${offset.toFixed(2)}px 0 rgba(0,0,0,.41)` : "none";
  }

  function updateLastExportRow() {
    const last = state.lastExport;
    if (!last) {
      els.lastExportRow.hidden = true;
      return;
    }
    const url = last.download_url || (last.filename ? `/api/projects/${state.project.id}/exports/${last.filename}` : "");
    if (!url) {
      els.lastExportRow.hidden = true;
      return;
    }
    els.lastExportRow.hidden = false;
    els.lastExportName.textContent = last.filename || "Vidéo exportée";
    els.lastExportLink.href = url;
    els.lastExportLink.setAttribute("download", last.filename || "cadence-export.mp4");
  }

  async function startExport() {
    if (!state.project || state.exportActive) return;
    state.exportActive = true;
    const saved = await ensureSaved();
    if (!saved) {
      state.exportActive = false;
      toast("Impossible d’exporter : les dernières modifications n’ont pas été enregistrées.", "error", 6500);
      setExportView("setup");
      return;
    }
    state.showExportSuccess = false;
    setExportView("progress");
    updateExportProgress({ progress: 0, message: "Préparation du rendu…" });
    try {
      const data = await api(`/api/projects/${state.project.id}/export`, {
        method: "POST",
        body: {},
      });
      state.exportJob = data.job;
      pollExport(data.job.id);
    } catch (error) {
      state.exportActive = false;
      setExportView("setup");
      toast(error.message, "error");
    }
  }

  function pollExport(jobId) {
    stopExportPoll();
    const run = async () => {
      try {
        const data = await api(`/api/jobs/${jobId}`);
        const job = data.job;
        if (!state.project || job.project_id !== state.project.id) return;
        state.exportJob = job;
        updateExportProgress(job);
        if (job.status === "done") {
          state.exportActive = false;
          state.lastExport = job.result;
          state.showExportSuccess = true;
          state.exportJob = job;
          updateLastExportRow();
          if (els.exportDialog.open) {
            showExportSuccess(job.result);
          } else {
            toast("Votre vidéo est prête à être téléchargée.", "success", 6000);
          }
          return;
        }
        if (job.status === "error") {
          state.exportActive = false;
          setExportView("setup");
          populateExportModal();
          toast(job.error || "L’export a échoué.", "error", 7000);
          return;
        }
        state.exportTimer = setTimeout(run, 750);
      } catch (error) {
        state.exportTimer = setTimeout(run, 1500);
      }
    };
    run();
  }

  function stopExportPoll() {
    clearTimeout(state.exportTimer);
    state.exportTimer = null;
  }

  function updateExportProgress(job) {
    const percent = clamp(Number(job.progress) || 0, 0, 100);
    els.exportRing.style.setProperty("--value", String(percent));
    els.exportPercent.textContent = `${Math.round(percent)} %`;
    els.exportProgressFill.style.width = `${percent}%`;
    els.exportMessage.textContent = job.message || "Rendu en cours…";
    els.exportProgressNote.textContent = "Vous pouvez fermer cette fenêtre, le rendu continue.";
  }

  function showExportSuccess(result) {
    setExportView("success");
    const filename = result.filename || "cadence-export.mp4";
    const url = result.download_url || `/api/projects/${state.project.id}/exports/${filename}`;
    els.exportSuccessMeta.textContent = `${filename} · ${formatBytes(result.size)} · ${result.cue_count ?? state.cues.length} sous-titre${(result.cue_count ?? state.cues.length) > 1 ? "s" : ""}`;
    els.downloadExportBtn.href = url;
    els.downloadExportBtn.setAttribute("download", filename);
    updateLastExportRow();
  }

  /* =========================================================================
     Confirm dialog
     ========================================================================= */

  function confirmAction({ title, text, confirmLabel = "Confirmer", danger = false }) {
    if (els.confirmDialog.open) els.confirmDialog.close();
    els.confirmTitle.textContent = title;
    els.confirmText.textContent = text;
    els.confirmOkBtn.textContent = confirmLabel;
    els.confirmOkBtn.className = `btn ${danger ? "danger" : "primary"}`;
    return new Promise((resolve) => {
      confirmResolve = resolve;
      els.confirmDialog.showModal();
    });
  }

  function closeConfirm(value) {
    if (els.confirmDialog.open) els.confirmDialog.close();
    if (confirmResolve) {
      const resolve = confirmResolve;
      confirmResolve = null;
      resolve(value);
    }
  }

  /* =========================================================================
     Chrome du studio : historique, transport, zoom, aide
     ========================================================================= */

  function renderOverlayFontMenu() {
    const menu = els.overlayFontMenu;
    menu.innerHTML = "";
    FONTS.forEach((font) => {
      const option = document.createElement("button");
      option.type = "button";
      option.className = "overlay-font-option";
      option.dataset.font = font.name;
      option.setAttribute("role", "option");
      const name = document.createElement("span");
      name.className = "overlay-font-name";
      name.textContent = font.label || font.name;
      name.style.fontFamily = `"${font.name}", sans-serif`;
      const kind = document.createElement("span");
      kind.className = "overlay-font-kind";
      kind.textContent = font.kind;
      option.append(name, kind);
      menu.appendChild(option);
    });
  }

  function toggleOverlayFontMenu(open) {
    const menu = els.overlayFontMenu;
    const button = els.overlayFontButton;
    if (!open) {
      menu.hidden = true;
      button.classList.remove("open");
      button.setAttribute("aria-expanded", "false");
      return;
    }
    if (!menu.childElementCount) renderOverlayFontMenu();
    $$(".overlay-font-option", menu).forEach((option) => {
      option.classList.toggle("active", option.dataset.font === state.style.font);
      option.setAttribute("aria-selected", String(option.dataset.font === state.style.font));
    });
    // la scène masque ce qui dépasse : on ouvre du côté où il y a le plus de place
    const stageRect = els.stage.getBoundingClientRect();
    const buttonRect = button.getBoundingClientRect();
    const below = stageRect.bottom - buttonRect.bottom - 16;
    const above = buttonRect.top - stageRect.top - 16;
    const openUp = below < 300 && above > below;
    menu.classList.toggle("open-up", openUp);
    menu.style.maxHeight = `${clamp(Math.round(openUp ? above : below), 140, 320)}px`;
    menu.hidden = false;
    button.classList.add("open");
    button.setAttribute("aria-expanded", "true");
    menu.querySelector(".overlay-font-option.active")?.scrollIntoView({ block: "nearest" });
  }

  function setOverlayFontLabel(font) {
    const label = $("span", els.overlayFontButton);
    if (label) label.textContent = fontLabel(font);
    else els.overlayFontButton.textContent = fontLabel(font);
  }

  function snapshot() {
    return JSON.stringify({
      style: state.style,
      effect: state.effect,
      cues: state.cues,
    });
  }

  function resetHistory() {
    clearTimeout(state.historyTimer);
    state.restoringHistory = false;
    state.history = [snapshot()];
    state.historyIndex = 0;
    updateHistoryButtons();
  }

  function recordHistory() {
    const current = snapshot();
    if (state.history[state.historyIndex] === current) return;
    state.history = state.history.slice(0, state.historyIndex + 1);
    state.history.push(current);
    if (state.history.length > 60) {
      state.history.shift();
    }
    state.historyIndex = state.history.length - 1;
    updateHistoryButtons();
  }

  function scheduleHistory() {
    if (state.restoringHistory) return;
    clearTimeout(state.historyTimer);
    state.historyTimer = setTimeout(recordHistory, 550);
  }

  function updateHistoryButtons() {
    els.undoBtn.disabled = state.historyIndex <= 0;
    els.redoBtn.disabled = state.historyIndex >= state.history.length - 1;
  }

  function applyHistory(step) {
    recordHistory();
    const index = state.historyIndex + step;
    if (index < 0 || index >= state.history.length) return;
    state.historyIndex = index;
    state.restoringHistory = true;
    const data = JSON.parse(state.history[index]);
    state.style = normalizeStyle(data.style);
    state.effect = data.effect;
    state.cues = data.cues.map((cue) => ({ ...cue }));
    state.preset = detectPreset(state.style);
    state.activeWordIndex = undefined;
    syncStyleControls();
    applyOverlayStyle();
    renderCueList();
    renderTimeline();
    updateStageEffect();
    updateCounts();
    updateActiveCue(state.currentTime);
    updateHistoryButtons();
    scheduleSave();
    state.restoringHistory = false;
  }

  function cycleSpeed() {
    const index = SPEEDS.indexOf(state.speed);
    state.speed = SPEEDS[(index + 1) % SPEEDS.length];
    els.video.playbackRate = state.speed;
    els.speedBtn.textContent = `${state.speed}x`;
  }

  function jumpCue(direction) {
    if (!state.cues.length) return;
    const current = state.currentTime + (direction > 0 ? 0.05 : -0.05);
    const sorted = [...state.cues].sort((a, b) => a.start - b.start);
    const target = direction > 0
      ? sorted.find((cue) => cue.start > current)
      : [...sorted].reverse().find((cue) => cue.start < current - 0.2);
    seekTo(target ? target.start : direction > 0 ? state.duration : 0);
  }

  function showShortcuts() {
    toast(
      "Espace : lecture · ← → : ±5 s · N : nouveau sous-titre · Ctrl+Z / Ctrl+Y : annuler · Ctrl+E : exporter",
      "success",
      7000,
    );
  }

  function bindStudioChrome() {
    els.undoBtn.addEventListener("click", () => applyHistory(-1));
    els.redoBtn.addEventListener("click", () => applyHistory(1));
    els.topGenerateBtn.addEventListener("click", () => {
      setPanel("ai");
      generateSubtitles();
    });
    els.prevCueBtn.addEventListener("click", () => jumpCue(-1));
    els.nextCueBtn.addEventListener("click", () => jumpCue(1));
    els.speedBtn.addEventListener("click", cycleSpeed);
    els.shortcutsBtn.addEventListener("click", showShortcuts);
    els.helpBtn.addEventListener("click", showShortcuts);
    els.zoomInBtn.addEventListener("click", () => setZoom(1));

    document.addEventListener("pointerdown", (event) => {
      if (els.overlayFontMenu.hidden) return;
      if (event.target.closest(".overlay-font-picker")) return;
      toggleOverlayFontMenu(false);
    });
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && !els.overlayFontMenu.hidden) toggleOverlayFontMenu(false);
    });

    if (window.ResizeObserver && els.stageShell) {
      let lastWidth = 0;
      let lastHeight = 0;
      const observer = new ResizeObserver(() => {
        const width = els.stageShell.clientWidth;
        const height = els.stageShell.clientHeight;
        if (Math.abs(width - lastWidth) < 2 && Math.abs(height - lastHeight) < 2) return;
        lastWidth = width;
        lastHeight = height;
        fitStage();
      });
      observer.observe(els.stageShell);
    }
    els.zoomOutBtn.addEventListener("click", () => setZoom(-1));

    els.timeline.addEventListener("wheel", (event) => {
      if (!event.ctrlKey) return;
      event.preventDefault();
      setZoom(event.deltaY < 0 ? 1 : -1);
    }, { passive: false });

    document.addEventListener("keydown", (event) => {
      if (!state.project) return;
      const key = event.key.toLowerCase();
      if ((event.ctrlKey || event.metaKey) && key === "z" && !event.shiftKey) {
        event.preventDefault();
        applyHistory(-1);
      } else if ((event.ctrlKey || event.metaKey) && (key === "y" || (key === "z" && event.shiftKey))) {
        event.preventDefault();
        applyHistory(1);
      }
    });

    document.body.classList.add("home-mode");
    resetHistory();
  }

  /* =========================================================================
     Start
     ========================================================================= */

  document.addEventListener("DOMContentLoaded", init);
})();
