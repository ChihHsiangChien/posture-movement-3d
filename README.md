# 搬重物姿勢 3D 互動模擬器

**線上互動**：https://chihhsiangchien.github.io/spine-lifting-3d/

六組動作：深蹲搬箱、硬舉、錯誤彎腰、坐姿起身、過頭舉箱、單手提桶。拖曳旋轉、雙指／滾輪縮放、點選脊椎逐節高亮、肌肉／神經層開關、動作微調滑桿與參數匯出。

這是 2021 年四支 2D 骨骼搬重物動畫的 Blender 3D 重製版（擬真 v2）。

骨骼與肌肉使用 BodyParts3D 真實解剖網格（© The Database Center for Life Science，CC BY 4.0，詳見 `ATTRIBUTION.md`），在 Blender 逐節綁定；保留原片的紅色脊椎中立線、髖部發力箭頭、黃色箱子與藍色壺鈴。

紅色中立線定義：不是身體內的連線，而是體表後側三點折線——顱骨最後點（枕骨最凸）→ 胸椎最後點（約 T6–T8 棘突最凸）→ 薦椎最後點（薦骨後側最凸）。三個錨點隨頭部／胸椎／骨盆姿勢移動，折線貼在身體後方外側；錯誤彎腰時折線在胸椎點形成明顯折角，與彎曲的脊椎對照。Blender 內為 `Skeleton_NeutralLine`（枕骨→胸椎）與 `Skeleton_NeutralLine_B`（胸椎→薦骨）兩段。

手部朝向依握持方式調整前臂旋前／旋後（`forearm_twist` 參數，右手有號角度、左手鏡像）：搬箱 0° 中立位掌心朝內貼箱側；硬舉／單手提桶前臂 -65°／手 -75° 旋前掌心朝後握壺鈴把手；過頭舉箱前臂 +65°／手 +90° 旋後掌心朝上托箱底；坐姿起身前臂 -40°／手 -70° 掌心朝大腿，站起後回到中立。

評估過 BodyVista：程式碼 MIT，但主模型為 Z-Anatomy 且標示 NC exceptions／research only，公開散布授權不乾淨，故改用 BodyParts3D 官方網格。

## 交付檔案

- Blender 主檔（.blend）與渲染影片存於 Google Drive（連結見下方），不進 repo。
- `exports/spine_lifting_3d.glb`：主角色、肌肉／神經層與動作的 GLB 匯出。
- `exports/motion_params.json`：Blender 與 Three.js 共用的動作參數。
- `index.html`：Three.js 課堂互動版，含六組動作切換、旋轉／縮放、側面／正面／45 度／俯視、逐節脊椎高亮、肌肉與神經層開關，以及「動作微調」滑桿（軀幹前傾／脊椎彎曲／髖部高度／負重距離偏移）與參數 JSON 匯出。
- `renders/`：側面、正面、45 度與正誤對照預覽圖。
- `scripts/build_realistic_v2.py`：擬真版完整建模、綁定、動作、渲染與匯出腳本（需另行下載 BodyParts3D 官方壓縮檔）。
- `scripts/build_spine_lifting_3d.py`：v1 程序化版腳本，v2 共用其動作／場景／匯出函式。
- `ATTRIBUTION.md`：模型來源與授權標示。
- `scripts/validate_spine_lifting_3d.py`：重新開啟 `.blend` 並匯入 GLB 的驗證腳本。
- `scripts/export_glb.py`：從既有 `.blend` 重新匯出 GLB（處理隱藏圖層與場景根節點）。

## 場景

### SpineLifting_Main

單一骨骼角色，含六組動作。每組 121 格、24 fps（約 5 秒）：第 1–97 格動作進行，第 97–121 格停留。

- `SquatLift`：深蹲搬箱，髖膝同步伸展，脊椎接近紅色中立線。
- `Deadlift`：硬舉／髖鉸鏈，髖部後移較多、膝彎較少，負重為壺鈴。
- `WrongLift`：錯誤彎腰，脊椎逐節彎曲並明顯偏離紅色中立線。
- `SitToStand`：坐姿起身，坐在椅面（椅子道具只在此模式顯示）、軀幹前傾後站直，手輕扶大腿。
- `OverheadLift`：過頭舉箱，箱子從腰高舉到頭頂上方，脊椎中立，手臂伸直托箱底。
- `OneHandCarry`：單手提桶，右手單側提壺鈴，髖鉸鏈加側彎拿取，站起後軀幹輕微向左代償，交錯站姿。

Blender 內切換動作時，骨架與負重／紅線／箭頭各有同名開頭的 Action，例如 `SquatLift_Skeleton_Armature`、`SquatLift_Skeleton_LoadBox`。選取骨架後在 Action Editor 切換骨架 Action；若要同步切換負重顯示，也切換箱子、壺鈴、紅線與箭頭的同組 Action。

相機：

- `Main_Camera_Side`：側面教學視角。
- `Main_Camera_Front`：正面視角。
- `Main_Camera_Perspective`：45 度透視視角。

### SpineLifting_Compare

左右並排的正確深蹲與錯誤彎腰角色，停在動作中段，方便截圖或課堂對照。相機為 `Compare_Camera_CompareSide` 與 `Compare_Camera_ComparePerspective`。

## 骨架與模型

- 脊椎 24 節：L5–L1、T12–T1、C7–C1，每節都是 BodyParts3D 真實椎骨網格，另有椎間盤網格。
- 另含骨盆、薦骨、12 對肋骨、胸骨、鎖骨、肩胛骨、頭骨（含下頜）、四肢、手掌／手指與腳掌／腳趾骨。
- 肌肉層：臀肌、股四頭肌、腿後肌群、小腿、三角肌、肱二頭／三頭肌、斜方肌、胸大肌、腹外斜肌、豎脊肌群（longissimus／iliocostalis／spinalis／semispinalis，依脊椎節段切片跟隨彎曲）等真實肌肉網格。
- 神經層：脊髓與神經根為教學示意管線，逐節跟隨脊椎。
- 動作以逐格 FK 關鍵格烘焙，方便 GLB 匯出與網頁播放；不是即時 IK 控制器。肌肉為剛性跟隨所屬骨段，跨關節肌肉在極端角度會有輕微脫離，屬教學取捨。
- 教學模型，不是醫療或臨床解剖模型。

## 重跑方式

```bash
~/workspace/blender/blender --background --python ~/workspace/blender/spine-lifting-3d/scripts/build_realistic_v2.py
```

驗證：

```bash
~/workspace/blender/blender --background ~/workspace/blender/spine-lifting-3d/spine_lifting_3d.blend --python ~/workspace/blender/spine-lifting-3d/scripts/validate_spine_lifting_3d.py
```

## Three.js 互動版

在專案資料夾啟動本機伺服器後開啟 `index.html`：

```bash
cd ~/workspace/blender/spine-lifting-3d
python3 -m http.server 8000
```

瀏覽器開啟 `http://localhost:8000/`。Three.js 已放在本資料夾 `vendor/`，模型與動作參數也使用本資料夾的 GLB／JSON，可離線使用；不要直接以 `file://` 開啟，瀏覽器會阻擋 GLB 載入。

網址參數可直接指定狀態，例如 `?mode=OneHandCarry&t=2&playing=0&view=front`，微調值也可帶入：`&trunk=5&curve=3&hip=2&load=5`。

### 動作微調與參數回報

「動作微調」滑桿在動畫播放後即時疊加偏移（預設 0＝原動作）：軀幹前傾與脊椎彎曲平均／加權分配到 24 節脊椎骨骼，髖部高度平移骨盆，負重距離平移箱子／壺鈴（手不會跟著移動，屬示意）。調好後按「匯出參數」，頁面會產生含模式、時間與微調值的 JSON 並嘗試複製到剪貼簿；把 JSON 貼回給助理，即可精確重現該姿勢並回寫 Blender 參數。

## 下一步可擴充

- 抱箱上階梯、推車／拉車、抱物轉身。
- 手機低頭、久坐駝背、骨盆前後傾、脊椎側彎。
- 肌肉層、神經根與椎間盤受壓示意。

## 影片與主檔

渲染影片與 Blender 主檔：<!-- DRIVE_LINK -->
