# 阶段 5 验收：硬约束与交付前检查

完成阶段 1~3（生成/装配后）必须走完本节，检查硬约束。**默认只读**：用户未明确要求写操作时，只输出计划、清单与建议，不得修改预制件/场景/配置。

## 0. 运行轻量校验脚本（只读）

以下脚本路径相对于本 skill 根目录（`SKILL.md` 所在目录）：

```bash
python3 scripts/audit_check.py \
  --plan /tmp/plan<房间>.json --assets Assets --out /tmp/audit<房间>.json
```

- 脚本会重新识别 `commonRule`/`specialRule`/`click`/`dragEffect`/`npcAnim`/`name`/`flip` 等关键词，对比 `matchedRules` 找漏配，并检查各规则必需字段、基础字段一致性、本房间 Feature 副本、目标预制件跨房间引用，以及预制件上 `DragItem{N}`/`DragFurniture{N}` 是否被禁用（`m_Enabled: 0`）。
- 所有 `FAIL` 必须修复或向用户说明；`WARN` 逐条确认（如缺失预制件是否属于已知内嵌/生成/点名范围外）。

## 1. 只读与范围约束（最高优先级）

- 除非用户**明确**要求写操作，否则不得新增、修改、删除、重命名任何预制件/场景对象/配置。
- 允许（只读）：抽取 PRD、跑 `plan_assets.py` 体检、跑 `audit_check.py`、读预制件与场景、给缺失清单和建议。
- 视为「明确要求」：出现“生成 / 创建 / 新建 / 修改 / 删掉 / 重新生成 / 补 collider / 配置 XX 字段”等动词，或直接点名编号范围（如“生成 id 1-10 的物品”）。
- 不视为明确要求：只是给 PRD、只说“看看 / 核对 / 检查 / 差哪些 / 规划一下”。
- **补结构也算修改预制件**：只读模式下即使发现 PRD 要求而预制件缺少 `sitroom`、`collider`、`btn1`、`btnOpen`/`btnClose`+`CabinetFeature`、Feature 等结构，也只能写进待补清单，不得直接加节点/组件、改 Layer、尺寸或字段值。要动预制件必须用户明确点名。
- 写操作只做被点名的范围内对象；范围外的一律不动（不顺手改其他预制件、不批量重打 AB、不清理“多余”文件）。
- **目标预制件已存在时一律跳过生成**：不删除、不覆盖、不改名、不改字段。只有用户明确说“重新生成 / 覆盖 / 删除重建”时才允许替换，并且先列出受影响文件清单再执行。

## 2. 流程与产物硬规则

- **skill 与生成代码必须同改**：改 skill 里任何「生成器会自动做」的描述，同一轮必须改 `Assets/Editor/RoomPrdPrefabGenerator.cs`（或 `scripts/plan_assets.py`）并编译验证；反过来改生成器行为/新增自动补齐项时，同一轮必须回写 skill 并更新「生成后仍需人工补齐」清单（`manual-followup.md`）。只改一边视为未完成。对照见 `references/generator-map.md`。
- **目录与命名**：家具 `Assets/Level{N}/Furniture`，物品 `.../Item`，箱子同名文件夹；二层用 `Furniture2/Item2` + `{N}_big_2_x`。预制件命名 `{N}_{PRD编号}`（同编号美术有差异才加 `_1.._n`，实例数等于 PRD 数量）；`data.name` 必须等于文件名。
- **固定家具与入箱**：固定家具 `isFixed=1` + 写 `StreamingAssets/Level{N}_furnituredata.json`，不进箱；非固定家具进大箱；物品按「放置在物品箱中 / 放置在家具箱中」决定进小箱还是大箱。
- **创建模式**：PRD 物品编号为非数字前缀（`clothes_`/`cloth_`/`glasses_`/`hat_`/`outfit_` 等）时 `creationMode=smallBoxResource`，**禁止生成房间预制件**；处理方式见 [smallbox-resource.md](../keywords/smallbox-resource.md)。
- **胶水层边界**：交互实现只看 `Level{N}/Script/Features`，规则见 `room-feature-development.md`（Trae：`.trae/rules/room-feature-development.md`；Antigravity：`.agents/AGENTS.md`）。不新建第 5 个派生类；`DragItem{N}`/`NewUIController{N}` 只放无法组件化的一次性逻辑。
- **核心拖拽组件必须启用**：预制件根节点上的 `DragItem{N}` / `DragFurniture{N}` 必须保持 `m_Enabled: 1`；若误置为 `m_Enabled: 0`，Unity 仍会执行 `Awake()` 订阅回调但跳过 `Start()`，导致从侧栏拖出时因 `newUIController == null` 报错。
- **房间隔离与场景引用**：预制件里不得出现 `Level{M}`（M≠当前房间）的脚本或资源；除明确在公共层的组件外，所有 Feature 必须使用本房间 `Assets/Level{N}/Script/Features` 副本。场景里不得内嵌本房间可拖预制件（会造成跨包），固定家具走 `furnituredata.json`。
- **碰撞体 Layer 硬规则**：所有挂 `Collider2DTool` / `Collider2DTool{N}` 的节点（`collider`、`collider_1..N`、`storage/collider` 等，无论容器还是吸附台面）Layer 必须为 `7`（`ColiiderLayer`），不得为 `5`；根节点、`icon`、`close`、`open` 等 UI 节点保持 Layer `5`。不挂 `Collider2DTool` 的专用交互区按各自规则保留 Layer `5`（`sitroom`/`sleeproom`/`petsleeproom`/`trashroom`/`toiletroom`、`drink`/`receiveWater`/`foodCollider`、`hookup` 挂点等）。
- **存档位互斥**：新增或组合多个 Feature 时，确认同一预制件上没有两个组件冲突占用同一 `statuses[]` 位（例如 `statuses[0]` 的灯光/开关/音频与 `FrameOpenCloseFeature.statusIndex`、`SleepToggleFeature.statusIndex=2`、`StoveFeature.statusIndex=3` 等）。
- **事件统计 / 埋点（仅新增/复制 Feature 必查）**：底层统一走 `AnalyticsManager.SendEvent`（Console 搜索 `send to firebase,event = Event:move_` 可核对）：
  1. **点击类 Feature（`IClickEventCSCallHandler`）**：带过渡/忙态/状态未变拒绝守卫、需动态决定 ID、或已自行调用 `SendEvt`/`SendFinishEvt` 的 Feature，必须在 `ClickEvent{N}.IsSkipEvent(Transform)` 返回 `true`，并仅在非 `isInMenu` 且动作真实生效时成对自报；同一根节点混挂的其他点击 Feature 必须同步改为自报并加入 `IsSkipEvent`。
  2. **拖拽作用类 Feature（`IDragItem*Handler`）**：仅在外部目标真实生效并保存后调用 `item.UpdateFinishInfo(ItemActionType.Totarget, target)`（NPC 传 `player.GetPlayerID()` 完整编号）；严禁在 Tween 启动前或拒绝分支提前登记。
  3. **非拖拽态自动触发防护**：静止叠放等自动触发调用 `UpdateFinishInfo` 前必须校验 `item.drag != null && item.drag.isDragging`。
  4. **防重复收尾**：分支已显式调用 `SendFinishEvt()` 时必须跳过公共收尾（如人物回栏置 `willjump = true`）。
  5. **ID 一致性**：核对 `item_id`、`target_item_id` 符合预期，不误用旧特例映射。

## 3. 通用基线与按卡验收

### 3.1 通用基线（所有预制件）

- **物品 `triggerType`（阶段 5 必重算）**：按**根节点最终组件**重算（不能只看阶段 1 基线），规则见 [item-base.md](../base/item-base.md) 第 3 节（默认 `Point`；食物/饮品 `Range`；书籍/细长物/手持信息按 `(高, 宽)` 对调 `Range`；`triggerRange = root 尺寸 × 0.00244`）。
- **物品 `direct` / `artName`**：按 [item-base.md](../base/item-base.md) 第 1–2 节核对是否符合 PRD 与贴图复用说明。
- **家具命中区**：家具 `icon` 与根节点 `Image.raycastTarget` 必须为 `true`（Floor 薄条家具也一样），不要为了「不挡物品」而关掉。
- **取色字段**：涉及颜色的字段（食物、饮品、染发、口红等）按 `SKILL.md`「取色例外」核对，不得漏填默认白色或误取描边色 `#000000`。
- **Feature 音效核对**：PRD 音效列（`sound1`/`sound2` 等）或交互说明中写了音效的，逐一核对对应 Feature 的序列化音效字段是否已配置（未配、仍为无关默认占位音、或缺失音频文件且未说明的不得跳过）；房间专属音使用 `room{N}_x`，不得硬编码其他房间音名（`room{M}_x`，M≠N）。

### 3.2 按 `matchedRules` 逐卡验收

> 规则卡是各类交互功能与专属硬约束的**唯一真源**，不在本清单重复抄写细节。

1. 对 `plan.json` 每一行，对照 [keywords/index.md](../keywords/index.md) 确认 `matchedRules` 无漏配。
2. 逐张打开该行命中的 `references/keywords/<id>.md`，逐项核对其 **`## 验收点`**（及「组合与冲突」小节）。
3. 重点核查跨卡组合是否有漏：例如 `unwrap` + `food` 并存、`plate-stack` 覆盖 `storage-stack`、`hair-dye` 覆盖普通 `drag-effect`、`lamp` 的 `initiallyLitAfterUnbox` 走箱体列表且预制件默认关闭。

## 4. 复检与联调（写操作后）

1. 重跑阶段 1 的 `plan_assets.py`，确认「缺少预制件」清零或全部有解释。
2. 重跑 `audit_check.py`，所有 `FAIL` 清零或说明。
3. 进 Play Mode，用 `Tools/房间测试/按 PRD 编号生成` 逐个生成、拖拽、存读档；必要时用它的清除按钮重置存档。
4. 确认没有跨房间引用：预制件里不应出现 `Level{M}`（M≠当前房间）的脚本或资源，命中就用同房间等价物替换。
5. 确认场景里没有内嵌本房间预制件（会造成跨包），固定家具走 `furnituredata.json`。
6. 核对 `manual-followup.md` 中命中功能的人工项均已写入交付说明。

## 5. 交付物

- 默认只读交付：`plan.json`（含 `matchedRules`、每行判定与问题）+ 缺失/待补清单，不动任何资产。
- 明确要求写操作时才追加：新增预制件清单（生成器 Console 输出）、被删除/覆盖的文件清单、`audit_check.py` 报告、人工待补清单。
