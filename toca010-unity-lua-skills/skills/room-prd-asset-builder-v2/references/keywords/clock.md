# 关键词规则卡：clock（挂钟按当前时间显示）

- 规则 id：`clock`
- 触发来源：`name` / `notes` / PRD 说明
- 触发条件：名称含「挂钟 / 时钟 / 钟表 / 座钟 / 闹钟」等钟表类，或 PRD 明确要求钟表按当前时间显示指针；预制件有表盘底图 + 独立时针/分针贴图（如 `{编号}.png` + `{编号}_1.png` / `{编号}_2.png`）。
- 适用：`kind=furniture`（家具挂钟；物品钟表可参考同结构）
- 产物摘要：`icon` 下的 `hour` / `minute` 指针节点 + 本房间 `RoomClockFeature`（不占存档位、无按钮/音效）
- 参考实现：`Assets/Level44/Furniture/44_143.prefab`（当前房间副本 `Assets/Level44/Script/Features/RoomClockFeature.cs`）、`Assets/Level35/Furniture2/35_2023.prefab`。
- 生成器现状：**自动装配**（`RoomPrdPrefabGenerator.EnsureClock` 读取 `plan.clock` 及几何字段，自动补 `icon/hour`、`icon/minute` 与 `RoomClockFeature` 并回填字段）；若本房间缺 `RoomClockFeature.cs` 副本，生成器会告警跳过挂载。

## plan 字段（模型判断）

| 字段 | 含义 |
|---|---|
| `clock` | 布尔，命中本卡时模型填 `true`，生成器据此执行钟表装配 |
| `clockDialOffset` | `[x, y]`，指针轴心（表盘圆心）相对 `icon` 中心的 `anchoredPosition` |
| `clockHourPivot` / `clockMinutePivot` | `[x, y]`，时针/分针贴图的归一化 pivot（落在贴图红色轴心中心） |
| `clockHourAngleOffset` / `clockMinuteAngleOffset` | 指针朝向补偿角：贴图 0° 朝上填 `0`，0° 朝右填 `90` |

- 模型填写 `clock=true` 并按贴图实测填写 `clockDialOffset`/`clockHourPivot`/`clockMinutePivot`/`clockHourAngleOffset`/`clockMinuteAngleOffset`；未填几何字段时生成器会告警并用默认值占位。
- `matchedRules` 同时记录 `"clock"`。

## 节点与组件要求（生成器自动补齐，几何由 plan 驱动）

| 项 | 要求 |
|---|---|
| 组件副本 | `Assets/Level{N}/Script/Features/RoomClockFeature.cs`，命名空间 `Level{N}.Features`，从 Level44 复制；**禁止跨房间引用** |
| 挂载位置 | 家具根节点（与 `DragFurniture` 同节点），通过 `GetComponent<DragFurniture>()/DragItem()` 判断侧栏状态 |
| 组件字段 | `hourHand`（时针 Transform）、`minuteHand`（分针 Transform）、`hourAngleOffset`、`minuteAngleOffset`（贴图朝向补偿角，见下） |
| 指针节点 | 挂在 `icon` 下，节点名 `hour` / `minute`，各带 `Image`（`raycastTarget=0`），贴图按约定取 `{编号}_1.png`（时针，`hour`）与 `{编号}_2.png`（分针，`minute`），在 `icon` 子节点中按 `hour` → `minute` 顺序（分针盖在时针上） |
| 轴心 pivot | 必须落在指针贴图的**红色轴心（铆钉/圆头）中心**，按归一化 pivot 填写；旋转绕轴心进行，不能直接用默认 `(0.5,0.5)` |
| 摆位 | 指针 pivot（即轴心）`anchoredPosition` 对齐表盘圆心（相对 `icon` 中心计算，不一定是 `(0,0)`）；`anchorMin=anchorMax=(0.5,0.5)` |
| 指针朝向补偿 | 贴图 0° 朝上（12 点方向）时偏移填 `0`；贴图 0° 朝右（3 点方向）时偏移填 `90`。44_143 时针 `143_1.png` 朝右 → `hourAngleOffset=90`；分针 `143_2.png` 朝上 → `minuteAngleOffset=0` |
| 渲染顺序 | 指针是 `icon` 的子节点，自动渲染在表盘之上；不要挂到 `outline` 下 |

### 44_143 实测几何（可作模板）

- 表盘 `143.png` 尺寸 `240×301`，表盘圆心在图像像素 `(120, 177.5)`；相对 `icon` 中心 `(120, 150.5)` 偏移 `(0, -27)` → 两根指针 `anchoredPosition = (0, -27)`。
- 时针 `143_1.png` `61×35`，红色轴心在像素 `(16.5, 17)`（距左、距上）→ pivot `(0.2704918, 0.5142857)`，尺寸 `61×35`。
- 分针 `143_2.png` `35×77`，红色轴心在像素 `(17, 59.5)`（距左、距上）→ pivot `(0.4857143, 0.22727273)`，尺寸 `35×77`。

## 行为（RoomClockFeature）

- `OnEnable` 立即刷新一次；`Update` 每帧检查，按「秒」去重后每秒刷新，读取 **设备本地时间** `DateTime.Now`，不写存档。
- 分针：`angle = minuteAngleOffset - (minute + second / 60) * 6`。
- 时针：`angle = hourAngleOffset - (hour % 12 + minute / 60) * 30`（12 小时制，随分钟连续转动）。
- **侧栏预览（UI 栏）**：`DragFurniture`/`DragItem` 的 `isInMenu=true` 时，时针、分针固定在 12 点方向（即只应用 `hourAngleOffset` / `minuteAngleOffset` 补偿角），并重置秒缓存，回到房间后立即恢复按当前时间刷新。
- 不使用 `OnLoadStatus`、不占用 `statuses` 存档位，无交互按钮和音效；禁用/销毁时无需额外清理（无协程/补间）。

## 组合与冲突

- 与 `click-toggle-effect` 等点击类规则无关：挂钟不响应点击，不要挂 `ClickButton`/`btn1`。
- 同类组件按房间隔离：新房间必须复制为 `Level{N}.Features.RoomClockFeature`，不能直接挂 Level35/Level44 的脚本。
- 侧栏预览必须固定 12 点，避免菜单/预览状态显示随机时刻或与拖动交互穿帮。

## 人工补齐

- 本房间 `RoomClockFeature.cs` 源码副本与命名空间修改（若房间内尚无副本；生成器检测不到类型会告警跳过挂载）。
- 若未填几何字段或贴图按美术微调，需重新量取并更新 `clockDialOffset`/`clockHourPivot`/`clockMinutePivot`/朝向补偿角后重生成或手动修正节点。

## 验收点

- [ ] `matchedRules` 含 `clock`。
- [ ] 本房间存在 `RoomClockFeature.cs` 副本，组件挂在根节点且位于本房间无跨房间引用。
- [ ] `icon` 下有 `hour`/`minute` 两个 Image 节点，`raycastTarget=0`，轴心 pivot 位于指针红色轴心中心，`anchoredPosition` 对齐表盘圆心。
- [ ] `hourAngleOffset`/`minuteAngleOffset` 与贴图默认朝向匹配。
- [ ] 运行时指针随设备时间变化；侧栏预览（`isInMenu`）时两根指针指向 12 点。
