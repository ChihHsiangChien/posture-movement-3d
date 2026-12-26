# 姿勢與動作 3D 解剖模擬器
# Posture & Movement 3D Anatomy Simulator

由 2021 年四支 2D 骨骼搬重物動畫的 Blender 3D 重製（擬真 v2）擴大而成：
搬重物五組、姿勢評估四組（科技頸／駝背／骨盆前傾／骨盆後傾，單一姿勢定格不播放、時間軸停用）、運動動作四支：棒球投球（OpenBiomechanics Project，CC BY-NC-SA 4.0 非商業教育使用）、步行（Van Criekinge 全身步態資料集，CC0）、跑步與反向跳 CMJ（Pipelines Open Dataset，La Trobe 大學，CC BY 4.0），皆為動作捕捉重定向，見 `MANUAL.md` 第 13、14、15 節，
立正歸零後可用滑桿自製姿勢（瑜伽九組已於 2026-12-22 依指示刪除，由教師自行重製；舊存檔開啟會切換到立正並保留滑桿數值），
含滑桿與點選旋轉姿勢編輯（全關節各方向、部位書籤快速跳轉、肘／膝／旋前絕對角度、點選手掌三軸、腰椎獨立分組、手指握拳程度、立正歸零）、自訂動作編輯器、腳掌／手掌貼地解算、道具貼地（未握持自動落地面、握持跟手）、避免骨頭碰撞與重心投影。壺鈴把手直立、球底貼地、無方形底座。

**完整操作手冊見 [`MANUAL.md`](MANUAL.md)**：檔案地圖、姿勢調整（滑桿／點選旋轉／編輯器）、影片錄製、自訂動作 JSON 放哪裡、新動作如何加入。線上互動：https://chihhsiangchien.github.io/posture-movement-3d/（舊 repo 名 spine-lifting-3d，repo 舊網址自動 redirect、舊 Pages 網址已失效）

骨骼使用 BodyParts3D 真實解剖網格（肌肉層已於 2026-12-17 依指示全部移除，保留骨骼與神經／脊髓層，避免不必要的誤會和微調）（© The Database Center for Life Science，CC BY 4.0，詳見 `ATTRIBUTION.md`），在 Blender 逐節綁定；保留原片的紅色中立棒、貼在骨盆後側的髖部發力箭頭（固定大小、錯誤彎腰時隱藏）、黃色箱子與藍色壺鈴。

紅色中立棒定義（2026-12-18 定案）：一根直的紅色棒子，不可彎曲、不可穿過枕骨或薦椎，用途是指示中立。棒身固定貼在胸椎後凸頂點（T6–T8 棘突後方相切），方向跟隨胸椎切線，長度固定；正確中立時兩端接近枕骨與薦椎，未中立時其中一端明顯遠離，間隙即偏離量。Blender 內為單一物件 `Skeleton_NeutralLine`，互動程式每幀依實際骨骼位置重算。

手部朝向依握持方式調整前臂旋前／旋後（`pronation_deg` 參數，+旋前／-旋後，橈骨＋手掌繞尺骨長軸、尺骨不動，左右鏡像）：深蹲搬箱與錯誤彎腰手掌朝內、像硬舉一樣前臂旋前 65°（橈骨繞尺骨）握箱側把手；相撲硬舉前臂旋前 65°（橈骨繞尺骨）掌心朝後握壺鈴把手，腕部在把手中心後上方使掌心對準把手；坐姿起身前臂旋前 40° 掌心朝大腿，站起後回到中立；高爾夫式拾取支撐腳同側的右手前臂旋前 65°（橈骨繞尺骨）下伸握小壺鈴（掌心在鉸鏈底對準把手中心，拾取後壺鈴貼手上升），左臂向外後伸作反向平衡（不用椅子，椅子只在坐姿起身顯示），後伸腿不穿地板。舊的程序化風格化版保存在 `archive-v1-stylized/`。

評估過 BodyVista：程式碼 MIT，但主模型為 Z-Anatomy 且標示 NC exceptions／research only，公開散布授權不乾淨，故改用 BodyParts3D 官方網格。

## 交付檔案

- `spine_lifting_3d.blend`：Blender 主檔，含主場景與正誤對照場景。
- `exports/spine_lifting_3d.glb`：主角色、神經／脊髓層與動作的 GLB 匯出（不含肌肉節點）。
- `exports/motion_params.json`：Blender 與 Three.js 共用的動作參數。
- `MANUAL.md`：完整手冊（調整、錄製、新動作加入流程）。
- `custom-motions/`：自訂動作 JSON 存放處，檔名列入 `custom-motions/index.json` 後頁面自動載入。
- `scripts/record_videos.mjs`：互動頁逐格擷取錄影片（`node scripts/record_videos.mjs`）。
- `index.html`：Three.js 課堂互動版，右側面板五分頁（動作／姿勢調整／自訂編輯器／道具管理／顯示設定，可收合全屏、記住分頁與摺疊）；搬重物五組＋姿勢四組＋運動動作四支（投球／步行／跑步／反向跳）切換、立正自製姿勢、旋轉／縮放、逐節脊椎高亮、神經層開關、微調滑桿（四肢左右獨立、髖膝兩種鏈形式、蹲低程度協調、腕屈伸橈尺偏）、腳掌／手掌／身體部位（膝、臀、肘、前臂、背、頭）貼地解算與接觸部位顯示、道具貼地、重心投影、參數 JSON 匯出；面板頂部檔案選單（開新檔／開啟舊檔／存檔／另存新檔／最近檔案，Ctrl+N/O/S，未儲存圓點提示），內建道具調整自動存瀏覽器並含在匯出與存檔 JSON。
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
- `WrongLift`：錯誤彎腰，脊椎逐節彎曲，紅棒固定貼胸椎後凸，枕骨與薦椎明顯離開棒身兩端。
- `SitToStand`：坐姿起身，坐在椅面（椅子道具只在此模式顯示）、軀幹前傾後站直，手掌輕扶大腿。
- `GolfersLift`：高爾夫球員式拾取（Golfer's Lift），單腿平衡髖鉸鏈、不用椅子：站立開始，右腳支撐、左腿向後伸展膝微彎約 15°與軀幹成一直線作平衡（軀幹前傾約 82°、髖高約 0.68 m，後伸左腳自然蹠屈腳尖指向後下方），脊椎中立貼紅棒、骨盆向支撐腳平移並微側傾使重心投影落在支撐腳上；左臂向外後伸反向平衡（手指張開），支撐腳同側的右手下伸握取地面小壺鈴（0.72 倍縮放），掌心在鉸鏈底對準把手中心、手指包覆把手，拾取後壺鈴貼手上升，最後回到站立。壺鈴在此模式與相撲硬舉顯示；椅子只在坐姿起身顯示。適合拾取輕物。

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

「動作微調」滑桿分軀幹／下肢／上肢／負重四組，在動畫播放後即時疊加絕對偏移（預設 0＝原動作；每格先還原上一格偏移再套用絕對值，暫停／拖曳／切換模式／歸零都不累積漂移）：軀幹前傾 ±15° 與脊椎彎曲 ±10° 平均／加權分配到 24 節脊椎，骨盆傾角 ±15° 旋轉骨盆骨骼，頸部角度 ±20° 分配到頸椎與頭骨骼；髖部高度 ±8 cm 平移骨盆；四肢滑桿左右獨立（股骨上抬髖屈曲、軀幹髖鉸鏈、髖外展/內收、膝屈曲、踝背屈/蹠屈、肩前舉、肘屈曲、前臂旋前/旋後）；髖屈曲分兩種：股骨上抬（open chain，大腿往身體）與軀幹髖鉸鏈（closed chain，身體往股骨、雙腿固定、脊椎中立、臀部自動後移，左右可不同做單側鉸鏈），預設勾選「左右同步」可一併調整、取消後獨立；髖外展/內收（站距）繞股骨頭中心旋轉，股骨頭留在髖臼內，踝補償使腳掌平貼；負重距離 ±15 cm 與負重高度 ±15 cm 平移箱子／壺鈴／椅子並以肩／肘補償使手跟隨握持；頭部前移滑桿以頸椎逐節曲度分配達成（下頸屈曲＋上頸伸展代償＋上胸椎參與，不平移頭骨，頭不離頸）；道具管理含「道具貼地」勾選（預設開，未握持道具依包圍盒自動落到地面，握持時解除跟手，關鍵點切換握持平滑銜接）。調好後按「匯出參數」，頁面會產生含模式、時間、微調值與每骨骼偏移（歐拉角＋四元數）的 JSON 並嘗試複製到剪貼簿；把 JSON 貼回給助理，即可精確重現該姿勢並回寫 Blender 參數。

### 點選肢體旋轉（DesignDoll 式）

點選上臂／前臂／手、大腿／小腿／腳、頭、骨盆或任一脊椎節段，出現旋轉環（Three.js TransformControls 0.160.0，MIT，放在 `vendor/addons/controls/`），拖曳環把手以 FK 旋轉該肢體、子肢體跟隨；拖環時自動停用視角拖曳。點選肢體時動畫自動暫停，偏移保留在目前姿勢上，與滑桿偏移並存且不累積。軸向與角度限制：點選前臂＝肘屈曲（0° 伸直～145°）＋旋前／旋後（±80°）、點選小腿＝膝屈曲（0° 伸直～140°，不過伸）、點選手掌＝腕屈伸（屈 80°／伸 70°）＋橈尺偏（橈 20°／尺 40°）＋旋前／旋後三軸（中心在橈骨遠端），拖曳寫回滑桿同步顯示；髖／肩三軸、脊椎逐節 ±15°、頭／骨盆三軸。肘／膝／旋前滑桿為絕對角度（量測值即時顯示），「姿勢調整」分頁頂部有部位書籤列快速跳轉，左上角標題 overlay 已移除。面板顯示選中肢體中文名與目前偏移角度；「左右鏡像」把偏移鏡像到對側肢體，「回復原姿勢」清除骨骼偏移與滑桿。網址參數可程式化選取測試：`&select=Thigh_R&boneRotate=20&export=1`。

### 自訂動作編輯器

不用助理也能純手工自訂動作，支援逐步微調工作流：「自訂動作編輯器」面板（可摺疊）按「新增動作」建空白起始／結束，或「複製現有動作修改」把內建／自訂動作取樣成關鍵點轉為自訂動作（原動作不改），輸入動作名稱，先用微調滑桿＋點選肢體旋轉記錄起始與結束姿勢，按「播放自訂動作」直接看補間；在任意時間暫停，按「在此時間插入關鍵點」，系統以目前補間姿勢建立新關鍵點並自動選中進入編輯，之後用滑桿／旋轉環調整角度，調整即時寫回該關鍵點、補間預覽立即更新（在補間預覽中直接拉滑桿或拖旋轉環，也會自動在目前時間插入關鍵點）。關鍵點時間可任意拖曳時間軸圓點（即時顯示秒數與補間姿勢、拖過右端延長總時長）或輸入秒數調整（最小間隔防重疊），總時長可改。也可新增／刪除／複製關鍵點；道具統一在「道具管理」區操作（唯一新增入口，內建與自訂共用）：清單列出所有道具，點清單或點 3D 道具選取（高亮＋gizmo 移動／旋轉／縮放，與滑桿同步），可新增／改名／複製／隱藏／刪除（內建道具隱藏可回復），逐關鍵點顯示與握持記錄；內建動作新增道具後可「存為自訂副本」保存。

重物跟手（握持 attach）：道具為箱子／壺鈴時可設定握持——附著左手、右手或雙手中心（抱箱），附著後道具位置與旋轉跟隨手骨骼，調整手臂姿勢時重物永遠在手上；握持偏移（左右／上下／前後 cm 與 XYZ 旋轉）可微調，「以目前位置握持」以目前道具位置反算偏移、附著不跳動。握持狀態逐關鍵點記錄，補間在關鍵點瞬間切換：例如起始未握持（壺鈴放地面）、中間改附著右手（拾取）、結束維持握持。內建五組動作的重物跟手做法不同：手目標位置與道具軌跡由同一組 Blender 動作參數同步計算（參數化同步），所以手與重物一起移動，不需 attach。

按「儲存動作」保存在此瀏覽器（localStorage），自訂動作會出現在動作清單中可切換播放；點關鍵點回到該姿勢繼續微調，或刪除自訂動作（內建五組不可刪）。「匯出 JSON」下載檔案、「匯入 JSON」讀回、「分享連結」產生帶 `?custom=` 參數的網址（太長時會提示改用檔案）。限制：補間為直線插值、動作較機械；FK 擺姿勢時腳掌接觸需自己對齊（握持附著可保證重物不離手）；道具類型為箱子／壺鈴／椅子，可多個並存。

## 下一步可擴充

- 抱箱上階梯、推車／拉車、抱物轉身。
- 手機低頭、久坐駝背、骨盆前後傾、脊椎側彎。
- 神經根與椎間盤受壓示意。

## 影片錄製與新動作加入（精簡版）

姿勢先確認再錄。影片用互動程式逐格擷取：`?clean=1` 隱藏 UI，
`node scripts/record_videos.mjs` 逐格推進時間截 PNG、ffmpeg 合成 MP4，
詳見 `MANUAL.md` 第 8 章。

已錄影片：[棒球投球（OBP 試作）多角度慢動作 15 秒](https://drive.google.com/file/d/134ZsoN-rjYmU3h2cLWKqKFdgUQ5-l4C4/view?usp=drivesdk)
（2026-12-26，側面、事件字幕，資料 OpenBiomechanics Project
CC BY-NC-SA 4.0；重錄：`node scripts/record_pitch.mjs`）；
[跑步（Pipelines）慢動作 10 秒](https://drive.google.com/file/d/1D5aYoel9LbT0lrp9OoyTXRJLk9UbjwuG/view?usp=drivesdk)、
[反向跳 CMJ（Pipelines）慢動作 10 秒](https://drive.google.com/file/d/1gFDrUDzd7JHJ0RiaUKIY7OvClb0YEseK/view?usp=drivesdk)
（2026-12-26，側面＋正面重播、事件字幕，資料 Pipelines Open Dataset
CC BY 4.0；重錄：`node scripts/record_run_jump.mjs --mode Running`／
`--mode CounterMovementJump`）；
[步行（Van Criekinge）慢動作 10 秒](https://drive.google.com/file/d/1tktB7uUrAlLJYZbAEO2AhXHD3x_7mKbr/view?usp=drivesdk)
（2026-12-26，側面兩週期＋正面重播、雙支撐／單支撐事件字幕，資料
Van Criekinge 全身步態資料集 CC0；重錄：
`node scripts/record_run_jump.mjs --mode Walking`）。

新動作兩條路：(a) 編輯器匯出的 JSON 放 `custom-motions/` 並登記
`custom-motions/index.json`，頁面自動加入清單；(b) 改
`scripts/build_realistic_v2.py` 的 `MODES` 參數重跑建置成為內建動作。
欄位格式與驗證檢查表見 `MANUAL.md` 第 7 章。
