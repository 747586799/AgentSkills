# 关键词规则卡：umbrella（雨伞：开合尺寸 + 细长物手持 + 手持自动开合）

- 规则 id：`umbrella`
- 触发来源：`name` / `npcAnim` / 交互说明（`kind=item`）
- 触发条件：`kind=item`，且名称含「雨伞」或交互说明含「拖动到模特手上自动打开，从模特手上拖走自动折叠」。
- 产物摘要：`btn1/close`、`btn1/open`（旋转 `-90°`）、`LongItemFeature`、`HandHoldInfoFeature`、本房间 `OpenCloseFeature` + `UmbrellaFeature`、`triggerType=Range`。
- 参考实现：`Assets/Level35/Item/35_1062.prefab`、`Assets/Level46/Item/46_1119.prefab`、`Assets/Level46/Script/Features/UmbrellaFeature.cs`。

## plan 字段（均由模型显式填写，生成器不做文本关键词推断）

| 字段 | 类型 | 默认 | 说明 |
|---|---|---|---|
| `umbrella` | bool | `false` | 置 `true` 时触发 `EnsureUmbrella` |
| `umbrellaOpenArtName` | string | `""` | 打开态贴图名；留空时按 `{编号}_1` 查找（多色变体如 `1119`+`1119_2` 需显式填 `1119_2`） |
| `umbrellaAutoToggleOnHand` | bool | `true` | 为 `true` 时拖动到模特手上（`HandL`/`HandR`）自动打开、拖走自动折叠 |
| `umbrellaOpenSound` | string | `"object_umbrella_open"` | 打开音效 |
| `umbrellaCloseSound` | string | `"object_umbrella_close"` | 关闭音效 |

## 生成器自动部分（`EnsureUmbrella`）

读 plan 的 `umbrella`，为 `true` 时执行：

1. 将根 `icon` 的 `Image.color.a` 设为 `0`（保留 `raycastTarget=true`）。
2. 补 `btn1`（透明 `Image`、`raycastTarget=false`、`Button`、`ClickButton(index=prefabName)`），尺寸 = 关闭态贴图尺寸。
3. 在 `btn1` 下补：
   - `close`：`Image` 使用关闭态贴图（`{编号}.png`），尺寸 = 关闭态尺寸，`active=true`，`raycastTarget=true`。
   - `open`：`Image` 使用 `umbrellaOpenArtName`（为空回退 `{编号}_1.png`），尺寸 = 打开态尺寸，旋转 `(0, 0, -90)`，`active=false`，`raycastTarget=false`（点击热区需按美术在 `open` 下补透明子图，参考 `35_1062` 的 `Image`/`Image_1`）。
4. 挂公共层 `LongItemFeature`（`rotationAngle=-90`, `rotationTime=0.25`, `floorBottom=-1010`, `defaultOrientation=Horizontal`）与 `HandHoldInfoFeature`（`enableRotation=true`, `localRotationZ=90`）。
5. 挂本房间 `Level{N}.Features.OpenCloseFeature` 并回填 `toggleButton`、`openVisual`、`closedVisual`、`openSound`、`closeSound`。
6. 挂本房间 `Level{N}.Features.UmbrellaFeature` 并回填 `sizeTarget=root`、`openHeight=openSize.x`、`closedHeight=closeSize.y`、`autoToggleOnHand`、`openVisual`、`closedVisual`、`openSound`、`closeSound`。
7. 后续 `ApplyItemDragTrigger` 因根节点已挂 `LongItemFeature`/`HandHoldInfoFeature` 自动将 `UGUIDrag.triggerType` 设为 `Range`。
8. 缺失本房间 `OpenCloseFeature` / `UmbrellaFeature` 副本时告警并跳过挂载，**禁止跨房间引用**。

## 存档位

- 沿用 `statuses[0]`：`0` = 折叠，`1` = 打开；`OpenCloseFeature` 与 `UmbrellaFeature` 共用该位，不额外占用存档位。

## 组合与冲突

- 优先于 `item-open-close`：当 `umbrella=true` 时 `EnsureItemOpenClose` 自动跳过。
- 与 `flotation` 兼容：组件挂根节点即可。
- 已有 `UmbrellaFeature` 的房间直接复用本房间副本；新房间优先从 `Level46/Script/Features/UmbrellaFeature.cs` 复制并改命名空间。

## 仍需人工

- **握柄 `BoxCollider2D` 偏移与尺寸**：按美术握柄位置微调（如 `35_1062` / `46_1119` 的 `offset=(164.03, -0.07), size=(29.91, 74.90)`）。
- **`open` 展开态点击热区**：在 `btn1/open` 下按伞柄和伞面补透明 `Image`（`raycastTarget=true`），避免伞面外空白处误触。
- **多色变体配对**：如 2 色 4 图层，需复制预制件为 `_1` 并替换对应的关闭/打开贴图。
- **挂钩悬挂逻辑**：若房间需要类似 `Level35` 的 `1062hookup_` 挂钩吸附，按需在 `UmbrellaFeature` 补充 `IDragItemDropColliderHandler`。

## 验收点

- [ ] `matchedRules` 含 `umbrella`，`umbrella=true`。
- [ ] `btn1/close`（默认激活）、`btn1/open`（默认隐藏、旋转 `-90°`）贴图与尺寸正确；根 `icon` `alpha=0`。
- [ ] 根节点已挂 `LongItemFeature`、`HandHoldInfoFeature`、本房间 `OpenCloseFeature`、`UmbrellaFeature`。
- [ ] `UGUIDrag.triggerType=Range`；握柄碰撞盒与展开态热区已核对或列入人工待补清单。
- [ ] 本房间 Feature 副本存在，无跨房间引用。
