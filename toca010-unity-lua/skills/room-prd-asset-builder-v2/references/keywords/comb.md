# 关键词规则卡：comb（梳子类物品 / 头发区域粒子改色）

- 规则 id：`comb`
- 触发来源：`name`（道具名称含「梳」，如「梳子」「木梳」「发梳」「气垫梳」「梳篦」等，且 `kind=item`）
- 适用：`kind=item`
- 需求语义：梳子类物品拖拽时播放梳头发粒子，当刷毛区域接触角色头部/头发（或宠物头部/身体）时，**把粒子颜色切换为角色发色（宠物取毛色）**；离开目标或结束拖拽后恢复粒子默认颜色。怪物不换色。
- 参考实现：`Assets/Level44/Item/44_124.prefab` + `Assets/Level44/Script/Features/CombFeature.cs`；粒子 `Assets/MainApp/Effect/ParticlePrefab/UIPrefabs/ITEM_Comb.prefab`。
- 产物摘要：`DragEffectFeature` + `ITEM_Comb` 粒子子节点、本房间 `CombFeature`、plan 的 `comb=true`（`dragParticle`/`dragParticleSound` 可留空使用默认）。

## plan 字段

| 字段 | 要求 |
|---|---|
| `comb` | 名称含「梳」的物品由模型置 `true`，其余保持 `false`；生成器只读该字段，不按名称推断 |
| `dragParticle` | 选填；默认由生成器按 `ITEM_Comb` 处理；PRD 粒子列明确给出其它 `ITEM_xxx` 时填该名字 |
| `dragParticleSound` | 选填；留空时生成器在 `comb=true` 下默认 `object_comb_brush_loop`（44_124 的拖拽循环音） |

## 结构与组件（参考 44_124）

| 项 | 要求 |
|---|---|
| 根节点 | `DragItem{N}` + 本房间 `PlacementFilterFeature`（自动）+ `DragEffectFeature` + `CombFeature`；`ColLayers="0,3,4"`、`canHand=1`；`UGUIDrag.triggerType` 按最终组件规则计算（普通/细长组合按阶段 5 重算） |
| `icon` | 与根节点同尺寸（44_124 为 `67×161`），显示梳子贴图 `{编号}.png` |
| `ITEM_Comb` 粒子子节点 | 从 `Assets/MainApp/Effect/ParticlePrefab` 公共层实例化，**优先带 `UIParticle` 的 `UIPrefabs` 版本**（如 `UIPrefabs/ITEM_Comb`）；挂在根节点下、锚点居中、`(0,0)`、缩放 1、默认 `active=false`；名字固定与 `dragParticle` 一致（默认 `ITEM_Comb`） |
| `DragEffectFeature` | 挂根节点：`effectRoot=ITEM_Comb 节点`、`rotationTarget=null`、`dragRotationZ=0`、`rotationDuration=0`、`effectStopMode=Default(2)`、`loopSound=object_comb_brush_loop`；由生成器 `EnsureDragEffect` 自动补挂 |
| `CombFeature` | 本房间 `Assets/Level{N}/Script/Features/CombFeature.cs`（命名空间 `Level{N}.Features`，从 Level44 复制并改命名空间，禁止跨房间引用）；挂**根节点**，`effectRoot=ITEM_Comb 节点`、`brushArea=根节点 RectTransform`（44_124 做法；留空时代码也会用自身矩形） |

### CombFeature 行为（Feature 内已实现，房间接入时不要重复写）

- `OnBeginDrag` 停止旧监控、恢复粒子默认色，并每 `0.05s` 轮询 `RefreshColor`；`OnBeforeEndDrag` / `OnEndDrag` / `OnDisable` 停止轮询并恢复默认色。
- `RefreshColor` 用 `brushArea` 的世界矩形做 `Physics2D.OverlapBoxNonAlloc`（mask 取 `DragItem.drag.rayCastMask`、深度取 `drag.raycastDepth` 正负区间），只接受子节点不在梳子自身下的角色碰撞体。
- 通过 `col.transform.parent.GetComponent<NewDragToolPlayer>()` 找角色：
  - **宠物**：只认 `Head` / `Body` 碰撞体，取 `target.data.bodyColor` 作为粒子颜色。
  - **人形**：只认 `Head` / `Hair` 碰撞体，且 `data.hair` 非空且不为 `"null"`，取 `target.data.hairColor`。
  - **怪物**：保持粒子默认色，不换色。
- 改色时对 `effectRoot.GetComponentsInChildren<ParticleSystem>(true)` 的 `main.startColor` 统一赋色；恢复时还原 `Awake` 缓存的默认 `MinMaxGradient`。

## 生成器自动部分（`EnsureDragEffect` + `EnsureComb`）

- `EnsureDragEffect`：`comb=true` 时即使 `plan.dragParticle` 为空也按 `ITEM_Comb` 补粒子子节点、挂 `DragEffectFeature` 并回填 `effectRoot`；`dragParticleSound` 为空时循环音默认 `object_comb_brush_loop`。
- `EnsureComb`：读取 `comb=true`，查找 `ITEM_Comb` 粒子节点并挂本房间 `CombFeature`，回填 `effectRoot` 与 `brushArea=根节点 RectTransform`；找不到本房间 `CombFeature.cs` 时只告警跳过（需人工复制）。
- 不创建 Feature 源码，也不改角色预制件。

## 组合与冲突

- **`comb` + `drag-effect`**：都会落到同一个 `DragEffectFeature` 和 `ITEM_Comb` 粒子节点，以 `comb` 默认值（`ITEM_Comb` / `object_comb_brush_loop`）兜底，不要重复生成粒子和重复挂 `DragEffectFeature`。
- **`comb` + `通用_旋转角度03_细长类`**：44_124 同时带 `LongItemFeature` + `HandHoldInfoFeature`（`67×161` 纵向美术：`rotationAngle=-90`、`rotationTime=0.25`、`floorBottom=-1010`、`defaultOrientation=Vertical(1)`；`HandHoldInfoFeature.enableRotation=true`、`localRotationZ=0`），按 `long-item.md` 一并生成；阶段 5 按最终组件重算 `triggerType=Range`（`(高,宽)` 对调）。
- **不要与 `hair-dye.md` 混淆**：染发是拖拽倾倒料流接触头发后**永久修改角色发色/数据**；梳子只**临时切换梳子粒子颜色**，不改角色数据、不写存档。
- **`PlacementFilterFeature`**：所有生成物品根节点自动挂，不需要额外手工配置。

## 人工补齐

- 本房间 `CombFeature.cs` 副本（从 `Assets/Level44/Script/Features/CombFeature.cs` 复制并改命名空间 `Level{N}.Features`）。
- `ITEM_Comb` 粒子位置/缩放/层级、`brushArea` 矩形范围按美术微调；若使用自定义刷毛区域，可新增子节点并回填 `brushArea`。
- 拖拽循环音 `object_comb_brush_loop` 的实际资源与音量在 Unity 中确认；如 PRD 指定其他音效名，填 `dragParticleSound` 覆盖。

## 验收点

- [ ] `matchedRules` 含 `comb`；`comb=true`（名称含「梳」的物品不得漏填）。
- [ ] 根节点挂 `DragEffectFeature` 与 `CombFeature`，`CombFeature.effectRoot` 指向 `ITEM_Comb` 粒子节点、`brushArea` 指向根节点或合法刷毛区域。
- [ ] 根下存在 `ITEM_Comb` 粒子节点（优先 `UIPrefabs` 版本，默认 `active=false`）；`DragEffectFeature.loopSound` 为 `object_comb_brush_loop` 或 PRD 指定音效。
- [ ] 若同时有 `通用_旋转角度03_细长类`，`matchedRules` 同时含 `long-item`，`LongItemFeature`/`HandHoldInfoFeature` 字段与 44_124 一致。
- [ ] 本房间 `CombFeature.cs`/`DragEffectFeature.cs` 副本存在；预制件无跨房间引用。
- [ ] 粒子位置/缩放与 `brushArea` 已列入人工待补清单。
