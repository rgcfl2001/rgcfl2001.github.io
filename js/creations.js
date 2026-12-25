/**
 * QK & Pypy 的創作書房 — 創作與互動熱點資料庫
 *
 * 日後新增任何作品（畫作、音樂、文章、網頁小工具），
 * 只需喺對應分區嘅 `items` 陣列加入一個物件即可自動顯示喺 3D 空間入面！
 */

export const CAMERA_PRESETS = [
  {
    id: "overview",
    label: "全景書房",
    pos: [-0.26, 1.46, 3.26],
    look: [0.02, 0.98, -0.35],
    mobilePos: [-0.16, 1.54, 3.40],
    mobileLook: [0.02, 0.94, -0.25]
  },
  {
    id: "qk-pypy",
    label: "QK、Sun & Pypy",
    pos: [-0.26, 1.06, 1.72],
    look: [0.68, 0.58, 0.42],
    mobilePos: [-0.42, 1.14, 1.94],
    mobileLook: [0.64, 0.56, 0.42]
  },
  {
    id: "gallery",
    label: "畫廊牆",
    pos: [0.18, 1.62, 0.96],
    look: [1.70, 1.62, 0.96],
    mobilePos: [-0.24, 1.62, 0.96],
    mobileLook: [1.70, 1.62, 0.96]
  },
  {
    id: "desk",
    label: "剪聲書桌",
    pos: [0.21, 1.18, -0.96],
    look: [0.21, 0.99, -2.06],
    mobilePos: [0.21, 1.28, -0.58],
    mobileLook: [0.21, 0.98, -2.06]
  },
  {
    id: "music",
    label: "音樂角落",
    pos: [-0.42, 1.24, -0.28],
    look: [-1.06, 0.78, -1.96],
    mobilePos: [-0.28, 1.30, 0.02],
    mobileLook: [-1.06, 0.78, -1.96]
  },
  {
    id: "shelf",
    label: "暖燈書架",
    pos: [0.35, 1.44, 0.34],
    look: [-1.68, 1.32, 0.08],
    mobilePos: [0.62, 1.44, 0.48],
    mobileLook: [-1.68, 1.32, 0.08]
  }
];

export const STUDIO_POV_CAMERA = {
  pos: [0.21, 1.06, -1.18],
  look: [0.21, 0.99, -2.10],
  mobilePos: [0.21, 1.08, -1.10],
  mobileLook: [0.21, 0.98, -2.10]
};

export const STUDIO_ZONES = {
  "qk-pypy": {
    id: "qk-pypy",
    preset: "qk-pypy",
    title: "QK、Sun 與 Pypy 的暖燈角落",
    subtitle: "關於屋主一家與最忠實嘅創作夥伴",
    badge: "屋主角落",
    anchor: [0.68, 1.04, 0.36],
    description: "喺暖黃落地燈、白色衣櫃同編織地氈之間，呢度係 QK、Sun 同喜樂蒂牧羊犬 Pypy 每日充電、發呆同醞釀靈感嘅小天地。點擊下面按鈕，可以直接同 3D 嘅佢哋互動！",
    showInteractions: true,
    items: [
      {
        title: "QK",
        tag: "創作者",
        date: "2026",
        image: "./assets/qk-avatar.jpg",
        thumbPos: "center 24%",
        caption: "鍾意音樂、植物、閱讀、同埋用創作記低生活入面安靜而溫暖嘅光。Grounded in warmth, guided by quiet depth."
      },
      {
        title: "Sun",
        tag: "書房夥伴",
        date: "2026",
        caption: "坐喺衣櫃前面地板上陪住 QK 同 Pypy，一齊聽音樂、睇 Pypy 比手手，係書房入面最安穩溫暖嘅陪伴。"
      },
      {
        title: "QK & Pypy 合照插畫",
        tag: "陪伴日常",
        date: "2026",
        image: "./assets/qk-pypy-art.jpg",
        thumbPos: "center 26%",
        caption: "毛茸茸嘅白圍巾加上永遠笑住望實你嘅眼神——Pypy 係書房入面最療癒嘅首席監製。"
      },
      {
        title: "Pypy 近照",
        tag: "喜樂蒂小狗",
        date: "2026",
        image: "./assets/pypy-photo.jpg",
        thumbPos: "center 16%",
        caption: "最鍾意摸摸頭、比手手，同埋喺落地燈旁邊陪 QK 同 Sun 聽音樂。"
      }
    ]
  },

  "gallery": {
    id: "gallery",
    preset: "gallery",
    title: "右牆畫廊 · 視覺創作",
    subtitle: "畫作、影像與靜謐光影收藏",
    badge: "視覺作品",
    anchor: [1.66, 1.98, 0.56],
    description: "書房右邊牆身係專屬展覽牆，會持續換展同收錄 QK 嘅繪畫、數碼創作與視覺作品。",
    items: [
      {
        title: "Aura — Grounded in warmth, guided by quiet depth.",
        tag: "首展作品",
        date: "2026.12",
        image: "./assets/aura.jpg",
        caption: "深藍松綠水彩之間綻放暖金光暈，象徵紮根於溫暖之中，由寧靜深處引路。現正裱框懸掛於 3D 書房右牆。"
      },
      {
        title: "下一個畫框預留位",
        tag: "陸續上新",
        date: "Coming Soon",
        placeholder: true,
        caption: "隨時放新畫作或攝影作品入嚟，只要同我講聲，就會即刻裱框掛上書房牆身。"
      }
    ]
  },

  "desk": {
    id: "desk",
    preset: "desk",
    title: "Home Studio 剪聲工作台",
    subtitle: "27 吋監聽大 Mon · 監聽喇叭 · 錄音介面 · 電容咪",
    badge: "剪聲工作台",
    anchor: [0.21, 1.24, -2.02],
    description: "張木書桌已經升級成專屬家庭錄音與剪聲工作台！配備 27 吋主螢幕、一對白盆監聽喇叭、USB 錄音介面同防噴電容咪——直接點擊 3D 螢幕或者下面按鈕，就可以第一身坐喺電腦前面望住 Mon 即時剪聲同匯出無損 WAV。",
    showStudioLaunch: true,
    items: [
      {
        title: "Home Studio 3D 剪聲室（內置 FFmpeg.wasm iPhone 轉 WAV ＋ 剪聲器）",
        tag: "FFmpeg.wasm + Web Audio",
        date: "Live Now",
        caption: "內置 MIT 開源 18k+ 星 FFmpeg.wasm 引擎，100% 瀏覽器本地端將 Apple iPhone 錄音檔（.m4a AAC／Apple Lossless ALAC／.caf／.mov）無損轉成可剪裁 WAV，再即時波形裁剪、淡入淡出、音量平衡同匯出，零上傳、無廣告、完全私密。"
      },
      {
        title: "QK、Sun & Pypy 3D 互動書房",
        tag: "3D Web Space",
        date: "2026.12",
        image: "./assets/room-reference.jpg",
        caption: "以真實理想書房相片為藍本，用 Blender 同 Three.js 親手打造嘅溫暖植感 3D 個人創作空間。"
      }
    ]
  },

  "music": {
    id: "music",
    preset: "music",
    title: "左牆角音樂空間 · 白色數碼琴與電貝斯",
    subtitle: "旋律紀錄、鋼琴彈奏、翻彈與原創音軌",
    badge: "音樂空間",
    anchor: [-1.02, 1.08, -2.02],
    description: "書房左邊牆角係專屬音樂天地——純白 88 鍵數碼鋼琴連琴譜、日落漸層電貝斯同 Fender 音箱，所有鋼琴錄音、貝斯演奏或原創音樂都會收錄喺呢個角落。",
    items: [
      {
        title: "鋼琴與貝斯錄音槽已準備好",
        tag: "Audio Ready",
        date: "Coming Soon",
        placeholder: true,
        caption: "之後隨時可以將你嘅數碼琴錄音、電貝斯演奏或原創音樂放上嚟，訪客一點擊發光標記就可以喺書房入面邊聽歌邊睇 Pypy 搖擺。"
      }
    ]
  },

  "shelf": {
    id: "shelf",
    preset: "shelf",
    title: "暖燈書架 · 閱讀、文字與收藏",
    subtitle: "書單、散文、靈感札記與小物",
    badge: "文字收藏",
    anchor: [-1.42, 1.38, 0.18],
    description: "伴隨暖黃燈帶、月亮小夜燈同滿滿綠植嘅層架，專門收藏閱讀筆記、生活隨筆同值得留下嘅字句。",
    items: [
      {
        title: "書房第一頁筆記",
        tag: "開張小記",
        date: "2026.12",
        image: "./assets/qk-pypy-art.jpg",
        caption: "「想喺呢個網頁留下我嘅創作」——由今日開始，呢間暖燈書房會一路長大，慢慢填滿屬於 QK 同 Pypy 嘅故事與作品。"
      },
      {
        title: "閱讀書單與隨筆區",
        tag: "陸續上新",
        date: "Coming Soon",
        placeholder: true,
        caption: "日後每一本書評、靈感筆記或故事，都可以化作書架上一本真係撳得開嘅書。"
      }
    ]
  }
};
