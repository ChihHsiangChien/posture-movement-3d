# 搬重物姿勢 Blender 真 3D 重製

這是 2021 年四支 2D 骨骼搬重物動畫的 Blender 3D 重製版（擬真 v2）。

**完整操作手冊見 [`MANUAL.md`](MANUAL.md)**：檔案地圖、姿勢調整（滑桿／點選旋轉／編輯器）、影片錄製、自訂動作 JSON 放哪裡、新動作如何加入。線上互動：https://chihhsiangchien.github.io/spine-lifting-3d/

骨骼使用 BodyParts3D 真實解剖網格（肌肉層已於 2026-12-17 依指示全部移除，保留骨骼與神經／脊髓層，避免不必要的誤會和微調）（© The Database Center for Life Science，CC BY 4.0，詳見 `ATTRIBUTION.md`），在 Blender 逐節綁定；保留原片的紅色中立棒、貼在骨盆後側的髖部發力箭頭（固定大小、錯誤彎腰時隱藏）、黃色箱子與藍色壺鈴。

紅色中立棒定義：一根直的紅色棒子，不可彎曲、不可進入身體內部，用途是指示中立。下端貼薦椎最後點，棒身繞薦骨接觸點旋轉至與最凸的棘突相切；中立姿勢時同時貼住枕骨、胸椎棘突與薦骨，彎腰時改貼下胸椎甚至腰椎的後側凸點，枕骨與棒身的間隙即偏離中立的程度。Blender 內為單一物件 `Skeleton_NeutralLine`。

手部朝向依握持方式調整前臂旋前／旋後（`pronation_deg` 參數，+旋前／-旋後，橈骨＋手掌繞尺骨長軸、尺骨不動，左右鏡像）：深蹲搬箱與錯誤彎腰手掌朝內、像硬舉一樣前臂旋前 65°（橈骨繞尺骨）握箱側把手；相撲硬舉前臂旋前 65°（橈骨繞尺骨）掌心朝後握壺鈴把手，腕部在把手中心後上方使掌心對準把手；坐姿起身前臂旋前 40° 掌心朝大腿，站起後回到中立；高爾夫式拾取支撐腳同側的右手前臂旋前 65°（橈骨繞尺骨）下伸握小壺鈴（掌心在鉸鏈底對準把手中心，拾取後壺鈴貼手上升），左手掌心平貼左前方側放椅子的椅面，椅子與後伸腿軌跡錯開不穿模。舊的程序化風格化版保存在 `archive-v1-stylized/`。

評估過 BodyVista：程式碼 MIT，但主模型為 Z-Anatomy 且標示 NC exceptions／research only，公開散布授權不乾淨，故改用 BodyParts3D 官方網格。

## 交付檔案

- `spine_lifting_3d.blend`：Blender 主檔，含主場景與正誤對照場景。
- `exports/spine_lifting_3d.glb`：主角色、神經／脊髓層與動作的 GLB 匯出（不含肌肉節點）。
- `exports/motion_params.json`：Blender 與 Three.js 共用的動作參數。
- `MANUAL.md`：完整手冊（調整、錄製、新動作加入流程）。
- `custom-motions/`：自訂動作 JSON 存放處，檔名列入 `custom-motions/index.json` 後頁面自動載入。
- `scripts/record_videos.mjs`：互動頁逐格擷取錄影片（`node scripts/record_videos.mjs`）。
- `index.html`：Three.js 課堂互動版，含五組動作切換、旋轉／縮放、側面／正面／45 度／俯視、逐節脊椎高亮、神經層開關，以及「動作微調」滑桿（分組：軀幹前傾／脊椎彎曲／骨盆傾角／頸部角度、髖部高度／膝彎曲角／站距寬度、肘彎曲角、負重距離／負重高度偏移）與參數 JSON 匯出。
- `renders/`：側面、正面、45 度與正誤對照預覽圖。
- `scripts/build_realistic_v2.py`：擬真版完整建模、綁定、動作、渲染與匯出腳本（需 `source/bodyparts3d/` 的 BodyParts3D 壓縮檔）。
- `scripts/build_spine_lifting_3d.py`：v1 程序化版腳本，v2 共用其動作／場景／匯出函式。
- `ATTRIBUTION.md`：模型來源與授權標示。
- `scripts/validate_spine_lifting_3d.py`：重新開啟 `.blend` 並匯入 GLB 的驗證腳本。
- `scripts/export_glb.py`：從既有 `.blend` 重新匯出 GLB（處理隱藏圖層與場景根節點）。

## 場景

### SpineLifting_Main

單一骨骼角色，含五組動作。每組 121 格、24 fps（約 5 秒）：第 1–97 格動作進行，第 97–121 格停留。

- `SquatLift`：深蹲搬箱，膝外開避開箱子，髖膝同步伸展，脊椎貼近紅色中立棒。
- `Deadlift`：相撲硬舉，雙腳寬站（腳掌 x ±0.28、腳尖外轉）、膝外開，雙手在兩腿內側握壺鈴（直徑約 0.20 m），骨頭不進入物體。
- `WrongLift`：錯誤彎腰，脊椎逐節彎曲，紅棒改貼腰椎／下胸椎凸點，頭部明顯離開棒身。
- `SitToStand`：坐姿起身，坐在椅面（椅子道具在此模式與高爾夫式拾取顯示）、軀幹前傾後站直，手輕扶大腿。
- `GolfersLift`：高爾夫球員式拾取（Golfer's Lift），單腿髖鉸鏈：站立開始，右腳支撐、左腿向後伸展膝微彎約 15°（軀幹前傾約 68°、髖高約 0.68 m，後伸左腳自然蹠屈約 40°腳尖指向後下方），脊椎中立貼紅棒、骨盆保持水平；左手掌心平貼左前方側放椅子（椅背朝外側）的椅面，支撐腳同側的右手下伸握取地面小壺鈴（0.72 倍縮放），掌心在鉸鏈底對準把手中心、手指包覆把手前側，拾取後壺鈴貼手上升，最後回到站立。椅子在此模式與坐姿起身顯示（位置／方向依模式），壺鈴在此模式與相撲硬舉顯示。適合拾取輕物。

Blender 內切換動作時，骨架與負重／紅棒／箭頭各有同名開頭的 Action，例如 `SquatLift_Skeleton_Armature`、`SquatLift_Skeleton_LoadBox`。選取骨架後在 Action Editor 切換骨架 Action；若要同步切換負重顯示，也切換箱子、壺鈴、紅棒與箭頭的同組 Action。

相機：

- `Main_Camera_Side`：側面教學視角。
- `Main_Camera_Front`：正面視角。
- `Main_Camera_Perspective`：45 度透視視角。

### SpineLifting_Compare

左右並排的正確深蹲與錯誤彎腰角色，停在動作中段，方便截圖或課堂對照。相機為 `Compare_Camera_CompareSide` 與 `Compare_Camera_ComparePerspective`。

## 骨架與模型

- 脊椎 24 節：L5–L1、T12–T1、C7–C1，每節都是 BodyParts3D 真實椎骨網格，另有椎間盤網格。
- 另含骨盆、薦骨、12 對肋骨、胸骨、鎖骨、肩胛骨、頭骨（含下頜）、四肢、手掌／手指與腳掌／腳趾骨。
- 肌肉層已移除（build 腳本 `BUILD_MUSCLES = False`，重建不會加回）。
- 神經層：脊髓與神經根為教學示意管線，逐節跟隨脊椎。
- 動作以逐格 FK 關鍵格烘焙，方便 GLB 匯出與網頁播放；不是即時 IK 控制器。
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

網址參數可直接指定狀態，例如 `?mode=GolfersLift&t=2&playing=0&view=side`，微調值也可帶入：`&trunk=5&curve=3&pelvis=5&neck=5&hip=2&knee=5&stance=3&elbow=10&load=5&loadHeight=5`。

### 動作微調與參數回報

「動作微調」滑桿分軀幹／下肢／上肢／負重四組，在動畫播放後即時疊加絕對偏移（預設 0＝原動作；每格先還原上一格偏移再套用絕對值，暫停／拖曳／切換模式／歸零都不累積漂移）：軀幹前傾 ±15° 與脊椎彎曲 ±10° 平均／加權分配到 24 節脊椎，骨盆傾角 ±15° 旋轉骨盆骨骼，頸部角度 ±20° 分配到頸椎與頭骨骼；髖部高度 ±8 cm 平移骨盆，膝彎曲角 ±20° 旋轉雙側小腿（高爾夫式只影響支撐的右腿），站距寬度 ±10 cm 左右平移整條腿（腳掌不離地）；肘彎曲角 ±30° 旋轉雙側前臂；負重距離 ±15 cm 與負重高度 ±15 cm 平移箱子／壺鈴／椅子（手不會跟著移動，屬示意）。調好後按「匯出參數」，頁面會產生含模式、時間、微調值與每骨骼偏移（歐拉角＋四元數）的 JSON 並嘗試複製到剪貼簿；把 JSON 貼回給助理，即可精確重現該姿勢並回寫 Blender 參數。

### 點選肢體旋轉（DesignDoll 式）

點選上臂／前臂／手、大腿／小腿／腳、頭、骨盆或任一脊椎節段，出現旋轉環（Three.js TransformControls 0.160.0，MIT，放在 `vendor/addons/controls/`），拖曳環把手以 FK 旋轉該肢體、子肢體跟隨；拖環時自動停用視角拖曳。點選肢體時動畫自動暫停，偏移保留在目前姿勢上，與滑桿偏移並存且不累積。軸向與角度限制：膝／肘僅彎曲軸（偏移 -30°～+120°／+130°，避免反折）、髖／肩三軸、脊椎逐節 ±15°、頭／骨盆三軸。面板顯示選中肢體中文名與目前偏移角度；「左右鏡像」把偏移鏡像到對側肢體，「回復原姿勢」清除骨骼偏移與滑桿。網址參數可程式化選取測試：`&select=Thigh_R&boneRotate=20&export=1`。

### 自訂動作編輯器

不用助理也能純手工自訂動作，支援逐步微調工作流：「自訂動作編輯器」面板（可摺疊）輸入動作名稱、選道具（無／箱子／壺鈴／椅子），先用十二支微調滑桿＋點選肢體旋轉記錄起始與結束姿勢，按「播放自訂動作」直接看補間；在任意時間暫停，按「在此時間插入關鍵點」，系統以目前補間姿勢建立新關鍵點並自動選中進入編輯，之後用滑桿／旋轉環調整角度，調整即時寫回該關鍵點、補間預覽立即更新（在補間預覽中直接拉滑桿或拖旋轉環，也會自動在目前時間插入關鍵點）。關鍵點時間可拖曳時間軸圓點或輸入秒數調整（自動排序、強制最小間隔不重疊），總時長可改（關鍵點時間等比例縮放）。也可新增／刪除／複製關鍵點、調整道具位置偏移（左右／前後／高度 cm）。

重物跟手（握持 attach）：道具為箱子／壺鈴時可設定握持——附著左手、右手或雙手中心（抱箱），附著後道具位置與旋轉跟隨手骨骼，調整手臂姿勢時重物永遠在手上；握持偏移（左右／上下／前後 cm 與 XYZ 旋轉）可微調，「以目前位置握持」以目前道具位置反算偏移、附著不跳動。握持狀態逐關鍵點記錄，補間在關鍵點瞬間切換：例如起始未握持（壺鈴放地面）、中間改附著右手（拾取）、結束維持握持。內建五組動作的重物跟手做法不同：手目標位置與道具軌跡由同一組 Blender 動作參數同步計算（參數化同步），所以手與重物一起移動，不需 attach。

按「儲存動作」保存在此瀏覽器（localStorage），自訂動作會出現在動作清單中可切換播放；點關鍵點回到該姿勢繼續微調，或刪除自訂動作（內建五組不可刪）。「匯出 JSON」下載檔案、「匯入 JSON」讀回、「分享連結」產生帶 `?custom=` 參數的網址（太長時會提示改用檔案）。限制：補間為直線插值、動作較機械；FK 擺姿勢時腳掌接觸需自己對齊（握持附著可保證重物不離手）；道具只能選現有的箱子／壺鈴／椅子。

## 下一步可擴充

- 抱箱上階梯、推車／拉車、抱物轉身。
- 手機低頭、久坐駝背、骨盆前後傾、脊椎側彎。
- 神經根與椎間盤受壓示意。

## 影片錄製與新動作加入（精簡版）

姿勢先確認再錄。影片用互動程式逐格擷取：`?clean=1` 隱藏 UI，
`node scripts/record_videos.mjs` 逐格推進時間截 PNG、ffmpeg 合成 MP4，
詳見 `MANUAL.md` 第 8 章。

新動作兩條路：(a) 編輯器匯出的 JSON 放 `custom-motions/` 並登記
`custom-motions/index.json`，頁面自動加入清單；(b) 改
`scripts/build_realistic_v2.py` 的 `MODES` 參數重跑建置成為內建動作。
欄位格式與驗證檢查表見 `MANUAL.md` 第 7 章。
