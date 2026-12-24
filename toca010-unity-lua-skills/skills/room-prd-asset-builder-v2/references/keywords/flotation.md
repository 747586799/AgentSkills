# 关键词规则卡：flotation（PRD 浮沉 / 水中浮沉）

- 规则 id：`flotation`
- 触发来源：PRD「浮沉」列（`plan.json` 的 `floatState`）值为 `水面` / `水中` / `沉底`。
- 不触发：`NA`（或空值）——不挂 `DragToolFlotage`，`density` 保持 `0`。
- 适用：所有预制件行（物品/家具根节点）；组件挂**根节点**。
- 产物摘要：根节点 `MainApp.DragToolFlotage` 组件，按状态写入 `density`。
- 参考：公共层 [DragToolFlotage.cs](file:///Users/gongzhang/Documents/UnityProject/toca010-unity-lua/Assets/Script/NewDecorate/DragToolFlotage.cs)（命名空间 `MainApp`，`[DisallowMultipleComponent]`，直接复用，不复制房间副本）；Level43 浮水物品 `density=0.5`（如 `43_97`），沉底物品 `density=2`（如 `43_16`~`43_19`）。
- **已由生成器自动处理**（`RoomPrdPrefabGenerator.EnsureFlotation`）：按 `floatState` 在根节点补 `DragToolFlotage` 并把 `density` 写为下表数值；`NA`/空不挂组件。

## 浮沉 → density 映射

| PRD「浮沉」 | plan `floatState` | plan `density` | 是否挂 `DragToolFlotage` | 运行期表现 |
|---|---|---|---|---|
| `NA` / 空 | `NA` / 空串 | `0` | 否 | 按普通物品处理，不受水域浮沉影响 |
| `水面` | `水面` | `0.5` | 是 | `density < 1`，入水后浮在水面 |
| `水中` | `水中` | `0.8` | 是 | `density < 1`，入水后按浮体处理；数值为中间态预留，便于后续区分水面/水中 |
| `沉底` | `沉底` | `2` | 是 | `density >= 1`，入水后下沉并沉底 |

> 计算依据：`DragToolFlotage.Enter` 中 `floats = Player != null || canSwim || density < 1`，`density >= 1` 且 `canSwim=false` 时进入 `Sinking`/`Bottom`。因此 `水面`/`水中` 用 `<1` 的数值，`沉底` 用 `>=1` 的数值；不要给 `沉底` 填小于 1 的值，否则会漂在水面。

## 组件字段要求

| 字段 | 值 | 说明 |
|---|---|---|
| `density` | `0.5` / `0.8` / `2`（按上表） | 必填；生成器通过 `SerializedObject` 写入 |
| `canSwim` | `false`（默认） | 保持默认；置 `true` 会强制按浮体处理，沉底失效 |
| `dragInWater` | `false`（specialRule 含 `特殊_脱离水域`）/ `true`（其余） | 由 `plan_assets.py` 按 PRD「程序_特殊规则」自动写入 plan 的 `dragInWater`，生成器 `EnsureFlotation` 自动写入组件；无需人工处理 |
| `itemWaterline` / `npcWaterline` | 默认（`0.5` / `0.3`） | 不自动修改 |

- `DragToolFlotage` 只在房间存在 `WaterRegion` 水域节点时由 `Initialize` 生效；房间没有水域时组件不产生运行期效果。
- 浮沉只影响入水后的浮/沉表现，不改变碰撞体、放置、遮挡、`triggerType` 等其他规则。
- `dragInWater` 判定：PRD「程序_特殊规则」标记 `特殊_脱离水域` → `dragInWater=false`（起拖立即出水）；其余情况一律 `dragInWater=true`。该判定完全自动化，不需要人工调整。

## 组合与冲突

- 与 `通用_堆叠`、`通用_收纳`、`通用_喝`、`通用_吃` 等规则不冲突，组件直接挂在根节点即可。
- 与 `通用_素材变化` / 折叠展开 / 倾倒 / 旋转类物品组合时，若 PRD 程序特殊规则含 `特殊_脱离水域`，`EnsureFlotation` 自动写 `dragInWater=false`；本列只负责添加组件与 `density`/`dragInWater`。
- 本组件为公共层组件，**禁止**为本房间复制 `DragToolFlotage` 副本，也不要引到子节点上。

## 验收点

- [ ] PRD「浮沉」= `水面`/`水中`/`沉底` 的行，`matchedRules` 含 `flotation`，`floatState` 与 PRD 一致，`density` 分别为 `0.5`/`0.8`/`2`。
- [ ] 上述行的预制件根节点挂有 `DragToolFlotage`，`density` 与上表一致，`canSwim=false`，`dragInWater` 与 `specialRule` 的 `特殊_脱离水域` 判定一致（含标记为 `false`，其余为 `true`）。
- [ ] PRD「浮沉」= `NA` 或空的行未挂 `DragToolFlotage`，`density=0`，`matchedRules` 不含 `flotation`。
- [ ] 运行期验证：房间存在 `WaterRegion` 时，`水面`/`水中` 物品浮在水面，`沉底` 物品下沉到水底。
