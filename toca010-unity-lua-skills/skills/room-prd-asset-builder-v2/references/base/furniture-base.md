# 阶段 1 基线：家具（kind=furniture）

进入本文件的条件：`plan.json` 某行 `kind=furniture`（PRD「道具属性」含「家具」）。
本文件只定义**类型基线**：基础结构、基础组件、基础参数、collider 通用判定。PRD 规则/交互关键词（柜门、灯光、垃圾桶、可坐、音响等）在阶段 2/3 查 `references/keywords/index.md`。

## 1. 根节点与基础组件

| 项 | 要求 |
|---|---|
| 目录/命名 | `Assets/Level{N}/Furniture/{N}_{PRD编号}.prefab`；二层用 `Furniture2/` + `{N}_big_2_x` |
| 根节点组件 | `RectTransform + Image + UGUIDrag + DragFurniture{N}`（可选 `PolygonCollider2D`）；固定家具 `isFixed=1`（`DragValidCheck` 直接返回 false）、不进箱、写 `StreamingAssets/Level{N}_furnituredata.json` |
| 子节点 | 必须有 `outline`（`Image + MyOutline`，材质 `MainApp/Comm/Matrial/outline.mat`，默认隐藏）与 `icon`（真实显示）；其余 `btnFlip`/`collider_N`/`btn1`/`sitroom` 等按关键词卡补 |
| `data` | `data.name = 预制件文件名`、`type`（Floor/Wall/Top/Carpet）、`isFixed`、`canHand`、音效、灯光等由生成器写入 |
| 音效 | PRD `sound1`/`sound2` 经 `plan_assets.py` 转为 `furniture_pick_*` / `furniture_drop_*` |

## 2. 几何基线（Level35 76 件家具统计惯例）

| 放置位置 `type` | root / icon / outline 几何 |
|---|---|
| `Floor` | root 是**底部交互薄条**——宽=美术宽、高默认 40（扁平美术取美术高）；`icon`、`outline` 用美术尺寸并底边对齐 root，`anchoredY = (美术高 - root高) / 2` |
| `Top` | root 与 icon 均为美术尺寸，icon / outline 默认上移 `42` 像素，基础位置为 `(0, 42)`（`ApplyArt` 写入；其余需要对齐位置的子节点如 `btn1`/`open`/`collider_N`/`cabinet`/`drawer`/交互区等也随 `icon` 基础位置同步偏移，而非 `(0,0)`） |
| `Wall` / `Carpet` | root 与 icon 均为美术尺寸，icon 居中 `(0,0)` |

- `triggerRange`：家具与物品都由生成器按 `ApplyArt` 之后的 root 尺寸 × `UGUIDrag.UILossyScale` 重算（家具还写 `triggerPos`/`rayCastMask=ColiiderLayer(7)`/`sendHoverEvent`）；基层 Floor 家具的悬停判定就是那条底部薄带，与 `35_1032` 等一致。
- 家具 `icon` 与根节点的 `Image.raycastTarget` 必须为 `true`（Floor 薄条家具同样如此）：icon 是家具的拖拽与点击命中主体，关掉会导致家具无法拖动、点击交互失灵。家具内部物品的选中由子节点层级与 `btn1` 等独立按钮保证。从零构建基线与生成器均会写入 `raycastTarget=true`；缺贴图时为空壳默认值，需人工确认。
- `icon`/`outline` 由从零构建基线自动创建，不需要人工补齐：有同名贴图时 `ApplyArt` 会连同根节点几何一起自动写入（按 `Floor`/`Top`/`Wall`/`Carpet` 规则改 root、icon、outline 的尺寸、位置和图像）；只有缺少 `{编号}.png` 时才要人工补美术。

## 3. 家具 `UGUIDrag` 固定字段

- `triggerType = Range`、`triggerPos = 根节点 RectTransform`、`triggerRange = 根节点尺寸 × UGUIDrag.UILossyScale`（等价于检视面板的 **Load Rect Transform** 按钮）、`rayCastMask = ColiiderLayer(7)`、`sendHoverEvent = 1`。漏掉 `triggerPos`/`rayCastMask`/`sendHoverEvent` 会让 `GetRangeColliders()` 返回空数组，家具拖拽时没有悬浮和可放置判定。

## 4. collider 通用判定（是否建、容器还是吸附）

由 PRD「程序_通用规则」+ `Collider2DTool` 语义共同判断；关键词 `通用_收纳_敞口/封口`、`通用_堆叠` 在阶段 3 由 `keywords/storage-stack.md` 详细处理，本节是通用原则：

- **先判定 `isContainer`**（优先级高于 `isAdsorption`，两个都勾时按容器处理）：
  - **勾 1 ＝ 收纳格**：物品被塞进内部、成为该 collider 的子节点，水平夹在开口宽度内、按层高自底向上堆叠，并且**即使没勾 `checkWidth` 也强制做开口尺寸校验**；容器不参与自定义落位角度换算，也不进「可变高度吸附预览」。抽屉/柜子内部、箱体内部、书与书之间的归属格都属于这种。
  - **勾 0 ＝ 摆放面**：物品落在它的上表面（层板、桌面、台面、沙发扶手、床面），通常配 `isAdsorption=1`。
  - 判断依据：`通用_收纳_敞口` / `通用_收纳_封口` → 勾 1；只有 `通用_堆叠`、或美术说明是「摆在台面/层板上」→ 勾 0。
  - 抽屉/柜门（`EnsureCabinetOpenClose` 生成的 `storage/collider`）固定 `isContainer=1` + `isPutIn=1`；同件家具里，柜内的收纳格勾 1，柜门外的可摆放面勾 0。
  - 勾 1 后物品父节点会变成该 collider，`CabinetFeature` 收起 `storage` 时物品才会跟着一起缩放/隐藏；勾 0 的台面与此无关。
- 含 `通用_堆叠` 或需要承托物品 → **必须建 collider**，`colLayer` 固定 `4`。
- collider 的**个数/位置**由美术说明决定（层数、格位、样式、出货口、开口尺寸），生成器只按 `stack` 建一个默认 `collider_1`（=root 尺寸、`isAdsorption=1`，`isContainer` 按是否含 `通用_收纳` 取 1/0），其余人工补。
- `size` 子节点挂在 collider 下且可选：宽=开口宽度（通常略大于 collider 宽），高 `0` 表示只限宽，`100`/`248.45` 表示层板层高/柜内深度；不加视为不限宽；容器（勾 1）的宽度直接决定物品能被夹住的范围，必须配准。
- 从零构建基线默认不带 `collider_1..N`。
- 生成器自动部分：`ApplyFurnitureStructure` 会先防御性清理所有已有 `collider_*`（家具同时删掉名字含 `hookup` 的挂点）；「程序_通用规则」含 `通用_堆叠` 时建一个 `collider_1`（`RectTransform + BoxCollider2D` 尺寸 = 根节点、Layer `7`、`Collider2DTool{房间}` 的 `colLayer=4`、`isAdsorption=1`），并按时含 `通用_收纳` 自动把 `isContainer` 设为 `1`（否则 `0`）；**物品**仅含 `通用_收纳_敞口/封口` 而不堆叠时建一个 `collider` 容器（同上尺寸占位，`colLayer=4`、`isContainer=1`、`isAdsorption=0`）。它不含 `size` 子节点、也不按美术分层，所以仍需人工：collider 的位置/尺寸按美术台面、层板/格位或桶口再补 `collider_2..N`、按开口补 `size` 子节点、**逐个复核 `isContainer` 是否与「收纳格 / 摆放面」的实际用途一致**。

## 5. 家具基础参数（阶段 1 先填）

| plan 字段 | 基线规则 |
|---|---|
| `kind` | `furniture` |
| `placement` | `固定家具` → `roomData`；`inFurnitureBox=N 且 inItemBox=N` → `roomData`（默认直接摆进房间）；其余 → `bigBox`（非固定家具进大箱） |
| `type` | 由 PRD「放置位置」映射：`地板`→`Floor`、`墙面`→`Wall`、`天花板`→`Top`、`贴地`→`Carpet` |
| `isFixed` | PRD「道具属性=固定家具」为 `true` |
| `canHand` | 一般为 `false`；按 PRD 填写 |
| `flip` | PRD「装修模式下能否翻转」= `Y` 为 `true`，阶段 3 命中 `keywords/btn-flip.md` |
| `pickSound` / `dropSound` | 脚本映射 |
| `matchedRules` | 阶段 3 填写命中的关键词规则卡 id 列表 |

## 6. 家具常见功能（阶段 3 按关键词处理）

`flip=Y`（`btn-flip.md`）、可坐家具（`sitroom.md`）、垃圾桶/马桶（`trash-toilet.md`）、柜门/抽屉开合（`cabinet-open-close.md`）、灯光（`lamp.md`）、音响（`audio.md`）、白名单放置（`placement-filter.md`）等都在 `references/keywords/index.md` 索引，阶段 1 不要提前装配。
