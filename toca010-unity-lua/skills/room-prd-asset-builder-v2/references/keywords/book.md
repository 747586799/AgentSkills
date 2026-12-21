# 关键词规则卡：book（书籍类物品）

- 规则 id：`book`
- 触发来源：`name`（道具名称含「书」）+ `kind=item` + 有同名贴图
- 产物摘要：`close`/`open`、`collider`/`size`、`BookFeature`、`triggerRange` 按 `(高, 宽)` 对调
- 参考实现：`Assets/Level35/Item/35_3108.prefab`（`178×63`、竖放，`UGUIDrag.UILossyScale = 0.00244`）。
- 需求语义：书籍是「可平放、可竖放、手持可展开、可互相堆叠」的特殊物品，不能直接用普通物品基线结构，需按本卡重建。

## 生成器自动部分（`EnsureBook`）

**已由生成器自动处理**：识别条件是「`kind=item` 且名称含『书』」，按 `{编号}.png` 的尺寸比例重建，缺贴图时只告警并转人工。

| 节点 / 组件 | 要求 |
|---|---|
| 根节点 | `RectTransform 178×63` + `Image`（`alpha=0`、`raycastTarget=1`）+ `UGUIDrag` + `Rigidbody2D` + `BoxCollider2D` + `DragItem{N}` + `BookFeature` |
| 根 `BoxCollider2D` | 只覆盖书脊一侧：`size 30.64×62.88`、`offset x=-73.57`、`isTrigger=1`（不是整本书的矩形） |
| `icon` | 与 root 同尺寸，`Image.alpha=0`（透明占位，合上的封面画在 `close` 上） |
| `close` | 与 root 同尺寸，合上封面图，默认激活 |
| `open` | `172×205`、`y=71.1`（手持展开页），默认隐藏；`BookFeature` 在 `HandL/HandR` 下自动切换 `open`/`close`，右手会按 `scale.x=-1` 镜像 |
| `collider` | `RectTransform 160×7.2`、`y=15.3`；`BoxCollider2D 192×67.85`；**Layer `7`（`ColiiderLayer`）**；挂 `Collider2DTool{N}`（`colLayer=4`、`isContainer=1`）——书之间靠它互相收纳堆叠 |
| `size` | `180×0`（只限宽，开口宽度略大于书宽） |
| `DragItem{N}` | `ColLayers = 0,3,4`、`canHand=1`、`pickSound=item_pick_paper_`、`dropSound=item_drop_paper_` |
| `UGUIDrag` | `rayCastMask=33`、`triggerType=Range`、`sendHoverEvent=1`、`dragOffset=(0,60)`、`isDragOriginPoint=1` |
| `BookFeature` | `rotationAngle=90`、`rotationTime=0.25`、`openable=1`、`floorBottom=-1010` |

- `BookFeature` 在公共层 `Assets/Script/NewDecorate/Feature/Book/BookFeature.cs`，**不用复制到房间**（跨房间复用只能放在公共层，这类组件本身就在公共层）。
- **`triggerRange` 不能按 Load Rect Transform 得到**：书籍拖起时会旋转 90° 竖放，判定框按「高 × 宽」的顺序换算，即 `(书高 × UILossyScale, 书宽 × UILossyScale)`（35_3108 = `(0.15372, 0.43432)`）。生成器已自动按此公式写入；人工调尺寸时也要按同样规则重算，直接点 Load Rect Transform 会得到宽高颠倒的 `(0.43432, 0.15372)`，导致悬停/落位判定错位。
- 生成器使用的比例（基准 35_3108，`w×h` 为贴图尺寸）：`close` = `w×h`；`open` = `0.966w × 3.254h @ (0, 1.129h)` 默认隐藏；根 `BoxCollider2D` = `0.172w × 0.998h`、`offsetX=-0.413w`、trigger；`collider` 矩形 = `0.899w × 0.114h @ (0,0.243h)`，其 `BoxCollider2D` = `1.079w × 1.077h`、`offsetX=-0.413w`；`size` = `1.011w × 0`；`dragOffset=(0, 0.952h)`、`rayCastMask=33`。
- 竖放只在容器带 `LongItemPlacement` 且 `IsKeepVerticalItem=1` 时触发；其他落点保持 0°平放。
- 书本堆叠的碰撞体由 `BookFeature` 在运行时按「平放且 0°」开关，不要手工禁用/启用 `collider` 下的碰撞体。
- 手持展开靠 `openable=1` + `open`/`close` 两个节点，缺任一节点该功能静默失效。

## 人工补齐与硬约束

- 缺同名贴图时生成器只告警并转人工；补齐贴图后重跑或人工按比例重建。
- 书籍 `triggerRange` 必须按 `(书高, 书宽) × UILossyScale` 手动检验，禁止用 Load Rect Transform 的结果。
- 书籍与细长物（`LongItemFeature`，`long-item.md`）不要混用同一个物品。
- 人工调尺寸时同样按上述比例/公式重算。

## 组合与冲突

- 与 `food.md` 的 `triggerType` 规则一致：书籍走 `(高,宽)` 对调 `Range`。
- 与 `通用_收纳`/`通用_堆叠`：`collider` 为 `isContainer=1` 的容器，书与书之间靠它收纳堆叠；`通用_堆叠` 的普通 `collider_1` 由 `storage-stack.md` 处理，书籍结构优先以本卡为准。
- `通用_素材变化`（换图）若同时存在，注意 `BookFeature` 用 `open`/`close` 显隐，不与 `DragVisualFeature` 的 `targetImage=icon` 冲突。

## 验收点

- [ ] `matchedRules` 含 `book`；根节点有 `BookFeature`（`rotationAngle=90`/`openable=1`），子节点 `close`/`open`/`collider`/`size` 完整。
- [ ] `collider` 挂 `Collider2DTool{N}`（`colLayer=4`、`isContainer=1`），节点 Layer 为 `7`（`ColiiderLayer`），`DragItem` `ColLayers=0,3,4`。
- [ ] `UGUIDrag.triggerType=Range`，`triggerRange` 按 `(书高, 书宽)×0.00244` 对调填写（不是宽高正常顺序）。
- [ ] `open` 默认隐藏、`close` 默认激活；根/`icon` 透明占位正确。
- [ ] 缺贴图告警已处理或列入待补清单。
