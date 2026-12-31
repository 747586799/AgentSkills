# 关键词规则卡：flip-rotation（朝向变化特效旋转）

- 规则 id：`flip-rotation`
- 触发来源：`commonRule` + 粒子效果（`dragEffect` / `click` / `particle1..3` / `dragParticle` / `clickParticle`）
- 触发条件（**由大模型判断，脚本与生成器不做文本推断**）：
  - `commonRule` 包含 **`通用_朝向变化`**，且满足以下任一条件：
    1. 该物品带有**粒子效果**（如 `clickParticle`、`dragParticle`、`lightOnParticle` 或 `particle1..3` 含 `ITEM_xxx`）；
    2. `dragEffect` 描述**拖动时有粒子效果**（如「拖拽时，触发粒子效果」）。
- 适用：`kind=item`
- 产物摘要：在特效节点上挂载本房间 `FlipRotationFeature`，plan 的 `flipRotation` / `flipRotationPositiveZ` / `flipRotationNegativeZ`
- 参考实现：`Assets/Level44/Item/44_76.prefab`（`ITEM_FreshSpray` 上挂 `FlipRotationFeature`，`115` / `25`）、`Assets/Level46/Item/46_1015.prefab`、`Assets/Level46/Item/46_1016.prefab`（`ITEM_WaterGun` 上挂 `FlipRotationFeature`）。

## plan 字段

| 字段 | 含义 | 默认值 |
|---|---|---|
| `flipRotation` | 是否由生成器为特效节点添加 `FlipRotationFeature`（**由大模型判断后填写**） | `false` |
| `flipRotationPositiveZ` | `watchNode.localScale.x > 0` 时特效节点的本地 Z 角度 | `0` |
| `flipRotationNegativeZ` | `watchNode.localScale.x < 0` 时特效节点的本地 Z 角度 | `0` |

> 仅当大模型确认满足触发条件时将 `flipRotation` 设为 `true`；生成器只读这三个字段，不做任何 PRD 关键词推断。

## 生成器自动部分（`EnsureFlipRotation`）

在 `EnsureClickEffect` / `EnsureDragEffect` / `EnsureHairDye` / `EnsureComb` / `EnsureLamp` 等全部特效节点创建完成后执行。

| 项 | 要求 |
|---|---|
| 挂载位置 | **挂载于特效子节点**（`ITEM_xxx`），不是物品根节点 |
| 组件 | `FlipRotationFeature`（`Assets/Level{N}/Script/Features/FlipRotationFeature.cs`，命名空间 `Level{N}.Features`）；缺文件时生成器只告警不挂组件，需从 `Level46`（或 `Level35`）复制到本房间并改命名空间，**严禁跨房间引用** |
| 目标节点选择 | 优先按 `dragParticle`、`clickParticle`、`lightOnParticle` 名称在根节点直接子节点中查找；若上述字段均未找到对应子节点，则回退查找根节点下带 `UIParticle` 或 `ParticleSystem` 的直接子节点 |
| `watchNode` | 固定指向物品根节点 `instance.transform` |
| `positiveScaleXRotationZ` | 读取 `plan.flipRotationPositiveZ`（默认 `0`） |
| `negativeScaleXRotationZ` | 读取 `plan.flipRotationNegativeZ`（默认 `0`） |
| 行为 | 在 `OnEnable` 与 `LateUpdate` 中监听 `watchNode.localScale.x` 正负，同步本地 Z 角度；方向翻转时调用子级 `ParticleSystem.Clear(false)` 清除旧粒子，避免 UI 粒子映射到错误位置 |
| 存档 | 不占状态位 |

## 组合与冲突

- 与 `base-direct`（`direct=1/-1`）、`drag-effect`、`click-toggle-effect`、`comb`、`hair-dye`、`lamp` 并存组合。
- `FlipRotationFeature` 仅修改特效节点的 `localEulerAngles.z`，不修改缩放或特效启停状态。
- 与 `DragEffectFeature` 同用时，若特效需要随物品朝向翻转位置与喷射方向，注意核对 `DragEffectFeature` 的 `ApplyParentMirrorCompensation()` 是否会反向抵消位置/朝向（例如水枪类自定义 Feature 需避免反向补偿）。

## 人工补齐

- 在 Unity Inspector 中选中特效子节点（`ITEM_xxx`），根据实际美术喷射方向微调 `positiveScaleXRotationZ` 与 `negativeScaleXRotationZ`（如 `44_76` 喷雾为 `115` / `25`）。
- 若本房间缺少 `FlipRotationFeature.cs`，先从 `Level46`（或 `Level35`）复制到 `Assets/Level{N}/Script/Features/` 并修改命名空间。

## 验收点

- [ ] `commonRule` 含 `通用_朝向变化` 且有粒子效果/拖动粒子效果时，`matchedRules` 含 `flip-rotation` 且 `flipRotation=true`。
- [ ] `flipRotationPositiveZ`、`flipRotationNegativeZ` 已填写为数值。
- [ ] 本房间存在 `Assets/Level{N}/Script/Features/FlipRotationFeature.cs`，无跨房间脚本引用。
- [ ] `FlipRotationFeature` 挂在特效子节点而非根节点，`watchNode` 指向物品根节点。
