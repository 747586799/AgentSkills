---
name: room-prd-asset-builder
description: 按房间 PRD 批量生成家具与物品预制件、核对入箱落位并产出缺失清单。当用户要求按 PRD 建房、批量生成预制件、或核对某房间家具物品是否齐全时使用。默认只读，只有用户明确要求创建/修改/删除预制件时才写资产。不用于单个 Feature 的交互逻辑开发。
---

# 房间 PRD 资产构建

把一份 PRD sheet 变成可执行的资产计划，并驱动 Unity 生成预制件。全程以“名字”为契约：`{房间}_{PRD编号}` 同时是预制件名、AB 内资源名、箱内占位节点名。

## 默认只读（硬约束，优先级最高）

除非用户**明确**要求写操作，否则不得新增、修改、删除、重命名任何预制件/场景对象/配置：

- 允许（只读）：抽取 PRD、跑 `plan_assets.py` 体检、读预制件与场景、给缺失清单和建议。
- 视为「明确要求」：出现“生成 / 创建 / 新建 / 修改 / 删掉 / 重新生成 / 补 collider / 配置 XX 字段”等动词，或直接点名编号范围（如“生成 id 1-10 的物品”）。
- 不视为明确要求：只是给 PRD、只说“看看 / 核对 / 检查 / 差哪些 / 规划一下”。
- **补结构也算修改预制件**：只读模式下即使发现 PRD 要求而预制件缺少 `sitroom`、`collider`、`btn1`、`btnOpen`/`btnClose`+`CabinetFeature`（柜门/抽屉开合）、Feature 等结构，也只能写进待补清单，不得直接加节点/组件、改 Layer、尺寸或字段值。要动预制件必须用户明确点名（例如“给 44_20 补 sitroom”）。
- 写操作只做被点名的范围内对象；范围外的一律不动（不顺手改模板、不批量重打 AB、不清理“多余”文件）。
- **目标预制件已存在时一律跳过生成**：不删除、不覆盖、不改名、不改字段。只有用户明确说“重新生成 / 覆盖 / 删除重建”时才允许替换，并且先列出受影响文件清单再执行。

## 前置信息

向用户确认（缺失才问）：

1. PRD 文件路径（xlsx，工作表名默认 `PRD`）
2. 房间号，例如 `35`
3. 美术资源目录（贴图文件名以 PRD 编号开头，没有就先只生成空壳预制件）

## 流程

### 1. 抽取 PRD

```bash
python3 .trae/skills/room-prd-asset-builder/scripts/prd_extract.py <prd.xlsx> -o /tmp/prd<房间>.json
```

输出统一字段（`id/name/area/attr/count/inFurnitureBox/inItemBox/place/flip/canHand/click/commonRule/...`）。
编号会去掉 `.0`，名称中的换行会被压成空格。
`click` 是 PRD「单击交互效果」原文，模型判断柜门/抽屉是否需要开合结构（见第 3 步「柜门 / 抽屉开合」）时以此列文本为准，不看名称猜。

### 2. 生成计划与体检

```bash
python3 .trae/skills/room-prd-asset-builder/scripts/plan_assets.py \
  --prd /tmp/prd<房间>.json --room <房间> --assets Assets --out /tmp/plan<房间>.json
```

执行时先看脚本输出，再读 `plan.json`。每行关键字段：

| 字段 | 含义 |
|---|---|
| `kind` | `furniture` / `item`，由「道具属性」判定 |
| `placement` | `roomData`（写 furnituredata）/`bigBox`/`smallBox`/`spawnOnly` |
| `type` | `Floor/Wall/Top/Carpet`，来自「放置位置」 |
| `isFixed` | 「道具属性=固定家具」 |
| `prefabName` | `{房间}_{编号}`；穿戴/资源名前缀类（`creationMode=smallBoxResource`）为 PRD 原始资源名（`glass_` 归一为 `glasses_`） |
| `creationMode` | 创建模式：`prefab`（默认，克隆模板生成本房间预制件）/ `smallBoxResource`（PRD 编号为非数字前缀的资源名，如 `clothes_`、`cloth_`、`glasses_`、`hat_`、`outfit_` 等：不建预制件、不选模板，后续只在小箱 `pos` 添加同名空占位节点，运行时由 `yifu` 模板生成 `DragCloth`） |
| `template` | 同房间同类、优先同放置位置的现有预制件 |
| `light` / `lighting` | 「程序Notes」含灯光描述时 `light` 为 `true`（对应 `isLight`）；`lighting`（对应 `isLighting`）**由模型在生成计划时按 PRD 判断填写**（脚本不做文本关键词识别）：仅当该行为固定家具且 PRD「名称/单击交互效果/程序Notes」明确写了「初始打开」「【开箱前打开】」「默认打开/默认开启」等初始点亮描述时才填 `true`，其余（所有非固定家具、手持灯具、【开箱后默认打开】、无初始点亮描述的灯具）一律 `false`；生成器只读该字段 |
| `initiallyLitAfterUnbox` | **由模型读 PRD 后填写**：仅当该行为大箱内家具且 PRD 名称/说明明确标注【开箱后默认打开】时填 `true`，其余一律 `false`；生成器只读该字段自动写入对应大箱 `FurnitureBoxFeature.initiallyLitFurnitureIds`（不做关键词推断），预制件本身保持默认关闭 |
| `brightness` | 灯光档位 1/2/3，来自 Notes 关键字（`lightNote` 保留原文） |
| `drink` | 「程序_通用规则」含 `通用_喝` 时为 `true`，生成器补 drink 饮用区与饮品 Feature（见「可饮用物品」一节） |
| `drinkKind` | **可饮用物品的分类，由生成计划时的模型按名称/说明填写**：`cup`（可接水/互倒的杯子）/ `bottle`（一次性饮料）/ `infinite`（无限续杯）/ 空串（生成器按模板已有 `water`/`receiveWater` 推断） |
| `drinkType` | **液体类型，由模型填写**：`normal`（普通）/ `hot`（热饮）/ `soda`（汽水）/ 空串（不改模板的液体类型；模板缺省为 `normal`） |
| `drinkColor` | **倒出颜色，由模型填写**：`#RRGGBB`；空串表示沿用 `DrinkFeature` 原有的根图取色规则 |
| `dragEffect` | PRD「拖拽交互效果」原文，模型据此判断是否需要「手持后播放一次性动作」或「手持自动打开」 |
| `click` | PRD「单击交互效果」原文，模型据此判断 `openClose` 与 `screenCycle` |
| `handOpen` | **由模型读 `dragEffect` 后填写**：`true` 时生成器补 `icon_1`/`icon_2` 展开外观（`{编号}_1.png`）并挂本房间 `HandPaperVisualFeature`（拖到 NPC 手上自动打开） |
| `screenCycle` | **由模型读 `click` 后填写**：`true` 时生成器补透明 `btn1`、`screens`/`screen0..N` 并挂本房间 `ScreenCycleFeature`（单击开机/切换屏幕/关机） |
| `dragParticle` | **由模型先读 `dragEffect`、再读 `particle1/particle2/particle3` 后填写**：仅当 `dragEffect` 含「拖拽时，触发粒子效果」类描述时，才从粒子列提取形如 `ITEM_DragPillow` 的粒子预制体名；若某列是非 `ITEM_xxx` 的 NPC 表现项（如 `通用_染发` 行的 `particle1 = NPC_HairColor`），跳过它继续从后续列提取物品料流粒子（如 `ITEM_Cream`/`ITEM_SerumDrips`）；无该拖拽描述时保持空串。生成器对非空值补拖拽粒子子节点并挂本房间 `DragEffectFeature` |
| `dragParticleSound` | 拖拽循环音效名，PRD 明确要求时填写；默认空串；`通用_染发` 行留空时生成器默认 `object_oil_pour_loop` |
| `hairDyeColor` | **由模型读 `commonRule` 后填写**：`通用_染发` 行按美术主色/PRD 说明填 `#RRGGBB` 染发色（如 44_88 `#40C0D0`）；空串时保留料流粒子默认颜色。生成器 `EnsureHairDye` 把它写入嵌套粒子 `InitialModule.startColor.maxColor/minColor` |
| `lipColor` | **由模型读 `dragEffect` 后填写**：出现「拖拽到npc脸上可以涂口红」等嘴唇变色描述时填 `#RRGGBB` 唇色（如 44_162 填 `#F35A96`）；空串不挂 `LipColorFeature`。生成器 `EnsureLipstick` 挂本房间 `LipColorFeature` 并写唇色，同时把 `DragItem.canDrink` 置 0 |
| `artName` | **由模型判断复用美术时填写**：PRD `artNote=复用` 且房间内没有 `{编号}.png`、只有可复用贴图（如 44_162 口红复用 `Texture/room4/2122.png`）时填实际贴图名（如 `2122`）；空串按 `{编号}.png` 查找。生成器 `ApplyArt` 优先用它取根/`icon` 贴图 |
| `lightOnParticle` | **由模型在 `light=true` 且 `click` 为打开/关闭灯具时，读 `particle1` 后填写**：提取形如 `ITEM_Candle` 的燃烧粒子预制体名；无则空串 |
| `lightOffParticle` | **同上，读 `particle2` 后填写**：提取形如 `ITEM_CandleGoOut` 的熄灭粒子预制体名；无则空串 |
| `clickUnwrapItemId` | **由模型读 `click` 后填写**：出现「单击可拆袋掉落袋中物品（新物品生成），无法复原」类描述时，**必须先向用户询问产出物品的 PRD id，用户未指出不得猜测**；确认后填 PRD id（如 `127`） |
| `clickUnwrapParticle` | 可选：拆袋粒子资源名，读 `particle1` 提取 `ITEM_xxx`；无则空串 |
| `clickSpawnItemId` | **由模型读 `click` 后填写**：出现「单击生成奶油」「单击可生成新物品【抽纸】」类描述时，**必须先向用户询问产出物品的 PRD id，用户未指出不得猜测**；确认后填 PRD id（如 `126`、`123`） |
| `clickParticle` | **由模型读 `click` 后填写**：出现「单击可打开/关闭XX」且 `particle1..3` 有 `ITEM_xxx` 粒子预制体名时，填该粒子名（如 44_147 吹风机填 `ITEM_Dryer`）；`dragEffect` 无拖拽粒子描述时不要填到 `dragParticle` |
| `clickParticleSound` | 单击打开时持续播放的循环音效名（如 `object_hair_dryer_loop`），PRD 明确要求时填写；默认空串 |
| `holdWorkout` | **由模型读 `dragEffect` 后填写**：`true` 时生成器给物品挂 `DumbbellWorkoutFeature`（手持后播一次动作再恢复普通手持） |
| `workoutAnimIndex` | 手持动作的 Body 动画索引，默认 `22`（人形 `22juyalin`，注意 `animationNames` 含 0 号空位） |
| `workoutPlayCount` | 动作播放回合数，默认 `1`；PRD 写「持续两个回合」等时改对应值 |
| `keepWorldRotation` | 播放期间是否保持物品世界角度不随手部旋转，默认 `true` |
| `direct` | **拖拽朝向变化，由生成计划时的模型判断后填写**：`1`（原图朝右）/ `-1`（原图朝左）/ `0`（无朝向变化，默认）；生成器只读该字段，写入 `DragItem.direct` |
| `stack` | 「程序_通用规则」含 `通用_堆叠` 时为 `true`，生成一个 `collider_1` 台面 |
| `specialRule` | 「程序_特殊规则」原文；`特殊_垃圾桶/马桶` 需模型转写为 `specialArea`；`特殊_堆叠_盘子` 由生成器 `EnsurePlateStack` 直接读取并补盘子叠放结构 |
| `specialArea` | **投放区节点名，由生成计划时的模型判断后填写**：`trashroom`（垃圾桶）/ `toiletroom`（马桶）/ 空串（不需要）；生成器只读这个字段，不再按名称推断 |
| `sitType` | **可坐家具的入座类型，由生成计划时的模型判断后填写**：`stool`（凳/椅/长凳/坐墩）/ `toilet`（马桶）/ `sofa`（沙发）/ 空串（不需要 `sitroom`）；生成器只读这个字段 |
| `commonRule` | 「程序_通用规则」原文，生成器据此判定 `通用_收纳` → `isContainer=1`（完整判断规则见后文「是否建 collider、用容器还是吸附」一节） |
| `placementAllowedNames` | **由模型读 PRD「程序Notes」后填写**：接收方只能收纳指定物品时（如「只能收纳96-牙刷」「仅可放杂志和报纸」），填允许的物品预制件名，多个用逗号分隔（如 44_97 填 `44_96`）；空串不限制。生成器在接收方 `collider`/`collider_1` 挂 `PlacementTargetFilter.allowedNames` |
| `placementExcludedNames` | 可选：接收方禁止放入的物品预制件名，多个逗号分隔；空串不限制。生成器写入 `PlacementTargetFilter.excludedNames` |
| `longItemContainer` | **由模型判断后填写**：容器需要按细长物容器处理（细长物放入后保持竖直，如 44_97 牙刷杯）时填 `true`；生成器给 `collider`/`collider_1` 挂 `LongItemPlacement.LongItemContainer=1` |
| `keepLongItemVertical` | 配合 `longItemContainer`，需要指定物品保持竖直时填 `true`；生成器写 `LongItemPlacement.IsKeepVerticalItem=1` |
| `issues` | 缺失、未入箱、数量不足、内嵌生成、小箱资源名等 |

`specialArea` 与 `sitType` 必须由模型在生成计划时补：前者只在 `specialRule` 含整条 `特殊_垃圾桶/马桶` 的行按**道具名称**判断——含「马桶」写 `toiletroom`，其余写 `trashroom`；后者只在可坐家具（凳/椅/长凳/沙发/坐墩/马桶）行按名称写 `stool`/`toilet`/`sofa`。两者其余行一律留空，漏填时生成器不会建对应节点。`plan_assets.py` 只输出空串占位，不做推断。

`placementAllowedNames` / `placementExcludedNames` 同样由模型按 PRD「程序Notes」填写：出现「只能收纳96-牙刷」「仅可放杂志和报纸」等接收方限定时，把允许的物品预制件名逗号分隔写入 `placementAllowedNames`（如 44_97 填 `44_96`）；需要排除某些物品时写 `placementExcludedNames`；其余行留空。`longItemContainer` / `keepLongItemVertical` 只在容器需要按细长物容器收纳并保持竖直时由模型置 `true`（如 44_97 牙刷杯收纳 44_96 牙刷；一般敞口水桶等普通容器保持 `false`）。

`drinkKind` / `drinkType` / `drinkColor` 同样由模型在生成计划时补，且只在 `drink=true` 的行填写：

- `drinkKind`：名称/说明是杯子（杯、马克杯、纸杯、咖啡杯等，能接水或互相倒水）→ `cup`；一次性瓶/罐装饮料 → `bottle`；可无限次饮用、倒出（如饮料机出杯、续杯）→ `infinite`。留空时生成器按克隆模板是否已有 `water` / `receiveWater` 节点推断。
- `drinkType`：名称/说明含热饮（热咖啡、热茶、热水）→ `hot`；含汽水/气泡饮料 → `soda`；其余 → `normal` 或留空。
- `drinkColor`：能明确液体颜色（如橙汁、可乐、牛奶）时写 `#RRGGBB`；不确定就留空，生成后按美术再调。
- 可饮用行做模板选择时，`plan_assets.py` 会优先挑同房间**同样可饮用**的模板；房间内没有可饮用模板时会在 `issues` 里提示，生成器仍会补 drink 区与 `DrinkFeature`。此时建议在计划里明确填 `drinkKind=cup`，让生成器补 `receiveWater` 与 `WaterCupFeature`；`water` 图形始终需要人工补。

`holdWorkout` 只在 `dragEffect`（或 `npcAnim`）出现这类描述时由模型置 `true`：**「拖动到模特手持后触发 XX 动作，动作持续 N 个回合后恢复普通手持状态」**。填写规则：

- 触发动作是举哑铃且 PRD 未给其他动画 → `workoutAnimIndex` 留默认 `22`；PRD 明确是别的动作时，按 `animationNames` 索引填写（`22 = 22juyalin`，`23 = 23manpao`）。
- PRD 写「持续一个回合」→ `workoutPlayCount = 1`；写两个回合 → `2`，以此类推。
- PRD 要求物品在动作期间保持水平/朝向不变 → `keepWorldRotation = true`（默认）；要求跟手旋转 → `false`。
- 其余行 `holdWorkout` 保持 `false`，生成器不会加任何手持动作组件。

`direct` 由模型读 `commonRule`（如 `通用_朝向变化`）和道具说明后填写，生成器不再按字符串推断：需要拖拽朝向变化时填 `1`（美术原图朝右）或 `-1`（美术原图朝左，如镜面/单向造型）；普通物品保持 `0`。不确定朝向时先填 `1`，生成后按美术资源确认。

`hairDyeColor` 只在 `commonRule` 含 `通用_染发` 时填写：按物品美术主色/液体颜色填 `#RRGGBB`（Alpha 恒为 1；min 色由生成器按 0.68 倍计算），也可以留空沿用料流粒子默认颜色。它同时作为 NPC 头发染色和料流粒子颜色来源（`HairDyeFeature` 运行时读粒子 `main.startColor.colorMax`）。

`lipColor` 只在 `dragEffect` 出现「拖拽到npc脸上可以涂口红」等嘴唇变色描述时填写：按口红美术主色填 `#RRGGBB`（Alpha 恒为 1），如 44_162 口红填 `#F35A96`；其余行留空，生成器不会挂嘴唇变色组件。

`artName` 只在 PRD `artNote=复用` 且房间内没有 `{编号}.png` 时填写：填房间 `Texture` 下可复用的贴图名（不带扩展名，如 44_162 复用 `2122.png` 填 `2122`）；空串时按 `{编号}.png` 查找。

`handOpen` 只在 `dragEffect` 出现 **「拖拽到npc手上自动打开」** 时由模型置 `true`，其余行保持 `false`；生成器据此补展开外观并挂 `HandPaperVisualFeature`（见「手持自动打开」一节）。

`screenCycle` 只在 `click` 出现 **「单击开机/切换屏幕/关机」** 时由模型置 `true`，其余行保持 `false`；生成器据此补 `btn1`、`screens` 与 `ScreenCycleFeature`（见「屏幕循环切换」一节）。

`clickParticle` / `clickParticleSound` 只在 `click` 含 **「单击可打开/关闭XX」** 这类开关描述、且 `particle1..3` 给出 `ITEM_xxx` 粒子预制体名时由模型填写（如 44_147 吹风机：`click=单击可打开/关闭吹风机`、`particle1=吹风机 ITEM_Dryer`、循环音 `object_hair_dryer_loop`）；其余行保持空串。生成器据此补 `btn1`、粒子子节点并挂 `ClickToggleEffectFeature`（见「单击开关粒子与循环音效」一节），不要误填到拖拽用的 `dragParticle`。

`dragParticle` 由模型按两步填写：**先看 `dragEffect`（PRD「拖拽交互效果」）**，只有出现类似 **「拖拽时，触发粒子效果」** 的描述时，才去读 `particle1`/`particle2`/`particle3`，从中提取 **`ITEM_xxx`** 形式的粒子预制体名填入（如「拖动枕头 ITEM_DragPillow」→ `ITEM_DragPillow`，44_36/37 填 `ITEM_DragPillow`）；`通用_染发` 行的 `particle1` 常是 NPC 换色表现 `NPC_HairColor`，不是物品粒子，必须跳过它继续从后续列提取料流粒子（如 44_88~93/95 取 `particle2` 的 `ITEM_Cream`，44_94 取 `particle1` 的 `ITEM_SerumDrips`）；`dragEffect` 没有拖拽粒子描述时，即使粒子列有其他内容也保持空串，不生成拖拽粒子。生成器据此补拖拽粒子子节点并挂 `DragEffectFeature`（见「拖拽触发粒子」一节）。

`lightOnParticle` / `lightOffParticle` 只在 `light=true` 且 `click` 含打开/关闭灯具时由模型读取 `particle1` / `particle2` 填写：从「火焰燃烧_蜡烛 ITEM_Candle」这类描述中提取 `ITEM_xxx` 名称分别填入（如 44_40 填 `ITEM_Candle` / `ITEM_CandleGoOut`）；其余行保持空串。生成器据此给物品灯具自动挂燃烧/熄灭粒子（见「手持物品灯具」一节）。

`clickUnwrapItemId` 与 `clickSpawnItemId` 的产出物品 id **必须由用户明确指出**：`click` 出现「单击可拆袋掉落袋中物品（新物品生成），无法复原」或「单击生成奶油」「单击可生成新物品【抽纸】」等类似描述时，若用户没有给出产出物品的 PRD 编号，**必须先使用 AskUserQuestion/对话向用户询问，不得按名称猜测、不得留空直接生成**；得到确认后分别写入两个字段（拆袋的 `clickUnwrapParticle` 可另读 `particle1` 的 `ITEM_xxx`）。生成器只读这两个字段，空串时只告警提示先询问用户。

脚本能识别的“不用建预制件”情形，不要当缺失处理：

- 小箱资源名物品（`creationMode=smallBoxResource`，PRD 编号为非数字前缀的 `clothes_*`/`cloth_*`/`glasses_*`/`hat_*`/`outfit_*` 等）：不建预制件、不选模板，后续在小箱 `pos` 写同名空占位节点，运行时用衣服模板 `yifu` 自动生成
- 被别的预制件内嵌或作为 `rawId` 等字段引用（如包装→内容物）
- PRD 数量为 0 的运行期生成物（抽纸、出货商品等）

### 小箱资源名物品（`creationMode=smallBoxResource`：不建预制件，只入小箱 pos）

当 PRD 的**物品**编号不是数字开头（例如 `clothes_206`、`cloth_xxx`、`glass_24`/`glasses_24`、`hand_3`、`outfit_xxx`、`colorcloth_xxx`、`babyclothes_xxx`、`hat_xxx` 等）时，`plan_assets.py` 会判定 `creationMode = "smallBoxResource"`：

- `prefabName` 保留 PRD 原始资源名（`glass_` 归一为 `glasses_`），**不找模板、不生成预制件、不写入 `level{房间}_items.unity3d`**；生成器 `RoomPrdPrefabGenerator.Generate` 对 `prefabName` 不以 `{房间}_` 开头的行会自动跳过。
- **后续入箱**：在 PRD 指定的 `{房间}_small_*` 小箱预制件的 `pos` 下添加同名空占位节点（节点名与 `prefabName` 完全一致，数量 = PRD `expectedCount`；节点只需要 RectTransform 的位置/缩放/旋转，不要放预制件实例，`pos` 下不是实例）。
- **运行时机制**：`NewUIController.InitBox` 遍历小箱 `pos` 的子节点，按节点名从 `level{房间}_items.unity3d` 加载预制件；加载不到时回退实例化场景 `UIController.yifu`（`Assets/MainApp/UI/Animation/toolcloth.prefab`），按 `{type}_{index}` 拆分节点名设置 `DragCloth.type/index`、`data.isCloth=true`、`isFolder=true`，挂到箱子的 `container` 下。贴图由 `MainApp` 对应穿戴目录加载（如 `clothes/suspended/{index}.png` 与 `clothes/folder/{index}.png`，`glass_` 会归一到 `glasses` 资源前缀）。
- **小箱排版注意**：折叠态衣物尺寸明显小于普通占位物品，`pos` 节点必须让物品露出 `btn1` 按钮顶边并放在 `pos` 末尾（或避免被后置兄弟物品盖住），否则点击会命中 `btn1` 或上层物品，表现为拖不出来（可参考 `GameObject/Tools/一键整理箱子内物品` 的露出口径与 `Level8SceneBuilder.ConfigureSmallBoxLayout`）。
- 若该行 `placement != smallBox`，`plan_assets.py` 会在 `issues` 中提示不支持：大箱与房间数据不会按 `yifu` 模板自动生成这类物品。

### 3. 在 Unity 里生成预制件（写操作，仅明确要求时执行）

打开 `Tools/房间生成/按 PRD 计划生成预制件`（`Assets/Editor/RoomPrdPrefabGenerator.cs`），把 `plan.json` 拖到字段上执行。

它做的事：克隆同房间模板 → 解包成独立预制件 → 改名 `{房间}_{编号}` → 写入 `data.name`/`type`/`isFixed`/`canHand`/音效/灯光 → 按 `drink` 裁剪模板的 `drink` 饮用区（非 `通用_喝` 的物品删掉 drink 节点与模板继承的 `DrinkFeature`/`WaterCupFeature`；`通用_喝` 的物品按下文「可饮用物品」补 drink 判定区、`DrinkFeature`，`drinkKind=cup` 时再补 `receiveWater` 与 `WaterCupFeature`；`holdWorkout=true` 时挂本房间 `DumbbellWorkoutFeature` 并回填动作参数；`handOpen=true` 时补 `icon_1`/`icon_2` 展开外观并挂本房间 `HandPaperVisualFeature`；`screenCycle=true` 时补透明 `btn1` + `screens`/`screen0..N` 并挂本房间 `ScreenCycleFeature`；`dragParticle` 非空时补粒子子节点并挂本房间 `DragEffectFeature`（`commonRule` 含 `通用_染发` 时再由 `EnsureHairDye` 配置倾倒角度、料流粒子几何、`hairDyeArea`、本房间 `HairDyeFeature`、`hairDyeColor` 粒子染色与 `{编号}_1.png` 两态 `DragVisualFeature`，见下文「通用_染发 / 洗护品染发」；`lipColor` 非空时由 `EnsureLipstick` 挂本房间 `LipColorFeature` 并写入唇色，见下文「嘴唇变色 / 涂口红」）；所有物品根节点自动挂本房间 `PlacementFilterFeature`，plan 配了 `placementAllowedNames`/`placementExcludedNames` 时在 `collider`（回退 `collider_1`）挂本房间 `PlacementTargetFilter`，配了 `longItemContainer`/`keepLongItemVertical` 时在 `collider`（回退 `collider_1`）挂公共层 `LongItemPlacement`（见「物品白名单放置限制 / 细长物容器」）；`commonRule` 含 `通用_素材变化01_拖拽` 或 `通用_素材变化02_拖拽+放置位置` 时挂本房间 `DragVisualFeature` 并回填 `targetImage`/`restingSprite`/`draggingSprite`；`clickUnwrapItemId` 非空时补 `btn1` 并挂本房间 `UnwrapFeature`；`clickSpawnItemId` 非空时补 `btn1` 并挂本房间 `ClickSpawnFeature`） → 有同名贴图（`{编号}.png`）时把根 `Image`/`icon`/`outline` 全换成该贴图并按贴图尺寸改根节点与 `BoxCollider2D` → 删掉模板 `collider_*`（家具连 `hookup` 挂点也删）、`通用_堆叠` 时建默认 `collider_1`（含 `通用_收纳` 时 `isContainer=1`；物品同样适用）、物品仅含 `通用_收纳_敞口/封口` 不堆叠时建默认 `collider` 容器（`isContainer=1`） → 灯具补 `LightFeature`+`btn1`/`open`（物品灯具还会按 `{编号}_k.png` 更新亮灯图/火焰层，并按 `lightOnParticle`/`lightOffParticle` 挂燃烧/熄灭粒子） → `flip=Y` 补 `btnFlip`（默认 `active=false`；`flip=N` 删掉模板继承的） → 可坐家具补 `sitroom`、`特殊_垃圾桶/马桶` 补 `trashroom`/`toiletroom` → 名称含「书」的物品重建书籍结构（`close`/`open` + `collider`/`size` + `BookFeature`，`triggerRange` 自动按高×宽） → `通用_旋转角度03_细长类` 的物品补 `LongItemFeature` + `HandHoldInfoFeature`（按 root 宽高判断横/纵向美术并回填角度） → `特殊_堆叠_盘子` 的物品补 `collider` 叠放区与 `stackMutexGroup=plate`（见下文「特殊_堆叠_盘子」） → `通用_吃`/`通用_食物堆叠` 的物品补 `FoodComponent` + `Raw`/`Cooked`/`additive`/`foodCollider`（见下文「通用_食物堆叠 / 通用_吃（食物）」） → 按根节点最终挂载的组件写物品 `UGUIDrag.triggerType`（普通物品 `Point`；食物/饮品根尺寸 `Range`；书籍/细长物 `(高,宽)` 对调 `Range`，见下文「物品 triggerType 规则」） → 移除模板里的其他房间脚本 → 保存并打 `level<房间>_items.unity3d` 标签。没有贴图的再人工补美术。

饮品相关 Feature 必须在 `Assets/Level{N}/Script/Features` 里有本房间副本：`DrinkFeature`、`FeatureUtility`（含 `LiquidType`）、`WaterCupFeature`、`WaterDispenserFeature`、`CoffeeMachineFeature`。缺 `DrinkFeature` 时生成器只告警不挂组件；缺 `WaterCupFeature` 时只跳过杯子结构，不影响 `DrinkFeature`。

家具的额外处理：

- `UGUIDrag` 固定：`triggerType = Range`、`triggerPos = 根节点 RectTransform`、`triggerRange = 根节点尺寸 × UGUIDrag.UILossyScale`（等价于检视面板的 **Load Rect Transform** 按钮）、`rayCastMask = ColiiderLayer(7)`、`sendHoverEvent = 1`。漏掉 `triggerPos`/`rayCastMask`/`sendHoverEvent` 会让 `GetRangeColliders()` 返回空数组，家具拖拽时没有悬浮和可放置判定。
- 是否建 collider、用「容器」还是「吸附」，由 PRD「程序_通用规则」+ `Collider2DTool` 语义共同判断：
  - **先判定 `isContainer`**（优先级高于 `isAdsorption`，两个都勾时按容器处理）：
    - **勾 1 ＝ 收纳格**：物品被塞进内部、成为该 collider 的子节点，水平夹在开口宽度内、按层高自底向上堆叠，并且**即使没勾 `checkWidth` 也强制做开口尺寸校验**；容器不参与自定义落位角度换算，也不进「可变高度吸附预览」。抽屉/柜子内部、箱体内部、书与书之间的归属格都属于这种。
    - **勾 0 ＝ 摆放面**：物品落在它的上表面（层板、桌面、台面、沙发扶手、床面），通常配 `isAdsorption=1`。
    - 判断依据：`通用_收纳_敞口` / `通用_收纳_封口` → 勾 1；只有 `通用_堆叠`、或美术说明是「摆在台面/层板上」→ 勾 0。
    - 抽屉/柜门（`EnsureCabinetOpenClose` 生成的 `storage/collider`）固定 `isContainer=1` + `isPutIn=1`；同件家具里，柜内的收纳格勾 1，柜门外的可摆放面勾 0。
    - 勾 1 后物品父节点会变成该 collider，`CabinetFeature` 收起 `storage` 时物品才会跟着一起缩放/隐藏；勾 0 的台面与此无关。
  - 含 `通用_堆叠` 或需要承托物品 → **必须建 collider**，`colLayer` 固定 `4`；
  - collider 的**个数/位置**由美术说明决定（层数、格位、样式、出货口、开口尺寸），生成器只按 `stack` 建一个默认 `collider_1`（=root 尺寸、`isAdsorption=1`，`isContainer` 按「程序_通用规则」是否含 `通用_收纳` 取 1/0），其余人工补；
  - `size` 子节点挂在 collider 下且可选：宽=开口宽度（通常略大于 collider 宽），高 `0` 表示只限宽，`100`/`248.45` 表示层板层高/柜内深度；不加视为不限宽；容器（勾 1）的宽度直接决定物品能被夹住的范围，必须配准；
  - 模板带来的 `collider_1..N` 一律不继承。
- root / icon 几何按 Level35 惯例（`Assets/Level35/Furniture` 76 件的统计）区分：
  - `Floor`：root 是**底部交互薄条**——宽=美术宽、高默认 40（扁平美术取美术高）；`icon`、`outline` 用美术尺寸并底边对齐 root，`anchoredY = (美术高 - root高) / 2`。
  - `Top`：root 与 icon 均为美术尺寸，icon 居中 `(0,0)`（`ApplyArt` 不加偏移；35 老件里的 `+42` 是美术原始对齐值，新生成统一 0）。
  - `Wall` / `Carpet`：root 与 icon 均为美术尺寸，icon 居中 `(0,0)`。
  - 物品（`DragItem`）一律 root = icon = 美术尺寸。
  - `triggerRange`：家具与物品都由生成器按「`ApplyArt` 之后的 root 尺寸 × `UGUIDrag.UILossyScale`」重算（家具还写 `triggerPos`/`rayCastMask=ColiiderLayer(7)`/`sendHoverEvent`；物品保留模板的 `rayCastMask`，`triggerPos`/`triggerRange`/`dragOffset` 按下方「物品 triggerType 规则」重写）；基层 Floor 家具的悬停判定就是那条底部薄带，与 `35_1032` 等一致。**物品的例外是竖放书籍 / 会旋转 90° 的细长物，必须把宽高对调，其余非 Range 物品统一 Point 且 `triggerRange=(1,1)`**（见下方「物品 triggerType 规则」）。
- 家具 `icon` 与根节点的 `Image.raycastTarget` 必须为 `true`（Floor 薄条家具同样如此）：icon 是家具的拖拽与点击命中主体，关掉会导致家具无法拖动、点击交互失灵。家具内部物品的选中由子节点层级与 `btn1` 等独立按钮保证。生成器在有贴图时会把这些字段写成 `true`，没有贴图时沿用模板，需人工确认。

### 物品 triggerType 规则（Level35 261 件物品统计）

`UGUIDrag.triggerType` 枚举：`Point=0`（单点 `OverlapPointAll`）、`Circle=1`（圆形，Level35/44 物品均未使用）、`Range=2`（以 `triggerPos` 为中心的 `OverlapBoxAll(..., triggerRange * 2f, triggerPos.eulerAngles.z, ...)`）。物品统一：`rayCastMask=33`（Layer 0+5）、`sendHoverEvent=1`、`dragChangeRotate=0`、`triggerRadius=1`。

| 判定 | triggerType | triggerRange | triggerPos | dragOffset |
|---|---|---|---|---|
| **默认（普通物品）**：无特殊范围 Feature 的物品，以及容器（`Collider2DTool{N}`）、`LongItemPlacement`、`MagneticPaperFeature`、`HandPaperVisualFeature`、`DragEffectFeature`、`PaintableModelFeature`、`LightFeature`、拖拽类 Feature 等 | `Point` | `(1, 1)` | 空 | `(0, 60)` |
| **食物**：`FoodComponent` | `Range` | `根尺寸 × 0.00244`（长条食物按 `(高, 宽)` 对调） | 子节点 `triggerPos`（`RectTransform` 1×1 @ (0,0)） | `(0, 50)` |
| **饮品**：`DrinkFeature` / `WaterCupFeature` | `Range` | `根尺寸 × 0.00244` | 空（个别指 `icon`，尺寸同根节点） | `(0, 60)` |
| **书籍 / 细长物 / 手持信息**：`BookFeature` / `LongItemFeature` / `HandHoldInfoFeature`（拖起或放置会旋转 90°） | `Range` | `(高, 宽) × 0.00244` 对调 | 空 | `(0, 60)` |
| **特例**：小箱 / 拆包装等原点拖拽物（`isDragOriginPoint=0`） | `Point` | `(1, 1)` | 空 | `(0, 0)`，且 `isDragOriginPoint=0` |
| **特例**：带 `LongItemPlacement` 的长物容器额外放大拖拽 | `Point` | `(1, 1)` | 空 | `(0, 50)` + `dragChangeScale=1.2` |

- 选择依据：需要“物品整块矩形”参与悬停/重叠判定（食物入口与烹饪、饮品对嘴/倒水、竖放书籍与旋转细长物的整体范围）才用 `Range`；其余一律 `Point`，避免普通物品在远离中心处误触发。
- `triggerRange` 写法：`UGUIDrag.UILossyScale = 0.00244`，正常姿态 `= root.sizeDelta × 0.00244`；拖拽/放置旋转 90° 的物品写成 `(root.sizeDelta.y, root.sizeDelta.x) × 0.00244`。注意 `UGUIDrag` 查询时会再乘 2（代码注释称其为半尺寸），实际判定框约为根尺寸的 2 倍，这是既有约定，不要按 0.5 系数改写。
- 生成器自动：`RoomPrdPrefabGenerator.ApplyDragTrigger` → `ApplyItemDragTrigger`（在 `EnsureDrink`/`EnsureBook`/`EnsureHoldWorkout` 等补挂 Feature **之后**执行）：按根节点最终是否存在上述组件（含本房间 `Level{房间}.Features.*` 命名空间与公共层类型）决定 `Point`/`Range`、按公式写 `triggerRange`、`triggerPos`（食物自动补 1×1 `triggerPos` 子节点并写 `dragOffset=(0,50)`，其余 `triggerPos=null` 并保留模板 `dragOffset`）。**新增会旋转 90° 或需要整块触发的物品 Feature 时，必须把类型名加入 `ApplyItemDragTrigger` 的判定列表并同步本节。**
- 历史数据注意：Level35 部分旧件（细长物沿用固定 `32×169` / `72×148`、部分食物沿用 `157×187`、少数 `HandHoldInfoFeature`/`LongItemFeature` 仍是 Point）属于模板复制遗留，**不要作为模板照抄**；按公式重算或以 `ApplyItemDragTrigger` 的规则为准。非手持大件占位类物品（`canHand=0`）可用自定义 `Range` 表示占地框，需要人工确认。

### 通用_旋转角度03_细长类（细长物）

PRD「程序_通用规则」含 `通用_旋转角度03_细长类` 的物品（如 44_16 架子鼓棒、Level35 的雨伞/笔/拖把等）需要“手持/拖动时竖直、放到普通面时横躺”的旋转逻辑。**已由生成器自动处理**（`RoomPrdPrefabGenerator.EnsureLongItem`，在 `ApplyDragTrigger` 之前执行）：根节点补 `LongItemFeature` + `HandHoldInfoFeature`，并在后续 `ApplyItemDragTrigger` 自动把 `UGUIDrag.triggerType` 写成 `(高,宽)` 对调的 `Range`。

| 项 | 要求 |
|---|---|
| `LongItemFeature`（公共层 `Assets/Script/NewDecorate/Feature/LongItem/LongItemFeature.cs`，挂根节点） | `rotationAngle = -90`（按美术方向可改成 `90`）、`rotationTime = 0.25`、`floorBottom = -1010`、`defaultOrientation` 按美术方向：root **宽 > 高 = 横向美术** → `Horizontal(0)`；root **高 > 宽 = 纵向美术** → `Vertical(1)` |
| `HandHoldInfoFeature`（公共层 `Assets/Script/NewDecorate/Feature/HandHold/HandHoldInfoFeature.cs`，挂根节点） | `enableRotation = true`，`localRotationZ`：横向美术填与 `rotationAngle` 同号的值（默认 `-90`），纵向美术填 `0`；需要左右镜像时再开 `enableScaleX` + `localLeftScaleX`/`localRightScaleX`（按原图方向填 `1`/`-1`）；`enablePosition`/`localPosition` 默认关闭 |
| `UGUIDrag.triggerType` | `Range`，`triggerRange = (root 高, root 宽) × 0.00244`（对调，与书籍一致）；`triggerPos = null`；`dragOffset` 保持模板默认 `(0,60)` |
| 行为 | `LongItemFeature` 在拖起时按 `defaultOrientation` 转到竖直方向（横向美术旋转 `rotationAngle`，纵向美术保持 0°）；松手落到普通位置/地面时旋转回水平（`GetHorizontalAngle`）；放进带 `LongItemPlacement.LongItemContainer` 的容器时保持竖直；物品自身 `Collider2DTool` 下挂有别的物品（被堆叠）时 `IsActiveLongItem()=false`，保持 0° 不旋转；带 `size` 约束的落点按旋转后的宽高（90° 时对调）校验宽度 |

- 纵向/横向判断以 root 的 `sizeDelta` 比例为准：宽 > 高是横向美术（拖动时靠 `rotationAngle` 转竖），高 > 宽是纵向美术（0° 已经竖直，靠 `rotationAngle` 放到普通面时转横）。
- 若 PRD 明确要求手持时镜像或特殊握持位置，再人工补 `HandHoldInfoFeature` 的 `enableScaleX`/`localPosition`；生成器只填默认旋转参数，`rotationAngle` 正负与镜像方向需按美术复核。
- 书籍（`BookFeature`）与细长物不要混用同一个物品；两者都走 `(高,宽)` 对调 `Range`。

### 物品白名单放置限制 / 细长物容器（杯子只能装牙刷等）

触发条件：PRD「程序Notes」对接收方限定了可放物品（如 `44_97 牙刷杯` 的「只能收纳96-牙刷」，Level8 杂志架的「仅可放杂志和报纸」），或容器需要按细长物容器收纳（细长物放入后保持竖直）。

参考实现：Level8 的 `RoomPlacementTarget` + `RoomPlacementFeature` 白名单模式；数据层与校验层作为**本房间 Feature 副本**放在 `Assets/Level{N}/Script/Features`（命名空间 `Level{N}.Features`，参考 Level44 的 [PlacementTargetFilter.cs](file:///Users/gongzhang/Documents/UnityProject/toca010-unity-lua/Assets/Level44/Script/Features/PlacementTargetFilter.cs) / [PlacementFilterFeature.cs](file:///Users/gongzhang/Documents/UnityProject/toca010-unity-lua/Assets/Level44/Script/Features/PlacementFilterFeature.cs)），**不要放到公共层**：

| 项 | 要求 |
|---|---|
| `PlacementTargetFilter`（本房间 `Assets/Level{N}/Script/Features/PlacementTargetFilter.cs`，命名空间 `Level{N}.Features`） | 挂在**接收方碰撞体节点**（`collider` / `collider_1`，如 44_97 的 `collider`）；字段 `allowedNames`（为空不限制）、`excludedNames`（优先拒绝）；物品引用名为预制件名，如 `44_96` |
| `PlacementFilterFeature`（本房间 `Assets/Level{N}/Script/Features/PlacementFilterFeature.cs`，命名空间 `Level{N}.Features`） | 挂在**每个可拖拽物品根节点**，实现 `IDragItemTriggerColliderValidator`：`TriggerColliderValid` 读取目标节点 `PlacementTargetFilter`，不在 `allowedNames` 或命中 `excludedNames` 时返回 `false`；目标无过滤器时放行。参考 Level8 `RoomPlacementFeature.TriggerColliderValid` |
| `LongItemPlacement`（公共层） | 需要细长物竖直收纳时挂接收方碰撞体，`LongItemContainer = 1`、`IsKeepVerticalItem = 1`；与 `LongItemFeature` 配合保持竖直（参考 44_18 `collider_1`、44_97 `collider`） |
| 自动生成 | `RoomPrdPrefabGenerator.EnsurePlacementFilter`：给所有生成物品根节点自动挂 `PlacementFilterFeature`；plan 的 `placementAllowedNames`/`placementExcludedNames` 非空时在 `collider`（回退 `collider_1`）挂 `PlacementTargetFilter` 并写名单。`EnsureLongItemPlacement`：plan 的 `longItemContainer`/`keepLongItemVertical` 为 `true` 时在 `collider`（回退 `collider_1`）挂 `LongItemPlacement` 并写两个开关 |
| 示例 | `44_96 牙刷`：`通用_旋转角度03_细长类`（32×185 纵向美术，`LongItemFeature.defaultOrientation=Vertical`、`triggerType=Range` 对调）；`44_97 牙刷杯`：`collider` 为 `Collider2DTool44` 容器（`colLayer=4`、`isContainer=1`、`isAdsorption=0`），`PlacementTargetFilter.allowedNames=["44_96"]`、`LongItemPlacement(LongItemContainer=1, IsKeepVerticalItem=1)`；`44_98 牙膏`：普通物品 |

- 房间隔离：`PlacementFilterFeature`、`PlacementTargetFilter` 必须放在本房间 `Assets/Level{N}/Script/Features`（命名空间 `Level{N}.Features`），其他房间使用时从 Level44 复制并改命名空间，禁止跨房间引用；生成器通过 `Level{N}.Features.*` 查找，缺文件时只告警。`LongItemPlacement` 是已有公共层组件（`Assets/Script/NewDecorate/Feature/LongItem/LongItemPlacement.cs`），直接复用。不要为了白名单改 `DragItem{N}`。
- 已有房间物品补齐：新生成器会把 `PlacementFilterFeature` 挂到新生成物品；若房间内此前已有物品预制件，需要统一补挂该组件，否则旧物品拖到带 `PlacementTargetFilter` 的接收方时不会被拦截（Level44 已对全部 98 个物品补齐）。
- 接收方名单由模型从 PRD「程序Notes」填写；名单为空时 `PlacementTargetFilter` 不产生限制。杯口/容器 collider 的几何与 `size` 开口仍需按美术微调。
- 白名单只影响落位校验（`TriggerColliderValid`）；其他容器的 `isContainer=1` 行为、长条物竖直行为与普通落位一致。

### 特殊_堆叠_盘子（可叠放盘子）

PRD「程序_特殊规则」含 `特殊_堆叠_盘子` 的物品（如 44_167 盘子）可叠放在其他盘子上，盘子上的物品随盘子一起移动。项目已有实现参考：`Assets/Level36/Item/36_12.prefab`（空盘）、`36_127.prefab`（装食物的盘子）与 `Assets/Level45/Item/45_90.prefab`（177×63 盘子）。**已由生成器自动处理**（`RoomPrdPrefabGenerator.EnsurePlateStack`）：按根节点尺寸生成盘子叠放结构，并在后续 `ApplyItemDragTrigger` 按默认规则写 `triggerType`（无 Food/Drink/Book/Long/HHI 时 `Point`）。

| 项 | 要求 |
|---|---|
| 根节点 DragItem | `stackMutexGroup = "plate"`；`ColLayers` 需包含 `0,3,4`（模板 44_3 默认已有） |
| 子节点 `collider` | 根节点直接子节点、名字固定 `collider`；Layer 取 `ColiiderLayer`（7）；`BoxCollider2D` 覆盖整个盘面（`size ≈ 0.984w × 0.973h`，`offset` 使中心与根节点重合）、`isTrigger=1` |
| `collider` 的 RectTransform | 不是盘面，而是**叠放基准条**：宽 `w+1`、高 `10`、`y ≈ -0.105h`（参考 36_12 的 `261×10 @ y=-9`；45_90 的 `150×10` 为旧模板尺寸）。物品放到盘子上时底边对齐到该条带 `y - 5`，形成每层约 1/3 盘高的错位叠放 |
| `Collider2DTool{N}`（挂 `collider`） | `colLayer = "3"`、`isAdsorption = 1`、`isContainer = 0`、`checkWidth = 1`、`widthLimit = -1`（或按盘口宽）、`heightLimit = -1`、`isPutIn = 0`、`stackMutexGroup = "plate"`、`canHoldItemCount = -1`、`NumLimit = 0` |
| 堆叠互斥 | 由公共层 `DragItem.CanStackOnColliderByMutexGroup` 处理：`Collider2DTool.stackMutexGroup` 与物品 `DragItem.stackMutexGroup` 同为 `plate` 时，同一盘面只允许放一个同组盘子；盘子放上后成为该盘子 `collider` 的子节点，可再在顶盘 `collider` 上继续叠；普通物品（`stackMutexGroup` 为空）可放在空盘面上，但盘面上已有盘子时会被互斥拒绝 |

- 参考实现里 36 盘子的 `collider` 是 `isAdsorption=1 + checkWidth=1`（吸附面式），45_90 是 `isContainer=1 + widthLimit=178 + LongItemPlacement`（容器式）；本 skill 统一采用 36 的吸附面写法（与 44 的 `collider_1` 乐谱架子、`Collider2DTool44` 的 `GetPlacementArea` 兼容更好）。只有当品需要按容器方式（例如强制宽度上限、叠放层级按容器 minExposedHeight 计算）时再人工改 `isContainer=1`。
- 装食物的盘子（类似 36_127）如果带 `FoodComponent`，按「物品 triggerType 规则」会自动成为 `Range`；空盘子（44_167）没有 Food/Drink 等组件，保持 `Point` 即可。
- `collider` 的几何已按 root 尺寸比例自动填好；不同盘子口径/盘沿美术差异需进编辑器微调 `BoxCollider2D.size/offset` 与条带 `y`。盘子放在桌面上时若出现“桌子抢走了落点”，参考 `DragItem36.OnEndDragAction` + `TriggerColliderValid` 的 `nestedSurfacesUnderDrop` 做法在房间胶水层补嵌套承载区优先（当前 44 家具 collider 为顶层薄条，通常无需）。

### 通用_食物堆叠 / 通用_吃（食物）

PRD「程序_通用规则」含 `通用_吃`、`通用_食物堆叠` 的物品（如 44_168 甜甜圈、126 奶油、127 咖啡豆）由公共层 `FoodComponent`（`Assets/Script/NewDecorate/FoodComponent.cs`，`[RequireComponent(typeof(UGUIDrag), typeof(DragItem))]`）统一处理，不需要写房间专属脚本。项目参考实现：`Assets/Level8/Editor/Level8ProductionBuilder.cs` 的 `MakeFood` + `FoodComponent.InitLayout`（如 `8_1075.prefab`），以及 `35_2026.prefab`、`36_160.prefab`、`36_68.prefab`。**基础结构已由生成器自动处理**（`RoomPrdPrefabGenerator.EnsureFood`，在 `ApplyDragTrigger` 之前执行）。

| 项 | 要求 |
|---|---|
| 根节点 | `pivot=(0.5, 0)`（底边中心，FoodComponent 布局约定）；`Image` 透明（alpha=0、raycastTarget=1）；`BoxCollider2D` 为底部薄条 `size=(w,10)`、`offset=(0,5)`、`isTrigger=1`；`DragItem.ColLayers` 含 `0,3,4`；`DragTool.canEat` 同步 `通用_吃` |
| `icon` | 保留贴图但默认隐藏（`active=false`），仅作备用/兼容 `InitLayout` |
| `Raw`（当前显示状态） | 根节点子节点；锚点底边中心 `(0.5,0)`、`pivot=(0.5,0.5)`、`anchoredPosition=(0,h/2)`、`sizeDelta=(w,h)`；`Image` 用 `{编号}.png`、`color` 白色 alpha=1、raycastTarget=0；`active=true` |
| `Cooked` | 与 `Raw` 同尺寸同位置；`active=false`、`Image.color` alpha=0；贴图若有 `{编号}_1.png` 用之，否则复用 `{编号}.png` |
| `RawPiece` / `CookedPiece` / `Pack` | 只有 `通用_切`/加热切片、`通用_拆袋` 等规则才需要；基础食物可不建。`通用_拆袋` 行由 `EnsureFood` 按 35_2031 建 `Pack`（`active=true`、整包图 `{编号}.png`、`sizeDelta=(根宽,根高)`），`Raw`/`Cooked` 改用 `{编号}_1.png` 的贴图尺寸且 `active=false`（拆袋点击仍由 `UnwrapFeature` 生成内容物并删除包装） |
| `additive` | 空 `RectTransform`，锚点底边 `(0.5,0)`、`pivot=(0.5,0)`、`sizeDelta=(0,0)`、`anchoredPosition=(0,0)`；堆叠上去的食物会挂在这里，按底层食物 `topFoodPositionRate` 决定高度 |
| `foodCollider` | 子节点，`BoxCollider2D`：`size=(w,h)`、`offset=(0,0)`、`isTrigger=1`、Layer 5；用于食物之间合成/堆叠命中，运行时 `RefreshFoodRootRectSize` 会按当前状态节点刷新尺寸与 offset |
| `triggerPos` 与 `UGUIDrag` | 子节点 `triggerPos`（1×1 @ (0,0)）；`triggerType=Range`、`triggerRange=(根宽,根高)×0.00244`、`triggerPos` 指向该节点、`dragOffset=(0,50)`（由「物品 triggerType 规则」自动生成） |
| `FoodComponent` | `canEat = 含通用_吃`、`canStack = 含通用_食物堆叠`、`isSameForm=true`、`topFoodPositionRate=0.5`、`stackAngle=0`、`customCombineArea=false`、`customEvent=false`、`rawId/cookedId=预制件名`、`rawPieceId/cookedPieceId/packId=""`；`通用_拆袋` 行参考 35_2031：`isSameForm=false`、`customEvent=true`、`packId=预制件名`、`rawId/cookedId=clickUnwrapItemId 对应预制件名`（如 44_71~74 填 `44_127`）；`primaryColor`/`secondColor`/`packPrimaryColor`/`packSecondColor` 用于堆叠烟雾与食用粒子，**默认白色，需按食物贴图人工配色**（如 44_168 甜甜圈：主色棕 `#874221`、副色蓝 `#A9C2E7`） |

行为与存档：

- **吃**：拖到角色 `Mouth` / `AnimalMouth` 松手 → `FoodComponent.TryEat` 播放缩小 1 秒、`character_eat_`、`PlayEatAnim` 与角色 `dropfood` 粒子（即 PRD `NPC_Eat` 吃粒子），随后销毁并上报删除；`DragTool.canEat` 仅保留给老的吃逻辑/统计。
- **食物堆叠**：食物拖到另一个食物的 `foodCollider` 上且双方 `canStack=true` → `AddFood` 把被拖食物挂到底层食物 `additive` 下，`localPosition.y = 底层高度 × topFoodPositionRate`；烟雾粒子 `ITEM_FoodStack` 不在预制件里固定，运行时从 `newUIController.transform.Find("Menu/UIParticle/ITEM_FoodStack")` 实例化（Level44 场景的 `Menu` 预制件已带该模板），预制件无需自带粒子节点；叠在上面的食物会跟随底层一起拖动/整组食用。
- **存档位**：`FoodComponent` 用 `statuses[1]` 存食物状态（`Pack/Raw/Cooked/RawPiece/CookedPiece`）、`statuses[2]` 存熟度 alpha；没有状态时默认 `Raw`。与饮品（`statuses[0]` 颜色、`statuses[1]` 液体类型）不同，两者不会在同一物品上同时出现。
- 生成器只自动做基础食物（`Raw`/`Cooked`/`additive`/`foodCollider` + `FoodComponent`，根节点布局按上表）与 `通用_拆袋` 的 `Pack` 状态（参考 35_2031）；`通用_拆袋` 的拆袋点击由 `UnwrapFeature` 承担时无需 `FoodPackageFeature`，Pack 按钮/OpenPackage 与 `FoodPackageFeature`、加热变色、切割（`RawPiece`/`CookedPiece`）、合成 `combinationList` 等扩展规则仍需按对应房间参考人工补。

### 可饮用物品（PRD「程序_通用规则」含 `通用_喝`）

以 `Assets/Level35/Item/35_3086.prefab`（可接水杯，满/空两层 + `receiveWater` + `WaterCupFeature`）、`35_1066`（一次性饮料：满杯图 `1066.png` 放 `water` + 空杯图 `1066_1.png` 放 `icon`）、`35_1087`（饮水机）为基准。逻辑全部由物品根节点上的 `DrinkFeature` / `WaterCupFeature` 承担，不写进 `DragItem{N}`。

三种形态（plan 的 `drinkKind`，留空时生成器按模板已有节点推断）：

| `drinkKind` | 判定 | 节点 | 组件 | 行为 |
|---|---|---|---|---|
| `cup` | 有 `water` + `receiveWater` | `drink` / `water` / `receiveWater` / `icon` | `DrinkFeature` + `WaterCupFeature` | 接水、杯间互倒、混色、热饮/汽水效果、颜色+类型存档 |
| `bottle` | 有 `water`、无 `receiveWater` | `drink` / `water` / `icon` | `DrinkFeature` | 喝一次或倒空后 `water` 淡出、`icon` 显示为空容器，存 `statuses[0]="1"` |
| `infinite` | 无 `water` | `drink` / `icon` | `DrinkFeature` | 不消耗，可无限次喝、无限次往杯里倒，不写消耗存档 |

节点结构（参考 35_3086，root `98×127`）：

| 节点 / 组件 | 要求 |
|---|---|
| `drink` | 根节点直接子节点，**必须有**；只有 `RectTransform`，Layer `5`；是饮用与倒水的判定区（与角色 `Mouth` 或其他杯的 `receiveWater` 做世界矩形重叠判定）。35_3086 为 `98.45×38.79 @ (-0.08, 44.21)` |
| `water` | 液体图层 `Image`，Layer `5`；初始 `alpha=0` 表示空杯，`alpha=1` 表示满液。着色/淡出就是液体表现；无水节点即无限饮料。**层级必须在 `icon` 之下（被空杯图遮挡）**：`water` 在前、`icon` 紧随其上，不能反过来盖住空杯图 |
| `receiveWater` | 仅杯子（能承接倒入/液体混合）：Layer `5`、`RectTransform` + `BoxCollider2D isTrigger=1`（尺寸与 `drink` 相同/对齐，35_3086 碰撞体 `98.45×38.79`）、节点默认 `active=true`；其他容器拖到它上面即可倒水并混色 |
| `icon` | 空容器外观。`cup`：用空杯图 `{编号}.png` 且常显 `alpha=1`（水层淡出后露出）；`bottle`：用空杯图 `{编号}_1.png` 初始 `alpha=0`，`DrinkFeature` 用尽时 `water` 淡出、`icon` 淡入（参考 35_1066）；`infinite`：可沿用模板 `icon` |
| `DrinkFeature` | 挂根节点。`liquidType`：`0 普通 / 1 热饮 / 2 汽水`；`overridePourColor` + `pourColor` 控制倒出颜色。倒出颜色解析与 Level43 对齐：有水层且非空取水层实际 RGB → `overridePourColor` 时取 `pourColor` → 根 `Image` 有效 RGB → 已配置的非白色 `pourColor` → 旧默认色；空杯接收时先把 `water` 的 RGB 设为目标色、alpha=0 再 1 秒淡入，避免从白色渐变导致颜色不符 |
| `WaterCupFeature` | 仅杯子，挂根节点。`initialLiquidType` 默认 `0`；`pourVisual` 可选壶嘴水流节点 |

满杯/空杯两张图的用法（**注意 `cup` 与 `bottle` 的编号约定相反**：`cup` 空杯=`{编号}.png`、液体层=`{编号}_1.png`（如 47~51/53 玻璃杯）；`bottle` 满杯=`{编号}.png`、空杯=`{编号}_1.png`（参考 35_1066））：

| `drinkKind` | `water` | `icon` | 喝/倒空表现 |
|---|---|---|---|
| `bottle`（单次饮用、不可倒入） | `{编号}.png`、初始 `alpha=1` | `{编号}_1.png`、初始 `alpha=0` | `DrinkFeature` 1 秒 `water` 淡出 + `icon` 淡入，存 `statuses[0]="1"` |
| `cup`（单次/可承接倒入、`特殊_液体混合`，如 47~51/53 玻璃杯） | `{编号}_1.png`（液体层）、默认初始 `alpha=0`（空杯） | `{编号}.png`（空杯）、常显 `alpha=1` | `WaterCupFeature.EmptyLiquid()` 让 `water` 1 秒淡出露出空杯；可再被其他饮料倒入、混色并恢复满液 |
| `cup`（空杯、可接水，如 35_3086/44_52） | 液体遮罩/空杯区域图、初始 `alpha=0` | 空杯图、`alpha=1` | 接水/倒入时 `water` 变色并保持满液 `alpha=1` |

- `特殊_液体混合`：PRD specialRule 含该词（如 32/33 饮品、47~51/53 玻璃杯）表示饮品要能承接其他容器倒入并混色，**必须按 `cup` 结构生成**（`water` + `receiveWater` + `WaterCupFeature`，参考 `35_3086`）；模型在 plan 应填 `drinkKind=cup`，留空时生成器也会按该规则兜底为 `cup`。
- `特殊_雪顶/纹理液体`（带雪顶，或内里有纹理/配料的液体，如 32 饮品1、33 饮品2）：项目没有独立雪顶层/染色层实现，外观仍按 35_1066 的做法把整杯图（含奶油/雪顶/纹理/配料）放进 `water`、空杯图放进 `icon`；这类液体**不参与普通液体混合**，互相倒水按以下规则处理：
  1. 雪顶/纹理液体倒给雪顶/纹理液体：倒出一方变为空杯，被倒一方状态不变（不接液体、不混色、不改变外观）；
  2. 雪顶/纹理液体倒给空杯或常规饮品：倒出一方变为空杯，被倒一方接满液体或按普通规则进行液体混色；
  3. 常规饮品倒给雪顶/纹理液体：倒出的常规饮品变为空杯，雪顶/纹理液体状态不变（不接液体、不混色、不改变外观）。

  即雪顶/纹理液体作为**倒出方**时只清空自己；作为**接收方**时无论来源是同类还是常规饮品都保持原状，只有目标为空杯/常规饮品时才真正接收并接满/混色。已实现于 Level44 的饮品 Feature：`WaterCupFeature` 增加 `snowTopLiquid` 标记——`TryReceiveLiquid` 对雪顶标记直接返回 false（不改色、不接水、不写档），`TryStartFill` 禁止水龙头给雪顶杯接水；`WaterCupFeature.TryPour` 与 `DrinkFeature.TryPour` 在目标为雪顶时仍播放倒液音效并清空/用尽倒出一方。`RoomPrdPrefabGenerator.EnsureCupStructure` 会在 `specialRule` 含 `特殊_雪顶/纹理液体` 时自动把 `WaterCupFeature.snowTopLiquid` 置为 true，其余规则由上述 Feature 逻辑统一处理，无需逐房间再写分支。

交互与存档：

- **喝**：拖到角色 `Mouth` 上方悬停 0.5 秒 → 倾斜 45° → 播 `character_drink_`、角色 1 秒进食表情、上报 `Totarget` → 消耗。杯子交给 `WaterCupFeature.EmptyLiquid()`；一次性饮料淡出 `water`；无限饮料不消耗。
- **倒进其他杯**：目标是另一杯的 `receiveWater`；`DrinkFeature` 用于一次性/无限饮料，`WaterCupFeature` 用于杯间倒水（源杯须满液）。按透明度加权混色（`FeatureUtility.MixDrinkColor`），目标杯负责 1 秒变色、特效与存档。
- **接水**：杯子悬停或落入饮水机 `cuproom1/2`、咖啡机 `fillArea` 时，由 `WaterCupFeature` 调对应家具 Feature 取液体；饮水机两路出水 0.5 秒渐显、2.5 秒自动关，咖啡机 2 秒热咖啡。
- **加热**：微波炉运行期间收纳区内的杯子 `SetHeating(true)` → 变 `Hot` + 热气，3 秒后 0.2 秒内蒸发清空并保存；提前取出保存当前状态。
- **存档位**：杯子 `statuses[0]="r-g-b-a"` 颜色串（旧空杯兼容 `"0"`）、`statuses[1]=0/1/2` 液体类型；一次性饮料 `statuses[0]="1"` 表示用尽。读档只恢复表现，不播音效/粒子/不写档。
- **房间隔离**：`DrinkFeature`、`WaterCupFeature`、`WaterDispenserFeature`、`CoffeeMachineFeature` 都用本房间 `Assets/Level{N}/Script/Features` 副本；水源家具也必须用本房间实现，不得引用别的房间。

#### 喝完后按角色播放表情（`DrinkFeature.afterDrinkFaces`）

`DrinkFeature` 的序列化列表 `afterDrinkFaces`（元素为 `DrinkFaceRule { role, emojiIndex }`）用于按角色配置“喝完 1 秒吃喝反馈后播放并保持”的表情；**当前由人工在预制件上配置，生成器不自动写入**。

| 项 | 要求 |
|---|---|
| 字段 | `afterDrinkFaces`：`DrinkFeature` 上序列化列表；元素为 `role`（`DrinkFaceRole`：`Human=1`/`Pet=2`/`Monster=4`/`All=7`，Flags 可多选）+ `emojiIndex`（33~52） |
| 角色匹配 | 按列表顺序取第一条 `emojiIndex` 在 33~52 且 `role` 命中当前角色的规则；宠物用 `player.IsPetBody` / `CharacterBodyTypes.IsPet(shape)`，怪物 `shape == "monster"`，人类为 `adult/kid/toddler/baby/senior` |
| 表情索引 | 取 33~52：`33` 开心 … `50 = emo`（人形 `50emo` / 宠物 `14emo`）；与 `TreadmillFeature` 的表情索引约定一致 |
| 行为 | 饮用 1 秒吃喝临时表情结束后命中规则 → `PlayEatAnim(false)` → `PlayFaceEmoji(emojiIndex)` 并保持**不恢复**（`faceEmoji/animIndex/animFaceIndex` 由 `PlayFaceEmoji` 写入并随存档持久化）。未命中规则时保留原有恢复表情逻辑；吃喝中途被取消（物品禁用/打断）时只结束吃喝临时表情，不播放规则表情 |
| 宠物注意 | 宠物 `PlayFaceEmoji(50)` 播放 Base 轨 `14emo` 整套表情动画并设置 `animIndex/animFaceIndex=50`，**同时会改变动作**，不是仅叠加五官；现有临时叠加表情 `PlayTemporaryEmoji` 只支持 1（吃喝）/2（辣）/4（穿戴），`pet/emoji` 无 emo 叠加资源 |
| Level44 现状 | 酒1~9（`44_54~58`、`44_60~63`；59 是蜡烛3）在 `DrinkFeature.afterDrinkFaces` 配置 `role=Pet(2)`、`emojiIndex=50`；其他饮品留空，保持原有“吃喝后恢复表情”逻辑 |

生成器自动部分（`EnsureDrink` / `EnsureCupStructure`）：

- 只对根节点带 `DragItem` 的物品生效；家具误标 `通用_喝` 时只告警跳过。
- `drink` 缺失时按占位比例补：宽 `0.7×root宽`、高 `0.25×root高`、中心 `y=0.38×root高`，Layer `5`，**必须按美术微调**。
- 挂 `DrinkFeature`；`drinkType` 非空时写 `liquidType`，`drinkColor` 非空时写 `overridePourColor=1` + `pourColor`。
- `drinkKind=cup`/模板推断为 cup 时：补 `receiveWater`（Layer `5` + `BoxCollider2D isTrigger`，尺寸位置跟 `drink` 一致、确保 `active=true`）、挂 `WaterCupFeature` 并在 `drinkType` 非空时写 `initialLiquidType`；已有 `receiveWater` 的碰撞体不覆盖。
- 含 `特殊_液体混合` 且 plan 未填 `drinkKind` 时自动按 `cup` 处理（补 `receiveWater` + `WaterCupFeature`）。
- 缺 `water` 的 `cup`/`bottle`：若房间贴图同时存在 `{编号}.png` 与 `{编号}_1.png`，`EnsureDrinkArtLayers` 自动补：**`cup` 用 `{编号}.png` 作 `icon` 空杯（常显 `alpha=1`）、`{编号}_1.png` 作 `water` 液体层（默认初始 `alpha=0`，空杯状态）**；`bottle` 用 `{编号}.png` 作 `water` 满杯、`{编号}_1.png` 作 `icon` 空杯（初始 `alpha=0`）。生成后 `water` 放在 `icon` 之下（`water` 置首、`icon` 紧跟其后）被空杯图遮挡；自定义美术或节点已存在时不覆盖。
- **只补缺失节点，不删模板已有节点**：`drinkKind=infinite` 但模板带 `water`、或 `drinkKind=bottle` 但模板带 `receiveWater` 时会告警，需要人工删节点或改回 `cup`。
- 自动部分只保证结构可运行；液体形状、`water`/`drink`/`receiveWater` 的贴合位置、颜色与雪顶/纹理分层仍需按美术复核（缺少 `{编号}_1.png` 或自定义液体图时会保留告警）。

### 手持后播放一次性动作（举哑铃等）

触发条件：PRD「拖拽交互效果」出现类似 **「拖动到模特手持后触发举哑铃，动作持续 1 个回合后，恢复普通手持状态」** 的描述。参考实现：`Assets/Level44/Script/Features/DumbbellWorkoutFeature.cs` + `Assets/Level44/Item/44_4.prefab`。

实现方式：**物品侧 Feature**，挂在物品根节点，不改角色/NPC 预制件。

| 配置 | 要求 |
|---|---|
| 所在程序集 | `Assets/Level{N}/Script/Features/DumbbellWorkoutFeature.cs`，命名空间 `Level{N}.Features`；缺文件时生成器只告警不挂组件，需从 Level44 复制并改命名空间 |
| 挂载位置 | 物品根节点（必须同时有 `DragItem{N}`），不要挂到手/角色上 |
| `workoutAnimIndex` | 人形 Body 动画 `22 = 22juyalin`（`animationNames` 含 0 号空位）；跑步类 `23 = 23manpao` |
| `playCount` | 播放回合数，PRD「1 个回合」= 1 |
| `settleDelay` | 进手后延迟，默认 `0.2s`，等普通手持姿势混合完成 |
| `keepWorldRotation` | 动作期间保持物品世界角度不随手部旋转，默认 `true`；通过 `[DefaultExecutionOrder(10000)]` 的 `LateUpdate` 反向抵消手骨旋转，结束平滑回正 |
| 事件 | `IDragItemEndDragHandler` 判断父节点 `HandL`/`HandR`；`IDragItemDropFromHandHandler`/`IDragItemBeginDragHandler` 取消 |

运行逻辑（Feature 内已实现，房间接入时不要重复写）：

- 进手后延迟 `settleDelay`，再次校验仍在同一只手，才播放。
- 在 `HoldItem` 轨上**只对持物手臂骨骼**播 `workoutAnimIndex`（`HandL→LeftHand`、`HandR→RightHand`、双手持物→`TwoHand`）；另一只手继续走 Base 普通待机，避免空手也跟着举。
- 按 `动画时长 × playCount` 回调，调 `ChangeHandleAnim` 恢复 2/3/4 号普通手持姿势；可坐/睡眠、跑步机/自行车、宠物/婴儿、双手重复触发都会跳过。
- 读档恢复手持不触发；不在 `OnLoadStatus` 里播动作。

生成器自动部分（`EnsureHoldWorkout`）：只读 `holdWorkout` / `workoutAnimIndex` / `workoutPlayCount` / `keepWorldRotation`；`holdWorkout=true` 时补挂本房间 `DumbbellWorkoutFeature` 并回填字段，找不到类型时告警。不会替房间创建 Feature 源码，也不会改角色预制件。

生成后仍需人工：复制 Feature 到目标房间（改命名空间）、按 PRD 确认动画索引与回合数、分别测试左手/右手进手，必要时调 `settleDelay`。

### 手持自动打开（拖拽到npc手上自动打开）

触发条件：PRD「拖拽交互效果」含 **「拖拽到npc手上自动打开」**（如 44_131 植物杂志、154 杂志），美术通常提供 `{编号}.png`（关闭封面）与 `{编号}_1.png`（展开页）。参考实现：`Assets/Level35/Item/35_1076.prefab` 植物杂志（`icon` 普通、`icon_1` 左手展开、`icon_2` 右手镜像）+ `Assets/Level35/Script/Features/HandPaperVisualFeature.cs`。

**已由生成器自动处理**（`RoomPrdPrefabGenerator.EnsureHandOpen`）：读 plan 的 `handOpen`，为 `true` 时补 `icon_1`/`icon_2` 展开外观并挂本房间 `HandPaperVisualFeature`。

| 项 | 要求 |
|---|---|
| 组件 | `HandPaperVisualFeature`（`Assets/Level{N}/Script/Features/HandPaperVisualFeature.cs`，命名空间 `Level{N}.Features`）挂物品根节点；缺文件时生成器只告警不挂组件，需从 Level35 复制并改命名空间，**不要放到公共层** |
| `normalImage` | 普通关闭外观，指向 `icon` 的 `Image`（`color.a=1`） |
| `leftHandImage` | 左手展开外观节点 `icon_1`：根节点直接子节点，`RectTransform + CanvasRenderer + Image`，贴图优先 `{编号}_1.png`，尺寸按展开贴图，居中对齐 `icon`，`raycastTarget=false`、`color.a=0`、保持 `active=true` |
| `rightHandImage` | 右手展开外观节点 `icon_2`：与 `icon_1` 同尺寸/位置/贴图，`localScale.x = -1` 做左右镜像，`color.a=0`、保持 `active=true` |
| `handOpenSound` | 进入 NPC 手持时播放，默认 `object_book_open` |
| 行为 | `OnBeginDrag` 恢复普通外观；`OnEndDrag` 按父节点 `HandL`/`HandR` 切到 `icon_1`/`icon_2` 并播 `handOpenSound`；`OnDropFromHand` 恢复普通；`OnLoadStatus` 按当前父节点恢复，不写存档 |
| 存档 | 不占状态位；`foldButton` 为空时不读写状态 |

- 参考 35_1076 的做法：`icon_1`/`icon_2` 不做 `SetActive` 切换，三个 `Image` 常驻激活，只切 `color.a`（`icon_1`/`icon_2` 初始 alpha=0、`raycastTarget=false`），由 `HandPaperVisualFeature` 统一切换。
- `HandPaperVisualFeature` 自带的 `foldButton`（宣传单点击折叠）是 35 版本的扩展能力；物品没有折叠需求时留空，不占状态位。
- `{编号}_1.png` 缺失时生成器告警并用 `icon` 贴图占位，需人工补展开图并调 `icon_1`/`icon_2` 尺寸位置。
- `icon_1`/`icon_2` 只负责外观显隐；物品根节点尺寸、碰撞盒仍按关闭图生成，手持时按美术需要再微调。

### 屏幕循环切换（单击开机/切换屏幕/关机）

触发条件：PRD「单击交互效果」含 **「单击开机/切换屏幕/关机」**（如 44_139/141 游戏机；已上线参考 `Assets/Level44/Furniture/44_23.prefab` 电视）。行为由本房间 `Level{N}.Features.ScreenCycleFeature`（`Assets/Level{N}/Script/Features/ScreenCycleFeature.cs`）实现。

**已由生成器自动处理**（`RoomPrdPrefabGenerator.EnsureScreenCycle`）：读 plan 的 `screenCycle`，为 `true` 时补透明 `btn1`、`screens`/`screen0..N` 并挂 `ScreenCycleFeature`。

| 节点 / 组件 | 要求 |
|---|---|
| `btn1` | 根节点直接子节点，透明 Image（`alpha=0`、`raycastTarget=1`）+ `Button(Transition=None)` + `ClickButton(index=预制件名)`，尺寸与位置对齐 `icon` |
| `screens` | 根节点直接子节点，纯分组 `RectTransform`，尺寸取屏幕图最大宽高，位置对齐 `icon` |
| `screen0` | `screens` 下透明初始/关机画面（Image `alpha=0`、`raycastTarget=0`），默认激活 |
| `screen1..N` | 依次对应 `{编号}_1.png`、`{编号}_2.png`… 的屏幕帧子节点，尺寸取各自贴图尺寸、居中 `(0,0)`，默认隐藏 |
| `ScreenCycleFeature` | 挂根节点；`cycleButton=btn1.Button`、`screens=[screen0,screen1..N]`、`defaultScreen=0`、`offScreen=0`、`controlsLight=0`，音效默认空 |
| 贴图筛选 | 只收集 `{编号}_k.png`（k=1..10）中尺寸不超过 `icon` 的贴图；大于 `icon` 的（如 `139_1.png` 322×304）视为无关图，告警跳过，139 实际取 `139_2..139_4` |
| 存档 | 占 `statuses[0]`，保存从 0 开始的画面索引；`defaultScreen=offScreen=0`，点击按 `0→1→…→N→0` 循环（首态为关机/透明） |

- 与 44_23 的差异：电视用 `black` 黑屏图做关机态；生成器统一用透明 `screen0` 露出根 `icon` 的关机外观，不自带额外黑屏图。
- `screens` 位置与 `btn1` 范围按 `icon` 居中占位，需按美术屏幕区域微调（竖版游戏机的屏幕通常偏上）；本房间缺 `ScreenCycleFeature` 时只告警不跳过整体生成。

### 单击开关粒子与循环音效（ClickToggleEffectFeature）

触发条件：PRD「单击交互效果」`click` 含 **「单击可打开/关闭XX」** 等开关描述，且 `particle1..3` 给出 `ITEM_xxx` 粒子预制体名（如 44_147 吹风机 `click=单击可打开/关闭吹风机`、`particle1=吹风机 ITEM_Dryer`）。参考实现：`Assets/Level44/Item/44_147.prefab`。

**已由生成器自动处理**（`RoomPrdPrefabGenerator.EnsureClickEffect`）：读 plan 的 `clickParticle`/`clickParticleSound`，补透明 `btn1`、把公共粒子预制体实例化到根节点下（默认 `active=false`）并挂本房间 `ClickToggleEffectFeature`。

| 项 | 要求 |
|---|---|
| 组件 | `ClickToggleEffectFeature`（`Assets/Level{N}/Script/Features/ClickToggleEffectFeature.cs`，命名空间 `Level{N}.Features`）挂根节点；缺文件时生成器只告警不挂组件，需从 Level44 复制并改命名空间，**不要放到公共层** |
| `btn1` | 根节点直接子节点，透明 Image（`alpha=0`、`raycastTarget=1`）+ `Button(Transition=None)` + `ClickButton(index=预制件名)`，尺寸位置对齐 `icon`，并放在最后一位避免被粒子节点挡住点击 |
| 粒子子节点 | 名字固定为 `clickParticle` 值（如 `ITEM_Dryer`），从 `Assets/MainApp/Effect/ParticlePrefab` 公共层查找（**优先带 `UIParticle` 的 `UIPrefabs` 版本**），挂在根节点下、锚点居中、`(0,0)`、缩放 1、默认 `active=false` |
| 组件字段 | `toggleButton=btn1.Button`、`effectRoot=粒子节点`、`statusIndex=1`（占 `statuses[0]`，1 开 / 0 关）、`clickSound` 默认空、`loopSound=clickParticleSound` |
| 行为 | 点击切换开/关：开时激活 `effectRoot`、按粒子类型持续播放（`UIParticle.Play()+StartEmission()`、`Particle2DUGUI.ResetParticle()+Play()`、原生 `ParticleSystem.Play(false)`）并循环播放 `loopSound`；关时停止发射/清空/隐藏粒子并停止循环音；`OnDisable` 收尾并丢弃迟到的音效回调 |
| 存档 | 占 `statuses[0]`（`statusIndex=1`），1 开 / 0 关；`OnLoadStatus` 只恢复粒子持续发射，不爆破、不播音效、不写存档 |
| 差异 | 与 `DragEffectFeature` 不同：单击开关特效在**点击**时启停并持久保存状态，不随拖拽开始/结束启停；不要同时挂 `DragEffectFeature` 实现单击开关 |

### 拖拽触发粒子（DragEffectFeature）

触发条件：PRD「拖拽交互效果」`dragEffect` 出现 **「拖拽时，触发粒子效果」** 类描述，且 `particle1`/`particle2`/`particle3` 中给出形如 **`ITEM_xxx`** 的粒子预制体名（如 44_36/37 抱枕 `dragEffect=拖拽时，触发粒子效果`、`particle1=拖动枕头 ITEM_DragPillow`）。仅存在粒子列但 `dragEffect` 无拖拽粒子描述时不生成。参考实现：`Assets/Level35/Item/35_1089.prefab`（根节点 `DragEffectFeature` + 子节点粒子预制体 `effectRoot`）。

**已由生成器自动处理**（`RoomPrdPrefabGenerator.EnsureDragEffect`）：读 plan 的 `dragParticle`，非空时把公共粒子预制体实例化到根节点下并挂本房间 `DragEffectFeature`。

| 项 | 要求 |
|---|---|
| 组件 | `DragEffectFeature`（`Assets/Level{N}/Script/Features/DragEffectFeature.cs`，命名空间 `Level{N}.Features`）挂物品根节点；缺文件时生成器只告警不挂组件，需从 Level35 复制并改命名空间，**不要放到公共层** |
| 粒子子节点 | 名字固定为 `dragParticle` 值（如 `ITEM_DragPillow`），从 `Assets/MainApp/Effect/ParticlePrefab` 公共层查找，**优先选择带 `UIParticle` 组件的预制体（`UIPrefabs` 优先，如 `ITEM_OpenBox`、`ITEM_Cream`、`ITEM_FreshSpray`、`ITEM_SoapFoam` 都有 UI 版）**，没有 UIParticle 版本时才回退 `Prefabs` 原生版本（如 `ITEM_Candle`、`ITEM_DragPillow`）；挂在根节点下、锚点居中、`(0,0)`、缩放 1、默认 `active=false` |
| `effectRoot` | 指向上述粒子子节点的 `Transform` |
| `rotationTarget` / `dragRotationZ` / `rotationDuration` | 拖拽旋转节点与角度；纯粒子物品保持 `null` / `0` / `0` |
| `effectStopMode` | 枚举 `0 StopEmission / 1 Deactivate / 2 Default`；生成器默认写 `2`（Default：按 `EffectController` 位置自动判断，局部特效立即隐藏，世界/房间特效停止发射保留残余粒子） |
| `loopSound` | 对应 plan 的 `dragParticleSound`，默认空串 |
| 行为 | `OnBeginDrag` 激活 `effectRoot` 并按类型播放：`UIParticle.Play()+StartEmission()`、`Particle2DUGUI.ResetParticle()+Play()`、原生 `ParticleSystem.Play(false)`；可选旋转到 `dragRotationZ` 并播放循环音效；`OnBeforeEndDrag` 停循环音效；`OnEndDrag` 停止发射/隐藏并按需归零旋转；`OnDisable` 立即停效、清粒子、停音效 |
| 朝向镜像补偿 | 拖拽时根节点会因 `DragItem.direct` 切换 `localScale.x` 正负；`LateUpdate` 中按根节点 `lossyScale.x` 符号反向补偿 `effectRoot` 的 `localScale.x` 与 `localPosition.x`，保持粒子世界位置/朝向不随物品朝向镜像（`rotationTarget`/带旋转的特效仍需按美术确认） |
| 存档 | 不占状态位 |

- Level35 版只处理 `UIParticle` 与原生 `ParticleSystem`；Level44 副本补充了 `Particle2DUGUI` 分支（参考 Level8 的 DragEffectFeature），因此可直接驱动 `ITEM_DragPillow` 这类 2D UI 粒子预制体。
- 生成器只保证把粒子预制体挂到根节点并接到 `effectRoot`；粒子偏移、缩放、层级（`SetAsFirstSibling`/`SetAsLastSibling`）、是否需要在松手后延迟隐藏等按美术与交互实测微调。
- 带 `direct` 朝向变化的物品，根节点拖拽时会翻转 `localScale.x`；本房间 `DragEffectFeature` 已在 `LateUpdate` 中补偿 `effectRoot` 的 `localScale.x` / `localPosition.x`，避免粒子位置和朝向跟着镜像，粒子子节点尽量保持居中 `(0,0)` 以免产生额外偏移。
- 粒子仍引用 public `Assets/MainApp/Effect/ParticlePrefab/**` 共享预制体，不复制到房间、不引用其他房间资源。

### 通用_染发 / 洗护品染发（参考 `Assets/Level44/Item/44_88.prefab`~`44_95.prefab`，源头参考 `Assets/Level35/Item2/35_2105.prefab`）

触发条件：PRD「程序_通用规则」同时含 **`通用_旋转角度04_洗护品`、`通用_染发`** 的可倾倒洗护/染发类手持物品（如 44_88~44_95）。拖拽时物品倾斜倒出料流粒子，料流矩形持续接触人形 NPC 的 `Hair` 碰撞体后，把 NPC 头发染成料流颜色并播放换色特效、惊讶表情与音效。

**已由生成器自动处理**（`RoomPrdPrefabGenerator.EnsureHairDye`，在 `EnsureDragEffect` / `EnsureDragVisual` 之后执行）：读 plan 的 `dragParticle`/`dragParticleSound`/`hairDyeColor` 与 `commonRule`，自动配置 `DragEffectFeature` 倾倒参数、料流粒子几何、`hairDyeArea`、本房间 `HairDyeFeature` 挂载与 `flowArea`、粒子 `startColor` 染色值，以及存在 `{编号}_1.png` 时的 `DragVisualFeature`。**`HairDyeFeature.cs` 源码不会自动创建**：缺文件时生成器只告警并跳过挂载，需要先从 Level44 复制并改成本房间命名空间；染发逻辑全部在 Feature 内，不要写进 `DragItem{N}`。

| 项 | 要求 |
|---|---|
| 房间 Feature 副本 | `Assets/Level{N}/Script/Features/HairDyeFeature.cs`，命名空间 `Level{N}.Features`；从 `Assets/Level44/Script/Features/HairDyeFeature.cs` 复制并改命名空间，禁止引用其他房间组件；挂**物品根节点**，通过 `IDragItemBeginDragHandler` / `IDragItemBeforeEndDragHandler` 接收回调 |
| 料流粒子 | 取实际的 `ITEM_xxx` 料流粒子（不要取 `NPC_HairColor`）：44_88~93/95 为 `ITEM_Cream`，44_94 为 `ITEM_SerumDrips`；由 `dragParticle` 交 `EnsureDragEffect` 实例化到根节点下并挂 `DragEffectFeature`，粒子默认 `active=false` |
| `DragEffectFeature` | `rotationTarget = icon`、`dragRotationZ = -135`（按美术倾倒方向可改成正角度）、`rotationDuration = 0.2`、`effectRoot = 料流粒子节点`、`effectStopMode = Default(2)`、`loopSound = object_oil_pour_loop` |
| 料流粒子节点几何 | 挂在根节点下、不随 `icon` 旋转；倾倒后出料口在右下方。参考 35_2105（根 129×222 → `anchoredPosition(81, -93)`、`sizeDelta(172, 121)`），按比例换算：`anchoredPosition = (0.628w, -0.419h)`、`sizeDelta = (1.333w, 0.545h)`，`anchor/pivot` 居中 |
| `hairDyeArea` | 料流粒子节点下的子节点（Layer `5`，只带 `RectTransform`），`pivot = (0.5, 1)`、`anchoredPosition = (0, 0)`、`sizeDelta = (0.279w, 0.541h)`，表示从出料口向下延伸的料流范围；`HairDyeFeature.flowArea` 指向它（留空时按子节点名 `hairDyeArea` 查找）；不在预制件中挂碰撞体或图片 |
| 染发颜色 | 取自 plan 的 `hairDyeColor`（空串保留粒子默认色）；生成器覆盖嵌套粒子 `InitialModule.startColor.maxColor/minColor`（min = `0.68 × max`），`HairDyeFeature` 运行时读 `main.startColor.colorMax`（Alpha 置 1）；模型按各物品美术主色分别填写（44_88 青、44_89 浅蓝、44_90 米棕、44_91 淡黄、44_92~95 粉系） |
| 两态贴图 | PRD 美术note 为「2种状态：开/关」「放置/拖起」且存在 `{编号}_1.png` 时挂本房间 `DragVisualFeature`：`targetImage = icon 的 Image`、`restingSprite = {编号}.png`、`draggingSprite = {编号}_1.png`（44_88/90/91/92/95）；单图物品（44_89/93/94）不挂 |
| `DragItem` | `canDrink = 0`、`canHand = 1`、`pickSound = item_pick_light_`、`dropSound = item_drop_light_`；普通物品 `UGUIDrag.triggerType = Point`、`triggerRange = (1, 1)`、`dragOffset = (0, 60)` |
| 行为 | 拖拽时 `DragEffectFeature` 旋转 `icon` 并播料流粒子/循环音效；`HairDyeFeature` 以 `Physics2D.OverlapBox` 检测料流矩形内的 `Hair` 碰撞体，只接受人形体型（Adult/Kid/Baby/Senior/Toddler），需持续接触 `1s`；若颜色与 `modelSpine.Data.hairColor` 相同则跳过；变色时调用 `ChangeSlotColor(BodyParts.Hair, color)`、更新 `Data.hairColor`、`SaveData()`、`PlayHairChangeEffect(color, color × 0.8)`（激活 `eff_hairchange`，`smoke1 = 发色`、`smoke2 = 发色×0.8`，`MagicDust` 星星随激活播放）、`PlaySurprisedAnim()`（临时表情 `6`），并延迟 `0.5s` 播放 `object_new_bling` |
| 音效 | 拖拽循环音 `object_oil_pour_loop`（`DragEffectFeature.loopSound`）；染发完成音 `object_new_bling`（`HairDyeFeature` 内延迟 0.5s）；`NPC_HairColor` 粒子挂在 NPC 预制件上，不在物品预制件重复生成 |

- 生成器自动部分：`DragEffectFeature`（`rotationTarget=icon`、`dragRotationZ=-135`、`rotationDuration=0.2`、`effectStopMode=Default(2)`、`loopSound` 取 `dragParticleSound`，为空时默认 `object_oil_pour_loop`）、料流粒子节点几何、`hairDyeArea` 与 `HairDyeFeature.flowArea`、`HairDyeFeature` 挂载、粒子 `startColor`（`hairDyeColor`）、`DragItem`（`canDrink=0`、`item_pick_light_`/`item_drop_light_`）、存在 `{编号}_1.png` 时的两态 `DragVisualFeature` 与 `restingSprite`/`draggingSprite`。
- 判定条：只有同时出现 `通用_旋转角度04_洗护品` + `通用_染发` 才按本节补齐；普通「拖拽时，触发粒子效果」且无染发规则的行仍只按「拖拽触发粒子」挂 `DragEffectFeature`。
- 房间隔离：`HairDyeFeature`、`DragEffectFeature`、`DragVisualFeature` 都必须用本房间 `Assets/Level{N}/Script/Features` 副本；料流粒子引用公共 `Assets/MainApp/Effect/ParticlePrefab`（`UIPrefabs` 优先）。
- 生成后需按美术复核：`dragRotationZ` 正负与倾倒方向、料流粒子与 `hairDyeArea` 位置/尺寸、各物品染色值 `hairDyeColor` 是否贴合、两态贴图切换时机。

### 嘴唇变色 / 涂口红（LipColorFeature，参考 `Assets/Level21/Script/DragItem21.cs` 的 `21_2122`）

触发条件：PRD「拖拽交互效果」`dragEffect` 出现 **「拖拽到npc脸上可以涂口红」** 等嘴唇变色描述（如 44_162 口红）。拖拽口红类物品悬停到 NPC 脸部嘴部（`Mouth` 碰撞体）时，把角色唇色改为设定颜色并保存；离开或结束拖拽时停止循环音效。

**已由生成器自动处理**（`RoomPrdPrefabGenerator.EnsureLipstick`）：读 plan 的 `lipColor`，非空时挂本房间 `LipColorFeature` 并写入唇色，同时清掉模板继承的 `DragItem.canDrink`。**`LipColorFeature.cs` 源码不会自动创建**：缺文件时生成器只告警并跳过挂载，需要从 Level44 复制并改成本房间命名空间；嘴唇变色逻辑全部在 Feature 内，不要写进 `DragItem{N}`。

| 项 | 要求 |
|---|---|
| 房间 Feature 副本 | `Assets/Level{N}/Script/Features/LipColorFeature.cs`，命名空间 `Level{N}.Features`；从 `Assets/Level44/Script/Features/LipColorFeature.cs` 复制并改命名空间，禁止引用其他房间组件；挂**物品根节点**，通过 `IDragItemHoverColliderHandler` / `IDragItemHoverColliderOutHandler` / `IDragItemBeforeEndDragHandler` 接收回调 |
| `lipColor` | 唇色，来自 plan 的 `lipColor`（`#RRGGBB`，Alpha 恒为 1；默认 `#F35A96` 与 Level21 口红一致）；生成器写入 `LipColorFeature.lipColor` |
| `brushSoundPrefix` | 悬停涂口红时的循环音效前缀，默认 `object_makeup_brush_`，运行时在 `1~4` 中随机选一；离开嘴部、拖拽结束或组件禁用时立刻停止 |
| 检测目标 | 只接受名字为 `Mouth` 的碰撞体（通过 `GetComponentInParent<NewDragToolPlayer>()` 找 NPC），排除道具自身子节点；仅人形体型（Adult/Kid/Baby/Senior/Toddler）、带 `StandardHumanModelSpineManager`、非睡眠（`state != "sleep"`）且不在侧栏预放置状态的物品生效 |
| 行为 | 进入 `Mouth` 悬停后若目标变化则起循环音效；调用 `ChangeSlotColor(ModelSpineManager.BodyParts.Mouth, color)`、写回 `Data.mouthColor` 并 `SaveData()`；颜色与角色 `mouthColor` 相同则跳过；不消耗口红、不改变物品位置与外观 |
| `DragItem` / `UGUIDrag` | `canDrink = 0`、`canHand = 1`；普通物品 `UGUIDrag.triggerType = Point`、`triggerRange = (1, 1)`、`dragOffset = (0, 60)` |
| 美术复用 | PRD `artNote=复用` 且无 `{编号}.png` 时，plan 填 `artName`（如 44_162 填 `2122` 复用 `Assets/Level44/Texture/room4/2122.png`，根/`icon` 尺寸按该贴图 `44×120`） |

- 生成器自动部分：`LipColorFeature` 挂载与 `lipColor` 回填、`DragItem.canDrink=0`、`ApplyArt` 支持 `artName` 复用贴图。
- 存档：复用角色数据 `PlayerData.mouthColor`（`StandardHumanModelSpineManager.ApplySlotColor` 同时染色并写数据），口红物品本身不占状态位。
- 房间隔离：`LipColorFeature` 必须用本房间 `Assets/Level{N}/Script/Features` 副本，不要放到公共层；音效沿用公共 `object_makeup_brush_1~4`。
- 生成后需按美术复核：口红根/`icon` 尺寸、`BoxCollider2D` 与贴图一致，按需微调 `lipColor`。

### 单击拆袋生成物品（不可复原，UnwrapFeature）

触发条件：PRD「单击交互效果」`click` 含 **「单击可拆袋掉落袋中物品（新物品生成），无法复原」** 类描述。数据/美术参考 `35_2025` 包装与 `35_2026` 内容物；实现参考 Level35 的 `UnwrapFeature`（`35_2112.prefab`）。

**前提**：产出物品的 PRD id 必须由用户指出；用户未给出时必须先询问，禁止按名称猜测。

**已由生成器自动处理**（`RoomPrdPrefabGenerator.EnsureClickUnwrap`）：读 plan 的 `clickUnwrapItemId`，非空时补透明 `btn1`、挂本房间 `UnwrapFeature` 并回填字段；字段为空但 click 命中时只告警提示先向用户确认 id。

| 项 | 要求 |
|---|---|
| 组件 | `UnwrapFeature`（`Assets/Level{N}/Script/Features/UnwrapFeature.cs`，命名空间 `Level{N}.Features`）挂物品根节点；缺文件时告警跳过，需从 Level35 复制并改命名空间，**不要放公共层** |
| `openButton` | 透明 `btn1` 的 `Button`（`Image alpha=0`、`raycastTarget=1`、`ClickButton.index=预制件名`），尺寸位置对齐 `icon` |
| `contentsTemplate` | 产出物品预制件（由 `clickUnwrapItemId` 解析为 `Assets/Level{N}/Item/{N}_{id}.prefab`）；找不到时告警跳过 |
| `openingEffect` | 可选拆袋粒子 Transform，由 `clickUnwrapParticle` 从 `Assets/MainApp/Effect/ParticlePrefab` 挂为子节点，默认 `active=false`，拆开时迁移到新物品上播放 |
| `openSound` | 默认 `object_package_bag_open` |
| 行为 | `OnCSCall` 忽略侧栏、关闭小箱和重复点击；`UpdateFinishInfo(Spawn)` → `FeatureUtility.CreateRoomItem` 在原位/原父节点（保留手持）生成新物品 → 播拆袋音效与粒子 → `DeleteItem` + `RemoveUnit` 删除包装并销毁自身；**不可复原**、不写开关状态 |

- 若源行同时带 `通用_吃`/`通用_拆袋`（如 44_71~74 咖啡袋/咖啡罐、35_2031），源物品仍按食物处理：`EnsureFood` 生成 `Pack` 状态节点与 `FoodComponent`（`canEat=1`、`packId=预制件名`、`rawId/cookedId=产出物`），参考 35_2031；单击拆袋仍由 `UnwrapFeature` 生成内容物并删除包装本体，两者并存。产出的内容物预制件按自己的 `commonRule` 生成食物/饮品结构。
- 拆袋按钮范围、粒子位置按美术微调；新物品落位沿用 `FeatureUtility.CreateRoomItem` 的手持/物理规则。

### 单击生成物品（ClickSpawnFeature）

触发条件：PRD「单击交互效果」`click` 含 **「单击生成奶油」**、**「单击可生成新物品【抽纸】」** 等类似描述（源物品保留，可重复/无限次生成）。实现参考 Level35 `PaperDispenserFeature`（`35_2040.prefab` 生成 `35_3075.prefab`）。

**前提**：产出物品的 PRD id 必须由用户指出；用户未给出时必须先询问，禁止按名称猜测。

**已由生成器自动处理**（`RoomPrdPrefabGenerator.EnsureClickSpawn`）：读 plan 的 `clickSpawnItemId`，非空时补透明 `btn1`、挂本房间 `ClickSpawnFeature` 并回填字段；字段为空但 click 命中时只告警提示先向用户确认 id。

| 项 | 要求 |
|---|---|
| 组件 | `ClickSpawnFeature`（`Assets/Level{N}/Script/Features/ClickSpawnFeature.cs`，命名空间 `Level{N}.Features`）挂物品根节点；缺文件时告警跳过，需从 Level35 `PaperDispenserFeature` 复制并改命名空间，**不要放公共层** |
| `spawnButton` | 透明 `btn1` 的 `Button`，尺寸位置对齐 `icon` |
| `spawnItemId` | 产出物品在房间物品包内的资源名 `{N}_{id}`（由 `clickSpawnItemId` 解析） |
| `spawnLocalPosition` | 相对源物品根节点的生成位置，生成器占位 `(0, icon 高 × 0.3, 0)`，需按美术微调 |
| `registerOnSpawn` / `disableNestedItemPhysics` | 生成后是否登记房间物品列表 / 是否禁用生成物子物品物理；默认 `true` / `false` |
| `spawnSound` | 生成音效，默认 `object_new_bling` |
| 行为 | `OnCSCall` 忽略侧栏、关闭小箱；异步从 `level{N}/level{N}_items.unity3d` 加载 `spawnItemId`，在源物品下按 `spawnLocalPosition` 实例化后挂到 `controller.cont` 交给物理下落，初始化 `data`/控制器/光照/刚体并 `SaveData`；源物品**保留不删除**；`OnDisable` 作废未完成的异步加载请求；不占存档位 |

- 产出物品预制件需已生成并在 `level{N}_items.unity3d` 中；不在时生成器告警，需先补齐产出物品。

### 通用_素材变化01 / 02（拖拽换图与折叠状态）

这两类规则是「程序_通用规则」对拖拽外观的语义约定，组件统一放在本房间 `Assets/Level{N}/Script/Features`（不要引用别的房间脚本）。`EnsureDragVisual` 会自动挂本房间 `DragVisualFeature` 并回填 A/B 贴图；若根节点另有持久状态组件实现 `IDragVisualRefreshHandler`，拖拽结束后由接口刷新最终显示。

#### 通用_素材变化01_拖拽（服装配饰、毛巾类）

规则：拖拽前与拖拽后显示素材 A，**拖拽中替换为素材 B**；如毛巾拖拽前是折叠态、拖拽中展开、拖拽后恢复折叠；又如拖拽时盖子打开的洗护用品。

**已由生成器自动处理**（`RoomPrdPrefabGenerator.EnsureDragVisual`）：读 `commonRule` 含 `通用_素材变化01_拖拽` 时，挂本房间 `DragVisualFeature`，回填 `targetImage=icon 的 Image`、`restingSprite={编号}.png`（A）、`draggingSprite={编号}_1.png`（B）；贴图或 Feature 缺失时告警跳过。

| 项 | 要求 |
|---|---|
| 组件 | `DragVisualFeature`（`Assets/Level{N}/Script/Features/DragVisualFeature.cs`，命名空间 `Level{N}.Features`）挂物品根节点；缺文件时告警跳过，需从 Level8 复制并改命名空间，**不要放公共层** |
| `targetImage` | 需要换图的 `Image`，默认取 `icon` 的 `Image` |
| `restingSprite` | 静置/拖拽结束素材 A，取 `{编号}.png`（如 `142.png`） |
| `draggingSprite` | 拖拽中素材 B，取 `{编号}_1.png`（如 `142_1.png`） |
| 行为 | `OnBeginDrag` 切到 `draggingSprite` 并 `SetNativeSize`；`OnBeforeEndDrag`/`OnEndDrag`/`OnDropFromHand`/`OnPutInRoom`（仅拖拽中）恢复 `restingSprite`；`OnDisable` 兜底恢复 A 并清拖拽标记 |
| `IDragVisualRefreshHandler` | 恢复 A 后若根节点实现该接口（如 `TwoButtonOpenCloseFeature`），调用 `RefreshVisualAfterDrag()` 由持久状态组件刷新最终显示；否则保持 A。接口方法不写存档、不播音效 |
| 存档 | 不占状态位；Feature 只管理拖拽临时外观，不实现 `OnLoadStatus` |

- 项目参考实现（供新房间复制参考）：`Assets/Level8/Script/Features/DragVisualFeature.cs`（`8_1073.prefab`，最简单 A/B 换图）、`TowelFeature`（`8_1161` 等毛巾）、`FoldableComponent`（`36_132`/`38_2103`，拖拽中展开的毛巾语义）、`PropVisualFeature`（Level43，双素材 + 放置面/手持/水中切换）。
- Level44 现状：`44_142` 钥匙已挂 `DragVisualFeature`（`targetImage=icon`、`restingSprite=142.png`、`draggingSprite=142_1.png`）；`44_5` 瑜伽垫已挂 `DragVisualFeature`（`targetImage=icon`、`restingSprite=5.png` 展开、`draggingSprite=5_1.png` 折叠）并配合本房间 `YogaMatFeature` 实现 `IDragVisualRefreshHandler` 接口按落点刷新（已移除 `TwoButtonOpenCloseFeature`/`openbtn`/`closebtn`/`icon_1` 及 `statuses[0]` 开合存档）；`44_151` 浴球、`44_152` 毛巾（以及各穿戴 `clothes_*`）带该规则但尚未生成，生成时会自动挂 `DragVisualFeature`。
- 若物品同时有 `通用_朝向变化`（如 44_142 钥匙），换图逻辑要保留 `DragItem.direct` 的镜像缩放，不要覆盖根节点 scale。

#### 通用_素材变化02_拖拽+放置位置（瑜伽垫类）

规则：拖拽前与拖拽后的素材取决于**放置位置**（如瑜伽垫在地面为展开态，堆叠、收纳、放台面为折叠态），**拖拽中统一为素材 A（折叠态）**；折叠状态时上方不可堆叠，展开状态时上方可堆叠；一旦被堆叠，则该物品不可被拖动。

**已由生成器部分处理**（`RoomPrdPrefabGenerator.EnsureDragVisual`）：`commonRule` 含 `通用_素材变化02_拖拽+放置位置` 时，同样自动挂本房间 `DragVisualFeature`（`restingSprite={编号}.png`、`draggingSprite={编号}_1.png`），拖拽中显示折叠图、结束后默认恢复并由 `IDragVisualRefreshHandler` 刷新；但按落点自动换图、堆叠区开关和“被堆叠不可拖动”仍需人工补房间 Feature。

| 项 | 要求 |
|---|---|
| 拖拽中素材 | `DragVisualFeature` 自动配置：`draggingSprite` 为折叠态 `{编号}_1.png` |
| 落点状态 | 地面展开、堆叠/收纳/台面折叠；按落点父节点判定：父节点为 `Collider2DTool.colLayer=="0"` 且不在 `DragItem` 祖先下（含 `Content/floor`、地毯等 colLayer 0 落点）时展开，其余（台面/收纳/堆在其他物品上/手持/侧栏/箱内）折叠；拖拽中、`isMoving`/`IsJumping` 过渡期间不切换，等落位回调或回弹结束后收口 |
| 尺寸同步 | 展开/折叠切换时同步根 `RectTransform`、`icon`、根 `BoxCollider2D` 尺寸为对应贴图尺寸（`5.png` 784×223 / `5_1.png` 127×323），并按**底边保持不变**平移根节点，位置变化后调用 `SaveData()` 持久化；首次读档初始化只改尺寸不平移 |
| 堆叠限制 | 折叠时关闭上方堆叠区（`collider` 的 `BoxCollider2D.enabled=false`）及三个角色交互区，展开时开启；被其他物品堆叠（`collider` 下有 `DragItem` 子节点）或被角色占用（`sleeproom`/`yogaroom`/`sitroom` 任一 `childCount>0`）时禁用 `UGUIDrag.enabled=false` 禁止拖动，解除后自动恢复 |
| 44_5 现状 | 本房间 `YogaMatFeature` + `DragVisualFeature`（拖拽中折叠图）；已移除 `TwoButtonOpenCloseFeature`、`openbtn`/`closebtn`、`icon_1`，不再占 `statuses[0]`；`canHand` 不限（被拿到 NPC 手上时因不在落点而折叠）；`YogaMatFeature` 通过 `DragItemFeatureDispatcher` 回调 + `Update` 兜底轮询同步形态与拖动禁用状态 |
| 44_5 三区域 | 左 `sleeproom`（`SleepRoomProfile`，触发躺下）、中 `yogaroom`（公共层 `MainApp.YogaRoomProfile`，`animIndex=25` 对应 `25yujia2`，角色 `state="yoga"` 并循环播放）、右 `sitroom`（`SitRoomProfile`，`sitType=0` 触发坐下）；三个节点均为根节点直接子节点、Layer 5、各自 `BoxCollider2D` 独立占位，折叠时随 `interactionColliders` 禁用，展开时启用；公共层 `SupportedRoomType.yogaroom` 按 `room.childCount == 0` 保证每区限 1 人且可同时有人，有人占用时瑜伽垫不可拖动。初始为 `Menu.prefab` 侧栏占位（`StreamingAssets/Level44_itemdata.json` 无 44_5 预设记录），首次从侧栏拖入房间。 |

- `PropVisualFeature`（Level43）是最接近的通用参考：`restingSprite`/`alternateSprite` 表示两种放置态，`changeWhileDragging` 可让拖拽中固定用 alternate（折叠）素材，`restingInteraction`/`alternateInteraction` 切换堆叠/交互碰撞区，`HasStackedChildren()` 在有堆叠子物时禁止切到 alternate（保持折叠外观并保留层级），还会同步根尺寸、碰撞盒与 `triggerRange`。限制：`alternateSurface` 只支持单个父节点名，不能直接表达“地面展开 vs 台面/收纳折叠”的多落点分类；也没有“被堆叠后不可拖动”的完整限制。
- `FoldableComponent` / `TowelFeature` 实现了放置位置驱动的折叠，但拖拽中是**展开**（毛巾语义），与 02 的拖拽中折叠相反，不能直接套用。
- 结论：项目内**没有跨房间通用的 02 组件**；Level44 `44_5` 已落地完整参考实现 `Assets/Level44/Script/Features/YogaMatFeature.cs`（按落点 colLayer 0 判地面、同步根/icon/根碰撞盒尺寸并保持底边、开关堆叠区与角色区、被堆叠或被角色占用时禁用 `UGUIDrag`、拖拽中与回弹过渡延后收口）。后续房间生成瑜伽垫类物品时，按规则复制到本房间 `Script/Features` 并改名/改命名空间（禁止跨房间引用），保持 `通用_堆叠` 的台面结构与可坐/卧区域规则。

### btnFlip（「装修模式下能否翻转=Y」才建，参考 `Assets/Level35/Furniture2/35_2096.prefab`）

该结构**已由生成器自动处理**（`RoomPrdPrefabGenerator.EnsureBtnFlip`）：`flip=Y` 时按上表建节点并回填引用，`flip=N` 时删掉模板继承来的 `btnFlip`。下表是生成结果与人工校验的基准。

| 项 | 要求 |
|---|---|
| 节点 | `btnFlip`，挂在 **`icon` 下**（不是根节点子节点），名字固定；**默认 `active=false`**（`DragFurniture{N}` 在装修模式按 `isDecorate && !notDecorate && !notFlip` 自行打开） |
| RectTransform | `263×268`（固定尺寸），`x=0` 居中，`y = icon 高 / 2 + 206`（即 icon 顶部再往上 206） |
| 自身 `Image` | sprite 用公共资源 `Assets/MainApp/UI/Button/23.png`，`color.a ≈ 0.0039`（1/255，只做点击命中），`raycastTarget=1` |
| `Button` | `Transition = None`，`TargetGraphic = 自身 Image` |
| `ButtonScale` | `Assets/Packages/GameKit/Utils/ButtonScale.cs`：`type=0`、`baseScale=0`、`changeScale=0.1`、`during=0.5`、`on=1` |
| 子节点 `Image` | 必须有一层同名 `Image` 子节点：`263×268 @ (0,0)`、同 sprite（23.png）、`color.a=1`、`raycastTarget=0`，挂 `NightLight`（`Assets/Script/NightLight.cs`，夜间呼吸发光）——**真正显示翻转图标的是这一层**，父节点那层只是透明命中区 |
| 引用 | 必须回填 `DragFurniture{N}.btnFlip` 指向 `btnFlip` 节点 |

- **默认关闭**：预制件里 `btnFlip` 必须是 `active=false`，进入装修模式后由 `DragFurniture{N}` 打开；保持默认激活会在非装修模式下也露出翻转按钮（还可能挡住别的东西的点击）。
- **不要挂 `ClickButton`**：翻转由 `DragFurniture` 在 `Awake` 里自己绑 `Button.onClick`，多挂 ClickButton 会额外走 ClickEvent 分发。
- 生成器实测：44_84 `y=432.5`（453/2+206）、44_101 `y=657.5`（903/2+206）、44_106 `y=516.5`（621/2+206）、44_108 `y=430.5`（449/2+206），均已写入 23.png + ButtonScale + NightLight 并回填 `btnFlip`。
- 参考件 35_2096：美术 `442×733`（`icon @ (-85, 335)`）、`btnFlip 263×268 @ (0, 572)`＝`733/2 + 206`，其下 `Image` 层 `alpha=1` 并挂 `NightLight`。


### 书籍类物品（参考 `Assets/Level35/Item/35_3108.prefab`）

书籍是「可平放、可竖放、手持可展开、可互相堆叠」的特殊物品，结构不能直接用普通物品模板。参考件 `35_3108` 为 `178×63`、竖放，`UGUIDrag.UILossyScale = 0.00244`。该结构**已由生成器自动处理**（`RoomPrdPrefabGenerator.EnsureBook`）：识别条件是「`kind=item` 且名称含『书』」，按 `{编号}.png` 的尺寸比例重建，缺贴图时只告警并转人工。

| 节点 / 组件 | 要求 |
|---|---|
| 根节点 | `RectTransform 178×63` + `Image`（`alpha=0`、`raycastTarget=1`）+ `UGUIDrag` + `Rigidbody2D` + `BoxCollider2D` + `DragItem{N}` + `BookFeature` |
| 根 `BoxCollider2D` | 只覆盖书脊一侧：`size 30.64×62.88`、`offset x=-73.57`、`isTrigger=1`（不是整本书的矩形） |
| `icon` | 与 root 同尺寸，`Image.alpha=0`（透明占位，合上的封面画在 `close` 上） |
| `close` | 与 root 同尺寸，合上封面图，默认激活 |
| `open` | `172×205`、`y=71.1`（手持展开页），默认隐藏；`BookFeature` 在 `HandL/HandR` 下自动切换 `open`/`close`，右手会按 `scale.x=-1` 镜像 |
| `collider` | `RectTransform 160×7.2`、`y=15.3`；`BoxCollider2D 192×67.85`；挂 `Collider2DTool{N}`（`colLayer=4`、`isContainer=1`）——书之间靠它互相收纳堆叠 |
| `size` | `180×0`（只限宽，开口宽度略大于书宽） |
| `DragItem{N}` | `ColLayers = 0,3,4`、`canHand=1`、`pickSound=item_pick_paper_`、`dropSound=item_drop_paper_` |
| `UGUIDrag` | `rayCastMask=33`、`triggerType=Range`、`sendHoverEvent=1`、`dragOffset=(0,60)`、`isDragOriginPoint=1` |
| `BookFeature` | `rotationAngle=90`、`rotationTime=0.25`、`openable=1`、`floorBottom=-1010` |

- `BookFeature` 在公共层 `Assets/Script/NewDecorate/Feature/Book/BookFeature.cs`，**不用复制到房间**（跨房间复用只能放在公共层，这类组件本身就在公共层）。
- **`triggerRange` 不能按 Load Rect Transform 得到**：书籍拖起时会旋转 90° 竖放，判定框按「高 × 宽」的顺序换算，即 `(书高 × UILossyScale, 书宽 × UILossyScale)`（35_3108 = `(0.15372, 0.43432)`）。生成器已自动按此公式写入；人工调尺寸时也要按同样规则重算，直接点 Load Rect Transform 会得到宽高颠倒的 `(0.43432, 0.15372)`，导致悬停/落位判定错位。
- 生成器使用的比例（基准 35_3108，`w×h` 为贴图尺寸）：`close` = `w×h`；`open` = `0.966w × 3.254h @ (0, 1.129h)` 默认隐藏；根 `BoxCollider2D` = `0.172w × 0.998h`、`offsetX=-0.413w`、trigger；`collider` 矩形 = `0.899w × 0.114h @ (0,0.243h)`，其 `BoxCollider2D` = `1.079w × 1.077h`、`offsetX=-0.413w`；`size` = `1.011w × 0`；`dragOffset=(0, 0.952h)`、`rayCastMask=33`。
- 竖放只在容器带 `LongItemPlacement` 且 `IsKeepVerticalItem=1` 时触发；其他落点保持 0°平放。
- 书本堆叠的碰撞体由 `BookFeature` 在运行时按「平放且 0°」开关，不要手工禁用/启用 `collider` 下的碰撞体。
- 手持展开靠 `openable=1` + `open`/`close` 两个节点，缺任一节点该功能静默失效。


可坐家具（凳子、椅子、沙发、长凳、坐墩、马桶）需要额外的角色入座区域，参考 `Assets/Level44/Furniture/44_20.prefab`（板凳）：

**已由生成器自动处理**（`RoomPrdPrefabGenerator.EnsureSitRoom`）：读 plan 行的 `sitType`（`stool`/`toilet`/`sofa`），有值才补 `sitroom` 并写对应枚举（`0`/`1`/`2`）；空串不处理，所以手持物品（如 148 小凳子）只要计划里留空就不会被处理。已存在 `sitroom` 时只回填 `SitRoomProfile` 字段，不改几何。**类型判断由生成计划时的模型完成，生成器不做名称推断。**

生成比例来自 44 现有可坐家具实测（44_30 / 44_34 / 44_35）：

| 项 | 要求 |
|---|---|
| 节点 | `sitroom`，根节点直接子节点，名字固定（角色按节点名前缀识别） |
| Layer | `5` |
| RectTransform | 宽 `0.7×美术宽`、高 `0.27×美术高`；`AnchoredPosition.y = 0.47×美术高 − 根高/2`，`x=0` |
| `BoxCollider2D` | 与 RectTransform 同尺寸，`isTrigger` 关闭 |
| 组件 | `SitRoomProfile`（公共层 `Assets/Script/Common/SitRoomProfile.cs`，命名空间 `MainApp`） |
| `SitRoomProfile.sitType` | plan 的 `sitType` 映射：`stool`→`0`、`toilet`→`1`、`sofa`→`2` |
| `SitRoomProfile.sitLocalY` | 角色 `sitAlignPos` 的目标 Y，默认 `0` |

- `sitroom` 只挂 `BoxCollider2D` + `SitRoomProfile`，不挂 `Collider2DTool`，不参与物品落位。
- 实测参考：44_20 `176×72 @ y=163.59`、44_30 `205.87×89.5 @ y=182.25`、44_34 `247×117.53 @ y=182.89`、44_35（沙发）`1420.41×214.41 @ y=286.79`；44_20 的 `collider_1` 才是 `100×30 @ y=185.7`，别把这两个数搞混。
- 生成是启发式：座面高度/宽度仍要按美术实测微调，尤其躺椅、转角沙发。
- 只读模式下只把「需要 sitroom」写进待补清单，不得直接给预制件加节点。

### 垃圾桶（基础版无开合；开合参考 `Assets/Level35/Furniture2/35_2005.prefab`）

垃圾桶/马桶的核心只有一件事：根节点下放一个名字固定的投放区，物品拖进即被删除。**默认不做开盖/合盖开关**，投放区常开；只有 PRD 明确要求「可开盖 / 开盖才能扔」时才加开合组件。

**已由生成器自动处理**（`RoomPrdPrefabGenerator.EnsureSpecialAreas`）：读 plan 行的 `specialArea`（`trashroom`/`toiletroom`/空串），有值就补对应节点；已存在同名节点时跳过，不改几何。**该字段由生成计划时的模型按道具名称判断填写，生成器不做名称推断。**

| 节点 / 组件 | 要求 |
|---|---|
| 根节点 | Floor 家具（底部交互薄条 `Image alpha=0`、`raycastTarget=1`）+ `UGUIDrag` + `DragFurniture{N}`；**不挂 `FrameOpenCloseFeature` / `TrashCanFeature`** |
| `icon` | 家具整图、`y=(美术高-根高)/2`、`Image.raycastTarget=1`（必须可命中；35_2005 老件是 0，新生成统一 1） |
| `outline` | `Image + MyOutline`、材质 `outline.mat`，默认隐藏 |
| `trashroom` | 根节点直接子节点，名字固定；`BoxCollider2D isTrigger=1`、Layer `5`；不加 `Collider2DTool`；默认 `active=true`；生成尺寸 `(美术宽+2, 0.474×美术高) @ y=0.843×美术高−根高/2`（35_2005 为 `225×129 @ (0,208.9)`） |
| `toiletroom` | 同上但尺寸 `(0.75×美术宽, 0.28×美术高) @ y=0.45×美术高−根高/2`（马桶取桶身中部，按美术微调）；常开 |

- 投放识别只看碰撞体名字：`DragItem` 里 `trashroom` 直接删（`isLikeFurniture`、名字含 `_small_`、`SmallBoxFeature`、子级 `NewDragToolPlayer` 除外）；`toiletroom` 只对 `canHand=1` 的物品生效，且两者都会在 `sitroom` 有人时跳过删除。
- `trashroom` 播 `PlayTrashSqueezeAnimation()`（1.12/0.9 回弹）+ `object_dustbin_dump`；`toiletroom` 不挤压、播 `object_toilet_dump`（14_56 的垃圾桶也走 toilet 音）。都在公共逻辑里，房间不要重复实现。
- 马桶同时会被 `EnsureSitRoom` 补 `sitroom`（`sitType=1`），两个节点可并存。
- 点击/描边等基座行为由 `DragFurniture{N}` 负责；基础版没有按钮节点、没有存档位占用。35_2005 额外挂了 `UIPolygonRaycastFilter` + 一个禁用态 `PolygonCollider2D` 把点击裁成桶轮廓，属可选件；不挂就用矩形透明区。

要做「开盖才能扔」（35_2005 的做法）时再加，未明确要求不要加：

| 节点 / 组件 | 要求 |
|---|---|
| `cabinet` | 纯分组节点；`door1`/`btn1`/`btn2` 挂在其下 |
| `door1` | `AnimFrame`（`type=1`、`isLoop=0`、`isReverse=0`、`movetime=0.5`），子节点为开盖帧图 `1..N`，默认只激活第 1 帧 |
| `btn1` | 合盖态点击区（默认激活）：透明 `Image`（`alpha=0`、`raycastTarget=1`、约 `170×62`）+ `Button` + `ClickButton(index=预制件名)`，对齐盖顶 |
| `btn2` | 开盖态点击区（默认隐藏）：同上，约 `189×62`，对齐盖面 |
| `trashroom` | 改为**默认 `active=false`**，开盖才启用 |
| `FrameOpenCloseFeature` | `openButton=btn1.Button`、`closeButton=btn2.Button`、`frameAnimation=door1.AnimFrame`、`statusIndex=1`（占 `statuses[0]`，1 开 / 0 关）、`openSound=object_closet_open`、`closeSound=object_closet_close`、`restoreStatusOnLoad=1` |
| `TrashCanFeature` | `openCloseFeature` 指向上面的开合组件，`storageArea` 指向 `trashroom` 节点 |

- `TrashCanFeature`（`Assets/Level{N}/Script/Features`）只把 `FrameOpenCloseFeature.StateApplied` 转成 `storageArea.SetActive(isOpen)`，并在 `OnEnable` 用 `HasAppliedState` 补同步；读档走 `FrameOpenCloseFeature.OnLoadStatus`（无音效、不写档），所以读档为关时投放区必为关闭。
- `btn1`/`btn2` 是同一块盖子的两个互斥点击区：`ApplyState` 里 `openButton.SetActive(!isOpen)`、`closeButton.SetActive(isOpen)`，合盖只亮 `btn1`（点它开盖），开盖只亮 `btn2`（点它合盖）；注意 `btn1` 是**开盖**按钮、`btn2` 是**合盖**按钮，命名与「当前状态」相反。
- 两个按钮都必须挂 `ClickButton`：`Button` 没有 `ClickButton` 就没有 `onClick` 监听，点击不会进入 `UIController.OnCSCall → ClickEvent → ClickEventFeatureDispatcher`。`index` 按约定填预制件名（房间胶水层可能按 `num` 做特殊分支），但开合的按钮识别靠 `obj == openButton.gameObject / closeButton.gameObject`，与 `index` 内容无关。
- 可坐垃圾桶等混合家具：`trashroom` 与 `sitroom` 可并存，各自独立判定。

### 柜门 / 抽屉开合（PRD「单击交互效果」含「单击可打开/关闭柜门」或「单击可打开/关闭抽屉」时加一套）

**判断由模型读 PRD 的「单击交互效果」列完成**：出现「单击可打开/关闭柜门」「单击可打开/关闭抽屉」（同义表述如「单击打开柜门/抽屉」「点击开关柜门」也算）时，在 plan 行填 `openClose`（`cabinet` / `drawer`）与 `openCloseCount`（份数，默认 1），生成器据此补齐下图整套结构。**文本判断不做正则、不由生成器识别**（生成器只读这两个字段）；只读模式下只写进待补清单，不动预制件。

该结构**已由生成器自动处理**（`RoomPrdPrefabGenerator.EnsureCabinetOpenClose`）：建 `cabinet`/`doorN`/`drawerN` 分组、`storage`/`collider`（`Collider2DTool{N}`+`isContainer=1`+`isPutIn=1`）/`size`、`frames`（`AnimFrame` + 2 帧占位图）、`btnOpen`/`btnClose`，回填 N 个 `FrameOpenCloseFeature`（`statusIndex` 依次递增，`light=true` 时从 `statuses[1]` 起）与一个 `CabinetFeature.bindings`，并把按钮的 `ClickButton.index` 写成预制件名。下表是生成结果与人工校验的基准。

基准实现：`Assets/Level35/Furniture2/35_2100.prefab`（三个抽屉，每个抽屉一套）。

```
{N}_{编号}                     Image + UGUIDrag + DragFurniture{N} + CabinetFeature + FrameOpenCloseFeature ×N
├ outline
│  └ doorN_open / drawerN_open  打开态描边（Image + MyOutline），关闭时隐藏；材质必须是 Assets/MainApp/Comm/Matrial/outline.mat，颜色取父级 outline 的 Image 颜色
├ icon
├ cabinet / drawer1..N          纯分组节点，数量 = PRD 的门数 / 抽屉数
│  ├ storage                    容器外壳，CabinetFeature.storageRoot
│  │  └ collider                Collider2DTool{N} + BoxCollider2D + isContainer=1 + isPutIn=1
│  │     └ size                 开口尺寸（配 checkWidth）
│  ├ frames                     AnimFrame：type=1、isAwake=0、isLoop=0、isReverse=0、movetime=0.5、time≈0.08
│  │  └ 1..N                    开合序列帧，默认只激活第 1 帧
│  ├ btnOpen                    Image + Button + ClickButton(index=预制件名)，关闭态激活
│  └ btnClose                   同上，打开态激活
```

| 组件 | 要求 |
|---|---|
| `FrameOpenCloseFeature`（每个柜门/抽屉各一份，挂根节点） | `openButton=btnOpen`、`closeButton=btnClose`、`frameAnimation=frames`、`openOutline=doorN_open`、`restoreStatusOnLoad=1`、`handleClicks=1`；**`statusIndex` 每个占一位**（1、2、3…递增，避开灯光/饮料等已占用位） |
| `CabinetFeature`（根节点一份） | `bindings` 每条对应一个柜门/抽屉：`openClose`→该部分的 FrameOpenCloseFeature，`storageRoot`→该部分的 `storage`，`openOutline`→对应打开态遮罩，`storageColliders` 一般留空（自动取 `storage` 下带 `Collider2DTool` 节点上的所有 `Collider2D`） |

- 收纳区碰撞体固定配置：`Collider2DTool{N}` 的 `colLayer=4`、`isContainer=1`、`isAdsorption=1`、**`isPutIn=1`**（抽屉/柜门都必须勾选，只接受近距离低速放入、避免远距离误吸附），`collider` 节点 Layer 7。
- 打开态描边 `doorN_open`/`drawerN_open`：必须用 `Image + MyOutline`，**材质固定 `Assets/MainApp/Comm/Matrial/outline.mat`**，`Image.color` 取父级 `outline` 节点的颜色（与整件家具的描边一致，不要自说自话给白色）；生成器已按此回填，人工补节点时同样遵守。
- 存档位：一个柜门/抽屉一位（`statuses[statusIndex-1]`，1 开 / 0 关），多门递增，不能共用；读档走 `OnLoadStatus` 直接定位终帧，不播音效、不写档。
- 生成器只负责结构与接线：**所有生成节点的 `width`/`height` 固定 `100×100`，不按 root 或美术尺寸换算**，位置只按序号以 100 间距排布（柜门横向、抽屉纵向）；`frames` 下只有 2 帧且用 `icon` 图占位，**帧图必须替换、尺寸位置必须按美术重新调整**；`outline` 节点不存在时生成器不会创建 `doorN_open`/`drawerN_open`（`openOutline` 留空）。
- 「可关闭」的本质：关闭时 `CabinetFeature` 把 `storage` 下带 `Collider2DTool` 节点的 `Collider2D.enabled=false`（退出物品落点候选），同时容器缩到 `(0.001,0.001,1)` 并 `SetActive(false)`；开抽屉顺序是「缩到 0.001 → 显示 → 补间放大 → 完成后才启用碰撞」，关抽屉是「禁碰撞 → 缩小 → 隐藏」，补间期间 `ToggleRequested` 拒绝重复点击。
- 只禁 collider 不会把已放进去的物品吐出来（物品仍挂在 `storage` 下）；要它们跟着消失就保留 `SetActive`/缩放。若 PRD 只要求「关着不能放」，可以简化成只切 `Collider2D.enabled`，但必须在交付说明里写清这一处与 35_2100 的差异。
- 音效：抽屉 `object_drawer_open_` / `object_drawer_close_`，柜门 `object_closet_open` / `object_closet_close`；以 `_` 结尾按项目随机前缀播放。
- 房间隔离：用本房间 `Assets/Level{N}/Script/Features/FrameOpenCloseFeature.cs` 与 `CabinetFeature.cs`（`Level{N}.Features`），`collider` 用 `Collider2DTool{N}`，不得引用 Level35 的实现。
- PRD 只出现单向「单击可打开」而没有「关闭」时，先找策划确认：本套是对称开关，单向需求应改用 `OpenCloseFeature` 或房间胶水层点击分支，不要自行加 `btnClose`。

「程序Notes」出现灯光描述（如 `常规光：5`、`弱光：2.5`、`亮度：暖光灯、常规光5`）时，计划里 `light` 为 `true`、`brightness` 给出灯光档位，生成器会勾选 `DragFurniture`/`DragItem` 的 `isLight` 并写 `brightness`。`brightness` 是 int 档位：弱光 2.5→1、常规光 5→2、强光 7.5→3（Notes 只有关键词没有数字时用关键词默认档位）。`lighting`（`isLighting` 默认点亮）**由模型在生成计划时读 PRD 判断并填写**（生成器/脚本不做文本关键词识别）：只有在「固定家具」且 PRD 的名称/单击交互效果/程序Notes 明确写了「初始打开」「【开箱前打开】」「默认打开/默认开启」等初始点亮描述时才填 `true`；非固定家具（含【开箱后默认打开】）、手持灯具及无初始点亮描述的灯具一律填 `false`。

家具灯（`kind=furniture` 且 `light=true`）以 `Assets/Level{N}/Furniture/{N}_7.prefab` 为基准结构：

| 节点 / 组件 | 要求 |
|---|---|
| 根节点 | `RectTransform + Image(透明、raycast) + UGUIDrag + DragFurniture{N} + LightFeature` |
| `outline` | `Image + MyOutline`，材质 `MainApp/Comm/Matrial/outline.mat`，默认隐藏 |
| `icon` | 熄灯图，关灯时 `alpha=1` |
| `btn1` | 透明 `Image + Button + ClickButton(index=预制件名)` |
| `btn1/open` | 亮灯图，默认隐藏（仅 plan 的 `lighting=true` 时默认激活） |
| `LightFeature` | `toggleButton=btn1`、`onVisual=btn1/open`、`offIcon=icon`，音效前缀用默认值 |

- 模板优先克隆同房间灯具；生成器会把 `ClickButton.index` 自动改成新预制件名。模板不是灯具时，会补 `icon`/`btn1`/`open` 与 `LightFeature`（亮灯图取 `{N}_{编号}_1`，找不到先用 icon 同款图占位，等美术替换）。
- `LightFeature` 必须用本房间实现 `Assets/Level{N}/Script/Features/LightFeature.cs`（`Level{N}.Features`），不要引用别的房间；生成器找不到时会告警并跳过补结构。
- 非灯具不会克隆灯具结构：计划优先挑同房间非灯具外壳，生成器还会移除模板带来的 `LightFeature` 与 `btn1/open` 亮灯图。
- 默认打开：只有 plan 的 `lighting=true`（由模型判定：固定家具 + PRD 明确初始点亮描述如「初始打开」「【开箱前打开】」）才设置 `open` 默认激活 + `icon` 透明 + `isLight=1/isLighting=1`；其余灯具预制件默认 `open` 隐藏 + `icon` 正常显示 + `isLight=1/isLighting=0`。生成器 `EnsureLamp` 会同步写入 `DragFurniture.isLighting` 并清空模板可能继承的 `data.status.statuses`。要“进房就亮”还需在 `furnituredata.json`/`itemdata.json` 写 `statuses[0]="1"`；从箱子里出来才亮（【开箱后默认打开】）则保持预制件默认关闭（`open` 隐藏、`icon` alpha=1、`DragFurniture.isLighting=0`、`data.status.statuses=[]`），由生成器 `UpdateBigBoxInitiallyLitFurniture` 按 plan 的 `initiallyLitAfterUnbox=true` 自动写入对应箱体 `FurnitureBoxFeature.initiallyLitFurnitureIds`，出箱后写入状态点亮。
- **【开箱后默认打开】灯具必须靠箱体 `initiallyLitFurnitureIds` 点亮，禁止用预制件默认 `open` 激活冒充**：生成器 `UpdateBigBoxInitiallyLitFurniture` 会遍历 `plan.boxes.big` 与行内 `box` 指向的大箱预制件，自动清理模板残留的别房间 ID（如 `35_1009`/`35_1023`）并按 plan 的 `initiallyLitAfterUnbox` 增删本房间家具名（例：`44_big_3` → `44_101`，`44_big_2` → `44_28`；旧 plan 缺该字段时保留既有本房间配置并仅清理别房间 ID）；非默认打开的灯具（如 `44_83` 灯带）预制件同样必须默认关闭，且不写入该列表。若预制件默认 `open` 激活，大箱内容物实例化时 `NewUIController.SetItemLightMat` 会给图片挂上灯光材质，而无存档时 `FurnitureBoxFeature.ApplyInitialLightingState` 因 ID 未配置提前返回、`LightFeature` 不会执行 `ApplyState` 的 `SetItemLightMat(transform, false)`，导致出箱亮灯图偏暗，必须点击关闭再打开才恢复正常亮度。手持物品灯具（`EnsureItemLamp`）也统一强制 `open` 默认关闭、`icon` alpha=1 并清空物品 `data.status.statuses`。

### 手持物品灯具（`kind=item` 且 `light=true`）

适用于手持灯具/蜡烛（如 44_40 蜡烛2、44_44 小台灯2，参考 `Assets/Level44/Item/44_26.prefab`）。模板通常已是物品灯具（如 44_25），克隆后保留 `LightFeature` + `btn1` + `btn1/open`，生成器 `EnsureLamp` 会继续做以下自动替换（`EnsureItemLamp`）：

| 项 | 要求 |
|---|---|
| 亮灯图 `btn1/open` | 扫描本房间 `{编号}_1..8.png`，取**面积最大**的贴图作为亮灯图，写入 `open` 的 `Image` 并把 `open` 的 `sizeDelta` 设为贴图尺寸（如 40→`40_2.png` 240×240、44→`44_1.png` 486×482、26→`26_2.png` 240×240）；`anchoredPosition` 沿用模板，美术再微调 |
| 火焰层 `open/flame` | 当存在**宽高都小于 icon 一半**的 `{编号}_k.png` 时自动在 `open` 下建 `flame`（Image + CanvasRenderer，`raycastTarget=false`，`sizeDelta` 为该贴图尺寸，`anchoredPosition=(0,-2)`，默认激活；父节点 `open` 关闭时随之隐藏）；如 40→`40_1.png` 13×20、26→`26_1.png` 10×17；无小图则不建 |
| 燃烧粒子 `open/{ITEM_xxx}` | 读 `lightOnParticle`（如 `ITEM_Candle`），从 `Assets/MainApp/Effect/ParticlePrefab` 公共层实例化到 `open` 下（同样**优先带 `UIParticle` 组件的版本**，无 UI 版才回退 `Prefabs`，如 `ITEM_Candle` 无 UI 版），`(0,22)`、100×100，跟随亮灯显隐 |
| 熄灭粒子 `{ITEM_xxx}` | 读 `lightOffParticle`（如 `ITEM_CandleGoOut`），优先从 `UIPrefabs`/带 `UIParticle` 组件版本实例化到根节点下，`(0,62)`、100×100，并回填 `LightFeature.turnOffParticleRoot`，供关灯时 `LightFeature` 播放 |
| `LightFeature` | 确保 `toggleButton=btn1.Button`、`onVisual=btn1/open`；`turnOffParticleRoot` 指向熄灭粒子；模板缺失 `LightFeature` 时自动补挂 |

- 参考 44_26：`flame` 与 `ITEM_Candle` 挂在 `open` 下，`open` 关闭时火焰图与燃烧粒子一起隐藏；`ITEM_CandleGoOut` 挂根节点并由 `LightFeature` 在关灯时触发。
- 只对已有 `icon`/`btn1`/`open` 灯具结构的物品生效；模板缺任一节点、找不到亮灯图或粒子预制体时只告警，不破坏原结构。
- 自动写入的 `open`/`flame`/粒子位置尺寸为占位值，需按美术微调；`offIcon`、`onGlow` 等模板字段保留原配置不覆盖。

### 物品音响（`通用_音响` / `AudioItemFeature`，参考 `Assets/Level35/Item2/35_2050.prefab` 与 `Assets/Level44/Item/44_6.prefab`）

触发条件：PRD `commonRule` 含 `通用_音响`。**已由生成器自动处理**（`EnsureAudio`，读 plan 的 `audio`/`audioParticles`/`audioSounds`/`audioSwitchSound`）：自动补/回填 `outline`、`btn1`、`music`、`trackIndicators`、本房间 `AudioItemFeature` 与 `DragItem` 特殊物品参数；`AudioItemFeature.cs` 源码仍需手动复制到目标房间 `Features` 并改命名空间（缺文件只告警），禁止引用其他房间。

| 项 | 要求 |
|---|---|
| Feature | `Assets/Level{N}/Script/Features/AudioItemFeature.cs`（`Level{N}.Features`），实现 `IClickEventCSCallHandler`、`IClickEventLoadStatusHandler`、`IDragItemBeforeBeginDragHandler`、`IDragItemPutInRoomHandler`；逻辑收在组件内，不要硬编码进 `DragItem{N}` |
| 根节点 | `RectTransform + CanvasRenderer + Image(透明、raycast) + Rigidbody2D + BoxCollider2D + UGUIDrag + DragItem{N} + PlacementFilterFeature + AudioItemFeature`；`AudioItemFeature` 挂根节点（生成器设置根 `Image.raycastTarget=true`、alpha 0，`icon` 关闭 raycast） |
| `outline` | `Image + MyOutline`、`outline.mat`、贴图 `{编号}.png`、默认 `active=false`（与 `35_2050` 一致）；模板缺失时 `EnsureAudio` 自动新建于首位 |
| `icon` | `{编号}.png`（`raycastTarget=false`），尺寸与根一致（44_6 为 `330×304`） |
| `btn1` | 覆盖整个 icon 的透明 `Image + Button + ClickButton(index=预制件名)`，挂在根节点下且位于粒子之后，作为点击/切换入口；由 `EnsureToggleButton` 创建/复用 |
| `music` | `RectTransform`（参考 `143.458×76.953`，居中 `0,0`；缺失时生成器按图标比例 `0.4347w × 0.2531h` 建占位），下挂 3 个 `Assets/MainApp/Effect/ParticlePrefab/UIPrefabs/ITEM_Music01/02/03.prefab` 实例（优先 UIParticle 公共版本），默认 `active=false`；粒子位置/缩放按美术微调 |
| `trackIndicators` → `track1..3` | 3 个指示灯节点（默认 `active=false`，`Image.raycastTarget=false`）；当前播放曲目对应节点 `SetActive(true)`，其余隐藏；44_6 面板粉色按钮是底图，指示灯叠加 `6_2.png` 蓝灯（`6_1.png` 为粉灯备用），位置按美术面板按钮微调；生成器优先 `{编号}_2.png`、缺失回退 `{编号}_1.png`，按 44_6 面板比例生成三灯占位位置 |
| `AudioItemFeature` 字段 | `cycleButton=btn1.Button`；`switchSound` 取 plan 的 `audioSwitchSound`（默认 `object_door_open`）；`tracks` 长度按音响粒子数（默认 3）：`sound` 取 plan 的 `audioSounds`（默认 `room{N}_1..N`，音频未交付时先按命名约定占位，可人工改 plan）、`effect` 指向对应粒子 `UIParticle` 组件、`light` 指向 `track1..N` 的 `Transform` |
| `DragItem{N}` 配置 | 生成器自动设置特殊物品/类家具物品参数：`isLikeFurniture=1`、`ColLayers=0,4`、`canHand=0`、`canDrink=0`、`pickSound=furniture_pick_wood_`、`dropSound=furniture_drop_wood_`、`data.status.statuses=["1"]`（默认开启） |
| 行为 | 点击循环 `关闭 → 曲目1 → 曲目2 → 曲目3 → 关闭`；无存档时 `GetSavedIndex` 默认 `1`（满足「开箱前默认开启，播放队首音乐」）；从侧栏拖入/新建时强制切到曲目 1；读档/侧栏预览只恢复粒子与指示灯、不播音（侧栏预览也不停房间 BGM）；合箱时静音隐藏，开箱按当前曲目恢复；切歌/禁用/销毁时停止循环音效与粒子，并对迟到音效回调做失效判断；循环音乐按离房间原点距离衰减音量（参考 `AudioItemFeature` 的 `DistanceVolumeAttenuation` / `MinimumVolume`） |

**生成器自动处理（`EnsureAudio`）**：
- `plan_assets.py` 自动识别 `audio = '通用_音响' in commonRule`；从 `particle1/particle2/particle3` 提取 `ITEM_xxx` 填入 `audioParticles`（全缺时默认 `ITEM_Music01/02/03`），并按数量生成 `audioSounds = room{房间}_1..N`；模板选择优先同房间已有音响模板（保留已调好的 music/指示灯位置），无音响模板时回退普通物品外壳并提示补 `AudioItemFeature.cs` 副本。
- `EnsureAudio` 幂等补建：缺 `outline` 建 `Image + MyOutline + outline.mat`（默认隐藏）；`music` 下按 `audioParticles` 实例化公共 UIParticle 粒子（默认隐藏，`m_TransformParent` 指向 `music`）；建 `trackIndicators/track1..N` 指示灯；复用已有 `btn1` 或通过 `EnsureToggleButton` 新建；挂本房间 `AudioItemFeature` 并回填 `cycleButton`/`switchSound`/`tracks`（sound/effect/light）；写 `DragItem` 的 `isLikeFurniture`/`ColLayers`/`canHand`/`canDrink`/木质拿放音效与 `data.status.statuses=["1"]`。
- `itemdata.json` 初始摆放不在生成器范围内，仍需按下方规则人工写入；`AudioItemFeature.cs` 需从参考房间复制并改命名空间；BGM 实际音轨名与指示灯/粒子坐标以音频与美术确认为准。

**开箱前默认摆放（`itemdata.json`）**：
- PRD `attr=特殊物品`、`inFurnitureBox=N`、`inItemBox=N`、名称含「开箱前默认开启」的音响不进箱，需要在 `Assets/StreamingAssets/Level{N}_itemdata.json` 写一条 `from="default"` 的初始摆放（字段格式参考 `Level43_itemdata.json` / `Level45_itemdata.json`）：`path="GameUI/BG/Scroll View/Viewport/Content/floor"`、`parentid=""`、`floor=1`、`depth=6`、`from="default"`、`boxID=""`、`scale=(1,1,1)`、`angle=(0,0,0)`、`color=(1,1,1,0)`、`status.statuses=["1"]`（直接带开启态，进房即播队首）。
- 坐标取美术全屋效果图（如 `DOC/6.png`）1:1 摆放：效果图与场景 `Content` 同尺寸（房间44为 `13458×2048`），把物品贴图 `{编号}.png` 按 1:1 模板匹配得到左上角像素 `(px, py)`，中心像素 `(px + w/2, py + h/2)` 换算为场景坐标 `x = 像素X - 6729`、`y = 1024 - 像素Y`。44_6 匹配左上角 `(775,1232)`、贴图 `330×304` → 中心 `(940,1384)` → `position=(-5789, -360)`（区域1右侧靠上空地）。效果图是最终美术摆放依据，PRD 文字「以最终美术确认为准」冲突时用效果图坐标。
- 参考完整案例：`Assets/Level44/Item/44_6.prefab` + `Assets/Level44/Script/Features/AudioItemFeature.cs` + `Assets/StreamingAssets/Level44_itemdata.json`（预制件中 3 个 `ITEM_Music0x` 嵌套预制体实例可从 `35_2050.prefab` 复制，但必须重新映射本地 fileID 为小于 int64 上限的新 ID，并改 `m_TransformParent` 指向本房间 `music` 节点）。

生成后仍需人工补齐（脚本不会猜）：**通用_染发的本房间 Feature 副本与美术复核**（结构已由 `EnsureHairDye` 自动补齐，但 `HairDyeFeature.cs` 源码仍需从 Level44 复制并改命名空间；倾倒角度、料流粒子/`hairDyeArea` 位置尺寸与 `hairDyeColor` 需按美术复核）、**物品白名单与细长物容器的几何/既有物品覆盖**（`PlacementFilterFeature`/`PlacementTargetFilter`/`LongItemPlacement` 已自动配置，但接收 collider 的杯口位置与 `size` 开口需按美术调；房间既有旧物品需补齐 `PlacementFilterFeature`，否则拖到白名单接收方不会被拦截）、`collider` 的**几何与数量**（生成器已建默认 `collider_1` 台面或物品 `collider` 容器，见下）、`trashroom`/`toiletroom` 的**开合变体**（`FrameOpenCloseFeature` + `TrashCanFeature`）、**柜门/抽屉开合的帧图与尺寸位置**（节点和组件已由 `EnsureCabinetOpenClose` 建好：`frames` 下 2 帧是 `icon` 占位图，所有节点统一 `100×100` 占位尺寸）、**可饮用物品的液体美术与判定区几何**（`drink`/`receiveWater` 已按占位比例建好、`DrinkFeature`/`WaterCupFeature` 已挂并回填字段，但 `water` 图形、`drink`/`receiveWater` 贴合位置要按美术调；杯子缺 `water` 时接水不可见）、**喝完后按角色播放表情的 `DrinkFeature.afterDrinkFaces`**（PRD 宠物/角色交互说明写“播放完【吃喝】后立马播放【emo】”等时，在对应物品的 `DrinkFeature.afterDrinkFaces` 手动添加角色 + 表情索引；生成器不自动填）、**手持一次性动作 Feature 的房间副本**（生成器只挂已存在的 `DumbbellWorkoutFeature`，缺文件时需从 Level44 复制并改命名空间）、**手持自动打开的 `icon_1`/`icon_2` 尺寸位置与房间 Feature 副本**（`{编号}_1.png` 缺失时用 `icon` 占位；生成器只挂已存在的本房间 `HandPaperVisualFeature`）、**屏幕切换的 `screens` 位置与 `btn1` 范围**（按 `icon` 居中占位；本房间缺 `ScreenCycleFeature` 时需补齐副本）、**单击拆袋/生成物品的 `btn1` 范围、粒子与生成位置、产出预制件存在性**（`EnsureClickUnwrap`/`EnsureClickSpawn` 已自动补组件，产出 id 为空时会告警提示先询问用户）、**「通用_素材变化02」的落点自动折叠/堆叠与拖动限制**（`EnsureDragVisual` 已自动挂 `DragVisualFeature`，但按落点切换展开/折叠、堆叠区和被堆叠锁定仍需人工补房间 Feature）、**「通用_素材变化01/02」缺 A/B 贴图或本房间 `DragVisualFeature` 副本时的告警项**、**物品灯具的 `open`/`flame`/燃烧熄灭粒子位置尺寸**（图已按 `{编号}_k.png` 自动替换、粒子已自动挂接，但 `anchoredPosition` 为占位值需按美术微调）、**大箱 `FurnitureBoxFeature.initiallyLitFurnitureIds` 的核对**（生成器 `UpdateBigBoxInitiallyLitFurniture` 已按 plan 的 `initiallyLitAfterUnbox` 自动写入并清理模板残留的别房间 ID；若使用旧 plan 未填该字段，需改用新 plan 或在 plan 行补 `initiallyLitAfterUnbox: true` 后重跑生成器）、**拖拽粒子子节点的位置/缩放/层级与 `DragEffectFeature` 房间副本**（生成器只挂已存在的本房间 `DragEffectFeature`，粒子按公共预制体默认尺寸居中实例化）、容器上的 `LongItemPlacement`、**物品音响（`通用_音响`）的本房间 `AudioItemFeature.cs` 副本、BGM 实际音轨名与 `itemdata.json` 初始摆放**（结构/组件已由 `EnsureAudio` 自动补齐，音轨名先按 `room{N}_1..N` 占位，粒子/指示灯位置需美术微调）、除 `LightFeature`/`DrinkFeature` 之外的 Feature、特殊命名节点。

`collider` 的自动部分：`ApplyFurnitureStructure` 会先删掉模板带来的所有 `collider_*`（家具同时删掉名字含 `hookup` 的挂点）；「程序_通用规则」含 `通用_堆叠` 时建一个 `collider_1`（`RectTransform` + `BoxCollider2D` 尺寸 = 根节点、Layer `7`、`Collider2DTool{房间}` 的 `colLayer=4`、`isAdsorption=1`），并按时含 `通用_收纳` 自动把 `isContainer` 设为 `1`（否则 `0`）；**物品**仅含 `通用_收纳_敞口/封口` 而不堆叠时建一个 `collider` 容器（同上尺寸占位，`colLayer=4`、`isContainer=1`、`isAdsorption=0`）。它不含 `size` 子节点、也不按美术分层，所以仍需人工：collider 的位置/尺寸按美术台面、层板/格位或桶口再补 `collider_2..N`、按开口补 `size` 子节点、**逐个复核 `isContainer` 是否与「收纳格 / 摆放面」的实际用途一致**（判断规则见前文「是否建 collider、用「容器」还是「吸附」」一节）。

`icon`/`outline` 不需要人工补齐：有同名贴图时会连同根节点几何一起自动写入（`ApplyArt` 按 `Floor`/`Top`/`Wall`/`Carpet` 规则改 root、icon、outline 的尺寸、位置和图像）；只有「模板里本来没有该节点」或「没有 `{编号}.png`」时才要人工处理。生成器只更新已存在的 `icon`/`outline`，不会创建缺失的节点。

### 4. 入箱与排序（写操作，仅明确要求时执行）

- 固定家具：把预制件临时拖到场景 `Content/{wall|floor|top|carpet}` 下摆好，用 `Tools/房间生成/房间家具数据生成` 烘焙成 `Level{N}_furnituredata.json`（可勾选生成后删除场景实例）。
- 数量：`Tools/房间生成/读取Excel生成房间Prefab` 的「同步 Small 箱内普通节点数量」，或按 `plan.json` 的 `expectedCount` 手工增删 `pos` 下同名空节点；`creationMode=smallBoxResource` 的行同样按 `prefabName`（资源名）在小箱 `pos` 下补同名空占位节点，不走生成器。
- 排布：选中箱体 `container` 用 `GameObject/Tools/一键整理箱子内物品`；需要按美术可视化摆位时，用 `Tools/箱子工具/预制体与 pos 占位互转` 先把 `pos` 转成预制体实例，排完再转回 `pos` 占位。
- 挪箱后：用 `Tools/箱子工具/移动大箱子位置` 补偿 `pos` 子节点坐标。

记住：`pos` 下是**空占位节点**，不是预制件实例；运行期按节点名从 `level<房间>_items.unity3d` 加载。

### 5. 复检与联调

1. 重跑第 2 步，确认「缺少预制件」清零或全部有解释。
2. 进 Play Mode，用 `Tools/房间测试/按 PRD 编号生成` 逐个生成、拖拽、存读档；必要时用它的清除按钮重置存档。
3. 确认没有跨房间引用：预制件里不应出现 `Level{M}`（M≠当前房间）的脚本或资源，命中就用同房间等价物替换。
4. 确认场景里没有内嵌本房间预制件（会造成跨包），固定家具走 `furnituredata.json`。

## 硬规则（违反即返工）

- **skill 与生成代码必须同改**：改本文件里任何「生成器会自动做」的描述，同一轮必须改 `Assets/Editor/RoomPrdPrefabGenerator.cs`（或 `scripts/plan_assets.py`）并编译验证；反过来改生成器行为/新增自动补齐项时，同一轮必须回写本文件并更新「生成后仍需人工补齐」清单。只改一边视为未完成。
- 默认只读：只做抽取、体检、给建议；没有用户明确要求就不许新增/修改/删除预制件、场景对象和配置，写操作只覆盖被点名的范围。
- 未明确要求不动预制件：补 `sitroom`/`collider`/`btn1`/Feature 这类“补结构”同样算修改预制件，只能写进待补清单，必须等用户点名才动手。
- 已存在即跳过：同名预制件存在时生成器只记录“已存在，跳过”，禁止删除/覆盖；要刷新旧预制件必须用户明确要求“重新生成/覆盖”。
- 目录：家具 `Assets/Level{N}/Furniture`，物品 `.../Item`，箱子同名文件夹；二层用 `Furniture2/Item2` + `{N}_big_2_x`。
- 命名：`{N}_{PRD编号}`；同编号美术有差异才加 `_1.._n`，实例数必须等于 PRD 数量。
- 固定家具：`isFixed=1` + 写 `StreamingAssets/Level{N}_furnituredata.json`；不进箱。
- 非固定家具：进大箱；物品按「放置在物品箱中 / 放置在家具箱中」决定进小箱还是大箱。
- 创建模式：PRD 物品编号为非数字前缀（`clothes_`/`cloth_`/`glasses_`/`hat_`/`outfit_` 等）时 `creationMode=smallBoxResource`，**禁止生成房间预制件或选模板**；只在小箱 `pos` 添加同名空占位节点，运行时由 `NewUIController` 回退 `yifu`（`toolcloth.prefab`）模板生成 `DragCloth`。
- 书籍物品：生成器按「书籍类物品」小节自动建结构（名称含「书」+ 有同名贴图时）；`triggerRange` 由生成器按 `(书高, 书宽) × UILossyScale` 写入，人工改尺寸时也必须按比例重算，禁止用 Load Rect Transform 的结果。
- 物品 triggerType：默认 `Point` + `triggerRange=(1,1)` + `triggerPos=null` + `dragOffset=(0,60)`；只有食物（`FoodComponent`，另需 1×1 `triggerPos` 子节点与 `dragOffset=(0,50)`）、饮品（`DrinkFeature`/`WaterCupFeature`，根尺寸 `Range`）、书籍/细长物/手持信息（`BookFeature`/`LongItemFeature`/`HandHoldInfoFeature`，`(高,宽)` 对调 `Range`）例外；`triggerRange` 统一按 root 尺寸 × `0.00244` 计算，不要偷懒对普通物品全局写 Range。
- 可饮用物品：只有 `drink=true`（`通用_喝`）的物品保留 `drink` 区并挂 `DrinkFeature`；`drinkKind=cup` 才补 `receiveWater` + `WaterCupFeature`。有 `water` 节点＝会消耗（一次性/杯子），无 `water`＝无限饮料；存档位固定为杯子 `statuses[0]` 颜色串 + `statuses[1]` 类型、一次性饮料 `statuses[0]="1"`，新 Feature 不得占用这两位。`drink`/`receiveWater` 的占位几何必须按美术复核，`water` 图形必须人工补。喝完后按角色播表情用 `DrinkFeature.afterDrinkFaces`（`role` + 33~52 `emojiIndex`；命中时吃喝 1 秒结束后 `PlayFaceEmoji` 并保持不恢复，宠物 `50=14emo` 会切整段表情动画；列表为空保持原有恢复逻辑；生成器不自动配置，需按 PRD 交互说明手动添加）。
- `通用_旋转角度03_细长类`：生成器按 root 宽高自动补 `LongItemFeature`（纵向美术 `defaultOrientation=Vertical(1)`、横向 `Horizontal(0)`、`rotationAngle=-90`）与 `HandHoldInfoFeature`（横向 `localRotationZ=-90`、纵向 `0`、`enableRotation=true`），且 `UGUIDrag.triggerType` 自动为对调 `(高,宽)` 的 `Range`；`rotationAngle` 正负、镜像/手持位置需按美术复核，禁止只加 Feature 不改 triggerType。
- `特殊_堆叠_盘子`：生成器自动补 `collider`（Layer 7、BoxCollider2D 覆盖盘面、Collider2DTool{N} 的 `colLayer=3`/`isAdsorption=1`/`checkWidth=1`/`stackMutexGroup=plate`）并写 `DragItem.stackMutexGroup=plate`；盘子靠该 collider 互相叠放，盘面上放东西会挂到盘子 collider 下随盘子移动，禁止另外手写一套互斥逻辑。
- 食物（`通用_吃`/`通用_食物堆叠`）：逻辑只在公共层 `FoodComponent`，预制件按「通用_食物堆叠 / 通用_吃（食物）」建 `Raw`/`Cooked`/`additive`/`foodCollider`，根节点 pivot 必须在底边 `(0.5,0)`、根碰撞盒必须是底部薄条 `(w,10)@(0,5)`；禁止把 `Raw` 做成 `pivot=(0.5,0.5)` 的居中根节点，也不要漏 `additive`/`foodCollider`，否则堆叠定位和吃判定会错位。`clickUnwrapItemId` 非空的拆袋包装源物品跳过食物结构。
- 手持一次性动作：只有 PRD「拖拽交互效果」明确写了「拖动到模特手持后触发 XX 动作，持续 N 个回合后恢复普通手持」才把 `holdWorkout` 置 `true`；动作由物品侧 `DumbbellWorkoutFeature` 实现，只动持物手臂、另一只手保持普通动作、默认锁世界角度，禁止改角色预制件或把动画写进 `DragItem{N}`。
- 手持自动打开：只有 `dragEffect` 含「拖拽到npc手上自动打开」才把 `handOpen` 置 `true`；外观切换走本房间 `Level{N}.Features.HandPaperVisualFeature`（参考 35_1076：`normalImage`/`leftHandImage`/`rightHandImage` 对应 `icon`/`icon_1`/`icon_2`，靠 `Image.color.a` 切换，三节点常驻激活），不放在公共层，也不要写进 `DragItem{N}`。
- 屏幕循环切换：只有 `click` 含「单击开机/切换屏幕/关机」才把 `screenCycle` 置 `true`；由 `ScreenCycleFeature` + `btn1` + `screens`/`screen0..N` 实现，首态 `screen0` 透明代表关机/初始画面，禁止把切换逻辑写进 `DragItem{N}` 或复用 `LightFeature` 的界面切换。
- 单击开关粒子与循环音效：`click` 含「单击可打开/关闭XX」且粒子列有 `ITEM_xxx` 时，由模型填 plan 的 `clickParticle`/`clickParticleSound`（不要误填 `dragParticle`）；生成器 `EnsureClickEffect` 补 `btn1` + 粒子节点并挂本房间 `ClickToggleEffectFeature`，点击启停粒子与循环音、状态写入 `statuses[0]`，禁止用 `DragEffectFeature`（拖拽启停）实现单击开关，也不要把逻辑写进 `DragItem{N}`。
- 物品音响：`commonRule` 含 `通用_音响` 时 `plan_assets.py` 自动置 `audio=true` 并从 `particle1..3` 提取 `audioParticles`、默认 `audioSounds=room{房间}_1..N`；由本房间 `AudioItemFeature` + `btn1` + `music` 粒子 + `trackIndicators` 实现，生成器 `EnsureAudio` 自动补结构与 `DragItem` 特殊物品默认开启参数，禁止把切换/播放逻辑写进 `DragItem{N}`；`AudioItemFeature.cs` 需本房间副本，只读模式不得直接改预制件。
- 拖拽触发粒子：只有 `dragEffect` 含「拖拽时，触发粒子效果」类描述时才由模型读取 `particle1/particle2/particle3` 并把 `ITEM_xxx` 资源名填入 `dragParticle`（否则留空），生成器只读 `dragParticle`；`通用_染发` 行的 `particle1 = NPC_HairColor` 是 NPC 换色表现不是物品粒子，必须跳过并取后续列的料流 `ITEM_xxx`；粒子预制体从 `Assets/MainApp/Effect/ParticlePrefab` 公共层加载并以子节点实例化，**查找时必须优先选带 `UIParticle` 组件的预制体（`UIPrefabs` 优先，如同名同时存在 UI/原生版本一律用 UI 版，只有不存在带 `UIParticle` 的版本时才回退 `Prefabs` 原生版）**，拆袋粒子、灯具亮灭粒子等所有粒子查找共用该规则；`DragEffectFeature` 用本房间副本（支持 UIParticle / Particle2DUGUI / 原生 ParticleSystem），禁止写进 `DragItem{N}`，也不要把粒子或 Feature 放进房间私有目录。
- 嘴唇变色（涂口红）：只有 `dragEffect` 含「拖拽到npc脸上可以涂口红」等描述时才把 plan 的 `lipColor` 填 `#RRGGBB`；由本房间 `Level{N}.Features.LipColorFeature` 实现（检测 NPC 的 `Mouth` 碰撞体，调 `ChangeSlotColor(BodyParts.Mouth, lipColor)` + `SaveData()`，悬停播 `object_makeup_brush_1~4` 循环音效，离开/结束拖拽停止），禁止写进 `DragItem{N}` 或引用 Level21 的硬编码逻辑；生成器 `EnsureLipstick` 只读 `lipColor`，缺本房间 Feature 源码时只告警。
- 通用_染发：由 `EnsureHairDye` 自动补齐 `DragEffectFeature` 倾倒参数、料流粒子位置/尺寸、`hairDyeArea`、本房间 `HairDyeFeature` 挂载与 `flowArea`、粒子 `startColor` 染色值（plan 的 `hairDyeColor`）及存在 `{编号}_1.png` 时的两态 `DragVisualFeature`；`HairDyeFeature.cs` 源码仍需从 Level44 复制到本房间 `Features` 并改命名空间，缺文件生成器只告警；染发颜色取料流粒子 `startColor.colorMax`，禁止写进 `DragItem{N}`，禁止跨房间引用 Feature；`dragParticle` 必须填实际 `ITEM_xxx` 料流粒子，禁止填 `NPC_HairColor`。
- 物品白名单放置限制 / 细长物容器：由 `EnsurePlacementFilter` 自动给所有生成物品根节点挂本房间 `PlacementFilterFeature`，plan 的 `placementAllowedNames`/`placementExcludedNames` 非空时在 `collider`/`collider_1` 挂本房间 `PlacementTargetFilter`；由 `EnsureLongItemPlacement` 按 `longItemContainer`/`keepLongItemVertical` 在 `collider`/`collider_1` 挂公共层 `LongItemPlacement`（参考 Level8 白名单实现与 44_97 牙刷杯只能放 44_96）。名单由模型按 PRD Notes 填写（如「只能收纳96-牙刷」→ `44_96`）；禁止把白名单逻辑写进 `DragItem{N}`；`PlacementFilterFeature`/`PlacementTargetFilter` 必须用本房间 `Assets/Level{N}/Script/Features` 副本，不要放到公共层；房间已有旧物品需补齐 `PlacementFilterFeature` 才能被白名单拦截。
- 素材变化：`通用_素材变化01_拖拽` 与 `通用_素材变化02_拖拽+放置位置` 由 `EnsureDragVisual` 自动挂本房间 `DragVisualFeature`（A=`{编号}.png`、B=`{编号}_1.png`）；01 拖拽结束恢复 A，根节点有 `IDragVisualRefreshHandler` 时调用 `RefreshVisualAfterDrag()` 刷新最终显示，不实现 `OnLoadStatus`、不占存档位；02 还需人工补按落点折叠/展开、尺寸同步、折叠不可被堆叠、展开可堆叠、被堆叠或被角色占用后不可拖动（参考本房间 `44_5` 的 `YogaMatFeature` 实现：落点 colLayer 0 判定、底边对齐、禁用 `UGUIDrag`、`isMoving`/`IsJumping` 期间延后收口，不把限制写进 `DragItem{N}`）。
- 单击拆袋/生成物品：`click` 含「单击可拆袋掉落袋中物品（新物品生成），无法复原」「单击生成XX」「单击可生成新物品【XX】」类描述时，产出物品的 PRD id **必须由用户指出**；用户未指出必须询问，禁止猜测。拆袋走本房间 `UnwrapFeature`（生成新物品并删除源包装、不可复原，`clickUnwrapItemId`/`clickUnwrapParticle`）；单击生成走本房间 `ClickSpawnFeature`（源物品保留、可重复生成，`clickSpawnItemId`）。
- 物品灯具：`light=true` 且 `click` 为打开/关闭灯具时，模型读取 `particle1`/`particle2` 的 `ITEM_xxx` 分别填入 `lightOnParticle`/`lightOffParticle`；生成器自动把 `btn1/open` 换成本房间 `{编号}_k.png` 中面积最大的亮灯图，把小于 icon 一半的小图建成 `open/flame`，按字段挂燃烧粒子（`open` 下）与熄灭粒子（根节点、优先 `UIPrefabs`）并回填 `LightFeature.turnOffParticleRoot`；亮灯图不得继续沿用模板 `25_1.png` 等其他物品图。
- 家具 `icon` 与根节点 `Image.raycastTarget` 必须为 `true`（Floor 薄条家具也一样），它承担家具的拖拽/点击命中；不要为了「不挡物品」而关掉，物品选中由层级与独立按钮节点处理。
- 垃圾桶：默认只建常开的投放区（`BoxCollider2D isTrigger=1`、不加 `Collider2DTool`），不加开合组件；节点名由 plan 的 `specialArea` 决定（生成计划时按道具名称判断 `trashroom`/`toiletroom`），PRD 明确要求开盖才能扔时，才加 `cabinet/door1` + `btn1/btn2` + `FrameOpenCloseFeature` + `TrashCanFeature` 并把投放区改默认 inactive。
- 柜门/抽屉开合：触发判断只由模型读 PRD「单击交互效果」完成（出现「单击可打开/关闭柜门」「单击可打开/关闭抽屉」才加），结果写进 plan 的 `openClose`/`openCloseCount`；生成器不做文本推断，只按字段建节点与组件。只读模式不得直接加节点。
- 灯光：Notes 含 `常规光/弱光/强光 + 数值`（可带「亮度」前缀）时，`isLight=1`，`brightness` 按档位 2.5→1 / 5→2 / 7.5→3 写入；`isLighting` **由模型在计划阶段判断并填 plan 的 `lighting` 字段（禁止在生成器或脚本里用关键词文本推断）**：只有「固定家具」且 PRD 的名称/单击交互效果/程序Notes 明确写了「初始打开」「【开箱前打开】」「默认打开/默认开启」等初始点亮描述时才填 `true`，其余（所有非固定家具、手持灯具、【开箱后默认打开】、普通灯具）一律为 `false`；【开箱后默认打开】通过箱体 `FurnitureBoxFeature.initiallyLitFurnitureIds` 在出箱后点亮，预制件必须保持默认关闭（`open` 隐藏、`isLighting=0`、`statuses=[]`），不得靠默认 `open` 激活，否则出箱亮灯图会因挂有灯光材质而偏暗；箱体列表需人工填写并替换模板残留的别房间 ID。只在名称/美术里提到「暖光灯」而无强度的，不当作灯光强度处理。
- 交互实现只看 `Level{N}/Script/Features`，规则见 `.trae/rules/room-feature-development.md`。
- 不新建第 5 个派生类；`DragItem{N}`/`NewUIController{N}` 只放无法组件化的一次性逻辑。

## skill 与生成代码对照（改一边必须同步另一边）

| 本文件章节 | 对应实现 |
|---|---|
| 「它做的事」流程、`btnFlip` | `RoomPrdPrefabGenerator.EnsureBtnFlip` |
| 书籍类物品结构 | `EnsureBook`（名称含「书」+ 同名贴图，按 35_3108 比例重建） |
| `sitroom` | `EnsureSitRoom`（只读 plan 的 `sitType`，不按名称推断） |
| 垃圾桶/马桶（`trashroom`/`toiletroom`） | `EnsureSpecialAreas`（只读 plan 的 `specialArea`，不按名称推断） |
| 柜门/抽屉开合（`FrameOpenCloseFeature` ×N + `CabinetFeature`） | `EnsureCabinetOpenClose`（只读 plan 的 `openClose`/`openCloseCount`，不按 PRD 文本推断） |
| `collider` 自动部分（删模板 collider/hookup、`stack` 建 `collider_1`、物品收纳规则建 `collider` 容器、`isContainer`） | `ApplyFurnitureStructure` |
| `icon`/`outline` 与根几何、贴图 | `ApplyArt` |
| 家具灯 `LightFeature`/`btn1`/`open` | `EnsureLamp`（+ `StripLampStructure`；同步默认关闭状态、`isLighting`、清空模板 `statuses`） |
| 大箱出箱默认点亮（`initiallyLitAfterUnbox` → 箱体 `initiallyLitFurnitureIds`） | `UpdateBigBoxInitiallyLitFurniture`（读 `plan.boxes.big`/行 `box` 与 `initiallyLitAfterUnbox`，清理别房间 ID 并增删本房间家具名） |
| 手持物品灯具（亮灯图替换、`flame` 火焰层、燃烧/熄灭粒子、`LightFeature.turnOffParticleRoot`） | `EnsureLamp` → `EnsureItemLamp`（读 `lightOnParticle`/`lightOffParticle`，按 `{编号}_k.png` 尺寸自动挑选亮灯图与小图火焰） |
| 单击拆袋生成新物品（不可复原，`UnwrapFeature`） | `EnsureClickUnwrap`（读 `clickUnwrapItemId`/`clickUnwrapParticle`，补 `btn1`，挂 `UnwrapFeature` 并回填 `openButton`/`contentsTemplate`/`openingEffect`；缺产出 id 只告警提示先询问用户） |
| 单击生成物品（`ClickSpawnFeature`） | `EnsureClickSpawn`（读 `clickSpawnItemId`，补 `btn1`，挂 `ClickSpawnFeature` 并回填 `spawnButton`/`spawnItemId`/`spawnLocalPosition`；缺产出 id 只告警提示先询问用户） |
| 单击开关粒子与循环音效（`ClickToggleEffectFeature`） | `EnsureClickEffect`（读 `clickParticle`/`clickParticleSound`，补 `btn1` 与粒子子节点，挂本房间 `ClickToggleEffectFeature` 并回填 `toggleButton`/`effectRoot`/`statusIndex`/`clickSound`/`loopSound`；缺本房间 Feature 只告警） |
| `通用_素材变化01`（拖拽换图） | `EnsureDragVisual`（读 `commonRule`，自动挂本房间 `DragVisualFeature` 并回填 `targetImage`/`restingSprite`/`draggingSprite`） |
| `通用_素材变化02`（拖拽+放置位置折叠、堆叠/拖动限制） | `EnsureDragVisual` 自动挂 `DragVisualFeature`（拖拽中 `{编号}_1.png`）；落点折叠、尺寸同步、堆叠区开关与被堆叠/被占用不可拖动仍需人工补房间 Feature（参考 Level44 `YogaMatFeature` + `44_5` 预制件） |
| 可饮用物品（drink 裁剪、`drink`/`receiveWater`、`DrinkFeature`/`WaterCupFeature` 与液体配置；`afterDrinkFaces` 喝完后表情列表为人工配置，生成器暂不写入） | `EnsureDrink` + `EnsureCupStructure`（只读 plan 的 `drink`/`drinkKind`/`drinkType`/`drinkColor`；`drinkKind` 为空时按模板节点推断） |
| `通用_旋转角度03_细长类`（`LongItemFeature` + `HandHoldInfoFeature`，按 root 宽高判横/纵向美术） | `EnsureLongItem`（读 plan 的 `commonRule`，在 `ApplyDragTrigger` 之前补组件，随后 triggerType 自动为对调 Range） |
| `特殊_堆叠_盘子`（`collider` 叠放区、`stackMutexGroup=plate`、吸附面参数） | `EnsurePlateStack`（读 plan 的 `specialRule`，按 root 尺寸生成 collider/Box/Collider2DTool{房间} 并写 DragItem 互斥组） |
| `通用_吃` / `通用_食物堆叠`（`FoodComponent`、`Raw`/`Cooked`/`additive`/`foodCollider`、根节点底边 pivot 与底部薄条碰撞盒；`通用_拆袋` 另建 `Pack` 初始状态） | `EnsureFood`（读 plan 的 `commonRule` 与 `clickUnwrapItemId`，在 `ApplyDragTrigger` 之前建食物节点并配置 `FoodComponent.canEat/canStack/rawId/cookedId/packId`） |
| 手持后播放一次性动作（举哑铃等） | `EnsureHoldWorkout`（`holdWorkout=true` 时挂本房间 `DumbbellWorkoutFeature`，回填 `workoutAnimIndex`/`playCount`/`keepWorldRotation`；缺 Feature 只告警） |
| 手持自动打开（拖拽到npc手上自动打开） | `EnsureHandOpen`（读 plan 的 `handOpen`；补 `icon_1`/`icon_2` 展开节点并挂本房间 `HandPaperVisualFeature`，回填 `normalImage`/`leftHandImage`/`rightHandImage`/`handOpenSound`） |
| 屏幕循环切换（单击开机/切换屏幕/关机） | `EnsureScreenCycle`（读 plan 的 `screenCycle`；补 `btn1` + `screens`/`screen0..N`，挂本房间 `ScreenCycleFeature` 并回填 `cycleButton`/`screens`/`defaultScreen`/`offScreen`） |
| 物品音响（`通用_音响`，`AudioItemFeature` + `btn1`/`music` 粒子/`trackIndicators` + `DragItem` 特殊物品默认开启） | `EnsureAudio`（读 plan 的 `audio`/`audioParticles`/`audioSounds`/`audioSwitchSound`；补/回填 `outline`/`btn1`/`music`/`trackIndicators` 与本房间 `AudioItemFeature` 的 `cycleButton`/`switchSound`/`tracks`，写 `DragItem` 的 `isLikeFurniture`/`ColLayers`/`canHand`/`canDrink`/木质音效/`statuses=["1"]`；缺本房间 `AudioItemFeature` 只告警）；`plan_assets.py` 自动识别 `audio` 并提取 `audioParticles`/`audioSounds`，模板优先同房间音响 |
| 拖拽触发粒子（DragEffectFeature） | `EnsureDragEffect`（读 plan 的 `dragParticle`/`dragParticleSound`；实例化公共粒子预制体到根节点下，挂本房间 `DragEffectFeature` 并回填 `effectRoot`/`effectStopMode`/`rotationTarget`/`dragRotationZ`/`rotationDuration`/`loopSound`） |
| 通用_染发 / 洗护品染发（`HairDyeFeature`、料流粒子/`hairDyeArea`/粒子染色/两态 `DragVisualFeature`） | `EnsureHairDye`（读 `commonRule` 含 `通用_染发`、`dragParticle`/`dragParticleSound`/`hairDyeColor`；配置 `DragEffectFeature` 倾倒、料流粒子几何、`hairDyeArea`、挂本房间 `HairDyeFeature` 并回填 `flowArea`、粒子 `startColor` 染色、`DragItem` 音效与两态 `DragVisualFeature`；缺本房间 `HairDyeFeature` 只告警） |
| 嘴唇变色 / 涂口红（`LipColorFeature`、`lipColor`、`artName` 复用贴图） | `EnsureLipstick`（读 plan 的 `lipColor`，挂本房间 `Level{N}.Features.LipColorFeature` 并回填 `lipColor`，清 `DragItem.canDrink`；缺本房间 `LipColorFeature` 只告警）+ `ApplyArt`（优先按 `artName` 查找复用贴图） |
| 物品白名单放置限制（本房间 `PlacementFilterFeature` + `PlacementTargetFilter`） | `EnsurePlacementFilter`（所有生成物品根节点自动挂本房间 `Level{N}.Features.PlacementFilterFeature`；读 `placementAllowedNames`/`placementExcludedNames`，在 `collider`/`collider_1` 挂本房间 `Level{N}.Features.PlacementTargetFilter` 并写名单；参考 Level8 `RoomPlacementFeature`/`RoomPlacementTarget`；组件须为本房间副本，不放公共层） |
| 细长物容器（`LongItemPlacement`、`longItemContainer`/`keepLongItemVertical`） | `EnsureLongItemPlacement`（读 plan 布尔值，在 `collider`/`collider_1` 挂 `LongItemPlacement` 并写 `LongItemContainer`/`IsKeepVerticalItem`） |
| `UGUIDrag`/`DragItem` 字段、`data.name`/`type`/`isFixed`/`canHand` | `ApplyFurniture`/`ApplyItem`/`ApplyDragTrigger` |
| 物品 `triggerType` 规则（Point/Range、`triggerPos`/`triggerRange`/`dragOffset`，食物补 `triggerPos` 子节点） | `ApplyDragTrigger` → `ApplyItemDragTrigger`（在 `Ensure*` 之后调用，按根节点最终组件判定） |
| 小箱资源名物品（`creationMode=smallBoxResource`，不建预制件） | `scripts/plan_assets.py` 输出 `creationMode`/`prefabName`（资源名）并跳过模板选择；`RoomPrdPrefabGenerator.Generate` 因 `prefabName` 不以 `{房间}_` 开头跳过；`NewUIController.InitBox` 在小箱 `pos` 找不到同名预制件时回退 `yifu`（`toolcloth.prefab`）生成 `DragCloth` |
| plan 字段（`creationMode`/`light`/`lighting`/`drink`/`drinkKind`/`drinkType`/`drinkColor`/`dragEffect`/`click`/`handOpen`/`screenCycle`/`audio`/`audioParticles`/`audioSounds`/`audioSwitchSound`/`dragParticle`/`dragParticleSound`/`hairDyeColor`/`lightOnParticle`/`lightOffParticle`/`clickUnwrapItemId`/`clickUnwrapParticle`/`clickSpawnItemId`/`clickParticle`/`clickParticleSound`/`holdWorkout`/`workoutAnimIndex`/`workoutPlayCount`/`keepWorldRotation`/`stack`/`specialRule`/`specialArea`/`sitType`/`openClose`/`openCloseCount`/`placementAllowedNames`/`placementExcludedNames`/`longItemContainer`/`keepLongItemVertical`/`commonRule`/`template`…） | `scripts/plan_assets.py` 的行输出；生成器只读这里出现的键（`specialArea`/`sitType`/`openClose`/`openCloseCount`/`drinkKind`/`drinkType`/`drinkColor`/`handOpen`/`screenCycle`/`audio`/`audioParticles`/`audioSounds`/`audioSwitchSound`/`dragParticle`/`dragParticleSound`/`hairDyeColor`/`lightOnParticle`/`lightOffParticle`/`clickUnwrapItemId`/`clickUnwrapParticle`/`clickSpawnItemId`/`clickParticle`/`clickParticleSound`/`holdWorkout`/`workoutAnimIndex`/`workoutPlayCount`/`keepWorldRotation`/`placementAllowedNames`/`placementExcludedNames`/`longItemContainer`/`keepLongItemVertical`/`lighting` 由模型在计划阶段填写，`lighting` 禁止用脚本/生成器关键词推断；`initiallyLitAfterUnbox` 同理由模型填写） |
| PRD 抽取字段（`id/name/attr/place/flip/commonRule/specialRule/...`） | `scripts/prd_extract.py` |

- 生成器新增/改名方法、增删 plan 字段或自动补齐项时：同步改上表对应章节与「生成后仍需人工补齐」，并跑一次 `csc` 编译验证（DOTween 引 `Assets/Packages/GameKit/DoTween/DOTween/DOTween.dll`）。
- 反过来只改本文件、不动生成器，会让文档与实际产出不一致，视为未完成。

## 交付物

- 默认只读交付：`plan.json`（含每行判定与问题）+ 缺失/待补清单，不动任何资产。
- 明确要求写操作时才追加：新增预制件清单（生成器 Console 输出）、被删除/覆盖的文件清单。
