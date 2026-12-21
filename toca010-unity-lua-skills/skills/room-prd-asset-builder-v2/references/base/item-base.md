# 阶段 1 基线：物品（kind=item）

进入本文件的条件：`plan.json` 某行 `kind=item`（PRD「道具属性」不含「家具」）。
本文件只定义**类型基线**：基础结构、基础组件、基础参数。PRD 里出现的规则/交互关键词在阶段 2/3 查 `references/keywords/index.md` 处理。

## 1. 根节点与基础组件

| 项 | 要求 |
|---|---|
| 目录/命名 | `Assets/Level{N}/Item/{N}_{PRD编号}.prefab`；同名是预制件名、AB 内资源名、箱内占位节点名的统一契约 |
| 根节点组件 | `RectTransform + CanvasRenderer + Image + Rigidbody2D + BoxCollider2D + UGUIDrag + DragItem{N}`（从零构建基线 + 生成器写入；特殊功能会追加组件；缺 `DragItem{N}` 时告警并回落基类 `DragItem`） |
| 根节点几何 | 物品一律 root = icon = 美术尺寸（`ApplyArt` 按 `{编号}.png` 尺寸写入；无贴图时先只生成空壳） |
| `data` | `data.name = 预制件文件名`、`type`、`isFixed = 0`、`canHand` 按 PRD「可手持」 |
| 拖拽朝向 | plan 的 `direct`：`1`（原图朝右）/ `-1`（原图朝左）/ `0`（无朝向变化，默认）。读 `commonRule`（如 `通用_朝向变化`）与道具说明由模型填写，生成器只读该字段写 `DragItem.direct`；不确定朝向时先填 `1`，生成后按美术资源确认 |
| 音效 | PRD `sound1`/`sound2` 经 `plan_assets.py` 转为 `pickSound`/`dropSound`（如 `item_pick_paper_`/`item_drop_paper_`） |
| 自动挂载 | 所有生成物品根节点自动挂本房间 `Level{N}.Features.PlacementFilterFeature`（见 `keywords/placement-filter.md`） |
| 无预制件情形 | 小箱资源名（`creationMode=smallBoxResource`，见 `keywords/smallbox-resource.md`）、被别的预制件内嵌或作为 `rawId` 等引用（如包装→内容物）、PRD 数量为 0 的运行期生成物（抽纸、出货商品等），不按缺失处理 |

## 2. 基础参数（阶段 1 先填）

| plan 字段 | 基线规则 |
|---|---|
| `kind` | `item` |
| `placement` | `smallBox`（入物品箱）/ `bigBox`（入家具箱）/ `spawnOnly`（运行时生成） |
| `type` | 置空或沿用脚本结果；物品不使用家具的 Floor/Wall/Top/Carpet |
| `isFixed` | `false` |
| `canHand` | PRD「可手持=Y」为 `true` |
| `creationMode` | 默认 `prefab`（生成器按类型从零构建）；PRD 编号为非数字前缀时由脚本置 `smallBoxResource`，阶段 1 不生成预制件 |
| `pickSound` / `dropSound` | 脚本按 `sound1`/`sound2` 后缀映射；为空保持空串 |
| `direct` | 默认 `0`；命中 `通用_朝向变化` 或说明要求朝向变化时按上文填 `±1` |
| `artName` | 仅 PRD `artNote=复用` 且房间内没有 `{编号}.png`、只有可复用贴图时填写实际贴图名（如 44_162 复用 `2122.png` 填 `2122`）；空串按 `{编号}.png` 查找。`ApplyArt` 优先用它取根/`icon` 贴图 |
| `matchedRules` | 阶段 3 填写命中的关键词规则卡 id 列表（如 `["food","unwrap"]`），供验收脚本核对闭环 |

## 3. `triggerType` 基线（阶段 1 先按默认填，阶段 5 按最终组件重算）

`UGUIDrag.triggerType` 枚举：`Point=0`（单点 `OverlapPointAll`）、`Circle=1`（圆形，Level35/44 物品均未使用）、`Range=2`（以 `triggerPos` 为中心的 `OverlapBoxAll(..., triggerRange * 2f, triggerPos.eulerAngles.z, ...)`）。
物品统一：`rayCastMask=33`（Layer 0+5）、`sendHoverEvent=1`、`dragChangeRotate=0`、`triggerRadius=1`。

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
- 生成器自动：`RoomPrdPrefabGenerator.ApplyDragTrigger` → `ApplyItemDragTrigger`（在 `EnsureDrink`/`EnsureBook`/`EnsureHoldWorkout` 等补挂 Feature **之后**执行）：按根节点最终是否存在上述组件（含本房间 `Level{房间}.Features.*` 命名空间与公共层类型）决定 `Point`/`Range`、按公式写 `triggerRange`、`triggerPos`（食物自动补 1×1 `triggerPos` 子节点并写 `dragOffset=(0,50)`，其余 `triggerPos=null` 并写默认 `dragOffset=(0,60)`）。**新增会旋转 90° 或需要整块触发的物品 Feature 时，必须把类型名加入 `ApplyItemDragTrigger` 的判定列表并同步本表。**
- 历史数据注意：Level35 部分旧件（细长物沿用固定 `32×169` / `72×148`、部分食物沿用 `157×187`、少数 `HandHoldInfoFeature`/`LongItemFeature` 仍是 Point）属于早期复制遗留，**不要照抄**；按公式重算或以 `ApplyItemDragTrigger` 的规则为准。非手持大件占位类物品（`canHand=0`）可用自定义 `Range` 表示占地框，需要人工确认。

## 4. 基础 collider 与收纳（概要，细节见关键词卡）

- 从零构建的物品基线默认不带 `collider_*`（生成器仍防御性清理已有台面）；命中 `通用_收纳_敞口/封口` 且不堆叠时生成器建默认 `collider` 容器（`isContainer=1`、`isAdsorption=0`、`colLayer=4`），命中 `通用_堆叠` 时建默认 `collider_1` 台面（`isContainer` 按时是否含 `通用_收纳` 取 1/0）。详见 `keywords/storage-stack.md` 与 `references/base/furniture-base.md` 的 collider 判定。
- **collider Layer**：所有挂 `Collider2DTool{N}` 的节点（含物品自身容器 `collider`、堆叠台面 `collider_1..N`）Layer 必须为 `7`（`ColiiderLayer`），不得用 Layer `5`；根节点、`icon`、`close`、`open` 等 UI 节点保持 Layer `5`。Layer `5` 会被物品 `UGUIDrag.rayCastMask=33`（Layer 0+5）命中，导致落位走 `OnDropColliderAction` 旧逻辑（如拖出后松手仍在原 collider 内时跳过归位/旋转/重新堆叠），引发显示错误。不挂 `Collider2DTool` 的 `drink`/`receiveWater`/`foodCollider` 等交互区仍按各自规则保留 Layer `5`。
- 物品放置限制/细长物容器（`PlacementTargetFilter`、`LongItemPlacement`）见 `keywords/placement-filter.md`。

## 5. 常见功能会追加的基础结构（阶段 3 处理）

食物、饮品、书籍、细长物、盘子叠放、染发、口红、手自动打开、手持动作、拆袋、单击生成、屏幕循环、单击粒子、拖拽粒子、音响、灯具、素材变化等均在 `references/keywords/index.md` 中按关键词索引，不要在本基线里提前装配。
