# 关键词规则卡：hand-open（手持自动打开 / 拖拽到npc手上自动打开）

- 规则 id：`hand-open`
- 触发来源：`dragEffect`
- 触发条件：`dragEffect` 含 **「拖拽到npc手上自动打开」**（如 44_131 植物杂志、154 杂志），美术通常提供 `{编号}.png`（关闭封面）与 `{编号}_1.png`（展开页）。
- 适用：`kind=item`
- 产物摘要：`icon_1`/`icon_2` 展开外观、本房间 `HandPaperVisualFeature`、plan 的 `handOpen=true`
- 参考实现：`Assets/Level35/Item/35_1076.prefab` 植物杂志（`icon` 普通、`icon_1` 左手展开、`icon_2` 右手镜像）+ `Assets/Level35/Script/Features/HandPaperVisualFeature.cs`。

## plan 字段

- `handOpen`：只在 `dragEffect` 出现 **「拖拽到npc手上自动打开」** 时由模型置 `true`，其余行保持 `false`。

## 生成器自动部分（`EnsureHandOpen`）

读 plan 的 `handOpen`，为 `true` 时补 `icon_1`/`icon_2` 展开外观并挂本房间 `HandPaperVisualFeature`。

| 项 | 要求 |
|---|---|
| 组件 | `HandPaperVisualFeature`（`Assets/Level{N}/Script/Features/HandPaperVisualFeature.cs`，命名空间 `Level{N}.Features`）挂物品根节点；缺文件时生成器只告警不挂组件，需从 Level35 复制并改命名空间，**不要放到公共层** |
| `normalImage` | 普通关闭外观，指向 `icon` 的 `Image`（`color.a=1`） |
| `leftHandImage` | 左手展开外观节点 `icon_1`：根节点直接子节点，`RectTransform + CanvasRenderer + Image`，贴图优先 `{编号}_1.png`，尺寸按展开贴图，居中对齐 `icon`，`raycastTarget=false`、`color.a=0`、保持 `active=true` |
| `rightHandImage` | 右手展开外观节点 `icon_2`：与 `icon_1` 同尺寸/位置/贴图，`localScale.x = -1` 做左右镜像，`color.a=0`、保持 `active=true` |
| `handOpenSound` | 进入 NPC 手持时播放，默认 `object_book_open` |
| 行为 | `OnBeginDrag` 恢复普通外观；`OnEndDrag` 按父节点 `HandL`/`HandR` 切到 `icon_1`/`icon_2` 并播 `handOpenSound`；`OnDropFromHand` 恢复普通；`OnLoadStatus` 按当前父节点恢复，不写存档 |
| 存档 | 不占状态位；`foldButton` 为空时不读写状态 |

## 注意与人工补齐

- 参考 35_1076 的做法：`icon_1`/`icon_2` 不做 `SetActive` 切换，三个 `Image` 常驻激活，只切 `color.a`（`icon_1`/`icon_2` 初始 alpha=0、`raycastTarget=false`），由 `HandPaperVisualFeature` 统一切换。
- `HandPaperVisualFeature` 自带的 `foldButton`（宣传单点击折叠）是 35 版本的扩展能力；物品没有折叠需求时留空，不占状态位。
- `{编号}_1.png` 缺失时生成器告警并用 `icon` 贴图占位，需人工补展开图并调 `icon_1`/`icon_2` 尺寸位置。
- `icon_1`/`icon_2` 只负责外观显隐；物品根节点尺寸、碰撞盒仍按关闭图生成，手持时按美术需要再微调。
- 本房间 `HandPaperVisualFeature.cs` 副本。

## 组合与冲突

- 硬约束：只有 `dragEffect` 含「拖拽到npc手上自动打开」才置 `handOpen=true`；外观切换走本房间 Feature，不要写进 `DragItem{N}`，也不要放公共层。
- 与 `通用_素材变化01/02`（`DragVisualFeature`）同时存在时，两者分别管手持外观与拖拽/放置外观；确认 `targetImage`/节点不互相覆盖（`icon_1`/`icon_2` 与 `DragVisualFeature` 的 `targetImage=icon` 不同）。
- 若与 `通用_朝向变化`（根 `localScale.x` 翻转）并存，注意 `icon_2` 的镜像缩放与根翻转叠加后的视觉效果，按美术验证。

## 验收点

- [ ] `matchedRules` 含 `hand-open`；`handOpen=true`。
- [ ] 根节点有 `icon_1`/`icon_2`（常驻激活、初始 alpha=0、raycastTarget=false，`icon_2` 为 x 镜像）与 `HandPaperVisualFeature`，字段已回填。
- [ ] 本房间 `HandPaperVisualFeature.cs` 存在；无跨房间引用。
- [ ] 缺 `{编号}_1.png` 或 `icon_1`/`icon_2` 尺寸位置待调已列入人工待补清单。
