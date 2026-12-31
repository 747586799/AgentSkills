# 关键词规则卡：item-open-close（通用物品开合 / 展开-合上）

- 规则 id：`item-open-close`
- 触发来源：`click`（`kind=item`）
- 触发条件：`kind=item`，且 `click` 含「展开/合上」「单击展开/合上」「打开/关闭」等两态外观切换描述（且不属于书籍 `book`、灯具 `lamp`、屏幕循环 `screen-cycle`、拆袋 `unwrap`、单击生成 `click-spawn` 或雨伞 `umbrella`）。
- 产物摘要：`btn1`（`Button` + `ClickButton`）、`btn1/close`、`btn1/open`、本房间 `OpenCloseFeature`、可选 `OpenCloseResizeFeature`（同步开合尺寸与 `BoxCollider2D`）。
- 参考实现：`Assets/Level46/Item/46_1124.prefab`（信：展开/合上，170×135 ↔ 198×217）+ `Assets/Level46/Script/Features/OpenCloseFeature.cs` + `OpenCloseResizeFeature.cs`。

## plan 字段（均由模型显式填写，生成器不做文本关键词推断）

| 字段 | 类型 | 默认 | 说明 |
|---|---|---|---|
| `itemOpenClose` | bool | `false` | 置 `true` 时触发 `EnsureItemOpenClose` |
| `itemOpenArtName` | string | `""` | 展开/打开态贴图名；留空时按 `{编号}_1` 查找 |
| `itemOpenSound` | string | `"object_book_open"` | 展开/打开音效；可按 PRD 音效列覆盖 |
| `itemCloseSound` | string | `"object_book_close"` | 合上/关闭音效；可按 PRD 音效列覆盖 |
| `itemOpenCloseResize` | bool | `true` | 为 `true` 时同时挂本房间 `OpenCloseResizeFeature` 同步开合前后尺寸 |

## 生成器自动部分（`EnsureItemOpenClose`）

读 plan 的 `itemOpenClose`，为 `true`（且未命中 `umbrella=true`、`book`）时执行：

1. 将根 `icon` 的 `Image.color.a` 设为 `0`（保留 `raycastTarget=true`），由 `btn1/close` 与 `btn1/open` 承担显示。
2. 补根节点直接子节点 `btn1`（透明 `Image`、`raycastTarget=true`、`Button`、`ClickButton(index=prefabName)`），尺寸 = 关闭态贴图尺寸。
3. 在 `btn1` 下补：
   - `close`：`Image` 使用关闭态贴图（`{编号}.png`），尺寸 = 关闭态尺寸，`active=true`，`raycastTarget=true`。
   - `open`：`Image` 使用 `itemOpenArtName`（为空回退 `{编号}_1.png`），尺寸 = 展开态尺寸，`active=false`，`raycastTarget=true`。
4. 在根节点挂本房间 `Level{N}.Features.OpenCloseFeature` 并回填 `toggleButton`、`openVisual`、`closedVisual`、`openSound`、`closeSound`。
5. 若 `itemOpenCloseResize=true`，在根节点挂本房间 `Level{N}.Features.OpenCloseResizeFeature` 并回填 `openSizeSource`、`closedSizeSource`、`openSize`、`closedSize`、`syncBoxCollider=true`、`restackOnToggle=true`、`playJumpOnToggle=false`。
6. 缺失本房间 `OpenCloseFeature` / `OpenCloseResizeFeature` 副本时告警并跳过挂载，**不要放公共层，不要跨房间引用**。

## 存档位

- 沿用 `statuses[0]`：`0` = 关闭/合上，`1` = 打开/展开；无记录时保持预制件默认关闭态。

## 组合与冲突

- 与 `umbrella` 互斥：雨伞由 `EnsureUmbrella` 处理（同时挂 `LongItemFeature`、`HandHoldInfoFeature`、`UmbrellaFeature`）。
- 与 `book` 互斥：名称含「书」且按书籍结构生成的物品走 `book.md`。
- 与 `lamp` / `screen-cycle` / `unwrap` / `click-spawn` 互斥：优先由各自专卡处理。
- 与 `flotation` 兼容：组件挂根节点即可，无存档位冲突。

## 仍需人工

- 缺失本房间 `OpenCloseFeature.cs` / `OpenCloseResizeFeature.cs` 时，优先从 `Level46`（或 `Level44`/`Level35`）复制到本房间 `Assets/Level{N}/Script/Features/` 并改命名空间。
- 缺展开态贴图 `{编号}_1.png` 时生成器告警并用关闭态占位，需补美术图后核对 `open` 尺寸。
- 多色变体需按美术配色手动复制并替换 `close`/`open` 贴图。

## 验收点

- [ ] `matchedRules` 含 `item-open-close`，`itemOpenClose=true`。
- [ ] `btn1/close`（默认激活）、`btn1/open`（默认隐藏）贴图与尺寸正确；根 `icon` `alpha=0`。
- [ ] 根节点已挂本房间 `OpenCloseFeature`（及按需 `OpenCloseResizeFeature`），按钮/外观/音效引用完整。
- [ ] 本房间 Feature 副本存在，无跨房间引用。
