# 关键词规则卡：bed-sleep（正面床被子开合 + 睡眠/清醒切换）

- 规则 id：`bed-sleep`
- 触发来源：`click` / `dragEffect` / `notes` / `name`
- 触发条件：床类家具（`kind=furniture`），PRD 描述包含「切换睡眠-清醒状态」「被子也会发生状态变化」「被子处于掀开状态时，拖 npc 到床上都会是清醒状态」等语义；预制件有被子开合两套外观（如 `icon_1` 掀开 / `icon_2` 盖好）与可供角色躺卧的 `sleeproom`。人形 NPC 与宠物（`petsleeproom`）均参与切换；若某房间 PRD 明确只要人形，则不把 `petsleeproom` 配进 `sleepRooms` 即可。
- 适用：`kind=furniture`（正面床 / 双人床；人形 NPC + 宠物）
- 产物摘要：`sleeproom`/`sleeproom_N`、`petsleeproom` + 被子开合外观 + 开关按钮 + 本房间 `SleepToggleFeature`。
- 参考实现：`Assets/Level44/Furniture/44_106.prefab`、`Assets/Level44/Script/Features/SleepToggleFeature.cs`；原始组件参考 `Assets/Level38/Furniture/38_2016.prefab`（`SleepToggleComponent` + `ToggleStateComponent`）、`Assets/Level45/Script/ClickEvent45.cs`（45_43）、`Assets/Level48/Script/ClickEvent48.cs`（48_1044）。
- 生成器现状：**自动装配**（`RoomPrdPrefabGenerator.EnsureBedSleep` 读取 `plan.bedSleepers`/`bedPets`/`bedOpenOffset`/`bedClosedOffset`，自动补睡眠区、宠物区、被子外观、透明按钮并挂 `SleepToggleFeature` 回填字段）；若本房间缺 `SleepToggleFeature.cs` 副本，生成器会告警跳过挂载。

## plan 字段（模型判断）

| 字段 | 含义 |
|---|---|
| `bedSleepers` | 人形睡眠区数量（1=单人床，2=双人床…，最多 8；`0` 表示不生成；命中本卡必须 >0） |
| `bedPets` | 布尔，是否同时补 `petsleeproom` 并加入 `sleepRooms` 参与切换（默认 `true`；PRD 明确宠物不参与时填 `false`） |
| `bedOpenOffset` / `bedClosedOffset` | 可选 `[x, y]`，被子掀开（`icon_1`）/盖好（`icon_2`）外观相对 `icon` 中心的偏移；缺省按 44_106 比例占位 |

- 模型填写 `bedSleepers` / `bedPets`（及可选偏移）并在 `matchedRules` 记录 `"bed-sleep"`。

## 预制件结构要求

| 项 | 要求 |
|---|---|
| 睡眠区 | `sleeproom`（必须为家具根节点**直接子节点**，名字前缀 `sleeproom` 才被角色识别）；双人床再加 `sleeproom_1`。Layer `5`，`BoxCollider2D`（`isTrigger` 关闭），挂公共层 `SleepRoomProfile`（`sleepLocalY` 控制躺卧 Y），同类已有 `44_106` 可按其比例参考；生成器按 44_106 比例占位并给 `sleeproom*` 挂 `RectMask2D`（padding=`(-宽, 0, -宽, -高)`），位置尺寸需按美术微调 |
| 宠物区 | `petsleeproom`（Layer `5`、`BoxCollider2D isTrigger=1`、挂公共层 `PetSleepRoomProfile`）**同样放进 `sleepRooms`**，与人形 `sleeproom*` 一起参与睡眠/清醒切换；宠物睡眠= 28sleep 动画(70)+打呼，清醒= 25idle(67) 且 `state` 置空 |
| 底部裁切遮罩 | 可在每个 `sleeproom*` 节点直接挂 `RectMask2D`（不新增中间父节点，避免改变角色存档路径 `sleeproom`），`SleepToggleFeature` 每帧把 `padding` 设为 `(-宽, 0, -宽, -高)`：底部保持按 sleeproom 自身下沿裁切，左右与顶部各扩出睡眠区自身尺寸，只裁角色底部超出部分，不裁床/被子本体，且不随被子开合变化 |
| 被子外观 | `openVisual` = 被子**掀开**（44_106 为 `icon_1` / `106_2.png`），`closedVisual` = 被子**盖好**（44_106 为 `icon_2` / `106_1.png`）；贴图沿用 `{编号}_2.png` 掀开 / `{编号}_1.png` 盖好约定，两套外观挂在根节点下且渲染顺序在 `sleeproom` 之后，保证覆盖角色 |
| 默认外观 | 预制件初始激活状态应为「盖好」：`openVisual` 不激活、`closedVisual` 激活（无存档记录时默认盖好） |
| 点击按钮 | 透明点击区域（`openBtn` / `btn1`，`Image.raycastTarget=1`、`Button(Transition=None)` + `ClickButton(index=预制件名)`），放在被子/角色上层可覆盖床面 |
| 根节点组件 | `DragFurniture` + 本房间 `SleepToggleFeature`（通过 `ClickEventFeatureDispatcher` 收点击/读档，忽略 `furniture.isInMenu`）；不要改 `DragItem{N}`/`NewDragToolPlayer` 主逻辑 |

## 组件配置（SleepToggleFeature）

| 字段 | 要求 |
|---|---|
| `toggleButton` | 点击开关按钮的 `Button` 组件引用 |
| `openVisual` / `closedVisual` | 被子掀开 / 盖好的 GameObject 引用 |
| `sleepRooms` | `Transform[]`，显式配置所有参与切换的睡眠区：人形 `sleeproom`/`sleeproom_1` + 宠物 `petsleeproom`（不在列表中的区域不参与切换） |
| `statusIndex` | **必须避开 `statuses[0]`，默认 `2`（写 `statuses[1]`）**，值 `0` 盖好 / `1` 掀开 |
| `openSound` / `closeSound` | 开关音效，默认 `object_common_pop` |

## 行为

- **点击切换**：点击按钮在掀开/盖好间切换并更新 `openVisual`/`closedVisual`、播放开关音效、写 `statuses[statusIndex-1]`；同时遍历 `sleepRooms` 中的角色：
  - 人形（`!IsPetBody`，仅 `room.name.StartsWith("sleeproom")`、`state=="sleep"`）：
    - 盖好 → 睡眠：`faceEmoji=0`、`ChangeSlotSprite(Emoji, "18")`、`PlayFaceAnim(1, true)`、`PlaySleepEffect()`、`SaveData()`；
    - 掀开 → 清醒：`ChangeSlotSprite(Emoji, "")`、`PlayFaceAnim(1, true)`、`StopSleepEffect()`、`SaveData()`；**角色保持 `state = "sleep"` 躺在 sleeproom 中**，只去掉睡脸与睡眠特效。
  - 宠物（`IsPetBody`，仅 `room.name.StartsWith("petsleeproom")`，`state=="sleep"` 或为空）：
    - 盖好 → 睡眠：`PlaySleepEffect()`（内部 `StopSleepEffect()` + `PlayPetSleepAnim()`：`state="sleep"`、播放 28sleep(70)、开始 `character_snore`）；
    - 掀开 → 清醒：`StopSleepEffect()`、`StopTemporaryEmoji()`、`state=null`、播放 25idle(67)、`SaveData()`。
  - 睡/醒判定：人形 `data.emoji == "18"` 为睡；宠物 `data.anim == 70`（`NewPetModelSpineManager.SleepAnimationIndex`）为睡。
- **掀开时拖入即清醒**：`LateUpdate` 轮询配置的 `sleepRooms`，检测新进入且未同步的角色；若被子处于掀开状态且其处于睡眠（人形 `data.emoji == "18"` / 宠物 `data.anim == 70`）则立即叫醒；只叫醒不强制哄睡（避免读档顺序把醒着的人改成睡）。
- **读档恢复**：`OnLoadStatus` 只按 `statuses[statusIndex-1] == "1"` 恢复被子外观（无记录默认盖好）并清空同步缓存，不播音效、不写存档；人形睡眠由 `data.state` + `data.emoji == "18"` 恢复睡眠特效，宠物睡眠由 `data.state=="sleep"` + `data.anim==70` 恢复 28sleep/打呼，掀开状态下残留的睡眠由 `LateUpdate` 叫醒。
- **宠物参与**：`petsleeproom` 与 `sleeproom*` 一样加入 `sleepRooms`；宠物拖入 `petsleeproom` 时公共层会先让其睡觉，被子掀开则由 `LateUpdate` 立即切到清醒（25idle、无打呼）。

## 关键坑位与记录

1. **禁止使用 `statuses[0]` 存被子状态**：公共层 `NewDragToolPlayer.RoomPlacement.cs` 在落入 `sleeproom` 时会读取家具 `data.status.statuses[0] == "1"` 并当成「不可睡」（源自 room21 的 `21_2071` 折叠床/room45、room48 的语义，`"1"` 表示掀开/不可睡），会跳过设置睡脸/`state="sleep"` 与 `PlaySleepEffect`，导致统一睡姿被破坏。44_106 旧 `OpenCloseFeature` 曾用 `statuses[0]` 表示掀开，与公共语义冲突——新床 `SleepToggleFeature` 固定用 `statusIndex=2`（`statuses[1]`）。
2. **清醒不是离床，但人形/宠物表示不同**：都保持原父节点（人形仍 `state="sleep"` 仅清 emoji `"18"` 与特效，绝对不要把 `state` 置空；宠物无 emoji 睡脸，清醒用 `state=null` + 25idle(67)，睡眠用 `state="sleep"` + 28sleep(70)），否则重新点击/存档恢复/后续拖拽都会异常。判定睡/醒分别用 `data.emoji == "18"` 与 `data.anim == 70`。
3. **人形/宠物按父节点前缀分流**：只处理直接子节点且 `transform.parent == room`；人形仅 `sleeproom*`，宠物仅 `petsleeproom`，不要遍历整棵子树误抓手持角色或 `petsitroom`/`petstretchroom`/`petshitroom` 里的宠物；`sleepRooms` 不配 `petsleeproom` 即可退回只切人形。
4. **依赖现有组件勿重复造**：`ClickButton` 点击经 `ClickEventFeatureDispatcher` 分发给根节点 Feature；`OpenCloseFeature` 的家具路径不触发 `StateApplied/ToggleCompleted`，且只负责外观/存档，不适合联动角色睡眠，需由独立 Feature 接管按钮与外观。
5. **侧栏预览忽略**：`furniture.isInMenu` 时直接 return，不播音效、不改角色。
6. **读档不强制哄睡**：`LateUpdate` 仅执行「掀开→叫醒」，不要在加载时根据被子状态把醒着的人强制改成睡眠（读档顺序可能角色先于被子恢复）。
7. **存档与表情**：睡眠脸是 `ModelSpineManager.BodyParts.Emoji` 槽位 `"18"`；`PlayFaceAnim(1, true)` 会触发 `SaveData`，切换后仍统一调用 `player.SaveData()` 保证 `data.emoji/state/anim/animface` 落盘。
8. **Feature 必须为本房间副本**：复制到 `Assets/Level{N}/Script/Features/SleepToggleFeature.cs` 并改命名空间 `Level{N}.Features`，禁止跨房间引用 Level38/Level44/Level36。
9. **底部超出用 `RectMask2D` 按 sleeproom 自身底部裁切**：角色躺在 `sleeproom*` 中会 SetParent 到该节点，`RectMask2D` 必须直接挂在 `sleeproom*` 上并把 padding 向左右/顶部扩出（`(-宽, 0, -宽, -高)`，单位为 canvas 空间），否则会改变角色存档路径（`GetParentNode` 把中间节点名拼进 `data.path`，旧存档 `"sleeproom"` 无法找回）或把角色横向/顶部一起裁掉；底部保持 `padding.y=0`，直接按 sleeproom 自身下沿裁切，不依赖被子外观（44_106 两个 sleeproom 尺寸均为 `273.8×582.9`，padding 为 `{-273.8, 0, -273.8, -582.9}`）。

## 人工补齐

- 本房间 `SleepToggleFeature.cs` 源码副本与命名空间（若房间内尚无副本；生成器检测不到类型会告警跳过挂载）。
- `bedSleepers`/`bedPets` 与可选偏移按 PRD 与美术确认；生成器按 44_106 比例占位，`sleeproom`/`petsleeproom` 几何、`SleepRoomProfile.sleepLocalY`、按钮范围、`openVisual`/`closedVisual` 位置与缺失贴图需按美术微调。
- 旧存档若残留旧逻辑写在 `statuses[0]` 的被子状态，新逻辑读 `statuses[1]` 会按默认盖好恢复，必要时清理旧存档或补迁移。

## 验收点

- [ ] `matchedRules` 含 `bed-sleep`，`bedSleepers>0`、`bedPets` 为布尔。
- [ ] 本房间存在 `SleepToggleFeature.cs` 副本，挂在床根节点，字段 `toggleButton`/`openVisual`/`closedVisual`/`sleepRooms` 全部回填，`statusIndex=2`（`EnsureBedSleep` 已自动生成结构与回填，需确认副本存在且无告警跳过）。
- [ ] 预制件初始外观为盖好（`openVisual` 隐藏、`closedVisual` 显示），点击按钮可切换被子并播放音效。
- [ ] 点击切换后，床上人形 NPC 同步进入/退出睡眠：盖好有睡脸 `"18"` + 睡眠特效；掀开无睡脸/无特效，角色仍躺在 `sleeproom` 中。
- [ ] 点击切换后，`petsleeproom` 中的宠物同步切换：盖好玩 28sleep(70) 并打呼，掀开玩 25idle(67)、停止打呼且 `state` 为空。
- [ ] 被子掀开状态下新拖入的人形 NPC / 宠物均为清醒状态（无睡脸/无睡眠特效/无打呼）；`sleepRooms` 包含 `petsleeproom`。
- [ ] 未占用 `statuses[0]`，存档/读档后被子外观与角色睡/醒状态一致。
- [ ] 如挂 `RectMask2D`：仅挂在 `sleeproom*` 节点上、未改变层级路径；角色底部在 sleeproom 自身下沿以下的部分不显示，横向/顶部不被误裁（padding 为 `(-宽, 0, -宽, -高)`）。
