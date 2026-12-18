# 关键词规则卡：trash-toilet（垃圾桶 / 马桶投放区）

- 规则 id：`trash-toilet`
- 触发来源：`specialRule` 含 `特殊_垃圾桶/马桶` + 道具名称
- 适用：`kind=furniture`
- 产物摘要：`trashroom` / `toiletroom` 节点；plan 的 `specialArea`；默认不做开合（只有 PRD 明确要求「可开盖 / 开盖才能扔」才加开合组件）
- 参考：`Assets/Level35/Furniture2/35_2005.prefab`（开合变体）、`Assets/Level44/Furniture/44_20.prefab`（`sitroom` 相关参考）。
- 核心语义：根节点下放一个名字固定的投放区，物品拖进即被删除。**默认不做开盖/合盖开关**，投放区常开；只有 PRD 明确要求「可开盖 / 开盖才能扔」时才加开合组件。

## plan 字段（模型判断）

`specialArea` 必须由模型在生成计划时补：只在 `specialRule` 含整条 `特殊_垃圾桶/马桶` 的行按**道具名称**判断——含「马桶」写 `toiletroom`，其余写 `trashroom`；其余行一律留空，漏填时生成器不会建对应节点。`plan_assets.py` 只输出空串占位，不做推断。

## 生成器自动部分（`EnsureSpecialAreas`）

读 plan 行的 `specialArea`（`trashroom`/`toiletroom`/空串），有值就补对应节点；已存在同名节点时跳过，不改几何。**该字段由生成计划时的模型按道具名称判断填写，生成器不做名称推断。**

| 节点 / 组件 | 要求 |
|---|---|
| 根节点 | Floor 家具（底部交互薄条 `Image alpha=0`、`raycastTarget=1`）+ `UGUIDrag` + `DragFurniture{N}`；**不挂 `FrameOpenCloseFeature` / `TrashCanFeature`** |
| `icon` | 家具整图、`y=(美术高-根高)/2`、`Image.raycastTarget=1`（必须可命中；35_2005 老件是 0，新生成统一 1） |
| `outline` | `Image + MyOutline`、材质 `outline.mat`，默认隐藏 |
| `trashroom` | 根节点直接子节点，名字固定；`BoxCollider2D isTrigger=1`、Layer `5`；不加 `Collider2DTool`；默认 `active=true`；生成尺寸 `(美术宽+2, 0.474×美术高) @ y=0.843×美术高−根高/2`（35_2005 为 `225×129 @ (0,208.9)`） |
| `toiletroom` | 同上但尺寸 `(0.75×美术宽, 0.28×美术高) @ y=0.45×美术高−根高/2`（马桶取桶身中部，按美术微调）；常开 |

## 行为与识别

- 投放识别只看碰撞体名字：`DragItem` 里 `trashroom` 直接删（`isLikeFurniture`、名字含 `_small_`、`SmallBoxFeature`、子级 `NewDragToolPlayer` 除外）；`toiletroom` 只对 `canHand=1` 的物品生效，且两者都会在 `sitroom` 有人时跳过删除。
- `trashroom` 播 `PlayTrashSqueezeAnimation()`（1.12/0.9 回弹）+ `object_dustbin_dump`；`toiletroom` 不挤压、播 `object_toilet_dump`（14_56 的垃圾桶也走 toilet 音）。都在公共逻辑里，房间不要重复实现。
- 马桶同时会被 `EnsureSitRoom` 补 `sitroom`（`sitType=1`），两个节点可并存（见 `sitroom.md`）。
- 点击/描边等基座行为由 `DragFurniture{N}` 负责；基础版没有按钮节点、没有存档位占用。35_2005 额外挂了 `UIPolygonRaycastFilter` + 一个禁用态 `PolygonCollider2D` 把点击裁成桶轮廓，属可选件；不挂就用矩形透明区。

## 开盖变体（仅 PRD 明确要求「可开盖 / 开盖才能扔」时加）

未明确要求不要加：

| 节点 / 组件 | 要求 |
|---|---|
| `cabinet` | 纯分组节点；`door1`/`btn1`/`btn2` 挂在其下 |
| `door1` | `AnimFrame`（`type=1`、`isLoop=0`、`isReverse=0`、`movetime=0.5`），子节点为开盖帧图 `1..N`，默认只激活第 1 帧 |
| `btn1` | 合盖态点击区（默认激活）：透明 `Image`（`alpha=0`、`raycastTarget=1`、约 `170×62`）+ `Button` + `ClickButton(index=预制件名)`，对齐盖顶 |
| `btn2` | 开盖态点击区（默认隐藏）：同上，约 `189×62`，对齐盖面 |
| `trashroom` | 改为**默认 `active=false`**，开盖才启用 |
| `FrameOpenCloseFeature` | `openButton=btn1.Button`、`closeButton=btn2.Button`、`frameAnimation=door1.AnimFrame`、`statusIndex=1`（占 `statuses[0]`，1 开 / 0 关）、`openSound=object_closet_open`、`closeSound=object_closet_close`、`restoreStatusOnLoad=1` |
| `TrashCanFeature` | `openCloseFeature` 指向上面的开合组件，`storageArea` 指向 `trashroom` 节点 |

- `TrashCanFeature`（`Assets/Level{N}/Script/Features`）只把 `FrameOpenCloseFeature.StateApplied` 转成 `storageArea.SetActive(isOpen)`，并在 `OnEnable` 用 `HasAppliedState` 补同步；读档走 `FrameOpenCloseFeature.OnLoadStatus`（无音效、不写档），所以读档为关时投放区必为关闭。
- `btn1`/`btn2` 是同一块盖子的两个互斥点击区：`ApplyState` 里 `openButton.SetActive(!isOpen)`、`closeButton.SetActive(isOpen)`，合盖只亮 `btn1`（点它开盖），开盖只亮 `btn2`（点它合盖）；注意 `btn1` 是**开盖**按钮、`btn2` 是**合盖**按钮，命名与「当前状态」相反。
- 两个按钮都必须挂 `ClickButton`：`Button` 没有 `ClickButton` 就没有 `onClick` 监听，点击不会进入 `UIController.OnCSCall → ClickEvent → ClickEventFeatureDispatcher`。`index` 按约定填预制件名（房间胶水层可能按 `num` 做特殊分支），但开合的按钮识别靠 `obj == openButton.gameObject / closeButton.gameObject`，与 `index` 内容无关。
- 可坐垃圾桶等混合家具：`trashroom` 与 `sitroom` 可并存，各自独立判定。

## 人工补齐与硬约束

- 默认只建常开的投放区（`BoxCollider2D isTrigger=1`、不加 `Collider2DTool`），不加开合组件。
- 只有 PRD 明确要求开盖才能扔时，才加 `cabinet/door1` + `btn1/btn2` + `FrameOpenCloseFeature` + `TrashCanFeature`，并把投放区改默认 inactive。
- 开合变体的帧图/尺寸位置按美术调整；本房间 `FrameOpenCloseFeature`/`TrashCanFeature` 副本。

## 验收点

- [ ] `matchedRules` 含 `trash-toilet`；`specialArea` 为 `trashroom`/`toiletroom` 且与名称匹配。
- [ ] 默认版：根下对应投放区节点存在（Layer 5、BoxCollider2D isTrigger=1、默认激活、无 Collider2DTool），未挂开合组件。
- [ ] 马桶同时有 `sitroom`（`sitType=toilet`）且 `specialArea=toiletroom`。
- [ ] 若加开合变体：`cabinet/door1`、`btn1`/`btn2`（均挂 ClickButton）、`FrameOpenCloseFeature`、`TrashCanFeature` 齐全，`trashroom` 默认 inactive，且是 PRD 明确要求。
- [ ] 投放区几何/开盖帧图已列入人工待补清单。
