# 关键词规则卡：audio（物品音响 / 通用_音响）

- 规则 id：`audio`
- 触发来源：`commonRule` 含 `通用_音响`
- 适用：`kind=item`（特殊物品）
- 产物摘要：本房间 `AudioItemFeature`、`outline`、`btn1`、`music` 粒子、`trackIndicators`、`DragItem` 特殊物品参数、`itemdata.json` 初始摆放（人工）；plan 的 `audio`/`audioParticles`/`audioSounds`/`audioSwitchSound`
- 参考实现：`Assets/Level35/Item2/35_2050.prefab` 与 `Assets/Level44/Item/44_6.prefab`、`Assets/Level44/Script/Features/AudioItemFeature.cs`、`Assets/StreamingAssets/Level44_itemdata.json`。

## 触发与 plan 字段

- `plan_assets.py` 自动识别 `audio = '通用_音响' in commonRule`；从 `particle1/particle2/particle3` 提取 `ITEM_xxx` 填入 `audioParticles`（全缺时默认 `ITEM_Music01/02/03`），并按数量生成 `audioSounds = room{房间}_1..N`（音频未交付时先按命名约定占位，可人工改 plan）。
- `audioSwitchSound` 默认 `object_door_open`；PRD 明确要求时由模型/人工覆盖。

## 生成器自动部分（`EnsureAudio`）

读 plan 的 `audio`/`audioParticles`/`audioSounds`/`audioSwitchSound`：自动补/回填 `outline`、`btn1`、`music`、`trackIndicators`、本房间 `AudioItemFeature` 与 `DragItem` 特殊物品参数；`AudioItemFeature.cs` 源码仍需手动复制到目标房间 `Features` 并改命名空间（缺文件只告警），禁止引用其他房间。

| 项 | 要求 |
|---|---|
| Feature | `Assets/Level{N}/Script/Features/AudioItemFeature.cs`（`Level{N}.Features`），实现 `IClickEventCSCallHandler`、`IClickEventLoadStatusHandler`、`IDragItemBeforeBeginDragHandler`、`IDragItemPutInRoomHandler`；逻辑收在组件内，不要硬编码进 `DragItem{N}` |
| 根节点 | `RectTransform + CanvasRenderer + Image(透明、raycast) + Rigidbody2D + BoxCollider2D + UGUIDrag + DragItem{N} + PlacementFilterFeature + AudioItemFeature`；`AudioItemFeature` 挂根节点（生成器设置根 `Image.raycastTarget=true`、alpha 0，`icon` 关闭 raycast） |
| `outline` | `Image + MyOutline`、`outline.mat`、贴图 `{编号}.png`、默认 `active=false`（与 `35_2050` 一致）；模板缺失时 `EnsureAudio` 自动新建于首位 |
| `icon` | `{编号}.png`（`raycastTarget=false`），尺寸与根一致（44_6 为 `330×304`） |
| `btn1` | 覆盖整个 icon 的透明 `Image + Button + ClickButton(index=预制件名)`，挂在根节点下且位于粒子之后，作为点击/切换入口；由 `EnsureToggleButton` 创建/复用 |
| `music` | `RectTransform`（参考 `143.458×76.953`，居中 `0,0`；缺失时生成器按图标比例 `0.4347w × 0.2531h` 建占位），下挂 3 个 `Assets/MainApp/Effect/ParticlePrefab/UIPrefabs/ITEM_Music01/02/03.prefab` 实例（优先 UIParticle 公共版本），默认 `active=false`；粒子位置/缩放按美术微调 |
| `trackIndicators` → `track1..3` | 3 个指示灯节点（默认 `active=false`，`Image.raycastTarget=false`）；当前播放曲目对应节点 `SetActive(true)`，其余隐藏；44_6 面板粉色按钮是底图，指示灯叠加 `6_2.png` 蓝灯（`6_1.png` 为粉灯备用），位置按美术面板按钮微调；生成器优先 `{编号}_2.png`、缺失回退 `{编号}_1.png`，按 44_6 面板比例生成三灯占位位置 |
| `AudioItemFeature` 字段 | `cycleButton=btn1.Button`；`switchSound` 取 plan 的 `audioSwitchSound`（默认 `object_door_open`）；`tracks` 长度按音响粒子数（默认 3）：`sound` 取 plan 的 `audioSounds`（默认 `room{N}_1..N`，音频未交付时先按命名约定占位，可人工改 plan）、`effect` 指向对应粒子 `UIParticle` 组件、`light` 指向 `track1..N` 的 `Transform` |
| `DragItem{N}` 配置 | 生成器自动设置特殊物品/类家具物品参数：`isLikeFurniture=1`、`ColLayers=0,4`、`canHand=0`、`canDrink=0`、`pickSound=furniture_pick_wood_`、`dropSound=furniture_drop_wood_`、`data.status.statuses=["1"]`（默认开启） |
| 行为 | 点击循环 `关闭 → 曲目1 → 曲目2 → 曲目3 → 关闭`；无存档时 `GetSavedIndex` 默认 `1`（满足「开箱前默认开启，播放队首音乐」）；从侧栏拖入/新建时强制切到曲目 1；读档/侧栏预览只恢复粒子与指示灯、不播音（侧栏预览也不停房间 BGM）；合箱时静音隐藏，开箱按当前曲目恢复；切歌/禁用/销毁时停止循环音效与粒子，并对迟到音效回调做失效判断；循环音乐按离房间原点距离衰减音量（参考 `AudioItemFeature` 的 `DistanceVolumeAttenuation` / `MinimumVolume`） |

## 生成器自动处理明细

- `plan_assets.py` 自动识别 `audio`；从 `particle1/particle2/particle3` 提取 `ITEM_xxx` 填入 `audioParticles`（全缺时默认 `ITEM_Music01/02/03`），并按数量生成 `audioSounds = room{房间}_1..N`；模板选择优先同房间已有音响模板（保留已调好的 `music`/指示灯位置），无音响模板时回退普通物品外壳并提示补 `AudioItemFeature.cs` 副本。
- `EnsureAudio` 幂等补建：缺 `outline` 建 `Image + MyOutline + outline.mat`（默认隐藏）；`music` 下按 `audioParticles` 实例化公共 UIParticle 粒子（默认隐藏，`m_TransformParent` 指向 `music`）；建 `trackIndicators/track1..N` 指示灯；复用已有 `btn1` 或通过 `EnsureToggleButton` 新建；挂本房间 `AudioItemFeature` 并回填 `cycleButton`/`switchSound`/`tracks`（sound/effect/light）；写 `DragItem` 的 `isLikeFurniture`/`ColLayers`/`canHand`/`canDrink`/木质拿放音效与 `data.status.statuses=["1"]`。
- `itemdata.json` 初始摆放不在生成器范围内，仍需按下方规则人工写入；`AudioItemFeature.cs` 需从参考房间复制并改命名空间；BGM 实际音轨名与指示灯/粒子坐标以音频与美术确认为准。

## 开箱前默认摆放（`itemdata.json`）

- PRD `attr=特殊物品`、`inFurnitureBox=N`、`inItemBox=N`、名称含「开箱前默认开启」的音响不进箱，需要在 `Assets/StreamingAssets/Level{N}_itemdata.json` 写一条 `from="default"` 的初始摆放（字段格式参考 `Level43_itemdata.json` / `Level45_itemdata.json`）：`path="GameUI/BG/Scroll View/Viewport/Content/floor"`、`parentid=""`、`floor=1`、`depth=6`、`from="default"`、`boxID=""`、`scale=(1,1,1)`、`angle=(0,0,0)`、`color=(1,1,1,0)`、`status.statuses=["1"]`（直接带开启态，进房即播队首）。
- 坐标取美术全屋效果图（如 `DOC/6.png`）1:1 摆放：效果图与场景 `Content` 同尺寸（房间44为 `13458×2048`），把物品贴图 `{编号}.png` 按 1:1 模板匹配得到左上角像素 `(px, py)`，中心像素 `(px + w/2, py + h/2)` 换算为场景坐标 `x = 像素X - 6729`、`y = 1024 - 像素Y`。44_6 匹配左上角 `(775,1232)`、贴图 `330×304` → 中心 `(940,1384)` → `position=(-5789, -360)`（区域1右侧靠上空地）。效果图是最终美术摆放依据，PRD 文字「以最终美术确认为准」冲突时用效果图坐标。
- 参考完整案例：`Assets/Level44/Item/44_6.prefab` + `Assets/Level44/Script/Features/AudioItemFeature.cs` + `Assets/StreamingAssets/Level44_itemdata.json`（预制件中 3 个 `ITEM_Music0x` 嵌套预制体实例可从 `35_2050.prefab` 复制，但必须重新映射本地 fileID 为小于 int64 上限的新 ID，并改 `m_TransformParent` 指向本房间 `music` 节点）。

## 人工补齐

- 本房间 `AudioItemFeature.cs` 副本、BGM 实际音轨名、粒子/指示灯坐标、`itemdata.json` 初始摆放（若 PRD 要求开箱前默认摆放）。
- 嵌套粒子预制体复制时 fileID 必须 < int64 上限，避免被截断损坏。

## 验收点

- [ ] `matchedRules` 含 `audio`；`audio=true`，`audioParticles`/`audioSounds` 数量一致。
- [ ] 根节点有 `AudioItemFeature`、`btn1`、`music`（含对应粒子）、`trackIndicators/track1..N`；`outline` 默认隐藏。
- [ ] `tracks` 的 sound/effect/light 与粒子/指示灯一一对应；`DragItem` 特殊物品参数（`isLikeFurniture=1`、`ColLayers=0,4`、`canHand=0`、音效、`statuses=["1"]`）已写入。
- [ ] 本房间 Feature 副本存在；无跨房间引用。
- [ ] `itemdata.json` 初始摆放（如适用）、BGM 音轨名、位置尺寸已列入人工待补清单。
