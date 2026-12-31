# 关键词规则卡：drink（可饮用物品）

- 规则 id：`drink`
- 触发来源：`commonRule` 含 `通用_喝`；`specialRule` 含 `特殊_液体混合` 或 `特殊_雪顶/纹理液体`
- 适用：`kind=item`
- 产物摘要：`drink`/`water`/`receiveWater`/`icon` 节点、`DrinkFeature`、`WaterCupFeature`、`drink`/`drinkKind`/`drinkType`/`drinkColor` plan 字段；`afterDrinkFaces` 为人工配置。
- 参考实现：`Assets/Level35/Item/35_3086.prefab`（可接水杯，满/空两层 + `receiveWater` + `WaterCupFeature`）、`35_1066`（一次性饮料：满杯图 `1066.png` 放 `water` + 空杯图 `1066_1.png` 放 `icon`）、`35_1087`（饮水机）。逻辑全部由物品根节点上的 `DrinkFeature` / `WaterCupFeature` 承担，不写进 `DragItem{N}`。

## 触发与 plan 字段

- `plan_assets.py` 自动置 `drink = '通用_喝' in commonRule`。
- 模型在阶段 3 填写（仅 `drink=true` 的行）：
  - `drinkKind`：名称/说明是杯子（杯、马克杯、纸杯、咖啡杯等，能接水或互相倒水）→ `cup`；一次性瓶/罐装饮料 → `bottle`；可无限次饮用、倒出（如饮料机出杯、续杯）→ `infinite`。留空或非法时生成器告警并按 `cup` 构建（从零构建无模板节点可推断）。
  - `drinkType`：名称/说明含热饮（热咖啡、热茶、热水）→ `hot`；含汽水/气泡饮料 → `soda`；其余 → `normal` 或留空。
  - `drinkColor`：需要显式倒出颜色时，允许读取对应贴图（满杯/液体图）获取颜色，取**图片中颜色面积最宽的颜色**，写 `#RRGGBB`；无法确定或需按美术再调时留空。
  - `specialRule` 含 `特殊_液体混合` 时必须填 `drinkKind=cup`（留空时生成器也会按该规则兜底为 `cup`）。
- 生成器不再挑选/克隆模板：可饮用行直接从零构建 drink 区与 `DrinkFeature`，建议始终显式填 `drinkKind`；`water` 图形始终需要按美术复核/人工补。

## 三种形态

| `drinkKind` | 判定 | 节点 | 组件 | 行为 |
|---|---|---|---|---|
| `cup` | 有 `water` + `receiveWater` | `drink` / `water` / `receiveWater` / `icon` | `DrinkFeature` + `WaterCupFeature` | 接水、杯间互倒、混色、热饮/汽水效果、颜色+类型存档 |
| `bottle` | 有 `water`、无 `receiveWater` | `drink` / `water` / `icon` | `DrinkFeature` | 喝一次或倒空后 `water` 淡出、`icon` 显示为空容器，存 `statuses[0]="1"` |
| `infinite` | 无 `water` | `drink` / `icon` | `DrinkFeature` | 不消耗，可无限次喝、无限次往杯里倒，不写消耗存档 |

## 节点结构（参考 35_3086，root `98×127`）

| 节点 / 组件 | 要求 |
|---|---|
| `drink` | 根节点直接子节点，**必须有**；只有 `RectTransform`，Layer `5`；是饮用与倒水的判定区（与角色 `Mouth` 或其他杯的 `receiveWater` 做世界矩形重叠判定）。35_3086 为 `98.45×38.79 @ (-0.08, 44.21)` |
| `water` | 液体图层 `Image`，Layer `5`；初始 `alpha=0` 表示空杯，`alpha=1` 表示满液。着色/淡出就是液体表现；无水节点即无限饮料。**层级必须在 `icon` 之下（被空杯图遮挡）**：`water` 在前、`icon` 紧随其上，不能反过来盖住空杯图 |
| `receiveWater` | 仅杯子（能承接倒入/液体混合）：Layer `5`、`RectTransform` + `BoxCollider2D isTrigger=1`（尺寸与 `drink` 相同/对齐，35_3086 碰撞体 `98.45×38.79`）、节点默认 `active=true`；其他容器拖到它上面即可倒水并混色 |
| `icon` | 空容器外观。`cup`：用空杯图 `{编号}.png` 且常显 `alpha=1`（水层淡出后露出）；`bottle`：用空杯图 `{编号}_1.png` 初始 `alpha=0`，`DrinkFeature` 用尽时 `water` 淡出、`icon` 淡入（参考 35_1066）；`infinite`：沿用基线 `icon`（`{编号}.png`） |
| `DrinkFeature` | 挂根节点。`liquidType`：`0 普通 / 1 热饮 / 2 汽水`；`overridePourColor` + `pourColor` 控制倒出颜色。倒出颜色解析与 Level43 对齐：有水层且非空取水层实际 RGB → `overridePourColor` 时取 `pourColor` → 根 `Image` 有效 RGB → 已配置的非白色 `pourColor` → 旧默认色；空杯接收时先把 `water` 的 RGB 设为目标色、alpha=0 再 1 秒淡入，避免从白色渐变导致颜色不符 |
| `WaterCupFeature` | 仅杯子，挂根节点。`initialLiquidType` 默认 `0`；`pourVisual` 可选壶嘴水流节点 |

## 满杯/空杯两张图用法

**注意 `cup` 与 `bottle` 的编号约定相反**：`cup` 空杯=`{编号}.png`、液体层=`{编号}_1.png`（如 47~51/53 玻璃杯）；`bottle` 满杯=`{编号}.png`、空杯=`{编号}_1.png`（参考 35_1066）。

| `drinkKind` | `water` | `icon` | 喝/倒空表现 |
|---|---|---|---|
| `bottle`（单次饮用、不可倒入） | `{编号}.png`、初始 `alpha=1` | `{编号}_1.png`、初始 `alpha=0` | `DrinkFeature` 1 秒 `water` 淡出 + `icon` 淡入，存 `statuses[0]="1"` |
| `cup`（单次/可承接倒入、`特殊_液体混合`，如 47~51/53 玻璃杯） | `{编号}_1.png`（液体层）、默认初始 `alpha=0`（空杯） | `{编号}.png`（空杯）、常显 `alpha=1` | `WaterCupFeature.EmptyLiquid()` 让 `water` 1 秒淡出露出空杯；可再被其他饮料倒入、混色并恢复满液 |
| `cup`（空杯、可接水，如 35_3086/44_52） | 液体遮罩/空杯区域图、初始 `alpha=0` | 空杯图、`alpha=1` | 接水/倒入时 `water` 变色并保持满液 `alpha=1` |

## 特殊规则

### 特殊_液体混合

PRD `specialRule` 含 `特殊_液体混合`（如 32/33 饮品、47~51/53 玻璃杯）表示饮品要能承接其他容器倒入并混色，**必须按 `cup` 结构生成**（`water` + `receiveWater` + `WaterCupFeature`，参考 `35_3086`）；模型在 plan 应填 `drinkKind=cup`，留空时生成器也会按该规则兜底为 `cup`。

### 特殊_液体混合 + 特殊_雪顶/纹理液体（按 `43_25` 处理）

当 PRD `specialRule` **同时**包含 `特殊_液体混合` 与 `特殊_雪顶/纹理液体`（如 `43_25`、`46_1010`）时，**不设 `snowTopLiquid=true`**，改为按 `43_25` 的三图可混合模式装配：

- 贴图与节点层级（从下到上）：`outline` → `water`（`{编号}_2.png`，初始 `alpha=0`，可混合液体层，`raycastTarget=false`）→ `icon`（`{编号}_1.png`，空杯外观，初始 `Image.enabled=false`）→ `drink` → `initialDrink`（`{编号}.png`，初始雪顶/纹理满杯图，初始 `Image.enabled=true`、`alpha=1`，`raycastTarget=false`）→ `receiveWater`（Layer `5` + `BoxCollider2D isTrigger=1`）。
- 组件字段：`WaterCupFeature` 置 `snowTopLiquid=false`，并绑定 `initialDrink`、`body`（`icon`）、`outline` 与 `initialDrinkColor`（初始雪顶/纹理饮品色，用于倒出与首次混色）。
- 运行时行为：
  1. 初始显示 `initialDrink`；`HasLiquid=true`，可饮用、可倒出（取 `initialDrinkColor`）；
  2. 初始态（`initialDrink` 显示期间）**不能接收其他液体或接水**（`TryReceiveLiquid`/`TryStartFill` 返回 `false`）；倒空/喝完后关闭 `initialDrink`、启用 `icon`（空杯），同步 `outline` 的 sprite/size/position 到 `icon`，之后作为普通空杯可接水、可倒入并混色写入 `water`；
  3. 读档若存在有效 `statuses[0]` 颜色串，则关闭 `initialDrink` 并按普通可混合杯恢复 `icon` + `water`。

### 特殊_雪顶/纹理液体（仅含雪顶、不含 `特殊_液体混合`）

`特殊_雪顶/纹理液体`（带雪顶，或内里有纹理/配料的液体，如 32 饮品1、33 饮品2）：项目没有独立雪顶层/染色层实现，外观仍按 35_1066 的做法把整杯图（含奶油/雪顶/纹理/配料）放进 `water`、空杯图放进 `icon`；这类液体**不参与普通液体混合**，互相倒水按以下规则处理：

1. 雪顶/纹理液体倒给雪顶/纹理液体：倒出一方变为空杯，被倒一方状态不变（不接液体、不混色、不改变外观）；
2. 雪顶/纹理液体倒给空杯或常规饮品：倒出一方变为空杯，被倒一方接满液体或按普通规则进行液体混色；
3. 常规饮品倒给雪顶/纹理液体：倒出的常规饮品变为空杯，雪顶/纹理液体状态不变（不接液体、不混色、不改变外观）。

即雪顶/纹理液体作为**倒出方**时只清空自己；作为**接收方**时无论来源是同类还是常规饮品都保持原状，只有目标为空杯/常规饮品时才真正接收并接满/混色。已实现于 Level44 的饮品 Feature：`WaterCupFeature` 增加 `snowTopLiquid` 标记——`TryReceiveLiquid` 对雪顶标记直接返回 false（不改色、不接水、不写档），`TryStartFill` 禁止水龙头给雪顶杯接水；`WaterCupFeature.TryPour` 与 `DrinkFeature.TryPour` 在目标为雪顶时仍播放倒液音效并清空/用尽倒出一方。`RoomPrdPrefabGenerator.EnsureCupStructure` 会在 `specialRule` 含 `特殊_雪顶/纹理液体` 时自动把 `WaterCupFeature.snowTopLiquid` 置为 true，其余规则由上述 Feature 逻辑统一处理，无需逐房间再写分支。

### 喝完后按角色播放表情（`DrinkFeature.afterDrinkFaces`）

`DrinkFeature` 的序列化列表 `afterDrinkFaces`（元素为 `DrinkFaceRule { role, emojiIndex }`）用于按角色配置“喝完 1 秒吃喝反馈后播放并保持”的表情；**当前由人工在预制件上配置，生成器不自动写入**。

| 项 | 要求 |
|---|---|
| 字段 | `afterDrinkFaces`：`DrinkFeature` 上序列化列表；元素为 `role`（`DrinkFaceRole`：`Human=1`/`Pet=2`/`Monster=4`/`All=7`，Flags 可多选）+ `emojiIndex`（33~52） |
| 角色匹配 | 按列表顺序取第一条 `emojiIndex` 在 33~52 且 `role` 命中当前角色的规则；宠物用 `player.IsPetBody` / `CharacterBodyTypes.IsPet(shape)`，怪物 `shape == "monster"`，人类为 `adult/kid/toddler/baby/senior` |
| 表情索引 | 取 33~52：`33` 开心 … `50 = emo`（人形 `50emo` / 宠物 `14emo`）；与 `TreadmillFeature` 的表情索引约定一致 |
| 行为 | 饮用 1 秒吃喝临时表情结束后命中规则 → `PlayEatAnim(false)` → `PlayFaceEmoji(emojiIndex)` 并保持**不恢复**（`faceEmoji/animIndex/animFaceIndex` 由 `PlayFaceEmoji` 写入并随存档持久化）。未命中规则时保留原有恢复表情逻辑；吃喝中途被取消（物品禁用/打断）时只结束吃喝临时表情，不播放规则表情 |
| 宠物注意 | 宠物 `PlayFaceEmoji(50)` 播放 Base 轨 `14emo` 整套表情动画并设置 `animIndex/animFaceIndex=50`，**同时会改变动作**，不是仅叠加五官；现有临时叠加表情 `PlayTemporaryEmoji` 只支持 1（吃喝）/2（辣）/4（穿戴），`pet/emoji` 无 emo 叠加资源 |
| Level44 现状 | 酒1~9（`44_54~58`、`44_60~63`；59 是蜡烛3）在 `DrinkFeature.afterDrinkFaces` 配置 `role=Pet(2)`、`emojiIndex=50`；其他饮品留空，保持原有“吃喝后恢复表情”逻辑 |

## 交互与存档

- **喝**：拖到角色 `Mouth` 上方悬停 0.5 秒 → 倾斜 45° → 播 `character_drink_`、角色 1 秒进食表情、上报 `Totarget` → 消耗。杯子交给 `WaterCupFeature.EmptyLiquid()`；一次性饮料淡出 `water`；无限饮料不消耗。
- **倒进其他杯**：目标是另一杯的 `receiveWater`；`DrinkFeature` 用于一次性/无限饮料，`WaterCupFeature` 用于杯间倒水（源杯须满液）。按透明度加权混色（`FeatureUtility.MixDrinkColor`），目标杯负责 1 秒变色、特效与存档。
- **接水**：杯子悬停或落入饮水机 `cuproom1/2`、咖啡机 `fillArea` 时，由 `WaterCupFeature` 调对应家具 Feature 取液体；饮水机两路出水 0.5 秒渐显、2.5 秒自动关，咖啡机 2 秒热咖啡。
- **加热**：微波炉运行期间收纳区内的杯子 `SetHeating(true)` → 变 `Hot` + 热气，3 秒后 0.2 秒内蒸发清空并保存；提前取出保存当前状态。
- **存档位**：杯子 `statuses[0]="r-g-b-a"` 颜色串（旧空杯兼容 `"0"`）、`statuses[1]=0/1/2` 液体类型；一次性饮料 `statuses[0]="1"` 表示用尽。读档只恢复表现，不播音效/粒子/不写档。
- **房间隔离**：`DrinkFeature`、`WaterCupFeature`、`WaterDispenserFeature`、`CoffeeMachineFeature` 都用本房间 `Assets/Level{N}/Script/Features` 副本；水源家具也必须用本房间实现，不得引用别的房间。

## 生成器自动部分（`EnsureDrink` / `EnsureCupStructure`）

- 只对根节点带 `DragItem` 的物品生效；家具误标 `通用_喝` 时只告警跳过。
- `drink` 缺失时按占位比例补：宽 `0.7×root宽`、高 `0.25×root高`、中心 `y=0.38×root高`，Layer `5`，**必须按美术微调**。
- 挂 `DrinkFeature`；`drinkType` 非空时写 `liquidType`，`drinkColor` 非空时写 `overridePourColor=1` + `pourColor`。
- `drinkKind=cup` 时：补 `receiveWater`（Layer `5` + `BoxCollider2D isTrigger`，尺寸位置跟 `drink` 一致、确保 `active=true`）、挂 `WaterCupFeature` 并在 `drinkType` 非空时写 `initialLiquidType`；已有 `receiveWater` 的碰撞体不覆盖。
- 含 `特殊_液体混合` 且 plan 未填 `drinkKind` 时按 `cup` 处理（补 `receiveWater` + `WaterCupFeature`）。
- 缺 `water` 的 `cup`/`bottle`：若房间贴图同时存在 `{编号}.png` 与 `{编号}_1.png`，`EnsureDrinkArtLayers` 自动补：**`cup` 用 `{编号}.png` 作 `icon` 空杯（常显 `alpha=1`）、`{编号}_1.png` 作 `water` 液体层（默认初始 `alpha=0`，空杯状态）**；`bottle` 用 `{编号}.png` 作 `water` 满杯、`{编号}_1.png` 作 `icon` 空杯（初始 `alpha=0`）。生成后 `water` 放在 `icon` 之下（`water` 置首、`icon` 紧跟其后）被空杯图遮挡；自定义美术或节点已存在时不覆盖。
- 从零构建不会预置多余节点：`infinite` 不建 `water`，`bottle` 不建 `receiveWater`；若生成后人工改 `drinkKind`，需同步增删对应节点。
- 自动部分只保证结构可运行；液体形状、`water`/`drink`/`receiveWater` 的贴合位置、颜色与雪顶/纹理分层仍需按美术复核（缺少 `{编号}_1.png` 或自定义液体图时会保留告警）。

## 人工补齐

- `drink` / `receiveWater` 的占位几何按美术微调；`water` 图形必须人工补（缺 `water` 时接水不可见）。
- `afterDrinkFaces` 按 PRD 交互说明手动配置（生成器不自动填）。
- 本房间 `DrinkFeature.cs`、`WaterCupFeature.cs`、`FeatureUtility.cs`（含 `LiquidType`）、`WaterDispenserFeature.cs`、`CoffeeMachineFeature.cs` 需存在于 `Assets/Level{N}/Script/Features`（缺 `DrinkFeature` 只告警不挂；缺 `WaterCupFeature` 跳过杯子结构）。

## 组合与冲突

- `通用_喝 + 特殊_液体混合` → 必须 `cup`（`receiveWater` + `WaterCupFeature`）。
- `通用_喝 + 特殊_液体混合 + 特殊_雪顶/纹理液体` → 按 `43_25` 三图模式处理（`initialDrink` + `icon` + `water` + `receiveWater`、`snowTopLiquid=false`），首次倒空/接水后切换为空杯 + 可混合液体层。
- `通用_喝 + 特殊_雪顶/纹理液体`（不含 `特殊_液体混合`） → 仍按 `water`/`icon` 两图做法 + `snowTopLiquid=true`；不参与普通混色。
- 与 `通用_拆袋` 并存的包装物本身是食物时按 `food.md` 处理包装；产出内容物若带 `通用_喝`，在产出物品自己的行按其规则生成。
- 饮品物品的 `triggerType` 在阶段 5 按最终组件重算为 `Range`（根尺寸 × 0.00244），见 `references/base/item-base.md`。

## 验收点

- [ ] `drink=true` 物品根节点有 `drink` 子节点（Layer 5）与 `DrinkFeature`；`drinkKind=cup` 时有 `receiveWater`（Layer 5 + BoxCollider2D isTrigger）与 `WaterCupFeature`。
- [ ] `water` 位于 `icon` 之下；`cup`/`bottle` 的贴图编号约定未反。
- [ ] 存档位：杯子 `statuses[0]` 颜色串、`statuses[1]` 液体类型；一次性饮料 `statuses[0]="1"`。
- [ ] `specialRule` 液体混合/雪顶规则按上述分支处理，`snowTopLiquid` 由生成器写入或人工复核。
- [ ] 本房间 Feature 副本齐全（无跨房间引用）。
- [ ] 人工项（`water` 美术、`drink` 几何、`afterDrinkFaces`）已列入待补清单。
