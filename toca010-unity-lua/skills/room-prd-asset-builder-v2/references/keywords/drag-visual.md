# 关键词规则卡：drag-visual（通用_素材变化01 / 02：拖拽换图与折叠状态）

- 规则 id：`drag-visual`
- 触发来源：`commonRule` 含 `通用_素材变化01_拖拽` 或 `通用_素材变化02_拖拽+放置位置`
- 适用：`kind=item`
- 产物摘要：本房间 `DragVisualFeature`（`targetImage`/`restingSprite`/`draggingSprite`）；02 另需人工补落点折叠/展开、尺寸同步、堆叠限制、被堆叠/占用不可拖动的房间 Feature。
- 组件统一放在本房间 `Assets/Level{N}/Script/Features`（不要引用别的房间脚本）。`EnsureDragVisual` 会自动挂本房间 `DragVisualFeature` 并回填 A/B 贴图；若根节点另有持久状态组件实现 `IDragVisualRefreshHandler`，拖拽结束后由接口刷新最终显示。

## 通用_素材变化01_拖拽（服装配饰、毛巾类）

规则：拖拽前与拖拽后显示素材 A，**拖拽中替换为素材 B**；如毛巾拖拽前是折叠态、拖拽中展开、拖拽后恢复折叠；又如拖拽时盖子打开的洗护用品。

**已由生成器自动处理**（`EnsureDragVisual`）：读 `commonRule` 含 `通用_素材变化01_拖拽` 时，挂本房间 `DragVisualFeature`，回填 `targetImage=icon 的 Image`、`restingSprite={编号}.png`（A）、`draggingSprite={编号}_1.png`（B）；贴图或 Feature 缺失时告警跳过。

| 项 | 要求 |
|---|---|
| 组件 | `DragVisualFeature`（`Assets/Level{N}/Script/Features/DragVisualFeature.cs`，命名空间 `Level{N}.Features`）挂物品根节点；缺文件时告警跳过，需从 Level8 复制并改命名空间，**不要放公共层** |
| `targetImage` | 需要换图的 `Image`，默认取 `icon` 的 `Image` |
| `restingSprite` | 静置/拖拽结束素材 A，取 `{编号}.png`（如 `142.png`） |
| `draggingSprite` | 拖拽中素材 B，取 `{编号}_1.png`（如 `142_1.png`） |
| 行为 | `OnBeginDrag` 切到 `draggingSprite` 并 `SetNativeSize`；`OnBeforeEndDrag`/`OnEndDrag`/`OnDropFromHand`/`OnPutInRoom`（仅拖拽中）恢复 `restingSprite`；`OnDisable` 兜底恢复 A 并清拖拽标记 |
| `IDragVisualRefreshHandler` | 恢复 A 后若根节点实现该接口（如 `TwoButtonOpenCloseFeature`），调用 `RefreshVisualAfterDrag()` 由持久状态组件刷新最终显示；否则保持 A。接口方法不写存档、不播音效 |
| 存档 | 不占状态位；Feature 只管理拖拽临时外观，不实现 `OnLoadStatus` |

- 项目参考实现：`Assets/Level8/Script/Features/DragVisualFeature.cs`（`8_1073.prefab`，最简单 A/B 换图）、`TowelFeature`（`8_1161` 等毛巾）、`FoldableComponent`（`36_132`/`38_2103`，拖拽中展开的毛巾语义）、`PropVisualFeature`（Level43，双素材 + 放置面/手持/水中切换）。
- Level44 现状：`44_142` 钥匙已挂 `DragVisualFeature`（`targetImage=icon`、`restingSprite=142.png`、`draggingSprite=142_1.png`）；`44_5` 瑜伽垫已挂 `DragVisualFeature`（`targetImage=icon`、`restingSprite=5.png` 展开、`draggingSprite=5_1.png` 折叠）并配合本房间 `YogaMatFeature` 实现 `IDragVisualRefreshHandler` 接口按落点刷新（已移除 `TwoButtonOpenCloseFeature`/`openbtn`/`closebtn`/`icon_1` 及 `statuses[0]` 开合存档）；`44_151` 浴球、`44_152` 毛巾（以及各穿戴 `clothes_*`）带该规则但尚未生成，生成时会自动挂 `DragVisualFeature`。
- 若物品同时有 `通用_朝向变化`（如 44_142 钥匙），换图逻辑要保留 `DragItem.direct` 的镜像缩放，不要覆盖根节点 scale。

## 通用_素材变化02_拖拽+放置位置（瑜伽垫类）

规则：拖拽前与拖拽后的素材取决于**放置位置**（如瑜伽垫在地面为展开态，堆叠、收纳、放台面为折叠态），**拖拽中统一为素材 A（折叠态）**；折叠状态时上方不可堆叠，展开状态时上方可堆叠；一旦被堆叠，则该物品不可被拖动。

**已由生成器部分处理**（`EnsureDragVisual`）：`commonRule` 含 `通用_素材变化02_拖拽+放置位置` 时，同样自动挂本房间 `DragVisualFeature`（`restingSprite={编号}.png`、`draggingSprite={编号}_1.png`），拖拽中显示折叠图、结束后默认恢复并由 `IDragVisualRefreshHandler` 刷新；但按落点自动换图、堆叠区开关和“被堆叠不可拖动”仍需人工补房间 Feature。

| 项 | 要求 |
|---|---|
| 拖拽中素材 | `DragVisualFeature` 自动配置：`draggingSprite` 为折叠态 `{编号}_1.png` |
| 落点状态 | 地面展开、堆叠/收纳/台面折叠；按落点父节点判定：父节点为 `Collider2DTool.colLayer=="0"` 且不在 `DragItem` 祖先下（含 `Content/floor`、地毯等 colLayer 0 落点）时展开，其余（台面/收纳/堆在其他物品上/手持/侧栏/箱内）折叠；拖拽中、`isMoving`/`IsJumping` 过渡期间不切换，等落位回调或回弹结束后收口 |
| 尺寸同步 | 展开/折叠切换时同步根 `RectTransform`、`icon`、根 `BoxCollider2D` 尺寸为对应贴图尺寸（`5.png` 784×223 / `5_1.png` 127×323），并按**底边保持不变**平移根节点，位置变化后调用 `SaveData()` 持久化；首次读档初始化只改尺寸不平移 |
| 堆叠限制 | 折叠时关闭上方堆叠区（`collider` 的 `BoxCollider2D.enabled=false`）及三个角色交互区，展开时开启；被其他物品堆叠（`collider` 下有 `DragItem` 子节点）或被角色占用（`sleeproom`/`yogaroom`/`sitroom` 任一 `childCount>0`）时禁用 `UGUIDrag.enabled=false` 禁止拖动，解除后自动恢复 |
| 44_5 现状 | 本房间 `YogaMatFeature` + `DragVisualFeature`（拖拽中折叠图）；已移除 `TwoButtonOpenCloseFeature`、`openbtn`/`closebtn`、`icon_1`，不再占 `statuses[0]`；`canHand` 不限（被拿到 NPC 手上时因不在落点而折叠）；`YogaMatFeature` 通过 `DragItemFeatureDispatcher` 回调 + `Update` 兜底轮询同步形态与拖动禁用状态 |
| 44_5 三区域 | 左 `sleeproom`（`SleepRoomProfile`，触发躺下）、中 `yogaroom`（公共层 `MainApp.YogaRoomProfile`，`animIndex=25` 对应 `25yujia2`，角色 `state="yoga"` 并循环播放）、右 `sitroom`（`SitRoomProfile`，`sitType=0` 触发坐下）；三个节点均为根节点直接子节点、Layer 5、各自 `BoxCollider2D` 独立占位，折叠时随 `interactionColliders` 禁用，展开时启用；公共层 `SupportedRoomType.yogaroom` 按 `room.childCount == 0` 保证每区限 1 人且可同时有人，有人占用时瑜伽垫不可拖动。初始为 `Menu.prefab` 侧栏占位（`StreamingAssets/Level44_itemdata.json` 无 44_5 预设记录），首次从侧栏拖入房间。 |

- `PropVisualFeature`（Level43）是最接近的通用参考：`restingSprite`/`alternateSprite` 表示两种放置态，`changeWhileDragging` 可让拖拽中固定用 alternate（折叠）素材，`restingInteraction`/`alternateInteraction` 切换堆叠/交互碰撞区，`HasStackedChildren()` 在有堆叠子物时禁止切到 alternate（保持折叠外观并保留层级），还会同步根尺寸、碰撞盒与 `triggerRange`。限制：`alternateSurface` 只支持单个父节点名，不能直接表达“地面展开 vs 台面/收纳折叠”的多落点分类；也没有“被堆叠后不可拖动”的完整限制。
- `FoldableComponent` / `TowelFeature` 实现了放置位置驱动的折叠，但拖拽中是**展开**（毛巾语义），与 02 的拖拽中折叠相反，不能直接套用。
- 结论：项目内**没有跨房间通用的 02 组件**；Level44 `44_5` 已落地完整参考实现 `Assets/Level44/Script/Features/YogaMatFeature.cs`（按落点 colLayer 0 判地面、同步根/icon/根碰撞盒尺寸并保持底边、开关堆叠区与角色区、被堆叠或被角色占用时禁用 `UGUIDrag`、拖拽中与回弹过渡延后收口）。后续房间生成瑜伽垫类物品时，按规则复制到本房间 `Script/Features` 并改名/改命名空间（禁止跨房间引用），保持 `通用_堆叠` 的台面结构与可坐/卧区域规则。

## 人工补齐

- 本房间 `DragVisualFeature.cs` 副本；01/02 缺 A/B 贴图时保留告警项。
- 02 的落点自动折叠/展开、尺寸同步、堆叠区开关、被堆叠/占用不可拖动：需人工补本房间 Feature（参考 `YogaMatFeature`）；生成器只挂 `DragVisualFeature`。

## 验收点

- [ ] `matchedRules` 含 `drag-visual`；`commonRule` 含 01 或 02 时根节点挂 `DragVisualFeature`，`targetImage`/`restingSprite`/`draggingSprite` 已回填。
- [ ] 02 的落点折叠、堆叠限制、占用锁定已列入人工待补/已补房间 Feature 检查。
- [ ] 与 `通用_朝向变化` 的 `direct` 镜像缩放不冲突。
- [ ] 本房间 Feature 副本存在；无跨房间引用。
