# 搬重物姿勢 3D 完整手冊

線上互動：https://chihhsiangchien.github.io/spine-lifting-3d/
Repo：https://github.com/ChihHsiangChien/spine-lifting-3d

本手冊說明：檔案地圖、線上操作、姿勢調整、自訂動作編輯器、影片錄製、
以及未來新動作如何加入（JSON 貼到哪裡）。教學模型，不是醫療診斷工具。

---

## 1. 專案總覽與檔案地圖

架構：**Blender 逐節綁定 → 匯出 GLB → Three.js 課堂互動**，同一套動作
參數可回 Blender 渲染，也可由互動頁逐格擷取錄成影片（第 6 章）。

骨骼網格來自 BodyParts3D 真實解剖網格（CC BY 4.0，見第 9 章），
24 節脊椎（L5–C1）逐節剛性綁定。**肌肉層已於 2026-12-17 全部刪除**
（避免誤會與不必要的微調），只保留骨骼與神經／脊髓示意層。

| 檔案 | 用途 | 來源／產出 |
|---|---|---|
| `scripts/build_realistic_v2.py` | 擬真版完整建置：讀 BodyParts3D 網格、綁定、五組動作 `MODES` 參數、`pose_points()` 姿勢計算、渲染、匯出 GLB 與 `motion_params.json` | **原檔案（來源）**，改內建動作改這裡 |
| `scripts/build_spine_lifting_3d.py` | v1 程序化版腳本，v2 共用其道具／場景／匯出函式 | 來源（共用函式庫） |
| `source/bodyparts3d/` | BodyParts3D 官方壓縮檔與部件索引（本機專用，不進 repo） | 外部來源 |
| `spine_lifting_3d.blend` | Blender 主檔：主場景 `SpineLifting_Main`＋正誤對照場景 | 產出（由建置腳本生成；大檔不進 repo，存 Drive） |
| `exports/spine_lifting_3d.glb` | 網頁載入的模型＋五組動畫（約 7 MB） | 產出 |
| `exports/motion_params.json` | 建置腳本寫出的動作參數快照（fps／frames／各模式參數） | 產出（勿手改，改 `MODES` 後重跑） |
| `index.html` | Three.js 互動頁：五模式、微調滑桿、點選旋轉、自訂編輯器、clean 錄製模式 | **原檔案（來源）** |
| `vendor/` | 離線 Three.js 0.160.0（MIT）與 OrbitControls／TransformControls | 外部函式庫 |
| `custom-motions/` | 純手工自訂動作 JSON 的存放約定（第 7.1 節） | 來源（人工放入） |
| `scripts/record_videos.mjs` | 互動頁逐格擷取錄影片（第 6 章） | 工具 |
| `scripts/export_glb.py` | 從既有 `.blend` 重新匯出 GLB | 工具 |
| `scripts/validate_spine_lifting_3d.py` | 重開 `.blend`＋匯入 GLB 驗證 | 工具 |
| `renders/` | 驗證渲染圖與截圖 | 產出 |
| `videos/` | 錄製影片輸出（預設目錄） | 產出 |
| `README.md` / `MANUAL.md` / `ATTRIBUTION.md` | 說明／本手冊／授權標示 | 文件 |
| `archive-v1-stylized/` | 舊程序化風格化版存檔（本機專用） | 存檔 |

Repo 只放網頁需要的檔案（`index.html`、`exports/`、`vendor/`、
`custom-motions/`、腳本、文件、代表渲染圖）；`.blend`、影片大檔、
`source/` 不進 repo。

## 2. 線上互動操作

開啟線上版或本機伺服器（`python3 -m http.server 8000` 後開
`http://localhost:8000/`；不要用 `file://`，瀏覽器會擋 GLB 載入）。

- **五組動作**：深蹲搬箱 `SquatLift`、相撲硬舉 `Deadlift`、錯誤彎腰
  `WrongLift`、坐姿起身 `SitToStand`、高爾夫式拾取 `GolfersLift`。
  每組 121 格、24 fps、約 5 秒（第 1–97 格動作、第 97–121 格停留；
  高爾夫式為站立→鉸鏈→站立的往返）。
- **播放控制**：進度拖曳、播放／暫停、回到起點、速度 0.3×–1.8×。
  勾選「**到底倒回播放**」後正播到底自動倒播回起點再正播，反覆
  ping-pong（內建五模式與自訂動作皆適用，進度條與時間同步倒走，
  速度滑桿仍有效；暫停／拖曳進度照常，切換模式或按回到起點時
  方向重置為正播）。網址可帶 `?pingpong=1`。
- **視角**：側面／正面／45 度／俯視按鈕；拖曳旋轉、雙指或滾輪縮放；
  自動旋轉開關。
- **解剖圖層**：神經／脊髓層、肋骨、紅色中立棒、髖部發力箭頭
  （箭頭在錯誤彎腰與高爾夫式自動隱藏）。肌肉層已刪除，無此開關。
- **逐節脊椎**：點 3D 椎骨或用選單選 L5–C1，該節高亮並顯示說明。
- **網址參數**可直接指定狀態，例如
  `?mode=GolfersLift&t=2&playing=0&view=side`；
  `layers=nerve,ribs`、`vertebra=L3`、微調值（第 3 章）也可帶入。

## 3. 姿勢調整方法一：十二支微調滑桿

滑桿即時疊加在目前動作上，預設 0＝原動作。實作是「絕對偏移」：
每格先還原上一格偏移再套用目前值，暫停／拖曳／切換模式／歸零都不會
累積漂移或飛走。

| 分組 | 滑桿 | 範圍 | 作用 |
|---|---|---|---|
| 軀幹 | 軀幹前傾偏移 | ±15° | 平均分配到 24 節脊椎 |
| 軀幹 | 脊椎彎曲偏移 | ±10° | 中段加權分配，改變弓背程度 |
| 軀幹 | 骨盆傾角偏移 | ±15° | 旋轉骨盆骨骼 |
| 軀幹 | 頸部角度偏移 | ±20° | 分配到頸椎與頭骨骼 |
| 下肢 | 髖部高度偏移 | ±8 cm | 平移骨盆（腳會離地／入地，屬示意） |
| 下肢 | 膝屈曲偏移 | -10°～+60° | +屈曲（小腿向後，腳跟朝臀部）／-伸直；雙側小腿，高爾夫式只影響支撐右腿；調整時小腿高亮 |
| 下肢 | 站距寬度偏移 | ±10 cm | 整腿左右平移，腳掌不離地 |
| 下肢 | 踝背屈／蹠屈 | 背屈 +20°／蹠屈 -50° | +背屈 Dorsiflexion（腳尖上勾、腳背朝脛骨）／-蹠屈 Plantarflexion（腳尖下壓指向）；雙腳，高爾夫式只影響後伸左腳；左右同號 |
| 上肢 | 肘屈曲偏移 | -10°～+60° | 雙側前臂屈曲 |
| 上肢 | 前臂旋前／旋後 | ±80° | +旋前 Pronation（掌心朝後／朝下）／-旋後 Supination（掌心朝前／朝上）。真實機制：**尺骨不動**（肘端滑車關節穩定），橈骨＋手掌繞「肱骨小頭－尺骨頭」軸旋轉，旋前時橈骨遠端跨過尺骨前方、旋後橈尺平行；左右鏡像 |
| 負重 | 負重距離偏移 | ±15 cm | 平移箱子／壺鈴／椅子（手不跟隨，屬示意） |
| 負重 | 負重高度偏移 | ±15 cm | 同上，上下平移 |

**道具調整**（微調區下方）：先選道具（箱子／壺鈴／椅子），再調位置
左右／前後／高度（cm）、大小縮放（40%–220%）、旋轉 X／Y／Z（±180°），
即時預覽；「此道具調整歸零」只重置選中道具。內建模式為即時偏移；
自訂編輯器逐關鍵點記錄（`propAdjust` 欄位）並補間，localStorage 與
`custom-motions/` 載入同步。網址可帶
`?propTarget=chair&propX=-15&propScale=140&propRotY=20`。

網址帶入範例：
`?mode=SquatLift&t=2&playing=0&trunk=5&curve=3&pelvis=5&neck=5&hip=2&knee=5&stance=3&elbow=10&pronation=45&ankle=-30&load=5&loadHeight=5`

## 4. 姿勢調整方法二：DesignDoll 式點選肢體旋轉

- 點選上臂／前臂／手、大腿／小腿／腳、頭、骨盆或任一脊椎節段
  （肋骨、鎖骨、肩胛、頭骨、髖骨會對應到所屬骨骼），出現旋轉環，
  拖曳環把手以 FK 旋轉，子肢體跟隨；拖環時自動停用視角拖曳。
- 點選肢體時動畫自動暫停，偏移保留在目前姿勢上，與滑桿並存。
- **軸向與角度限制**：見第 4.1 節關節審查表。膝只能向後屈曲
  （禁止往前反折）；前臂可繞長軸旋前／旋後 ±80°。
- 選中肢體以青色高亮（滑桿調整時對應肢體也高亮），與脊椎逐節
  橘色高亮互不衝突；面板顯示中文名與解剖角度（膝屈曲、前臂旋前等）。
- 「左右鏡像」把偏移鏡像到對側肢體；「回復原姿勢」清除骨骼偏移與滑桿。
- **取消選取**（高亮與旋轉環消失）：輕點 3D 畫面空白處（輕點未拖曳才算，
  拖曳旋轉視角不會取消）、按 **Esc**、或按面板「**取消選取**」按鈕。
  滑桿高亮在滑桿歸零或切換到另一支滑桿時自動取消／轉移。
- FK 調整時腳掌接觸與握持要自己對齊（編輯器握持附著可保證重物不離手，
  見第 5 章）。

### 4.1 關節運動審查表（軸向、中心、範圍、鏡像）

骨骼 local 軸：Y＝長軸（head→tail），X＝內外側屈曲軸，Z＝前後軸。
旋轉中心：髖在股骨頭中心（±0.088, 0.023, 0.891 m）、肩在肱骨頭
中心／關節盂（±0.160, 0.027, 1.380 m），已由網格量測校正
（舊錨點偏外約 2.4／2.6 cm），六模式肱骨頭不脫盂。

| 關節 | 動作 | 軸向（local） | 範圍（偏移） | 左右鏡像 |
|---|---|---|---|---|
| 膝 | 屈曲／伸直 | X（屈曲為 -X，小腿向後） | 屈曲 0–135°，禁止過伸 | 同號 |
| 肘 | 屈曲／伸直 | X（屈曲為 +X） | -5°～140° | 同號 |
| 前臂 | 旋前／旋後 | Y（長軸，橈骨繞尺骨） | ±80° | 反號（右旋前 -Y、左 +Y） |
| 腕 | 屈／伸、橈尺偏 | X、Z | 屈 80°／伸 70°、偏 ±25° | 偏反號 |
| 踝 | 背屈／蹠屈 | X（+X 背屈腳尖上勾、-X 蹠屈腳尖下壓） | 背屈 20°／蹠屈 50° | 同號 |
| 髖 | 屈／伸、外展／內收、旋轉 | X、Z、Y | 屈 120°／伸 30°、外展 50°、旋轉 ±45° | 外展反號 |
| 肩 | 前舉／後伸、外展／內收、旋轉 | X、Z、Y | 前舉 170°／後伸 60°、外展 170°、旋轉 ±90° | 外展反號 |
| 脊椎逐節 | 屈伸／側彎／旋轉 | X、Z、Y | 每節 ±15° | 側彎反號 |
| 骨盆 | 前後傾／側傾／旋轉 | X、Z、Y | ±45° | — |
| 頭頸 | 屈伸／旋轉／側彎 | X、Y、Z | ±60°／±70°／±45° | — |

**肩胛節律（scapulohumeral rhythm）**：上臂抬升角以與重力下方向
夾角計算（手臂自然下垂時耦合量為 0，彎腰內建姿勢的肩帶不被
耦合層改動）。起始 30° 以盂肱關節為主，之後每 3° 總抬升肩胛骨
上旋 1°（盂肱：肩胛胸廓 2:1，上限 40°），鎖骨同步上抬 0.2 倍
（上限 8°，維持肩鎖關節貼合）。肩胛繞關節盂（肱骨頭中心）、
鎖骨繞目前姿勢的胸鎖關節（鎖骨內側端）旋轉；每格先還原原始
姿勢再套絕對耦合量，冪等不累積，回到下垂完全復原。編輯器
調整上臂上舉時即時生效（Three.js 偏移層）。

## 5. 姿勢調整方法三：匯出參數 JSON

調好後按「匯出參數」，頁面產生 JSON 並嘗試複製到剪貼簿。
把 JSON 貼回給助理，即可精確重現姿勢並回寫 Blender 參數。格式：

```json
{
  "mode": "SquatLift",
  "timeSeconds": 2.0,
  "tweaks": {
    "trunkDeg": 5, "curveDeg": 3, "pelvisDeg": 0, "neckDeg": 0,
    "hipCm": 0, "kneeDeg": 0, "stanceCm": 0, "elbowDeg": 0,
    "loadDistanceCm": 0, "loadHeightCm": 0
  },
  "boneOffsets": {
    "Thigh_R": {
      "eulerDeg": [20, 0, 0],
      "quaternion": [0.1736, 0, 0, 0.9848]
    }
  }
}
```

`mode` 為目前內建模式，`timeSeconds` 為動作時間，`tweaks` 為十二支滑桿值，
`boneOffsets` 為點選旋轉的每骨骼偏移（歐拉角＋四元數）。

## 6. 自訂動作編輯器（純手工，不透過助理）

「自訂動作編輯器」面板可摺疊，iPad 觸控目標 44px 以上。

### 6.1 逐步微調工作流

1. 輸入**動作名稱**，選**道具**（無／箱子／壺鈴／椅子）與道具位置偏移
   （左右／前後／高度 cm）。
2. 先用十二支滑桿＋點選旋轉擺**起始姿勢**，按「記錄此姿勢」；
   再擺**結束姿勢**記錄（預設關鍵點在 0／2.5／5 秒）。
3. 按「播放自訂動作」直接看補間。
4. 在不對勁的時間**暫停**，按「**在此時間插入關鍵點**」——系統以目前
   補間姿勢建立新關鍵點並自動選中進入編輯。更直接：在補間預覽中拉
   滑桿或拖旋轉環，會自動在目前時間插入關鍵點。
5. 調整角度**即時寫回**該關鍵點，補間預覽立即更新，不用手動重播。
6. 繼續播放檢查，重複插入微調。
7. **時間調整**：拖曳時間軸圓點或輸入秒數（自動排序、最小間隔
   0.05 秒不重疊）；改總時長時關鍵點時間等比例縮放。
8. 關鍵點可新增／刪除／複製；點關鍵點回到該姿勢繼續微調。

### 6.2 道具與握持附著（重物跟手）

道具為箱子／壺鈴時可設定**握持**：未握持（放地面／固定位置）、
附著左手、附著右手、附著雙手中心（抱箱，中心跟隨、朝向取平均）。
附著後道具位置與旋轉跟隨手骨骼，調整手臂姿勢時重物永遠在手上。

- 握持偏移可微調：左右／上下／前後 cm＋XYZ 旋轉。
- 「以目前位置握持」以目前道具位置反算偏移，附著瞬間不跳動。
- **握持狀態逐關鍵點記錄**，補間在關鍵點瞬間切換：例如起始未握持
  （壺鈴放地面）→中間改附著右手（拾取）→結束維持握持。
- 內建五組不用 attach：手目標與道具軌跡由同一組 Blender 參數同步
  計算（參數化同步），效果相同。

### 6.3 存檔、匯出、分享

- 「儲存動作」存入此瀏覽器 **localStorage**（鍵 `spineCustomActionsV1`），
  自訂動作出現在動作清單可切換；可編輯／刪除（內建五組不可刪）。
- 「匯出 JSON」下載檔案；「匯入 JSON」讀回；「分享連結」產生
  `?custom=` 網址（太長時提示改用檔案）。
- 要讓所有人打開頁面就看到你的動作，把 JSON 放進 repo 的
  `custom-motions/`，見第 7.1 節。

限制：補間為直線插值（滑桿線性、骨骼四元數 slerp），動作較機械，
可用多加關鍵點改善；FK 擺姿勢腳掌接觸需自己對齊；道具只能選現有三種。

## 7. 未來新動作如何加入原檔案

兩條路：(a) 純手工編輯器 JSON，不碰程式；(b) 參數化內建動作，
改建置腳本重跑。先試 (a)，定版要進內建清單再走 (b)。

### 7.1 路徑 A：自訂動作 JSON 貼到哪裡

編輯器「匯出 JSON」得到的檔案，三種用法：

1. **貼回給助理**：把 JSON 內容貼在對話裡，助理可重現、檢查或轉成
   內建參數化動作（路徑 B）。
2. **放進 repo 讓所有人可用**（推薦定版方式）：
   - 檔案放 `custom-motions/` 目錄，例如 `custom-motions/farmer-carry.json`
   - 在 `custom-motions/index.json` 清單加檔名：
     ```json
     ["farmer-carry.json"]
     ```
   - commit＋push 後，頁面開啟時自動載入清單中的每個 JSON，
     通過驗證（有名稱、至少兩個已記錄關鍵姿勢）就出現在動作清單。
     同 `id` 時 repo 版覆蓋瀏覽器 localStorage 版。
3. **分享連結**：`?custom=` 參數開啟即載入該動作，適合臨時傳閱。

自訂動作 JSON 欄位（編輯器匯出格式，勿手改骨骼數據）：

```json
{
  "id": "custom-xxxxxx",
  "name": "農夫走路",
  "prop": "kettlebell",
  "keyframes": [
    { "time": 0, "pose": { "baseMode": "SquatLift", "baseTime": 0,
        "tweaks": { "...": "十二支滑桿值" },
        "boneOffsets": { "Thigh_R": [0, 0, 0, 1] },
        "bones": { "Pelvis": { "q": [0,0,0,1], "p": [0,0,0] } },
        "prop": "kettlebell",
        "propOffset": { "x": 0, "y": 0, "z": 0 },
        "attach": { "mode": "none",
                    "offset": { "x": 0, "y": -18, "z": 0 },
                    "rotation": { "x": 0, "y": 0, "z": 0 } },
        "propTransform": { "p": [0,0,0], "q": [0,0,0,1], "s": [1,1,1] } } },
    { "time": 5, "pose": { "...": "結束姿勢" } }
  ]
}
```

- `id`：唯一識別（編輯器自動產生）；`name`：顯示名稱；
  `prop`：`none`／`box`／`kettlebell`／`chair`。
- `keyframes[].time`：秒；`pose.bones`：每骨骼完整姿勢（四元數＋位置），
  補間的依據；`pose.tweaks`／`boneOffsets`：該關鍵點的滑桿與旋轉偏移，
  回到關鍵點微調時還原；`pose.attach.mode`：`none`／`left`／`right`／
  `both`，逐關鍵點切換拾取瞬間；`pose.propAdjust`：三道具位置／縮放／
  旋轉調整，逐關鍵點補間；`pose.meshTransforms`：橈骨／手掌旋前網格
  變換（舊檔無此欄位時回到中立）。

### 7.2 路徑 B：參數化內建動作（改原檔案）

1. 在 `scripts/build_realistic_v2.py` 的 `MODES` 字典加一組參數：
   `load`（box／kettlebell／chair）、`hip0/hip1`（髖部前後 y、高度 z，
   單位公尺）、`trunk0/trunk1`（軀幹前傾角）、`curve0/curve1`（脊椎
   彎曲量）、`neck0/neck1`、`load_y0/load_y1`（負重前後位置）、
   `pronation_deg`（+旋前／-旋後，橈骨＋手掌繞尺骨軸、尺骨不動，左右鏡像）；
   特殊動作再加專屬欄位（參考 `GolfersLift` 的 `hand_mode`、
   `support_side`、`chair_pos` 等）。
2. 若姿勢型態超出既有參數（單腿、側彎、扶椅等），在同檔
   `pose_points(char, mode_name, raw_t)` 加分支：回傳每骨骼起訖點、
   道具位置、紅棒錨點。手腳用兩段式 IK 解析解，腳掌固定、
   手對準把手。
3. 重跑建置（需 `source/bodyparts3d/` 壓縮檔）：
   ```bash
   ~/workspace/blender/blender --background --python \
     ~/workspace/blender/spine-lifting-3d/scripts/build_realistic_v2.py
   ```
   產出更新 `.blend`、`exports/spine_lifting_3d.glb`、
   `exports/motion_params.json` 與驗證渲染圖。
   只改動作不重建模型時，可開既有 `.blend` 重烘 action 後跑
   `scripts/export_glb.py` 匯出。
4. `index.html` 加模式按鈕（`#modes` 區）、`modeInfo` 說明、
   `propModes` 道具顯隱對應。
5. 驗證檢查表：
   - [ ] `scripts/validate_spine_lifting_3d.py` 通過，GLB 動畫數正確
   - [ ] 起始／中段／結束渲染放大檢查：肩關節不脫位、L5 貼薦骨、
         腕部連續、手指不穿物體
   - [ ] 骨骼頂點進入物體檢查歸零（物體大用相撲式：腿張開、手在腿內側）
   - [ ] 握持：掌心對準把手、旋前／旋後正確、重物與手相連
   - [ ] 紅棒：直棒不彎不入體，中立貼枕骨／胸椎／薦骨
   - [ ] Headless Chrome 截圖確認新模式載入與道具顯隱
6. 同步 repo（`index.html`、`exports/`、`scripts/`、文件）commit＋push，
   Pages 自動更新。

## 8. 影片錄製（互動程式逐格擷取）

姿勢先確認再錄。方法不是即時螢幕錄影，而是**逐格擷取**：
時間逐格推進、每格拍一張，永遠不掉格，畫面與互動程式完全一致。

### 8.1 原理與 clean 模式

- 網址加 `clean=1` 隱藏所有 UI（面板、標題、狀態列），只留 3D 畫面：
  `index.html?mode=SquatLift&view=side&t=0&playing=0&clean=1`
- 頁面提供 `window.__recordSetTime(seconds)`：暫停並把動畫精確設到
  該秒後重繪一格；`window.__recordReady` 表示模型載入完成。
- 錄製腳本逐格呼叫 `__recordSetTime(frame / fps)`，以 DevTools
  Protocol 截 PNG，最後 ffmpeg 合成 MP4。

### 8.2 錄製腳本

```bash
cd ~/workspace/blender/spine-lifting-3d
# 五組全錄（預設 1280x720、24fps、5 秒、側面，輸出 videos/）
node scripts/record_videos.mjs
# 只錄兩組、45 度、1080p
node scripts/record_videos.mjs --modes SquatLift,GolfersLift \
  --view perspective --width 1920 --height 1080 --out videos
```

參數：`--modes`（逗號分隔）、`--view side|front|perspective|top`、
`--fps`、`--duration`（秒）、`--width`／`--height`、`--out`、
`--chrome`（指定 Chrome 路徑）、`--keep-frames`（保留 PNG 序列）。
需求：Node.js、Chrome／Chromium、ffmpeg。腳本自己起本機 HTTP 伺服器
與無頭 Chrome，不需先開伺服器。輸出檔名如 `SquatLift_side.mp4`。

手動合成 PNG 序列的 ffmpeg 指令（腳本內部即此指令）：

```bash
ffmpeg -y -framerate 24 -i frame_%04d.png \
  -c:v libx264 -pix_fmt yuv420p -crf 18 output.mp4
```

### 8.3 規格建議與速度

- 教學播放：1280×720、24 fps、5 秒足夠；要投影放大用 1920×1080。
- 本機無 GPU 時 Chrome 用 SwiftShader 軟體渲染，實測 1280×720
  約數秒一格，五組全錄約數十分鐘；有 GPU 的機器快很多。
  先用 `--duration 0.5` 試錄確認構圖再全錄。
- 與即時錄影（MediaRecorder）差別：逐格擷取時間精確、不掉格、
  可超取樣；即時錄影快但可能掉格與時間漂移。
- 與 Blender Cycles 差別：互動版光影較平面但與課堂畫面一致、
  不占算圖工人；Cycles 有柔和陰影與材質質感，適合定版宣傳片。

## 9. 教學原則（不可違反）

- **紅色中立棒**：一根直棒，不可彎曲、不可進入身體。下端貼薦椎
  最後點，繞薦骨接觸點旋轉至與最凸棘突相切；中立時同時貼枕骨、
  胸椎、薦骨；彎腰時改貼下胸椎甚至腰椎凸點，頭與棒的間隙即偏離
  中立程度。用途是指示中立，不是脊椎形狀。
- **握持旋前／旋後**：重物在手時手掌與前臂旋轉要正確才抓得住。
  搬箱與錯誤彎腰手掌朝內如硬舉（旋前 65°，橈骨跨過尺骨前方）；壺鈴掌心朝後
  握把手、掌心對準把手中心；坐姿起身掌心朝大腿；高爾夫式支撐腳
  同側手撿壺鈴、另一手掌心平貼椅面。重物必須與手相連，不可懸空
  或小指勾著。
- **防穿模**：骨頭不可進入物體。物體過大用相撲式——腿張開、
  手在腿內側；膝外開避箱；椅子與後腿軌跡錯開。新增動作逐格檢查。
- **關節完整**：肱骨頭坐回關節盂、L5 貼薦骨、腕骨接前臂，
  起始／中段／結束都要檢查。
- **肌肉層已刪除**：不要加回（`BUILD_MUSCLES = False`），避免形狀與
  附著點誤會；骨骼＋神經層已足夠教學。
- **姿勢先確認才錄影片**；渲染／錄製前先給側面圖確認。

## 10. 授權與已知限制

- 骨骼網格：**BodyParts3D**，© The Database Center for Life Science，
  CC BY 4.0（https://dbarchive.biosciencedbc.jp/en/bodyparts3d/lic.html），
  使用須標示來源，詳見 `ATTRIBUTION.md`。脊髓與神經根為教學示意管線，
  不是 BodyParts3D 網格。Three.js 為 MIT。
- BodyVista 已評估不採用：程式碼 MIT，但主模型 Z-Anatomy 標示
  CC-BY-SA＋NC exceptions／research only，公開散布不乾淨。
- 已知限制：手指為直骨骼，握持是掌心對準＋手指貼近示意，非真正包覆；
  骨骼剛性跟隨骨段，無軟組織變形；自訂補間為直線插值；
  微調滑桿的髖高／負重偏移屬示意，手與腳不自動跟隨；
  教學模型，不是醫療或臨床解剖模型，角度與姿勢為教學簡化。
