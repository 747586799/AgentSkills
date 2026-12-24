# 关键词规则卡：cabinet-open-close（柜门 / 抽屉开合）

- 规则 id：`cabinet-open-close`
- 触发来源：`click`（PRD「单击交互效果」）
- 触发句式：出现「单击可打开/关闭柜门」「单击可打开/关闭抽屉」（同义表述如「单击打开柜门/抽屉」「点击开关柜门」也算）。
- 适用：`kind=furniture`
- 产物摘要：`cabinet`/`doorN`/`drawerN` 分组、`storage`/`collider`（`Collider2DTool{N}` + `isContainer=1` + `isPutIn=1`）/`size`、`frames`（`AnimFrame` + 2 帧占位图）、`btnOpen`/`btnClose`、N 个 `FrameOpenCloseFeature`、`CabinetFeature`、`outline/doorN_open`/`drawerN_open`；plan 的 `openClose` / `openCloseCount`
- 基准实现：`Assets/Level35/Furniture2/35_2100.prefab`（三个抽屉，每个抽屉一套）。

## 判断与 plan 字段

- **判断由模型读 PRD 的「单击交互效果」列完成**；文本判断不做正则、不由生成器识别（生成器只读这两个字段）。只读模式下只写进待补清单，不动预制件。
- `openClose`：柜门填 `cabinet`、抽屉填 `drawer`、空串表示不补。
- `openCloseCount`：份数（默认 1；PRD 多个门/抽屉时填对应数量）。
- PRD 只出现单向「单击可打开」而没有「关闭」时，先找策划确认：本套是对称开关，单向需求应改用 `OpenCloseFeature` 或房间胶水层点击分支，不要自行加 `btnClose`。

## 结构

```
{N}_{编号}                     Image + UGUIDrag + DragFurniture{N} + CabinetFeature + FrameOpenCloseFeature ×N
├ outline
│  └ doorN_open / drawerN_open  打开态描边（Image + MyOutline），关闭时隐藏；材质必须是 Assets/MainApp/Comm/Matrial/outline.mat，颜色取父级 outline 的 Image 颜色
├ icon
├ cabinet / drawer1..N          纯分组节点，数量 = PRD 的门数 / 抽屉数
│  ├ storage                    容器外壳，CabinetFeature.storageRoot
│  │  └ collider                Collider2DTool{N} + BoxCollider2D + isContainer=1 + isPutIn=1
│  │     └ size                 开口尺寸（配 checkWidth）
│  ├ frames                     AnimFrame：type=1、isAwake=0、isLoop=0、isReverse=0、movetime=0.5、time≈0.08
│  │  └ 1..N                    开合序列帧，默认只激活第 1 帧
│  ├ btnOpen                    Image + Button + ClickButton(index=预制件名)，关闭态激活
│  └ btnClose                   同上，打开态激活
```

## 组件要求

| 组件 | 要求 |
|---|---|
| `FrameOpenCloseFeature`（每个柜门/抽屉各一份，挂根节点） | `openButton=btnOpen`、`closeButton=btnClose`、`frameAnimation=frames`、`openOutline=doorN_open`、`restoreStatusOnLoad=1`、`handleClicks=1`；**`statusIndex` 每个占一位**（1、2、3…递增，避开灯光/饮料等已占用位） |
| `CabinetFeature`（根节点一份） | `bindings` 每条对应一个柜门/抽屉：`openClose`→该部分的 FrameOpenCloseFeature，`storageRoot`→该部分的 `storage`，`openOutline`→对应打开态遮罩，`storageColliders` 一般留空（自动取 `storage` 下带 `Collider2DTool` 节点上的所有 `Collider2D`） |

- 收纳区碰撞体固定配置：`Collider2DTool{N}` 的 `colLayer=4`、`isContainer=1`、`isAdsorption=1`、**`isPutIn=1`**（抽屉/柜门都必须勾选，只接受近距离低速放入、避免远距离误吸附），`collider` 节点 Layer 7。
- 打开态描边 `doorN_open`/`drawerN_open`：必须用 `Image + MyOutline`，**材质固定 `Assets/MainApp/Comm/Matrial/outline.mat`**，`Image.color` 取父级 `outline` 节点的颜色（与整件家具的描边一致，不要自说自话给白色）；生成器已按此回填，人工补节点时同样遵守。
- 存档位：一个柜门/抽屉一位（`statuses[statusIndex-1]`，1 开 / 0 关），多门递增，不能共用；读档走 `OnLoadStatus` 直接定位终帧，不播音效、不写档。

## 生成器自动部分（`EnsureCabinetOpenClose`）

建 `cabinet`/`doorN`/`drawerN` 分组、`storage`/`collider`（`Collider2DTool{N}`+`isContainer=1`+`isPutIn=1`）/`size`、`frames`（`AnimFrame` + 2 帧占位图）、`btnOpen`/`btnClose`，回填 N 个 `FrameOpenCloseFeature`（`statusIndex` 依次递增，`light=true` 时从 `statuses[1]` 起）与一个 `CabinetFeature.bindings`，并把按钮的 `ClickButton.index` 写成预制件名。

- 生成器只负责结构与接线：**所有生成节点的 `width`/`height` 固定 `100×100`，不按 root 或美术尺寸换算**，位置只按序号以 100 间距排布（柜门横向、抽屉纵向）；`frames` 下只有 2 帧且用 `icon` 图占位，**帧图必须替换、尺寸位置必须按美术重新调整**；`outline` 节点不存在时生成器不会创建 `doorN_open`/`drawerN_open`（`openOutline` 留空）。

## 行为与注意

- 「可关闭」的本质：关闭时 `CabinetFeature` 把 `storage` 下带 `Collider2DTool` 节点的 `Collider2D.enabled=false`（退出物品落点候选），同时容器缩到 `(0.001,0.001,1)` 并 `SetActive(false)`；开抽屉顺序是「缩到 0.001 → 显示 → 补间放大 → 完成后才启用碰撞」，关抽屉是「禁碰撞 → 缩小 → 隐藏」，补间期间 `ToggleRequested` 拒绝重复点击。
- 只禁 collider 不会把已放进去的物品吐出来（物品仍挂在 `storage` 下）；要它们跟着消失就保留 `SetActive`/缩放。若 PRD 只要求「关着不能放」，可以简化成只切 `Collider2D.enabled`，但必须在交付说明里写清这一处与 35_2100 的差异。
- 音效：抽屉 `object_drawer_open_` / `object_drawer_close_`，柜门 `object_closet_open` / `object_closet_close`；以 `_` 结尾按项目随机前缀播放。
- 房间隔离：用本房间 `Assets/Level{N}/Script/Features/FrameOpenCloseFeature.cs` 与 `CabinetFeature.cs`（`Level{N}.Features`），`collider` 用 `Collider2DTool{N}`，不得直接引用其他房间实现。缺少脚本时**优先从 `Level44` 复制并改命名空间**（含 `DoorField` 联动），不要优先取 `Level35`。

## 组合与冲突

- 与 `storage-stack`：柜门/抽屉内部的 `storage/collider` 固定 `isContainer=1` + `isPutIn=1`；柜门外可摆放面按普通台面规则（`isContainer=0`）。
- `light=true` 时 `FrameOpenCloseFeature.statusIndex` 从 `statuses[1]` 起（`statuses[0]` 留给灯光），避免存档位冲突。
- 与 `click-toggle-effect` 互斥（柜门/抽屉优先）。
- 与 `drag-visual`：若根节点同时实现 `IDragVisualRefreshHandler`，拖拽结束后由它刷新显示（见 `drag-visual.md`）。

## 人工补齐

- 帧图替换为真实开关帧；所有生成节点 `100×100` 占位尺寸与 100 间距位置按美术调整。
- 本房间 Feature 副本；单向需求先确认。

## 验收点

- [ ] `matchedRules` 含 `cabinet-open-close`；`openClose` 为 `cabinet`/`drawer`，`openCloseCount` 与 PRD 份数一致。
- [ ] 每个门/抽屉都有 `storage/collider`（`colLayer=4`、`isContainer=1`、`isAdsorption=1`、`isPutIn=1`）、`size`、`frames`（AnimFrame）、`btnOpen`/`btnClose`。
- [ ] 每个 `FrameOpenCloseFeature` 的 `statusIndex` 独立且避开已占用位；`CabinetFeature.bindings` 数量与门/抽屉一致。
- [ ] `doorN_open`/`drawerN_open` 使用 `outline.mat` 且颜色取父级 `outline`。
- [ ] 帧图已替换、位置尺寸已按美术调整（人工项记录）。
