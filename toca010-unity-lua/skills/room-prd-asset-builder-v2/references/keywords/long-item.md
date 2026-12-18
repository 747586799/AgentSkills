# 关键词规则卡：long-item（通用_旋转角度03_细长类）

- 规则 id：`long-item`
- 触发来源：`commonRule` 含 `通用_旋转角度03_细长类`
- 适用：`kind=item`（如 44_16 架子鼓棒、Level35 的雨伞/笔/拖把等）
- 产物摘要：`LongItemFeature` + `HandHoldInfoFeature`、`UGUIDrag.triggerType=Range`（宽高对调）
- 需求语义：需要“手持/拖动时竖直、放到普通面时横躺”的旋转逻辑。

## 生成器自动部分（`EnsureLongItem`）

**已由生成器自动处理**（在 `ApplyDragTrigger` 之前执行）：根节点补 `LongItemFeature` + `HandHoldInfoFeature`，并在后续 `ApplyItemDragTrigger` 自动把 `UGUIDrag.triggerType` 写成 `(高,宽)` 对调的 `Range`。

| 项 | 要求 |
|---|---|
| `LongItemFeature`（公共层 `Assets/Script/NewDecorate/Feature/LongItem/LongItemFeature.cs`，挂根节点） | `rotationAngle = -90`（按美术方向可改成 `90`）、`rotationTime = 0.25`、`floorBottom = -1010`、`defaultOrientation` 按美术方向：root **宽 > 高 = 横向美术** → `Horizontal(0)`；root **高 > 宽 = 纵向美术** → `Vertical(1)` |
| `HandHoldInfoFeature`（公共层 `Assets/Script/NewDecorate/Feature/HandHold/HandHoldInfoFeature.cs`，挂根节点） | `enableRotation = true`，`localRotationZ`：横向美术填与 `rotationAngle` 同号的值（默认 `-90`），纵向美术填 `0`；需要左右镜像时再开 `enableScaleX` + `localLeftScaleX`/`localRightScaleX`（按原图方向填 `1`/`-1`）；`enablePosition`/`localPosition` 默认关闭 |
| `UGUIDrag.triggerType` | `Range`，`triggerRange = (root 高, root 宽) × 0.00244`（对调，与书籍一致）；`triggerPos = null`；`dragOffset` 保持模板默认 `(0,60)` |
| 行为 | `LongItemFeature` 在拖起时按 `defaultOrientation` 转到竖直方向（横向美术旋转 `rotationAngle`，纵向美术保持 0°）；松手落到普通位置/地面时旋转回水平（`GetHorizontalAngle`）；放进带 `LongItemPlacement.LongItemContainer` 的容器时保持竖直；物品自身 `Collider2DTool` 下挂有别的物品（被堆叠）时 `IsActiveLongItem()=false`，保持 0° 不旋转；带 `size` 约束的落点按旋转后的宽高（90° 时对调）校验宽度 |

## 判定与人工项

- 纵向/横向判断以 root 的 `sizeDelta` 比例为准：宽 > 高是横向美术（拖动时靠 `rotationAngle` 转竖），高 > 宽是纵向美术（0° 已经竖直，靠 `rotationAngle` 放到普通面时转横）。
- 若 PRD 明确要求手持时镜像或特殊握持位置，再人工补 `HandHoldInfoFeature` 的 `enableScaleX`/`localPosition`；生成器只填默认旋转参数，`rotationAngle` 正负与镜像方向需按美术复核。
- 书籍（`BookFeature`）与细长物不要混用同一个物品；两者都走 `(高,宽)` 对调 `Range`。

## 组合与冲突

- 硬约束：禁止只加 Feature 不改 `triggerType`；阶段 5 按最终组件重算为 `(高,宽)` 对调 `Range`。
- 放进细长物容器时配合 `LongItemPlacement`（`LongItemContainer=1`、`IsKeepVerticalItem=1`），见 `placement-filter.md`。
- 与 `通用_素材变化`（`drag-visual.md`）并存时按两张卡各自处理，尺寸变化后需在阶段 5 重算 `triggerRange`（对调公式使用最终 root 尺寸）。

## 验收点

- [ ] `matchedRules` 含 `long-item`；根节点有 `LongItemFeature` 与 `HandHoldInfoFeature`，字段按 root 宽高比例填写。
- [ ] `UGUIDrag.triggerType=Range`、`triggerRange=(root 高, root 宽)×0.00244`、`triggerPos=null`。
- [ ] `rotationAngle` 正负/镜像方向已按美术复核（人工项）。
