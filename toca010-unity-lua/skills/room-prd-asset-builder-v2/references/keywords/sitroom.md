# 关键词规则卡：sitroom（可坐家具入座区域）

- 规则 id：`sitroom`
- 触发来源：`name`（可坐家具：凳子、椅子、沙发、长凳、坐墩、马桶）
- 适用：`kind=furniture`
- 产物摘要：`sitroom` 子节点 + `SitRoomProfile`；plan 的 `sitType`
- 参考实现：`Assets/Level44/Furniture/44_20.prefab`（板凳）。
- 生成比例来自 44 现有可坐家具实测（44_30 / 44_34 / 44_35）。

## plan 字段（模型判断）

`sitType` 由生成计划时的模型按道具名称判断填写，其余行留空：

| `sitType` | 对应家具 | `SitRoomProfile.sitType` 枚举 |
|---|---|---|
| `stool` | 凳/椅/长凳/坐墩 | `0` |
| `toilet` | 马桶 | `1` |
| `sofa` | 沙发 | `2` |
| 空串 | 不需要 `sitroom`（如手持物品 148 小凳子） | 不处理 |

> **类型判断由生成计划时的模型完成，生成器不做名称推断。** 空串不处理，所以手持物品只要 plan 留空就不会被处理。

## 生成器自动部分（`EnsureSitRoom`）

读 plan 行的 `sitType`（`stool`/`toilet`/`sofa`），有值才补 `sitroom` 并写对应枚举（`0`/`1`/`2`）；空串不处理。已存在 `sitroom` 时只回填 `SitRoomProfile` 字段，不改几何。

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

## 组合与冲突

- 马桶同时会被 `keywords/trash-toilet.md` 补 `toiletroom`（`specialArea=toiletroom`）且 `sitType=toilet`，两个节点可并存。
- `sitroom` 与 `通用_素材变化02`（瑜伽垫 `yogaroom` 等）同时存在时，按 `drag-visual.md` 的 44_5 三区域参考；`sitroom` 仍按本卡结构。
- 只读模式下只把「需要 sitroom」写进待补清单，不得直接给预制件加节点。

## 验收点

- [ ] `matchedRules` 含 `sitroom`；`sitType` 与家具名称匹配（stool/toilet/sofa，手持物品留空）。
- [ ] 根节点直接子节点 `sitroom`：Layer 5、`BoxCollider2D`（isTrigger 关闭）、`SitRoomProfile.sitType` 正确。
- [ ] `sitroom` 未挂 `Collider2DTool`，不参与物品落位。
- [ ] 座面几何按美术复核（人工项）。
