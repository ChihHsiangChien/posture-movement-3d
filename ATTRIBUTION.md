# 模型來源與授權

骨骼網格來自（肌肉層已於 2026-12-17 全部移除） **BodyParts3D** 4.0（PART-OF 與 IS-A 99% 減面 OBJ）：

> BodyParts3D, © The Database Center for Life Science licensed under CC Attribution 4.0 International

- 官方下載：https://dbarchive.biosciencedbc.jp/en/bodyparts3d/download.html
- 授權頁：https://dbarchive.biosciencedbc.jp/en/bodyparts3d/lic.html

本專案的修改：挑選骨骼部件、座標轉換、減面、逐節剛性綁定到
Blender armature、加上搬重物動作、箱子／壺鈴、紅色中立線與髖部箭頭，
再匯出 GLB 供 Three.js 課堂互動使用。脊髓與神經根為教學示意管線，
不是 BodyParts3D 網格。

評估過 [BodyVista](https://github.com/FreedomIntelligence/BodyVista)：
其程式碼為 MIT，但主模型來自 Z-Anatomy，catalog 標示
「CC-BY-SA-4.0 with per-source attribution and NC exceptions; research only」，
公開散布的授權不夠乾淨，因此改用 BodyParts3D 官方 CC BY 4.0 網格，
擬真度相同等級且只需標示來源。

## 棒球投球動作資料（OpenBiomechanics Project）

「棒球投球（OBP 試作）」模式的動作資料來自 Driveline
Baseball 的 OpenBiomechanics Project
（https://openbiomechanics.org/ ，
https://github.com/drivelineresearch/openbiomechanics ），
試驗 `session_pitch = 1031_2`（右投、90.4 mph 直球）的
處理後關節角度與 landmark 位置，經取樣與重定向到本專案
骨骼。資料授權 CC BY-NC-SA 4.0
（https://creativecommons.org/licenses/by-nc-sa/4.0/ ）：
非商業使用、標示來源、衍生作品同授權分享；教育使用
免費至 2030 年底。引用：Wasserberger KW, Brady AC,
Besky DM, Jones BR, Boddy KJ. *The OpenBiomechanics
Project: The open source initiative for anonymized,
elite-level athletic motion capture data.* (2022).

## 跑步與反向跳動作資料（Pipelines Open Dataset）

「跑步（Pipelines）」與「反向跳 CMJ（Pipelines）」模式的
動作資料來自 Pipelines Open Dataset（La Trobe University
Sports Biomechanics Laboratory），試驗 `P01_RUN_04` 與
`P01_CMJ_04` 的 modelled C3D 關節中心與關節角度，
經取樣與重定向到本專案骨骼。資料授權 CC BY 4.0
（https://creativecommons.org/licenses/by/4.0/ ）：標示
來源即可使用（含商業）。引用：Middleton, Kane;
Vickery-Howe, Danielle; Morgan, Stuart; Hall, Ashley;
Ballock, Aaron; Bayne, Helen; et al. (2026). Pipelines
Open Dataset. La Trobe. Dataset.
https://doi.org/10.26181/33383809.v2
（https://researchdata.edu.au/pipelines-open-dataset/4131947 ）

## 步行動作資料（Van Criekinge 全身步態資料集）

「步行（Van Criekinge）」模式的動作資料來自
Van Criekinge et al. 全身步態資料集，受試者
`SUBJ109` 試驗 (1) 的 C3D Plug-in Gait 標記點、
關節角度與力板步態事件，經取樣與重定向到本專案
骨骼。C3D 資料檔授權 CC0 1.0
（https://creativecommons.org/publicdomain/zero/1.0/ ）：
可自由使用，仍標示出處。資料 DOI：
https://doi.org/10.6084/m9.figshare.24192480 ；
論文：Van Criekinge T, et al. *A full-body
kinematic, kinetic and EMG dataset of 138 able-bodied
adults and 50 stroke survivors walking bare-footed at
their preferred speed.* Scientific Data (2023).
https://pmc.ncbi.nlm.nih.gov/articles/PMC10692332/
