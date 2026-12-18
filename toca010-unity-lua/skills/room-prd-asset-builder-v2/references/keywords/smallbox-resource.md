# 关键词规则卡：smallbox-resource（小箱资源名物品）

- 规则 id：`smallbox-resource`
- 触发来源：PRD 物品编号为非数字前缀的资源名（如 `clothes_206`、`cloth_xxx`、`glass_24`/`glasses_24`、`hand_3`、`outfit_xxx`、`colorcloth_xxx`、`babyclothes_xxx`、`hat_xxx` 等）
- 适用：`kind=item`，`placement=smallBox`
- 产物摘要：`creationMode=smallBoxResource`、不建预制件、不选模板、小箱 `pos` 下同名空占位节点。

## 规则（`plan_assets.py` 自动判定）

当 PRD 的**物品**编号不是数字开头时，`plan_assets.py` 会判定 `creationMode = "smallBoxResource"`：

- `prefabName` 保留 PRD 原始资源名（`glass_` 归一为 `glasses_`），**不找模板、不生成预制件、不写入 `level{房间}_items.unity3d`**；生成器 `RoomPrdPrefabGenerator.Generate` 对 `prefabName` 不以 `{房间}_` 开头的行会自动跳过。
- **禁止生成房间预制件或选模板**。

## 后续入箱

- 在 PRD 指定的 `{房间}_small_*` 小箱预制件的 `pos` 下添加同名空占位节点（节点名与 `prefabName` 完全一致，数量 = PRD `expectedCount`）。
- 节点只需要 `RectTransform` 的位置/缩放/旋转，**不要放预制件实例**，`pos` 下不是实例。

## 运行时机制

- `NewUIController.InitBox` 遍历小箱 `pos` 的子节点，按节点名从 `level{房间}_items.unity3d` 加载预制件；加载不到时回退实例化场景 `UIController.yifu`（`Assets/MainApp/UI/Animation/toolcloth.prefab`），按 `{type}_{index}` 拆分节点名设置 `DragCloth.type/index`、`data.isCloth=true`、`isFolder=true`，挂到箱子的 `container` 下。
- 贴图由 `MainApp` 对应穿戴目录加载（如 `clothes/suspended/{index}.png` 与 `clothes/folder/{index}.png`，`glass_` 会归一到 `glasses` 资源前缀）。

## 小箱排版注意

- 折叠态衣物尺寸明显小于普通占位物品，`pos` 节点必须让物品露出 `btn1` 按钮顶边并放在 `pos` 末尾（或避免被后置兄弟物品盖住），否则点击会命中 `btn1` 或上层物品，表现为拖不出来（可参考 `GameObject/Tools/一键整理箱子内物品` 的露出口径与 `Level8SceneBuilder.ConfigureSmallBoxLayout`）。

## 组合与限制

- 若该行 `placement != smallBox`，`plan_assets.py` 会在 `issues` 中提示不支持：大箱与房间数据不会按 `yifu` 模板自动生成这类物品。
- 这类行不适用普通物品的 `keywords/index.md` 功能装配（没有预制件）；只需要在小箱 `pos` 添加空占位节点。
- 不要被“缺少预制件”误判：这是合法的无预制件情形。

## 验收点

- [ ] `creationMode=smallBoxResource`，`prefabName` 为资源名（`glass_` 已归一为 `glasses_`）。
- [ ] 未生成房间预制件、未写入 `level{N}_items.unity3d`。
- [ ] 对应 `{房间}_small_*` 的 `pos` 下有同名空占位节点，数量 = `expectedCount`，节点只有 RectTransform。
- [ ] 小箱排版露出 `btn1` 且避免被后置兄弟遮挡。
