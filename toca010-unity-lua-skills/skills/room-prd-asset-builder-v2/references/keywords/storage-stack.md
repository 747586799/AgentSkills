# 关键词规则卡：storage-stack（收纳 / 堆叠 / collider）

- 规则 id：`storage-stack`
- 触发来源：`commonRule`
- 触发词：`通用_收纳_敞口`、`通用_收纳_封口`、`通用_堆叠`、`通用_收纳`（一般规则里可能写作 `通用_收纳_敞口/封口`）
- 产物摘要：`collider` / `collider_1`、`Collider2DTool{N}`、`isContainer` / `isAdsorption` / `isPutIn` / `colLayer` / `size`

## 通用判定规则（是否建 collider、容器还是吸附）

- **先判定 `isContainer`**（优先级高于 `isAdsorption`，两个都勾时按容器处理）：
  - **勾 1 ＝ 收纳格**：物品被塞进内部、成为该 collider 的子节点，水平夹在开口宽度内、按层高自底向上堆叠，并且**即使没勾 `checkWidth` 也强制做开口尺寸校验**；容器不参与自定义落位角度换算，也不进「可变高度吸附预览」。抽屉/柜子内部、箱体内部、书与书之间的归属格都属于这种。
  - **勾 0 ＝ 摆放面**：物品落在它的上表面（层板、桌面、台面、沙发扶手、床面），通常配 `isAdsorption=1`。
  - 判断依据：`通用_收纳_敞口` / `通用_收纳_封口` → 勾 1；只有 `通用_堆叠`、或美术说明是「摆在台面/层板上」→ 勾 0。
  - 抽屉/柜门（`EnsureCabinetOpenClose` 生成的 `storage/collider`）固定 `isContainer=1` + `isPutIn=1`；同件家具里，柜内的收纳格勾 1，柜门外的可摆放面勾 0。
  - 勾 1 后物品父节点会变成该 collider，`CabinetFeature` 收起 `storage` 时物品才会跟着一起缩放/隐藏；勾 0 的台面与此无关。
- 含 `通用_堆叠` 或需要承托物品 → **必须建 collider**，`colLayer` 固定 `4`。
- 所有挂 `Collider2DTool{N}` 的节点（`collider`/`collider_1..N`）Layer 固定 `7`（`ColiiderLayer`），不得用 Layer `5`；根/图标等 UI 节点保持 Layer `5`。Layer `5` 会被物品 `UGUIDrag.rayCastMask=33` 命中，导致拖出后松手仍在原 collider 内时走 `OnDropColliderAction` 旧逻辑、跳过归位/旋转/重新堆叠。
- collider 的**个数/位置**由美术说明决定（层数、格位、样式、出货口、开口尺寸），生成器只按 `stack` 建一个默认 `collider_1`（=root 尺寸、`isAdsorption=1`，`isContainer` 按是否含 `通用_收纳` 取 1/0），其余人工补。
- `size` 子节点挂在 collider 下且可选：宽=开口宽度（通常略大于 collider 宽），高 `0` 表示只限宽，`100`/`248.45` 表示层板层高/柜内深度；不加视为不限宽；容器（勾 1）的宽度直接决定物品能被夹住的范围，必须配准。
- 从零构建基线默认不带 `collider_1..N`。

## 生成器自动部分（`ApplyFurnitureStructure`）

- 防御性清理所有已有 `collider_*`（家具同时删掉名字含 `hookup` 的挂点）。
- `commonRule` 含 `通用_堆叠` 时建一个默认 `collider_1`：`RectTransform` + `BoxCollider2D` 尺寸 = 根节点、Layer `7`、`Collider2DTool{房间}` 的 `colLayer=4`、`isAdsorption=1`；按时含 `通用_收纳` 自动把 `isContainer` 设为 `1`，否则 `0`。
- **物品**仅含 `通用_收纳_敞口/封口` 而不堆叠时，建一个默认 `collider` 容器：同上尺寸占位，Layer `7`、`colLayer=4`、`isContainer=1`、`isAdsorption=0`。
- **`通用_收纳_敞口` 必挂 `LongItemPlacement`**：凡 `commonRule` 含 `通用_收纳_敞口` 的对象，都必须在 `collider` 上添加公共层 `LongItemPlacement` 并勾选 `LongItemContainer = 1`（`plan.longItemContainer=true`；`IsKeepVerticalItem` 仅在明确需要细长物保持竖直时才勾选，见 `placement-filter.md`）。
- 它不含 `size` 子节点、也不按美术分层；旧 `collider_*` / `hookup` 会被清理。

## 仍需人工

- `collider` 的位置/尺寸按美术台面、层板/格位或桶口补出来，按需补 `collider_2..N`、按开口补 `size` 子节点。
- **逐个复核 `isContainer` 是否与「收纳格 / 摆放面」的实际用途一致**。
- 抽屉/柜门由 `keywords/cabinet-open-close.md` 负责（固定 `isPutIn=1`）。

## 组合与冲突

- **`通用_堆叠` + `特殊_堆叠_盘子`（参考 `44_167`）**：物品（`kind=item`）同时存在 `通用_堆叠` 与 `特殊_堆叠_盘子`（且无 `通用_收纳`）时，**不命中 `storage-stack`**，仅按 `plate-stack` 执行（`plan.stack=false`、生成器跳过 `collider_1`），由 `plate-stack` 的 `collider` 同时承担叠盘子与放物品。
- `通用_收纳` + `通用_堆叠`：同一个 collider 命中容器优先（`isContainer=1`，即使也勾 `isAdsorption`）。
- 物品收纳容器 + 白名单/细长物容器：在 `collider`/`collider_1` 上额外挂 `PlacementTargetFilter` / `LongItemPlacement`，见 `placement-filter.md`；`longItemContainer` 的容器 `collider` 仍按容器规则配置。
- 柜门/抽屉开合的 `storage/collider` 固定 `isPutIn=1`，不与普通台面混用。

## 验收点（写入 `matchedRules` 后可核对）

- [ ] `通用_收纳` 命中时，生成的容器 `collider`（或 `collider_1`）`isContainer=1`；仅 `通用_堆叠` 时为 `0` 且 `isAdsorption=1`、`colLayer=4`；节点 Layer 均为 `7`（`ColiiderLayer`）。
- [ ] `通用_收纳_敞口` 命中时，`collider` 上已挂载 `LongItemPlacement` 且 `LongItemContainer=1`。
- [ ] 无旧 `collider_*` / `hookup` 残留（从零基线/清理逻辑自动）。
- [ ] 有 `size` 子节点的容器已核对开口宽度；需要多 collider 的家具已人工补位。
