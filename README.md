# QK、Sun & Pypy 的 3D 創作書房 (`rgcfl2001.github.io`)

以真實理想書房相片（溫暖植感音樂閱讀室）為藍本，使用 **Blender** 建模並結合 **Three.js WebGL** 打造嘅互動式 3D 個人創作空間，內置 **QK**、**Sun** 與喜樂蒂小狗 **Pypy** 嘅 3D 角色與即時互動動畫。

- **線上網址**：https://rgcfl2001.github.io/

## 專案結構

- `index.html` / `styles.css` — 網頁主介面、暖燈／晨光切換與創作展示抽屜
- `js/creations.js` — **所有創作內容與 3D 角落資料**（日後新增畫作、音樂、網頁工具或隨筆，只需喺呢度加一項即可）
- `js/scene.js` / `js/app.js` — Three.js 3D 場景載入、鏡頭平滑導覽、QK、Sun 與 Pypy 四種即時互動動畫（摸摸頭、比手手、一齊聽歌、靜靜陪伴）
- `assets/models/study_space.glb` — 由 Blender 匯出嘅 3D 書房及角色模型
- `blender/` — 可重現整個 3D 空間與角色嘅 Blender Python 建模腳本（`build_scene.py`、`build_avatars.py`、`tex_gen.py`）
