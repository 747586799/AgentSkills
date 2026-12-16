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
| `prefabName` | `{房间}_{编号}`（穿戴类为资源名本身） |
| `template` | 同房间同类、优先同放置位置的现有预制件 |
| `light` / `lighting` | 「程序Notes」含灯光描述时为 `true`（对应 `isLight` / `isLighting`） |
| `brightness` | 灯光档位 1/2/3，来自 Notes 关键字（`lightNote` 保留原文） |
| `drink` | 「程序_通用规则」含 `通用_喝` 时为 `true`，生成器补 drink 饮用区与饮品 Feature（见「可饮用物品」一节） |
| `drinkKind` | **可饮用物品的分类，由生成计划时的模型按名称/说明填写**：`cup`（可接水/互倒的杯子）/ `bottle`（一次性饮料）/ `infinite`（无限续杯）/ 空串（生成器按模板已有 `water`/`receiveWater` 推断） |
| `drinkType` | **液体类型，由模型填写**：`normal`（普通）/ `hot`（热饮）/ `soda`（汽水）/ 空串（不改模板的液体类型；模板缺省为 `normal`） |
| `drinkColor` | **倒出颜色，由模型填写**：`#RRGGBB`；空串表示沿用 `DrinkFeature` 原有的根图取色规则 |
| `dragEffect` | PRD「拖拽交互效果」原文，模型据此判断是否需要「手持后播放一次性动作」（见「手持后播放一次性动作」一节） |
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
| `issues` | 缺失、未入箱、数量不足、内嵌生成、穿戴类等 |

`specialArea` 与 `sitType` 必须由模型在生成计划时补：前者只在 `specialRule` 含整条 `特殊_垃圾桶/马桶` 的行按**道具名称**判断——含「马桶」写 `toiletroom`，其余写 `trashroom`；后者只在可坐家具（凳/椅/长凳/沙发/坐墩/马桶）行按名称写 `stool`/`toilet`/`sofa`。两者其余行一律留空，漏填时生成器不会建对应节点。`plan_assets.py` 只输出空串占位，不做推断。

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

脚本能识别的“不用建预制件”情形，不要当缺失处理：

- 穿戴类（`clothes_*`/`glasses_*` 等）：小箱写资源名，运行时用衣服模板生成
- 被别的预制件内嵌或作为 `rawId` 等字段引用（如包装→内容物）
- PRD 数量为 0 的运行期生成物（抽纸、出货商品等）

### 3. 在 Unity 里生成预制件（写操作，仅明确要求时执行）

打开 `Tools/房间生成/按 PRD 计划生成预制件`（`Assets/Editor/RoomPrdPrefabGenerator.cs`），把 `plan.json` 拖到字段上执行。

它做的事：克隆同房间模板 → 解包成独立预制件 → 改名 `{房间}_{编号}` → 写入 `data.name`/`type`/`isFixed`/`canHand`/音效/灯光 → 按 `drink` 裁剪模板的 `drink` 饮用区（非 `通用_喝` 的物品删掉 drink 节点与模板继承的 `DrinkFeature`/`WaterCupFeature`；`通用_喝` 的物品按下文「可饮用物品」补 drink 判定区、`DrinkFeature`，`drinkKind=cup` 时再补 `receiveWater` 与 `WaterCupFeature`；`holdWorkout=true` 时挂本房间 `DumbbellWorkoutFeature` 并回填动作参数） → 有同名贴图（`{编号}.png`）时把根 `Image`/`icon`/`outline` 全换成该贴图并按贴图尺寸改根节点与 `BoxCollider2D` → 家具删掉模板 `collider_*` 与 `hookup` 挂点、`通用_堆叠` 时建默认 `collider_1`（含 `通用_收纳` 时 `isContainer=1`） → 灯具补 `LightFeature`+`btn1`/`open` → `flip=Y` 补 `btnFlip`（默认 `active=false`；`flip=N` 删掉模板继承的） → 可坐家具补 `sitroom`、`特殊_垃圾桶/马桶` 补 `trashroom`/`toiletroom` → 名称含「书」的物品重建书籍结构（`close`/`open` + `collider`/`size` + `BookFeature`，`triggerRange` 自动按高×宽） → `通用_旋转角度03_细长类` 的物品补 `LongItemFeature` + `HandHoldInfoFeature`（按 root 宽高判断横/纵向美术并回填角度） → `特殊_堆叠_盘子` 的物品补 `collider` 叠放区与 `stackMutexGroup=plate`（见下文「特殊_堆叠_盘子」） → `通用_吃`/`通用_食物堆叠` 的物品补 `FoodComponent` + `Raw`/`Cooked`/`additive`/`foodCollider`（见下文「通用_食物堆叠 / 通用_吃（食物）」） → 按根节点最终挂载的组件写物品 `UGUIDrag.triggerType`（普通物品 `Point`；食物/饮品根尺寸 `Range`；书籍/细长物 `(高,宽)` 对调 `Range`，见下文「物品 triggerType 规则」） → 移除模板里的其他房间脚本 → 保存并打 `level<房间>_items.unity3d` 标签。没有贴图的再人工补美术。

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
| `RawPiece` / `CookedPiece` / `Pack` | 只有 `通用_切`/加热切片、`通用_拆袋` 等规则才需要；基础食物可不建（生成器目前只建 `Raw`/`Cooked`） |
| `additive` | 空 `RectTransform`，锚点底边 `(0.5,0)`、`pivot=(0.5,0)`、`sizeDelta=(0,0)`、`anchoredPosition=(0,0)`；堆叠上去的食物会挂在这里，按底层食物 `topFoodPositionRate` 决定高度 |
| `foodCollider` | 子节点，`BoxCollider2D`：`size=(w,h)`、`offset=(0,0)`、`isTrigger=1`、Layer 5；用于食物之间合成/堆叠命中，运行时 `RefreshFoodRootRectSize` 会按当前状态节点刷新尺寸与 offset |
| `triggerPos` 与 `UGUIDrag` | 子节点 `triggerPos`（1×1 @ (0,0)）；`triggerType=Range`、`triggerRange=(根宽,根高)×0.00244`、`triggerPos` 指向该节点、`dragOffset=(0,50)`（由「物品 triggerType 规则」自动生成） |
| `FoodComponent` | `canEat = 含通用_吃`、`canStack = 含通用_食物堆叠`、`isSameForm=true`、`topFoodPositionRate=0.5`、`stackAngle=0`、`customCombineArea=false`、`customEvent=false`、`rawId/cookedId=预制件名`、`rawPieceId/cookedPieceId/packId=""`；`primaryColor`/`secondColor` 用于堆叠烟雾与食用粒子，**默认白色，需按食物贴图人工配色**（如 44_168 甜甜圈：主色棕 `#874221`、副色蓝 `#A9C2E7`） |

行为与存档：

- **吃**：拖到角色 `Mouth` / `AnimalMouth` 松手 → `FoodComponent.TryEat` 播放缩小 1 秒、`character_eat_`、`PlayEatAnim` 与角色 `dropfood` 粒子（即 PRD `NPC_Eat` 吃粒子），随后销毁并上报删除；`DragTool.canEat` 仅保留给老的吃逻辑/统计。
- **食物堆叠**：食物拖到另一个食物的 `foodCollider` 上且双方 `canStack=true` → `AddFood` 把被拖食物挂到底层食物 `additive` 下，`localPosition.y = 底层高度 × topFoodPositionRate`；烟雾粒子 `ITEM_FoodStack` 不在预制件里固定，运行时从 `newUIController.transform.Find("Menu/UIParticle/ITEM_FoodStack")` 实例化（Level44 场景的 `Menu` 预制件已带该模板），预制件无需自带粒子节点；叠在上面的食物会跟随底层一起拖动/整组食用。
- **存档位**：`FoodComponent` 用 `statuses[1]` 存食物状态（`Pack/Raw/Cooked/RawPiece/CookedPiece`）、`statuses[2]` 存熟度 alpha；没有状态时默认 `Raw`。与饮品（`statuses[0]` 颜色、`statuses[1]` 液体类型）不同，两者不会在同一物品上同时出现。
- 生成器只自动做基础食物（`Raw`/`Cooked`/`additive`/`foodCollider` + `FoodComponent`，根节点布局按上表）；`通用_拆袋`（`Pack` + `FoodPackageFeature`）、加热变色、切割（`RawPiece`/`CookedPiece`）、合成 `combinationList` 等扩展规则会告警，需要按对应房间参考人工补。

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
| `water` | 液体图层 `Image`，Layer `5`；初始 `alpha=0` 表示空杯，`alpha=1` 表示满液。着色/淡出就是液体表现；无水节点即无限饮料 |
| `receiveWater` | 仅杯子（能承接倒入/液体混合）：Layer `5`、`RectTransform` + `BoxCollider2D isTrigger=1`（尺寸与 `drink` 相同/对齐，35_3086 碰撞体 `98.45×38.79`）、节点默认 `active=true`；其他容器拖到它上面即可倒水并混色 |
| `icon` | 空容器外观。`cup`：用空杯图 `{编号}_1.png` 且常显 `alpha=1`（水层淡出后露出）；`bottle`：用空杯图初始 `alpha=0`，`DrinkFeature` 用尽时 `water` 淡出、`icon` 淡入（参考 35_1066）；`infinite`：可沿用模板 `icon` |
| `DrinkFeature` | 挂根节点。`liquidType`：`0 普通 / 1 热饮 / 2 汽水`；`overridePourColor` + `pourColor` 控制倒出颜色（未勾选时取根 `Image` 的 RGB） |
| `WaterCupFeature` | 仅杯子，挂根节点。`initialLiquidType` 默认 `0`；`pourVisual` 可选壶嘴水流节点 |

满杯/空杯两张图的用法（参考 35_1066；`{编号}.png` 满杯、`{编号}_1.png` 空杯）：

| `drinkKind` | `water` | `icon` | 喝/倒空表现 |
|---|---|---|---|
| `bottle`（单次饮用、不可倒入） | `{编号}.png`、初始 `alpha=1` | `{编号}_1.png`、初始 `alpha=0` | `DrinkFeature` 1 秒 `water` 淡出 + `icon` 淡入，存 `statuses[0]="1"` |
| `cup`（单次/可承接倒入、`特殊_液体混合`） | `{编号}.png`、初始 `alpha=1`（或空杯时 `alpha=0`） | `{编号}_1.png`、常显 `alpha=1` | `WaterCupFeature.EmptyLiquid()` 让 `water` 1 秒淡出露出空杯；可再被其他饮料倒入、混色并恢复满液 |
| `cup`（空杯、可接水，如 35_3086/44_52） | 液体遮罩/空杯区域图、初始 `alpha=0` | 空杯图、`alpha=1` | 接水/倒入时 `water` 变色并保持满液 `alpha=1` |

- `特殊_液体混合`：PRD specialRule 含该词（如 32/33 饮品、47~51/53 玻璃杯）表示饮品要能承接其他容器倒入并混色，**必须按 `cup` 结构生成**（`water` + `receiveWater` + `WaterCupFeature`，参考 `35_3086`）；模型在 plan 应填 `drinkKind=cup`，留空时生成器也会按该规则兜底为 `cup`。
- `特殊_雪顶/纹理液体`：项目没有独立雪顶层/染色层实现，按 35_1066 的做法整杯图（含奶油/纹理/配料）放进 `water`、空杯图放 `icon`，喝空/倒空只切两层显隐；若需雪顶不随颜色混合变化，需另做分层 Feature。

交互与存档：

- **喝**：拖到角色 `Mouth` 上方悬停 0.5 秒 → 倾斜 45° → 播 `character_drink_`、角色 1 秒进食表情、上报 `Totarget` → 消耗。杯子交给 `WaterCupFeature.EmptyLiquid()`；一次性饮料淡出 `water`；无限饮料不消耗。
- **倒进其他杯**：目标是另一杯的 `receiveWater`；`DrinkFeature` 用于一次性/无限饮料，`WaterCupFeature` 用于杯间倒水（源杯须满液）。按透明度加权混色（`FeatureUtility.MixDrinkColor`），目标杯负责 1 秒变色、特效与存档。
- **接水**：杯子悬停或落入饮水机 `cuproom1/2`、咖啡机 `fillArea` 时，由 `WaterCupFeature` 调对应家具 Feature 取液体；饮水机两路出水 0.5 秒渐显、2.5 秒自动关，咖啡机 2 秒热咖啡。
- **加热**：微波炉运行期间收纳区内的杯子 `SetHeating(true)` → 变 `Hot` + 热气，3 秒后 0.2 秒内蒸发清空并保存；提前取出保存当前状态。
- **存档位**：杯子 `statuses[0]="r-g-b-a"` 颜色串（旧空杯兼容 `"0"`）、`statuses[1]=0/1/2` 液体类型；一次性饮料 `statuses[0]="1"` 表示用尽。读档只恢复表现，不播音效/粒子/不写档。
- **房间隔离**：`DrinkFeature`、`WaterCupFeature`、`WaterDispenserFeature`、`CoffeeMachineFeature` 都用本房间 `Assets/Level{N}/Script/Features` 副本；水源家具也必须用本房间实现，不得引用别的房间。

生成器自动部分（`EnsureDrink` / `EnsureCupStructure`）：

- 只对根节点带 `DragItem` 的物品生效；家具误标 `通用_喝` 时只告警跳过。
- `drink` 缺失时按占位比例补：宽 `0.7×root宽`、高 `0.25×root高`、中心 `y=0.38×root高`，Layer `5`，**必须按美术微调**。
- 挂 `DrinkFeature`；`drinkType` 非空时写 `liquidType`，`drinkColor` 非空时写 `overridePourColor=1` + `pourColor`。
- `drinkKind=cup`/模板推断为 cup 时：补 `receiveWater`（Layer `5` + `BoxCollider2D isTrigger`，尺寸位置跟 `drink` 一致、确保 `active=true`）、挂 `WaterCupFeature` 并在 `drinkType` 非空时写 `initialLiquidType`；已有 `receiveWater` 的碰撞体不覆盖。
- 含 `特殊_液体混合` 且 plan 未填 `drinkKind` 时自动按 `cup` 处理（补 `receiveWater` + `WaterCupFeature`）。
- 缺 `water` 的 `cup`/`bottle`：若房间贴图同时存在 `{编号}.png`（满杯）与 `{编号}_1.png`（空杯），`EnsureDrinkArtLayers` 自动补 `water`（满杯图）并把 `icon` 换成空杯图：`cup` 时 `icon` 常显 `alpha=1`，`bottle` 时 `icon` 初始 `alpha=0`；自定义美术或节点已存在时不覆盖。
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

「程序Notes」出现灯光描述（如 `常规光：5`、`弱光：2.5`、`亮度：暖光灯、常规光5`）时，计划里 `light`/`lighting` 为 `true`、`brightness` 给出灯光档位，生成器会勾选 `DragFurniture`/`DragItem` 的 `isLight`、`isLighting` 并写 `brightness`。`brightness` 是 int 档位：弱光 2.5→1、常规光 5→2、强光 7.5→3（Notes 只有关键词没有数字时用关键词默认档位）。

家具灯（`kind=furniture` 且 `light=true`）以 `Assets/Level{N}/Furniture/{N}_7.prefab` 为基准结构：

| 节点 / 组件 | 要求 |
|---|---|
| 根节点 | `RectTransform + Image(透明、raycast) + UGUIDrag + DragFurniture{N} + LightFeature` |
| `outline` | `Image + MyOutline`，材质 `MainApp/Comm/Matrial/outline.mat`，默认隐藏 |
| `icon` | 熄灯图，关灯时 `alpha=1` |
| `btn1` | 透明 `Image + Button + ClickButton(index=预制件名)` |
| `btn1/open` | 亮灯图，默认 `active` |
| `LightFeature` | `toggleButton=btn1`、`onVisual=btn1/open`、`offIcon=icon`，音效前缀用默认值 |

- 模板优先克隆同房间灯具；生成器会把 `ClickButton.index` 自动改成新预制件名。模板不是灯具时，会补 `icon`/`btn1`/`open` 与 `LightFeature`（亮灯图取 `{N}_{编号}_1`，找不到先用 icon 同款图占位，等美术替换）。
- `LightFeature` 必须用本房间实现 `Assets/Level{N}/Script/Features/LightFeature.cs`（`Level{N}.Features`），不要引用别的房间；生成器找不到时会告警并跳过补结构。
- 非灯具不会克隆灯具结构：计划优先挑同房间非灯具外壳，生成器还会移除模板带来的 `LightFeature` 与 `btn1/open` 亮灯图。
- 默认打开：`open` 默认激活 + `icon` 透明 + `isLight=1/isLighting=1`。要“进房就亮”还需在 `furnituredata.json`/`itemdata.json` 写 `statuses[0]="1"`；从箱子里出来才亮（【开箱后默认打开】）则填箱体 `FurnitureBoxFeature.initiallyLitFurnitureIds`。


生成后仍需人工补齐（脚本不会猜）：`collider` 的**几何与数量**（生成器已建默认 `collider_1`，见下）、`trashroom`/`toiletroom` 的**开合变体**（`FrameOpenCloseFeature` + `TrashCanFeature`）、**柜门/抽屉开合的帧图与尺寸位置**（节点和组件已由 `EnsureCabinetOpenClose` 建好：`frames` 下 2 帧是 `icon` 占位图，所有节点统一 `100×100` 占位尺寸）、**可饮用物品的液体美术与判定区几何**（`drink`/`receiveWater` 已按占位比例建好、`DrinkFeature`/`WaterCupFeature` 已挂并回填字段，但 `water` 图形、`drink`/`receiveWater` 贴合位置要按美术调；杯子缺 `water` 时接水不可见）、**手持一次性动作 Feature 的房间副本**（生成器只挂已存在的 `DumbbellWorkoutFeature`，缺文件时需从 Level44 复制并改命名空间）、容器上的 `LongItemPlacement`、除 `LightFeature`/`DrinkFeature` 之外的 Feature、特殊命名节点。

`collider` 的自动部分：`ApplyFurnitureStructure` 会先删掉模板带来的所有 `collider_*` 和名字含 `hookup` 的挂点；「程序_通用规则」含 `通用_堆叠` 时建一个 `collider_1`（`RectTransform` + `BoxCollider2D` 尺寸 = 根节点、Layer `7`、`Collider2DTool{房间}` 的 `colLayer=4`、`isAdsorption=1`），并按时含 `通用_收纳` 自动把 `isContainer` 设为 `1`（否则 `0`）。它不含 `size` 子节点、也不按美术分层，所以仍需人工：collider 的位置/尺寸按美术台面、层板/格位再补 `collider_2..N`、按开口补 `size` 子节点、**逐个复核 `isContainer` 是否与「收纳格 / 摆放面」的实际用途一致**（判断规则见前文「是否建 collider、用「容器」还是「吸附」」一节）。

`icon`/`outline` 不需要人工补齐：有同名贴图时会连同根节点几何一起自动写入（`ApplyArt` 按 `Floor`/`Top`/`Wall`/`Carpet` 规则改 root、icon、outline 的尺寸、位置和图像）；只有「模板里本来没有该节点」或「没有 `{编号}.png`」时才要人工处理。生成器只更新已存在的 `icon`/`outline`，不会创建缺失的节点。

### 4. 入箱与排序（写操作，仅明确要求时执行）

- 固定家具：把预制件临时拖到场景 `Content/{wall|floor|top|carpet}` 下摆好，用 `Tools/房间生成/房间家具数据生成` 烘焙成 `Level{N}_furnituredata.json`（可勾选生成后删除场景实例）。
- 数量：`Tools/房间生成/读取Excel生成房间Prefab` 的「同步 Small 箱内普通节点数量」，或按 `plan.json` 的 `expectedCount` 手工增删 `pos` 下同名空节点。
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
- 书籍物品：生成器按「书籍类物品」小节自动建结构（名称含「书」+ 有同名贴图时）；`triggerRange` 由生成器按 `(书高, 书宽) × UILossyScale` 写入，人工改尺寸时也必须按比例重算，禁止用 Load Rect Transform 的结果。
- 物品 triggerType：默认 `Point` + `triggerRange=(1,1)` + `triggerPos=null` + `dragOffset=(0,60)`；只有食物（`FoodComponent`，另需 1×1 `triggerPos` 子节点与 `dragOffset=(0,50)`）、饮品（`DrinkFeature`/`WaterCupFeature`，根尺寸 `Range`）、书籍/细长物/手持信息（`BookFeature`/`LongItemFeature`/`HandHoldInfoFeature`，`(高,宽)` 对调 `Range`）例外；`triggerRange` 统一按 root 尺寸 × `0.00244` 计算，不要偷懒对普通物品全局写 Range。
- 可饮用物品：只有 `drink=true`（`通用_喝`）的物品保留 `drink` 区并挂 `DrinkFeature`；`drinkKind=cup` 才补 `receiveWater` + `WaterCupFeature`。有 `water` 节点＝会消耗（一次性/杯子），无 `water`＝无限饮料；存档位固定为杯子 `statuses[0]` 颜色串 + `statuses[1]` 类型、一次性饮料 `statuses[0]="1"`，新 Feature 不得占用这两位。`drink`/`receiveWater` 的占位几何必须按美术复核，`water` 图形必须人工补。
- `通用_旋转角度03_细长类`：生成器按 root 宽高自动补 `LongItemFeature`（纵向美术 `defaultOrientation=Vertical(1)`、横向 `Horizontal(0)`、`rotationAngle=-90`）与 `HandHoldInfoFeature`（横向 `localRotationZ=-90`、纵向 `0`、`enableRotation=true`），且 `UGUIDrag.triggerType` 自动为对调 `(高,宽)` 的 `Range`；`rotationAngle` 正负、镜像/手持位置需按美术复核，禁止只加 Feature 不改 triggerType。
- `特殊_堆叠_盘子`：生成器自动补 `collider`（Layer 7、BoxCollider2D 覆盖盘面、Collider2DTool{N} 的 `colLayer=3`/`isAdsorption=1`/`checkWidth=1`/`stackMutexGroup=plate`）并写 `DragItem.stackMutexGroup=plate`；盘子靠该 collider 互相叠放，盘面上放东西会挂到盘子 collider 下随盘子移动，禁止另外手写一套互斥逻辑。
- 食物（`通用_吃`/`通用_食物堆叠`）：逻辑只在公共层 `FoodComponent`，预制件按「通用_食物堆叠 / 通用_吃（食物）」建 `Raw`/`Cooked`/`additive`/`foodCollider`，根节点 pivot 必须在底边 `(0.5,0)`、根碰撞盒必须是底部薄条 `(w,10)@(0,5)`；禁止把 `Raw` 做成 `pivot=(0.5,0.5)` 的居中根节点，也不要漏 `additive`/`foodCollider`，否则堆叠定位和吃判定会错位。
- 手持一次性动作：只有 PRD「拖拽交互效果」明确写了「拖动到模特手持后触发 XX 动作，持续 N 个回合后恢复普通手持」才把 `holdWorkout` 置 `true`；动作由物品侧 `DumbbellWorkoutFeature` 实现，只动持物手臂、另一只手保持普通动作、默认锁世界角度，禁止改角色预制件或把动画写进 `DragItem{N}`。
- 家具 `icon` 与根节点 `Image.raycastTarget` 必须为 `true`（Floor 薄条家具也一样），它承担家具的拖拽/点击命中；不要为了「不挡物品」而关掉，物品选中由层级与独立按钮节点处理。
- 垃圾桶：默认只建常开的投放区（`BoxCollider2D isTrigger=1`、不加 `Collider2DTool`），不加开合组件；节点名由 plan 的 `specialArea` 决定（生成计划时按道具名称判断 `trashroom`/`toiletroom`），PRD 明确要求开盖才能扔时，才加 `cabinet/door1` + `btn1/btn2` + `FrameOpenCloseFeature` + `TrashCanFeature` 并把投放区改默认 inactive。
- 柜门/抽屉开合：触发判断只由模型读 PRD「单击交互效果」完成（出现「单击可打开/关闭柜门」「单击可打开/关闭抽屉」才加），结果写进 plan 的 `openClose`/`openCloseCount`；生成器不做文本推断，只按字段建节点与组件。只读模式不得直接加节点。
- 灯光：Notes 含 `常规光/弱光/强光 + 数值`（可带「亮度」前缀）时，`isLight=1`、`isLighting=1`，`brightness` 按档位 2.5→1 / 5→2 / 7.5→3 写入；只在名称/美术里提到「暖光灯」而无强度的，不当作灯光强度处理。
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
| `collider` 自动部分（删模板 collider/hookup、`stack` 建 `collider_1`、`isContainer`） | `ApplyFurnitureStructure` |
| `icon`/`outline` 与根几何、贴图 | `ApplyArt` |
| 家具灯 `LightFeature`/`btn1`/`open` | `EnsureLamp`（+ `StripLampStructure`） |
| 可饮用物品（drink 裁剪、`drink`/`receiveWater`、`DrinkFeature`/`WaterCupFeature` 与液体配置） | `EnsureDrink` + `EnsureCupStructure`（只读 plan 的 `drink`/`drinkKind`/`drinkType`/`drinkColor`；`drinkKind` 为空时按模板节点推断） |
| `通用_旋转角度03_细长类`（`LongItemFeature` + `HandHoldInfoFeature`，按 root 宽高判横/纵向美术） | `EnsureLongItem`（读 plan 的 `commonRule`，在 `ApplyDragTrigger` 之前补组件，随后 triggerType 自动为对调 Range） |
| `特殊_堆叠_盘子`（`collider` 叠放区、`stackMutexGroup=plate`、吸附面参数） | `EnsurePlateStack`（读 plan 的 `specialRule`，按 root 尺寸生成 collider/Box/Collider2DTool{房间} 并写 DragItem 互斥组） |
| `通用_吃` / `通用_食物堆叠`（`FoodComponent`、`Raw`/`Cooked`/`additive`/`foodCollider`、根节点底边 pivot 与底部薄条碰撞盒） | `EnsureFood`（读 plan 的 `commonRule`，在 `ApplyDragTrigger` 之前建食物节点并配置 `FoodComponent.canEat/canStack/rawId`） |
| 手持后播放一次性动作（举哑铃等） | `EnsureHoldWorkout`（`holdWorkout=true` 时挂本房间 `DumbbellWorkoutFeature`，回填 `workoutAnimIndex`/`playCount`/`keepWorldRotation`；缺 Feature 只告警） |
| `UGUIDrag`/`DragItem` 字段、`data.name`/`type`/`isFixed`/`canHand` | `ApplyFurniture`/`ApplyItem`/`ApplyDragTrigger` |
| 物品 `triggerType` 规则（Point/Range、`triggerPos`/`triggerRange`/`dragOffset`，食物补 `triggerPos` 子节点） | `ApplyDragTrigger` → `ApplyItemDragTrigger`（在 `Ensure*` 之后调用，按根节点最终组件判定） |
| plan 字段（`light`/`drink`/`drinkKind`/`drinkType`/`drinkColor`/`dragEffect`/`holdWorkout`/`workoutAnimIndex`/`workoutPlayCount`/`keepWorldRotation`/`stack`/`specialRule`/`specialArea`/`sitType`/`openClose`/`openCloseCount`/`commonRule`/`template`…） | `scripts/plan_assets.py` 的行输出；生成器只读这里出现的键（`specialArea`/`sitType`/`openClose`/`openCloseCount`/`drinkKind`/`drinkType`/`drinkColor`/`holdWorkout`/`workoutAnimIndex`/`workoutPlayCount`/`keepWorldRotation` 由模型在计划阶段填写） |
| PRD 抽取字段（`id/name/attr/place/flip/commonRule/specialRule/...`） | `scripts/prd_extract.py` |

- 生成器新增/改名方法、增删 plan 字段或自动补齐项时：同步改上表对应章节与「生成后仍需人工补齐」，并跑一次 `csc` 编译验证（DOTween 引 `Assets/Packages/GameKit/DoTween/DOTween/DOTween.dll`）。
- 反过来只改本文件、不动生成器，会让文档与实际产出不一致，视为未完成。

## 交付物

- 默认只读交付：`plan.json`（含每行判定与问题）+ 缺失/待补清单，不动任何资产。
- 明确要求写操作时才追加：新增预制件清单（生成器 Console 输出）、被删除/覆盖的文件清单。
