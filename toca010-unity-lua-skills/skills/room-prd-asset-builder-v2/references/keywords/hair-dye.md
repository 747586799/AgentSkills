# 关键词规则卡：hair-dye（通用_染发 / 洗护品染发）

- 规则 id：`hair-dye`
- 触发来源：`commonRule` + `dragEffect` + `particle1..3`
- 触发条件：`commonRule` 同时含 **`通用_旋转角度04_洗护品`、`通用_染发`** 的可倾倒洗护/染发类手持物品（如 44_88~44_95）；`dragEffect` 描述拖拽倾倒料流，料流矩形持续接触人形 NPC 的 `Hair` 碰撞体后染色。
- 适用：`kind=item`
- 产物摘要：`DragEffectFeature` 倾倒参数、料流粒子几何、`hairDyeArea`、本房间 `HairDyeFeature`、粒子 `startColor` 染色、两态 `DragVisualFeature`、`DragItem` 参数；plan 的 `dragParticle`/`dragParticleSound`/`hairDyeColor`
- 参考实现：`Assets/Level44/Item/44_88.prefab`~`44_95.prefab`，源头参考 `Assets/Level35/Item2/35_2105.prefab`。

## plan 字段

| 字段 | 要求 |
|---|---|
| `dragParticle` | 必须填实际 `ITEM_xxx` 料流粒子（不要取 `NPC_HairColor`）：44_88~93/95 为 `ITEM_Cream`，44_94 为 `ITEM_SerumDrips`；由 `EnsureDragEffect` 实例化到根节点下并挂 `DragEffectFeature`，粒子默认 `active=false` |
| `dragParticleSound` | 拖拽循环音效；留空时生成器默认 `object_oil_pour_loop` |
| `hairDyeColor` | 只在 `commonRule` 含 `通用_染发` 时填写：允许读取物品对应贴图获取颜色，取**图片中颜色面积最宽的颜色**，填 `#RRGGBB`（Alpha 恒为 1；min 色由生成器按 0.68 倍计算），如 44_88 填 `#40C0D0`；也可以留空沿用料流粒子默认颜色。它同时作为 NPC 头发染色和料流粒子颜色来源（`HairDyeFeature` 运行时读粒子 `main.startColor.colorMax`）。 |

## 生成器自动部分（`EnsureHairDye`）

在 `EnsureDragEffect` / `EnsureDragVisual` 之后执行：读 plan 的 `dragParticle`/`dragParticleSound`/`hairDyeColor` 与 `commonRule`，自动配置 `DragEffectFeature` 倾倒参数、料流粒子几何、`hairDyeArea`、本房间 `HairDyeFeature` 挂载与 `flowArea`、粒子 `startColor` 染色值，以及存在 `{编号}_1.png` 时的 `DragVisualFeature`。**`HairDyeFeature.cs` 源码不会自动创建**：缺文件时生成器只告警并跳过挂载，需要先从 Level44 复制并改成本房间命名空间；染发逻辑全部在 Feature 内，不要写进 `DragItem{N}`。

| 项 | 要求 |
|---|---|
| 房间 Feature 副本 | `Assets/Level{N}/Script/Features/HairDyeFeature.cs`，命名空间 `Level{N}.Features`；从 `Assets/Level44/Script/Features/HairDyeFeature.cs` 复制并改命名空间，禁止引用其他房间组件；挂**物品根节点**，通过 `IDragItemBeginDragHandler` / `IDragItemBeforeEndDragHandler` 接收回调 |
| 料流粒子 | 取实际的 `ITEM_xxx` 料流粒子（不要取 `NPC_HairColor`）：44_88~93/95 为 `ITEM_Cream`，44_94 为 `ITEM_SerumDrips`；由 `dragParticle` 交 `EnsureDragEffect` 实例化到根节点下并挂 `DragEffectFeature`，粒子默认 `active=false` |
| `DragEffectFeature` | `rotationTarget = icon`、`dragRotationZ = -45`（**`通用_旋转角度04_洗护品` 只能取 `45` 或 `-45`**，按美术倾倒方向选正负，禁止填 `-135` 等其他角度）、`rotationDuration = 0.2`、`effectRoot = 料流粒子节点`、`effectStopMode = Default(2)`、`loopSound = object_oil_pour_loop` |
| 料流粒子节点几何 | 挂在根节点下、不随 `icon` 旋转；倾倒后出料口在右下方。参考 35_2105（根 129×222 → `anchoredPosition(81, -93)`、`sizeDelta(172, 121)`），按比例换算：`anchoredPosition = (0.628w, -0.419h)`、`sizeDelta = (1.333w, 0.545h)`，`anchor/pivot` 居中 |
| `hairDyeArea` | 料流粒子节点下的子节点（Layer `5`，只带 `RectTransform`），`pivot = (0.5, 1)`、`anchoredPosition = (0, 0)`、`sizeDelta = (0.279w, 0.541h)`，表示从出料口向下延伸的料流范围；`HairDyeFeature.flowArea` 指向它（留空时按子节点名 `hairDyeArea` 查找）；不在预制件中挂碰撞体或图片 |
| 染发颜色 | 取自 plan 的 `hairDyeColor`（空串保留粒子默认色）；生成器覆盖嵌套粒子 `InitialModule.startColor.maxColor/minColor`（min = `0.68 × max`），`HairDyeFeature` 运行时读 `main.startColor.colorMax`（Alpha 置 1）；模型按各物品美术主色分别填写（44_88 青、44_89 浅蓝、44_90 米棕、44_91 淡黄、44_92~95 粉系） |
| 两态贴图 | PRD 美术note 为「2种状态：开/关」「放置/拖起」且存在 `{编号}_1.png` 时挂本房间 `DragVisualFeature`：`targetImage = icon 的 Image`、`restingSprite = {编号}.png`、`draggingSprite = {编号}_1.png`（44_88/90/91/92/95）；单图物品（44_89/93/94）不挂 |
| `DragItem` | `canDrink = 0`、`canHand = 1`、`pickSound = item_pick_light_`、`dropSound = item_drop_light_`；普通物品 `UGUIDrag.triggerType = Point`、`triggerRange = (1, 1)`、`dragOffset = (0, 60)` |
| 行为 | 拖拽时 `DragEffectFeature` 旋转 `icon` 并播料流粒子/循环音效；`HairDyeFeature` 以 `Physics2D.OverlapBox` 检测料流矩形内的 `Hair` 碰撞体，只接受人形体型（Adult/Kid/Baby/Senior/Toddler），需持续接触 `1s`；若颜色与 `modelSpine.Data.hairColor` 相同则跳过；变色时调用 `ChangeSlotColor(BodyParts.Hair, color)`、更新 `Data.hairColor`、`SaveData()`、`PlayHairChangeEffect(color, color × 0.8)`（激活 `eff_hairchange`，`smoke1 = 发色`、`smoke2 = 发色×0.8`，`MagicDust` 星星随激活播放）、`PlaySurprisedAnim()`（临时表情 `6`），并延迟 `0.5s` 播放 `object_new_bling` |
| 音效 | 拖拽循环音 `object_oil_pour_loop`（`DragEffectFeature.loopSound`）；染发完成音 `object_new_bling`（`HairDyeFeature` 内延迟 0.5s）；`NPC_HairColor` 粒子挂在 NPC 预制件上，不在物品预制件重复生成 |

## 判定条与人工补齐

- 判定条：旋转角度由模型按优先级判断后显式写入 `plan.json` 的 `dragRotationZ` / `rotationDuration`：① 若 PRD 显式指定旋转规则（如 `通用_旋转角度01_调味料`/`调料品` → `150°/0.1s`、`通用_旋转角度04_洗护品` → `-45°/0.2s` 或 `45°/0.2s`），严格优先按显式规则填写；② 若未显式指定旋转规则但含 `通用_染发`，默认使用洗护品倾倒参数 `-45° / 0.2s`（生成器 `EnsureHairDye` 仅在 plan 未传字段时兜底 `-45 / 0.2`，已传则原样保留）；③ 普通「拖拽时，触发粒子效果」且无染发规则的行只按 `drag-effect.md` 挂 `DragEffectFeature`。若某行 `commonRule` 未写 `通用_染发` 但 `particle1` 含 `NPC_HairColor`，需先向用户/策划确认是否染发。
- 房间隔离：`HairDyeFeature`、`DragEffectFeature`、`DragVisualFeature` 都必须用本房间 `Assets/Level{N}/Script/Features` 副本；料流粒子引用公共 `Assets/MainApp/Effect/ParticlePrefab`（`UIPrefabs` 优先）。
- 生成后需按美术复核：`dragRotationZ` 正负（仅允许 `45` 或 `-45`）与倾倒方向、料流粒子与 `hairDyeArea` 位置/尺寸、各物品染色值 `hairDyeColor` 是否贴合、两态贴图切换时机。

## 组合与冲突

- 常同时命中 `drag-effect`（基础粒子节点）与 `drag-visual`（两态贴图）；以本卡参数覆盖普通拖拽粒子默认值，`matchedRules` 应同时包含 `hair-dye`（及实际的 `drag-effect`/`drag-visual`）。
- `particle1 = NPC_HairColor` 是 NPC 换色表现，必须跳过，取后续列的料流 `ITEM_xxx`。
- 硬约束：`dragRotationZ` / `rotationDuration` 必须由模型按「显式旋转规则优先 → 染发默认洗护品 `-45°/0.2s` → 调料品默认 `150°/0.1s`」传入 `plan.json`；染发颜色取料流粒子 `startColor.colorMax`；禁止写进 `DragItem{N}`；禁止跨房间引用 Feature。

## 验收点

- [ ] `matchedRules` 含 `hair-dye`；`dragParticle` 为 `ITEM_Cream`/`ITEM_SerumDrips` 等实际料流粒子，非 `NPC_HairColor`。
- [ ] 根节点有料流粒子子节点 + `hairDyeArea` 子节点 + `DragEffectFeature`（倾倒参数）+ `HairDyeFeature`（`flowArea` 指向 `hairDyeArea`）。
- [ ] 有 `{编号}_1.png` 的物品已挂 `DragVisualFeature` 并回填两张贴图；单图物品未挂。
- [ ] 粒子 `startColor` 已按 `hairDyeColor` 写入；`DragItem.canDrink=0` 且拿放音效正确。
- [ ] 本房间 Feature 副本齐全；无跨房间引用。
- [ ] `dragRotationZ` 为 `45` 或 `-45`；倾倒角度、粒子几何、染色值已列入人工复核项。
