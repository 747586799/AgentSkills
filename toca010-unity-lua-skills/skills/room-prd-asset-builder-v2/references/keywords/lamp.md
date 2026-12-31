# 关键词规则卡：lamp（灯光：家具灯 / 手持物品灯具）

- 规则 id：`lamp`
- 触发来源：`notes`（PRD「程序Notes」灯光描述）、`click`（打开/关闭灯具）、`name`（【开箱前打开】/【开箱后默认打开】等）
- 产物摘要：`LightFeature`、`btn1`/`open`/`flame`、亮灯图、燃烧/熄灭粒子、plan 的 `light`/`brightness`/`lighting`/`initiallyLitAfterUnbox`/`lightOnParticle`/`lightOffParticle`；大箱 `FurnitureBoxFeature.initiallyLitFurnitureIds`
- 房间隔离：`LightFeature` 必须用本房间 `Assets/Level{N}/Script/Features/LightFeature.cs`（`Level{N}.Features`），不得引用别的房间；缺文件时生成器告警并跳过补结构。

## 触发与 plan 字段

- `notes` 出现灯光描述（如 `常规光：5`、`弱光：2.5`、`亮度：5`、`亮度：暖光灯、常规光5`）时，`plan_assets.py` 自动标记 `light=true`、`lightNote` 原文，但 `brightness` 默认留空（`null`），**由模型侧根据 PRD 判断并填写**：
  - 弱光：2.5 等值 → `brightness = 1`
  - 常规光：5、亮度 5 等值 → `brightness = 2`
  - 高于 5（`> 5`）→ `brightness = 3`
  - （脚本不再自动推断档位；`brightness` 必须为 int `1`/`2`/`3`。只在名称/美术里提到「暖光灯」而无强度的，不当作灯光强度处理。）
- `lighting`（对应 `isLighting` 默认点亮）**由模型在生成计划时读 PRD 判断并填写**（生成器/脚本不做文本关键词识别）：
  - 仅当该行为「固定家具」且 PRD 名称/单击交互效果/程序Notes 明确写了「初始打开」「【开箱前打开】」「默认打开/默认开启」等初始点亮描述时才填 `true`；
  - 其余（所有非固定家具、手持灯具、【开箱后默认打开】、无初始点亮描述的灯具）一律填 `false`。
- `initiallyLitAfterUnbox`：仅当该行为大箱内家具且 PRD 名称/说明明确标注【开箱后默认打开】时填 `true`，其余一律 `false`；生成器只读该字段自动写入对应大箱 `FurnitureBoxFeature.initiallyLitFurnitureIds`（不做关键词推断），预制件本身保持默认关闭。
- `lightOnParticle` / `lightOffParticle`：只在 `light=true` 且 `click` 含打开/关闭灯具时由模型读取 `particle1`/`particle2` 填写：从「火焰燃烧_蜡烛 ITEM_Candle」这类描述中提取 `ITEM_xxx` 名称分别填入（如 44_40 填 `ITEM_Candle` / `ITEM_CandleGoOut`）；其余保持空串。
- `lightArtName`：家具灯亮灯图贴图名。用户或美术明确指定了非默认 `{编号}_1` 的亮灯图时由模型填写（如 46_1021 正常图 `1021.png`/亮灯图 `1021_2.png` 填 `1021_2`）；为空时按默认约定取 `{编号}_1`，仍找不到才用 `icon` 贴图占位。同编号变体（`{房间}_{编号}_1`）按同样规则单独补一行计划：`id`/`artName` 用变体的正常图，`lightArtName` 用变体的亮灯图（如 46_1021_1 正常 `1021_1.png`、亮灯 `1021_3.png`）。
- `keepOffIcon`：家具灯是否保留 `icon` 常显（默认 `false`）。当亮灯图只是局部叠加（如灯罩/光晕）而非整张替换熄灯图时填 `true`：`EnsureLamp` 会把 `LightFeature.offIcon` 置空，并在 `lighting=true` 默认点亮时也保持 `icon` 的 `alpha=1`，运行时点击开关同样不会隐藏 `icon`。

## 家具灯（`kind=furniture` 且 `light=true`）

基准结构：`Assets/Level{N}/Furniture/{N}_7.prefab`。

| 节点 / 组件 | 要求 |
|---|---|
| 根节点 | `RectTransform + Image(透明、raycast) + UGUIDrag + DragFurniture{N} + LightFeature` |
| `outline` | `Image + MyOutline`，材质 `MainApp/Comm/Matrial/outline.mat`，默认隐藏 |
| `icon` | 熄灯图，关灯时 `alpha=1` |
| `btn1` | 透明 `Image + Button + ClickButton(index=预制件名)` |
| `btn1/open` | 亮灯图（`lightArtName` 优先，否则 `{编号}_1`，再否则用 `icon` 占位），`sizeDelta` 按亮灯图贴图尺寸、居中占位，默认隐藏（仅 plan 的 `lighting=true` 时默认激活） |
| `LightFeature` | `toggleButton=btn1`、`onVisual=btn1/open`、`offIcon=icon`（`keepOffIcon=true` 时置空），音效前缀用默认值 |

- 生成器按类型从零构建灯具基线（已含 `icon`/`outline`），`EnsureLamp` 会按需补齐 `btn1`/`open` 与 `LightFeature`（亮灯图优先取 `lightArtName`，未填则取 `{编号}_1`，找不到先用 icon 同款图占位，等美术替换；`open` 尺寸同步设为亮灯图贴图尺寸），并把 `ClickButton.index` 自动写成新预制件名；`icon`/`btn1`/`open` 统一使用根节点同 Layer（5），`open.raycastTarget=false`。
- 非灯具不会添加灯具结构：若存在旧 `LightFeature` 与 `btn1/open` 亮灯图会被清理。
- 默认打开：只有 plan 的 `lighting=true`（必须由模型按上文判定）才设置 `open` 默认激活 + `icon` 透明（`keepOffIcon=true` 时保持 `icon` `alpha=1` 且 `offIcon=null`） + `isLight=1/isLighting=1`；其余灯具预制件默认 `open` 隐藏 + `icon` 正常显示 + `isLight=1/isLighting=0`。生成器 `EnsureLamp` 会同步写入 `DragFurniture.isLighting` 并清空 `data.status.statuses`。
- 要“进房就亮”还需在 `furnituredata.json`/`itemdata.json` 写 `statuses[0]="1"`；从箱子里出来才亮（【开箱后默认打开】）则保持预制件默认关闭（`open` 隐藏、`icon` alpha=1、`DragFurniture.isLighting=0`、`data.status.statuses=[]`），由生成器 `UpdateBigBoxInitiallyLitFurniture` 按 plan 的 `initiallyLitAfterUnbox=true` 自动写入对应箱体 `FurnitureBoxFeature.initiallyLitFurnitureIds`，出箱后写入状态点亮。
- **【开箱后默认打开】灯具必须靠箱体 `initiallyLitFurnitureIds` 点亮，禁止用预制件默认 `open` 激活冒充**：生成器 `UpdateBigBoxInitiallyLitFurniture` 会遍历 `plan.boxes.big` 与行内 `box` 指向的大箱预制件，自动清理箱体内残留的别房间 ID（如 `35_1009`/`35_1023`）并按 plan 的 `initiallyLitAfterUnbox` 增删本房间家具名（例：`44_big_3` → `44_101`，`44_big_2` → `44_28`；旧 plan 缺该字段时保留既有本房间配置并仅清理别房间 ID）；非默认打开的灯具（如 `44_83` 灯带）预制件同样必须默认关闭，且不写入该列表。若预制件默认 `open` 激活，大箱内容物实例化时 `NewUIController.SetItemLightMat` 会给图片挂上灯光材质，而无存档时 `FurnitureBoxFeature.ApplyInitialLightingState` 因 ID 未配置提前返回、`LightFeature` 不会执行 `ApplyState` 的 `SetItemLightMat(transform, false)`，导致出箱亮灯图偏暗，必须点击关闭再打开才恢复正常亮度。

## 手持物品灯具（`kind=item` 且 `light=true`）

适用于手持灯具/蜡烛（如 44_40 蜡烛2、44_44 小台灯2，参考 `Assets/Level44/Item/44_26.prefab`）。生成器从零基线补齐 `LightFeature` + `btn1` + `btn1/open`，再执行以下自动替换（`EnsureItemLamp`）：

| 项 | 要求 |
|---|---|
| 亮灯图 `btn1/open` | 扫描本房间 `{编号}_1..8.png`，取**面积最大**的贴图作为亮灯图，写入 `open` 的 `Image` 并把 `open` 的 `sizeDelta` 设为贴图尺寸（如 40→`40_2.png` 240×240、44→`44_1.png` 486×482、26→`26_2.png` 240×240）；`anchoredPosition` 为占位值（新建 `open` 居中 0），美术再微调 |
| 火焰层 `open/flame` | 当存在**宽高都小于 icon 一半**的 `{编号}_k.png` 时自动在 `open` 下建 `flame`（Image + CanvasRenderer，`raycastTarget=false`，`sizeDelta` 为该贴图尺寸，`anchoredPosition=(0,-2)`，默认激活；父节点 `open` 关闭时随之隐藏）；如 40→`40_1.png` 13×20、26→`26_1.png` 10×17；无小图则不建 |
| 燃烧粒子 `open/{ITEM_xxx}` | 读 `lightOnParticle`（如 `ITEM_Candle`），从 `Assets/MainApp/Effect/ParticlePrefab` 公共层实例化到 `open` 下（同样**优先带 `UIParticle` 组件的版本**，无 UI 版才回退 `Prefabs`，如 `ITEM_Candle` 无 UI 版），`(0,22)`、100×100，跟随亮灯显隐 |
| 熄灭粒子 `{ITEM_xxx}` | 读 `lightOffParticle`（如 `ITEM_CandleGoOut`），优先从 `UIPrefabs`/带 `UIParticle` 组件版本实例化到根节点下，`(0,62)`、100×100，并回填 `LightFeature.turnOffParticleRoot`，供关灯时 `LightFeature` 播放 |
| `LightFeature` | 确保 `toggleButton=btn1.Button`、`onVisual=btn1/open`；`turnOffParticleRoot` 指向熄灭粒子；`LightFeature` 缺失时自动补挂 |

- 参考 44_26：`flame` 与 `ITEM_Candle` 挂在 `open` 下，`open` 关闭时火焰图与燃烧粒子一起隐藏；`ITEM_CandleGoOut` 挂根节点并由 `LightFeature` 在关灯时触发。
- 从零构建基线会创建 `icon`；`EnsureItemLamp` 自动创建缺失的 `btn1`/`open`。找不到亮灯图或粒子预制体时只告警，不破坏已有结构。
- 自动写入的 `open`/`flame`/粒子位置尺寸为占位值，需按美术微调；`offIcon`、`onGlow` 等既有字段保留原配置不覆盖。
- 手持物品灯具（`EnsureItemLamp`）也统一强制 `open` 默认关闭、`icon` alpha=1 并清空物品 `data.status.statuses`。
- 亮灯图不得沿用旧示例图（如 `25_1.png`）等其他物品图。

## 人工补齐

- 亮灯图/火焰层/燃烧与熄灭粒子的 `anchoredPosition`、尺寸按美术微调。
- 大箱 `FurnitureBoxFeature.initiallyLitFurnitureIds` 核对（生成器按 `initiallyLitAfterUnbox` 写入并清理残留别房间 ID；旧 plan 缺字段时改用新 plan 或补字段后重跑）。
- 本房间 `LightFeature.cs` 副本。
- 进房就亮需在数据 json 写 `statuses[0]="1"`（按需人工执行）。

## 组合与冲突

- `notes` 有灯光强度但 `click` 无打开/关闭描述：仍按灯具结构/字段处理；`lightOnParticle`/`lightOffParticle` 保持空串。
- `click` 的「单击可打开/关闭XX」若对象是灯具，本卡优先，不要归到 `click-toggle-effect`。
- 与柜门/抽屉开合同时存在：`FrameOpenCloseFeature.statusIndex` 从 `statuses[1]` 起，避开 `statuses[0]` 灯光位。
- 与 `audio` 的 `statuses` 默认开启冲突时按 PRD 语义确认存档位。

## 验收点

- [ ] `matchedRules` 含 `lamp`；`light=true`、`brightness`/`lightNote` 正确；`lighting` 仅固定家具且 PRD 明确初始点亮才为 `true`；`initiallyLitAfterUnbox` 仅大箱家具且【开箱后默认打开】为 `true`。
- [ ] 家具灯：根有 `LightFeature`、`btn1`/`open`，`icon` 为熄灯图；默认关闭（除 `lighting=true`）。
- [ ] 手持灯具：`open` 亮灯图不是旧示例图残留，`flame`/粒子已按 `{编号}_k.png` 与 lightOn/OffParticle 生成。
- [ ] 出箱默认点亮通过 `initiallyLitFurnitureIds` 实现，预制件保持默认关闭。
- [ ] 本房间 `LightFeature.cs` 存在；无跨房间引用。
- [ ] 亮灯图/粒子位置、箱体列表已核对并列人工项。
