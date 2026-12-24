# 关键词规则卡：lip-color（嘴唇变色 / 涂口红）

- 规则 id：`lip-color`
- 触发来源：`dragEffect`
- 触发条件：`dragEffect` 出现 **「拖拽到npc脸上可以涂口红」** 等嘴唇变色描述（如 44_162 口红）。
- 适用：`kind=item`
- 产物摘要：本房间 `LipColorFeature`、`lipColor`；`DragItem.canDrink=0`；必要时 `artName` 复用贴图
- 参考实现：`Assets/Level21/Script/DragItem21.cs` 的 `21_2122`。

## plan 字段

| 字段 | 要求 |
|---|---|
| `lipColor` | 只在 `dragEffect` 出现「拖拽到npc脸上可以涂口红」等嘴唇变色描述时填写：允许读取口红对应贴图（或 `artName` 复用贴图）获取颜色，取**图片中颜色面积最宽的颜色**，填 `#RRGGBB`（Alpha 恒为 1），如 44_162 口红填 `#F35A96`；其余行留空，生成器不会挂嘴唇变色组件 |
| `artName` | PRD `artNote=复用` 且无 `{编号}.png` 时填写（如 44_162 填 `2122` 复用 `Assets/Level44/Texture/room4/2122.png`，根/`icon` 尺寸按该贴图 `44×120`）；见 `base/item-base.md` |

## 生成器自动部分（`EnsureLipstick`）

读 plan 的 `lipColor`，非空时挂本房间 `LipColorFeature` 并写入唇色，同时清掉 `DragItem.canDrink`。**`LipColorFeature.cs` 源码不会自动创建**：缺文件时生成器只告警并跳过挂载，需要从 Level44 复制并改成本房间命名空间；嘴唇变色逻辑全部在 Feature 内，不要写进 `DragItem{N}`。

| 项 | 要求 |
|---|---|
| 房间 Feature 副本 | `Assets/Level{N}/Script/Features/LipColorFeature.cs`，命名空间 `Level{N}.Features`；从 `Assets/Level44/Script/Features/LipColorFeature.cs` 复制并改命名空间，禁止引用其他房间组件；挂**物品根节点**，通过 `IDragItemHoverColliderHandler` / `IDragItemHoverColliderOutHandler` / `IDragItemBeforeEndDragHandler` 接收回调 |
| `lipColor` | 唇色，来自 plan 的 `lipColor`（`#RRGGBB`，Alpha 恒为 1；默认 `#F35A96` 与 Level21 口红一致）；生成器写入 `LipColorFeature.lipColor` |
| `brushSoundPrefix` | 悬停涂口红时的循环音效前缀，默认 `object_makeup_brush_`，运行时在 `1~4` 中随机选一；离开嘴部、拖拽结束或组件禁用时立刻停止 |
| 检测目标 | 只接受名字为 `Mouth` 的碰撞体（通过 `GetComponentInParent<NewDragToolPlayer>()` 找 NPC），排除道具自身子节点；仅人形体型（Adult/Kid/Baby/Senior/Toddler）、带 `StandardHumanModelSpineManager`、非睡眠（`state != "sleep"`）且不在侧栏预放置状态的物品生效 |
| 行为 | 进入 `Mouth` 悬停后若目标变化则起循环音效；调用 `ChangeSlotColor(ModelSpineManager.BodyParts.Mouth, color)`、写回 `Data.mouthColor` 并 `SaveData()`；颜色与角色 `mouthColor` 相同则跳过；不消耗口红、不改变物品位置与外观 |
| `DragItem` / `UGUIDrag` | `canDrink = 0`、`canHand = 1`；普通物品 `UGUIDrag.triggerType = Point`、`triggerRange = (1, 1)`、`dragOffset = (0, 60)` |
| 美术复用 | PRD `artNote=复用` 且无 `{编号}.png` 时，plan 填 `artName`（见上）；`ApplyArt` 优先按 `artName` 找贴图 |

## 存档与房间隔离

- 存档：复用角色数据 `PlayerData.mouthColor`（`StandardHumanModelSpineManager.ApplySlotColor` 同时染色并写数据），口红物品本身不占状态位。
- 房间隔离：`LipColorFeature` 必须用本房间 `Assets/Level{N}/Script/Features` 副本，不要放到公共层；音效沿用公共 `object_makeup_brush_1~4`。

## 人工补齐

- 口红根/`icon` 尺寸、`BoxCollider2D` 与贴图一致；按需微调 `lipColor`。
- 本房间 `LipColorFeature.cs` 副本。

## 组合与冲突

- 硬约束：只有 `dragEffect` 命中嘴唇变色描述才填 `lipColor`；禁止写进 `DragItem{N}` 或引用 Level21 的硬编码逻辑。
- 与 `drag-effect` 同时出现时，若 PRD 还要求拖拽粒子，则两者都装配并记 `matchedRules`。

## 验收点

- [ ] `matchedRules` 含 `lip-color`；`lipColor` 为非空 `#RRGGBB`；`artName` 在复用场景已正确填写。
- [ ] 根节点挂 `LipColorFeature`、`lipColor` 已回填、`DragItem.canDrink=0`。
- [ ] 本房间 `LipColorFeature.cs` 存在；无跨房间引用。
- [ ] 根/icon 尺寸、碰撞盒与贴图匹配（人工复核项）。
