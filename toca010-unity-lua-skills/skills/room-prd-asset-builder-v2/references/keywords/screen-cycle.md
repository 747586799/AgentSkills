# 关键词规则卡：screen-cycle（屏幕循环切换）

- 规则 id：`screen-cycle`
- 触发来源：`click`
- 触发句式：含 **「单击开机/切换屏幕/关机」**（如 44_139/141 游戏机；已上线参考 `Assets/Level44/Furniture/44_23.prefab` 电视）。
- 适用：`kind=item`（电视等家具参考同结构）；行为由本房间 `Level{N}.Features.ScreenCycleFeature`（`Assets/Level{N}/Script/Features/ScreenCycleFeature.cs`）实现。
- 产物摘要：透明 `btn1`、`screens`/`screen0..N`、`ScreenCycleFeature`、plan 的 `screenCycle=true`

## plan 字段

- `screenCycle`：只在 `click` 出现「单击开机/切换屏幕/关机」时由模型置 `true`，其余行保持 `false`。

## 生成器自动部分（`EnsureScreenCycle`）

读 plan 的 `screenCycle`，为 `true` 时补透明 `btn1`、`screens`/`screen0..N` 并挂本房间 `ScreenCycleFeature`。

| 节点 / 组件 | 要求 |
|---|---|
| `btn1` | 根节点直接子节点，透明 Image（`alpha=0`、`raycastTarget=1`）+ `Button(Transition=None)` + `ClickButton(index=预制件名)`，尺寸与位置对齐 `icon` |
| `screens` | 根节点直接子节点，纯分组 `RectTransform`，尺寸取屏幕图最大宽高，位置对齐 `icon` |
| `screen0` | `screens` 下透明初始/关机画面（Image `alpha=0`、`raycastTarget=0`），默认激活 |
| `screen1..N` | 依次对应 `{编号}_1.png`、`{编号}_2.png`… 的屏幕帧子节点，尺寸取各自贴图尺寸、居中 `(0,0)`，默认隐藏 |
| `ScreenCycleFeature` | 挂根节点；`cycleButton=btn1.Button`、`screens=[screen0,screen1..N]`、`defaultScreen=0`、`offScreen=0`、`controlsLight=0`，音效默认空 |
| 贴图筛选 | 只收集 `{编号}_k.png`（k=1..10）中尺寸不超过 `icon` 的贴图；大于 `icon` 的（如 `139_1.png` 322×304）视为无关图，告警跳过，139 实际取 `139_2..139_4` |
| 存档 | 占 `statuses[0]`，保存从 0 开始的画面索引；`defaultScreen=offScreen=0`，点击按 `0→1→…→N→0` 循环（首态为关机/透明） |

## 人工补齐与注意

- `screens` 位置与 `btn1` 范围按 `icon` 居中占位，需按美术屏幕区域微调（竖版游戏机的屏幕通常偏上）；本房间缺 `ScreenCycleFeature` 时只告警不跳过整体生成，需补齐本房间副本。
- 与 44_23 的差异：电视用 `black` 黑屏图做关机态；生成器统一用透明 `screen0` 露出根 `icon` 的关机外观，不自带额外黑屏图。
- 硬约束：禁止把切换逻辑写进 `DragItem{N}` 或复用 `LightFeature` 的界面切换。

## 组合与冲突

- 若与 `click-toggle-effect` 的“单击可打开/关闭XX + 粒子”同时命中，需区分主语义：屏幕循环是画面切换，不是粒子开关；如 PRD 两者都明确要求，先与用户确认是否并存，不能默默二选一。
- 与灯具（`lamp.md`）不共用 `LightFeature` 的界面切换逻辑。

## 验收点

- [ ] `matchedRules` 含 `screen-cycle`；`screenCycle=true`。
- [ ] 根节点有 `btn1`、`screens`（含 `screen0..N`）与 `ScreenCycleFeature`，字段已回填。
- [ ] 屏幕贴图按尺寸筛选（未把大于 icon 的无关图放进 `screens`）。
- [ ] 本房间 `ScreenCycleFeature.cs` 存在；无跨房间引用。
- [ ] `screens` 位置、`btn1` 范围已列入人工待补清单。
