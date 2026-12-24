# 阶段 5 验收：硬约束与交付前检查

完成阶段 1~3（生成/装配后）必须走完本节，检查硬约束。**默认只读**：用户未明确要求写操作时，只输出计划、清单与建议，不得修改预制件/场景/配置。

## 0. 运行轻量校验脚本（只读）

以下脚本路径相对于本 skill 根目录（`SKILL.md` 所在目录）：

```bash
python3 scripts/audit_check.py \
  --plan /tmp/plan<房间>.json --assets Assets --out /tmp/audit<房间>.json
```

- 脚本会重新识别 `commonRule`/`specialRule`/`click`/`dragEffect`/`npcAnim`/`name`/`flip` 等关键词，对比 `matchedRules` 找漏配，并检查各规则必需字段、基础字段一致性、本房间 Feature 副本、目标预制件跨房间引用。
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
- 目录：家具 `Assets/Level{N}/Furniture`，物品 `.../Item`，箱子同名文件夹；二层用 `Furniture2/Item2` + `{N}_big_2_x`。
- 命名：`{N}_{PRD编号}`；同编号美术有差异才加 `_1.._n`，实例数必须等于 PRD 数量。`data.name` 必须等于文件名（运行期按名加载）。
- 固定家具：`isFixed=1` + 写 `StreamingAssets/Level{N}_furnituredata.json`；不进箱。
- 非固定家具：进大箱；物品按「放置在物品箱中 / 放置在家具箱中」决定进小箱还是大箱。
- 创建模式：PRD 物品编号为非数字前缀（`clothes_`/`cloth_`/`glasses_`/`hat_`/`outfit_` 等）时 `creationMode=smallBoxResource`，**禁止生成房间预制件**；只在小箱 `pos` 添加同名空占位节点，运行时由 `NewUIController` 回退 `yifu`（`toolcloth.prefab`）模板生成 `DragCloth`。
- **Feature 开发规则**：交互实现只看 `Level{N}/Script/Features`，规则见 `room-feature-development.md`（Trae：`.trae/rules/room-feature-development.md`；Antigravity：`.agents/AGENTS.md`）。
- 不新建第 5 个派生类；`DragItem{N}`/`NewUIController{N}` 只放无法组件化的一次性逻辑。
- 房间隔离：预制件里不得出现 `Level{M}`（M≠当前房间）的脚本或资源；`PlacementFilterFeature`/`PlacementTargetFilter`、`DrinkFeature`/`WaterCupFeature`、`LightFeature`、`DragEffectFeature`、`HairDyeFeature`、`LipColorFeature`、`HandPaperVisualFeature`、`DumbbellWorkoutFeature`、`ScreenCycleFeature`、`ClickToggleEffectFeature`、`UnwrapFeature`、`ClickSpawnFeature`、`DragVisualFeature`、`AudioItemFeature`、`FrameOpenCloseFeature`、`CabinetFeature`、`RoomClockFeature`、`SleepToggleFeature`、`StoveFeature`、`ElevatorFeature`、`ElevatorRoomFeature` 等必须用本房间 `Assets/Level{N}/Script/Features` 副本。
- 场景里不得内嵌本房间可拖预制件（会造成跨包）；固定家具走 `furnituredata.json`。
- **碰撞体 Layer 硬规则**：所有挂 `Collider2DTool` / `Collider2DTool{N}` 的节点（`collider`、`collider_1..N`、`storage/collider` 等，无论容器还是吸附台面）Layer 必须为 `7`（`ColiiderLayer`），不得为 `5`；根节点、`icon`、`close`、`open` 等 UI 节点保持 Layer `5`。Layer `5` 会被物品 `UGUIDrag.rayCastMask=33`（Layer 0+5）命中，导致落位走 `OnDropColliderAction` 旧逻辑（如拖出后松手仍在原 collider 内时跳过归位/旋转/重新堆叠），引发显示错误。不挂 `Collider2DTool` 的专用交互区按各自规则保留 Layer `5`（`sitroom`/`sleeproom`/`petsleeproom`/`trashroom`/`toiletroom`、`drink`/`receiveWater`/`foodCollider`、`hookup` 挂点等）。

## 3. 物品硬规则

- **triggerType**：默认 `Point` + `triggerRange=(1,1)` + `triggerPos=null` + `dragOffset=(0,60)`；只有食物（`FoodComponent`，另需 1×1 `triggerPos` 子节点与 `dragOffset=(0,50)`）、饮品（`DrinkFeature`/`WaterCupFeature`，根尺寸 `Range`）、书籍/细长物/手持信息（`BookFeature`/`LongItemFeature`/`HandHoldInfoFeature`，`(高,宽)` 对调 `Range`）例外；`triggerRange` 统一按 root 尺寸 × `0.00244` 计算，不要偷懒对普通物品全局写 Range。阶段 5 必须按**最终根节点组件**重算，不能只看阶段 1 基线。
- **可饮用物品**：只有 `drink=true`（`通用_喝`）的物品保留 `drink` 区并挂 `DrinkFeature`；`drinkKind=cup` 才补 `receiveWater` + `WaterCupFeature`。有 `water` 节点＝会消耗（一次性/杯子），无 `water`＝无限饮料；存档位固定为杯子 `statuses[0]` 颜色串 + `statuses[1]` 类型、一次性饮料 `statuses[0]="1"`，新 Feature 不得占用这两位。`drink`/`receiveWater` 的占位几何必须按美术复核，`water` 图形必须人工补。喝完后按角色播表情用 `DrinkFeature.afterDrinkFaces`（生成器不自动配置，按 PRD 手动添加）。
- **`通用_旋转角度03_细长类`**：生成器按 root 宽高自动补 `LongItemFeature` 与 `HandHoldInfoFeature`，且 `UGUIDrag.triggerType` 自动为对调 `(高,宽)` 的 `Range`；`rotationAngle` 正负、镜像/手持位置需按美术复核，禁止只加 Feature 不改 `triggerType`。
- **`通用_旋转角度04_洗护品`**：拖拽旋转角度（`DragEffectFeature.dragRotationZ`）**只能取 `45` 或 `-45`**（按美术倾倒/使用方向选正负），禁止填 `-135` 等其他角度。
- **`特殊_堆叠_盘子`**：生成器自动补 `collider`（Layer 7、BoxCollider2D 覆盖盘面、`Collider2DTool{N}` 的 `colLayer=3`/`isAdsorption=1`/`checkWidth=1`/`stackMutexGroup=plate`）并写 `DragItem.stackMutexGroup=plate`；禁止另外手写一套互斥逻辑。
- **食物**：逻辑只在公共层 `FoodComponent`，预制件按食物结构建 `Raw`/`Cooked`/`additive`/`foodCollider`，根节点 pivot 必须在底边 `(0.5,0)`、根碰撞盒必须是底部薄条 `(w,10)@(0,5)`；禁止把 `Raw` 做成 `pivot=(0.5,0.5)` 的居中根节点，也不要漏 `additive`/`foodCollider`。**同行同时带 `通用_吃` 与 `通用_拆袋`（44_71~74、35_2031）时，食物 `Pack` 结构与 `UnwrapFeature` 并存，不要因 `clickUnwrapItemId` 非空就跳过食物结构。**
- **手持一次性动作**：只有 PRD「拖拽交互效果」明确写了「拖动到模特手持后触发 XX 动作，持续 N 个回合后恢复普通手持」才把 `holdWorkout` 置 `true`；由物品侧 `DumbbellWorkoutFeature` 实现，只动持物手臂、另一只手保持普通动作、默认锁世界角度，禁止改角色预制件或把动画写进 `DragItem{N}`。
- **手持自动打开**：只有 `dragEffect` 含「拖拽到npc手上自动打开」才把 `handOpen` 置 `true`；外观切换走本房间 `HandPaperVisualFeature`（`icon`/`icon_1`/`icon_2` 常驻激活、切 `color.a`），不放在公共层，不写进 `DragItem{N}`。
- **屏幕循环切换**：只有 `click` 含「单击开机/切换屏幕/关机」才把 `screenCycle` 置 `true`；由 `ScreenCycleFeature` + `btn1` + `screens`/`screen0..N` 实现，首态 `screen0` 透明，禁止写进 `DragItem{N}` 或复用 `LightFeature`。
- **单击开关粒子与循环音效**：`click` 含「单击可打开/关闭XX」且粒子列有 `ITEM_xxx` 时，模型填 `clickParticle`/`clickParticleSound`（不要误填 `dragParticle`）；生成器 `EnsureClickEffect` 补 `btn1` + 粒子并挂本房间 `ClickToggleEffectFeature`，状态写入 `statuses[0]`，禁止用 `DragEffectFeature` 实现单击开关，不写进 `DragItem{N}`。
- **物品音响**：`commonRule` 含 `通用_音响` 时由本房间 `AudioItemFeature` + `btn1` + `music` 粒子 + `trackIndicators` 实现，生成器 `EnsureAudio` 自动补结构与 `DragItem` 特殊物品默认开启参数，禁止把切换/播放逻辑写进 `DragItem{N}`；`AudioItemFeature.cs` 需本房间副本。
- **拖拽触发粒子**：只有 `dragEffect` 含「拖拽时，触发粒子效果」类描述时才由模型读 `particle1/2/3` 把 `ITEM_xxx` 填入 `dragParticle`（否则留空；`comb=true` 时生成器默认 `ITEM_Comb`/`object_comb_brush_loop`）；`通用_染发` 行的 `particle1 = NPC_HairColor` 必须跳过并取后续列料流 `ITEM_xxx`；所有粒子查找**优先带 `UIParticle` 的 `UIPrefabs` 版本**，无 UI 版才回退 `Prefabs` 原生版；`DragEffectFeature` 用本房间副本，不写进 `DragItem{N}`。
- **梳子类物品（comb）**：名称含「梳」的物品由模型置 `comb=true`；生成器补 `DragEffectFeature` + `ITEM_Comb` 粒子 + 本房间 `CombFeature`（`effectRoot=ITEM_Comb`、`brushArea=根节点 RectTransform`），拖拽接触头发/宠物区域时临时切换粒子颜色（人形取发色、宠物取毛色、怪物不换色），离开/结束恢复；不改角色数据、不写存档，不要与 `hair-dye` 染发混淆。
- **嘴唇变色（涂口红）**：只有 `dragEffect` 含「拖拽到npc脸上可以涂口红」等描述时才把 `lipColor` 填 `#RRGGBB`（允许读取贴图取颜色面积最宽的颜色）；由本房间 `LipColorFeature` 实现（检测 NPC 的 `Mouth` 碰撞体，调 `ChangeSlotColor(BodyParts.Mouth, lipColor)` + `SaveData()`，悬停播 `object_makeup_brush_1~4` 循环音效，离开/结束拖拽停止），禁止写进 `DragItem{N}` 或引用 Level21 的硬编码逻辑；生成器 `EnsureLipstick` 只读 `lipColor`，缺本房间 Feature 源码时只告警。
- **通用_染发**：`EnsureHairDye` 自动补齐 `DragEffectFeature` 倾倒参数（`dragRotationZ` 遵循 `通用_旋转角度04_洗护品` 约束，**只能取 `45` 或 `-45`**）、料流粒子位置/尺寸、`hairDyeArea`、本房间 `HairDyeFeature` 挂载与 `flowArea`、粒子 `startColor` 染色值及存在 `{编号}_1.png` 时的两态 `DragVisualFeature`；`HairDyeFeature.cs` 源码仍需从 Level44 复制到本房间 `Features` 并改命名空间；染发颜色取料流粒子 `startColor.colorMax`，禁止写进 `DragItem{N}`、禁止跨房间引用；`dragParticle` 禁止填 `NPC_HairColor`。
- **物品白名单放置限制 / 细长物容器**：`EnsurePlacementFilter` 自动给所有生成物品根节点挂本房间 `PlacementFilterFeature`，plan 名单非空时在 `collider`/`collider_1` 挂本房间 `PlacementTargetFilter`；`EnsureLongItemPlacement` 按 `longItemContainer`/`keepLongItemVertical` 在 `collider`/`collider_1` 挂公共层 `LongItemPlacement`；禁止把白名单逻辑写进 `DragItem{N}`；组件必须本房间副本，不放公共层；房间已有旧物品需补齐 `PlacementFilterFeature`。
- **素材变化**：`通用_素材变化01_拖拽` 与 `02_拖拽+放置位置` 由 `EnsureDragVisual` 自动挂本房间 `DragVisualFeature`（A=`{编号}.png`、B=`{编号}_1.png`）；01 拖拽结束恢复 A，有 `IDragVisualRefreshHandler` 时调用 `RefreshVisualAfterDrag()`，不实现 `OnLoadStatus`、不占存档位；02 还需人工补按落点折叠/展开、尺寸同步、折叠不可被堆叠、展开可堆叠、被堆叠或被角色占用后不可拖动（参考 `YogaMatFeature`），不把限制写进 `DragItem{N}`。
- **单击拆袋/生成物品**：`click` 命中拆袋/生成句式时，产出物品的 PRD id **必须由用户指出**；未指出必须询问，禁止猜测。拆袋走本房间 `UnwrapFeature`（生成新物品并删除源包装、不可复原，`clickUnwrapItemId`/`clickUnwrapParticle`）；单击生成走本房间 `ClickSpawnFeature`（源物品保留、可重复生成，`clickSpawnItemId`）。
- **物品灯具**：`light=true` 且 `click` 为打开/关闭灯具时，模型读 `particle1`/`particle2` 填 `lightOnParticle`/`lightOffParticle`；生成器自动把 `btn1/open` 换成 `{编号}_k.png` 中面积最大的亮灯图、把小图建成 `open/flame`、挂燃烧/熄灭粒子并回填 `LightFeature.turnOffParticleRoot`；亮灯图不得沿用旧示例图（如 `25_1.png`）等其他物品图。
- **书籍物品**：生成器按名称含「书」+ 同名贴图自动建结构；`triggerRange` 由生成器按 `(书高, 书宽) × UILossyScale` 写入，人工改尺寸时也必须按比例重算，禁止用 Load Rect Transform 的结果。
- **物品 `direct`**：由模型读 `commonRule`（如 `通用_朝向变化`）和道具说明填写，生成器不再按字符串推断；需要拖拽朝向变化时填 `1`（原图朝右）/`-1`（原图朝左），普通物品 `0`。
- **浮沉（`flotation`）**：`plan_assets.py` 按 PRD「浮沉」列自动写入 `floatState`/`density`（`水面=0.5`、`水中=0.8`、`沉底=2`、`NA`/空为 `0`），按 PRD「程序_特殊规则」是否含 `特殊_脱离水域` 自动写入 `dragInWater`（含=`false`，其余=`true`）；`matchedRules` 对 `水面`/`水中`/`沉底` 行记 `flotation`，生成器 `EnsureFlotation` 在根节点挂公共层 `DragToolFlotage` 并写 `density`/`dragInWater`，`NA`/空不挂组件；`density<1` 浮、`>=1` 沉底，`canSwim` 保持 `false`；禁止按名称猜测浮沉或给 `沉底` 填小于 1 的 density，`dragInWater` 不需要人工处理。

## 4. 家具硬规则

- **家具 `icon` 与根节点 `Image.raycastTarget` 必须为 `true`**（Floor 薄条家具也一样），它承担家具的拖拽/点击命中；不要为了「不挡物品」而关掉，物品选中由层级与独立按钮节点处理。
- **垃圾桶**：默认只建常开的投放区（`BoxCollider2D isTrigger=1`、不加 `Collider2DTool`），不加开合组件；节点名由 plan 的 `specialArea` 决定（生成计划时按道具名称判断 `trashroom`/`toiletroom`），PRD 明确要求开盖才能扔时，才加 `cabinet/door1` + `btn1/btn2` + `FrameOpenCloseFeature` + `TrashCanFeature` 并把投放区改默认 inactive。
- **柜门/抽屉开合**：触发判断只由模型读 PRD「单击交互效果」完成（出现「单击可打开/关闭柜门」「单击可打开/关闭抽屉」才加），结果写进 plan 的 `openClose`/`openCloseCount`；生成器不做文本推断，只按字段建节点与组件。只读模式不得直接加节点。收納 collider 固定 `isContainer=1` + `isPutIn=1`。
- **灯光**：Notes 含 `常规光/弱光/强光 + 数值` 时 `isLight=1`，`brightness` 按档位 2.5→1 / 5→2 / 7.5→3；`lighting` **由模型在计划阶段判断并填 plan 的 `lighting` 字段（禁止在生成器或脚本里用关键词文本推断）**：只有「固定家具」且 PRD 名称/单击交互效果/程序Notes 明确写了「初始打开」「【开箱前打开】」「默认打开/默认开启」等初始点亮描述时才填 `true`，其余（所有非固定家具、手持灯具、【开箱后默认打开】、普通灯具）一律 `false`；【开箱后默认打开】通过箱体 `FurnitureBoxFeature.initiallyLitFurnitureIds` 在出箱后点亮，预制件必须保持默认关闭（`open` 隐藏、`isLighting=0`、`statuses=[]`），不得靠默认 `open` 激活，否则出箱亮灯图会因挂有灯光材质而偏暗；箱体列表需人工填写并替换残留的别房间 ID。只在名称/美术里提到「暖光灯」而无强度的，不当作灯光强度处理。全房灯亮灯图默认取 `{编号}_1`，用户/美术指定了别的亮灯图时在 plan 填 `lightArtName`（如 `1021_2`、变体 `1021_3`）；同编号美术变体（`{房间}_{编号}_1`）单独补一行计划并用 `artName`/`lightArtName` 区分正常图与亮灯图。
- **`btnFlip`**：`flip=Y` 时生成器自动建在 `icon` 下且默认 `active=false`，必须回填 `DragFurniture.btnFlip`，不挂 `ClickButton`；`flip=N` 清理已有的 `btnFlip`。
- **可坐家具**：`sitType` 由模型按名称填 `stool`/`toilet`/`sofa`（手持小凳子留空），生成器只读该字段补 `sitroom`；`sitroom` 只挂 `BoxCollider2D + SitRoomProfile`，不挂 `Collider2DTool`。
- **挂钟按当前时间显示（clock）**：名称/说明命中钟表类时 `matchedRules` 记 `clock` 且 plan 填 `clock=true`，并按贴图实测填写 `clockDialOffset`/`clockHourPivot`/`clockMinutePivot`/`clockHourAngleOffset`/`clockMinuteAngleOffset`（贴图朝上 0、朝右 90；44_143 时针朝右 90、分针朝上 0）；生成器 `EnsureClock` 自动在 `icon` 下补 `hour`/`minute`（`raycastTarget=0`、贴图取 `{编号}_1`/`{编号}_2`）并挂本房间 `RoomClockFeature` 回填字段；人工确认 `RoomClockFeature.cs` 副本存在（否则生成器告警跳过挂载）与几何实测；侧栏预览固定 12 点，不占存档位、无按钮/音效。
- **正面床睡眠/清醒切换（bed-sleep）**：PRD 含切换睡眠-清醒/被子掀开拖入即清醒等描述时 `matchedRules` 记 `bed-sleep` 且 plan 填 `bedSleepers`（人形睡眠区数量，>0）与 `bedPets`（布尔，默认 true；可配 `bedOpenOffset`/`bedClosedOffset`）；生成器 `EnsureBedSleep` 自动补 `sleeproom`/`sleeproom_N`（根节点直接子节点、Layer 5、`SleepRoomProfile`、`RectMask2D`）、`petsleeproom`（`bedPets=true` 时：Layer 5、`BoxCollider2D isTrigger=1`、`PetSleepRoomProfile`）、`icon_1`/`icon_2` 被子外观（`{编号}_2` 掀开 / `{编号}_1` 盖好，默认盖好）与透明按钮 `openBtn`，挂本房间 `SleepToggleFeature` 回填字段且 **`statusIndex=2`（禁止用 `statuses[0]`）**；人工确认 `SleepToggleFeature.cs` 副本存在并复核比例占位的几何/贴图；`sleepRooms` 同时包含人形 `sleeproom*` 与宠物 `petsleeproom`（`bedPets=false` 则只切人形），人形与宠物都参与切换（人形清醒保持 `state="sleep"` 仅清睡脸/睡眠特效；宠物睡眠=28sleep(70)+打呼、清醒=25idle(67) 且 `state` 置空）；`RectMask2D` 直接挂睡眠区节点（不改存档路径），由 `SleepToggleFeature` 把 padding 设为 `(-宽, 0, -宽, -高)`，底部按该睡眠区自身下沿裁切、左右/顶部扩出。
- **灶台/烤箱烹饪（stove）**：家具具备灶台/烤箱加热烹饪食物功能时 `matchedRules` 记 `stove`；本房间需有 `StoveFeature.cs` 副本（挂家具根节点、无跨房间引用）、`DragItem{N}` 重写 `CheckIsCooking()`、`ClickEvent{N}.IsSkipEvent()` 放行 `StoveFeature`，`statusIndex`（默认 3，对应 `statuses[2]`）需与同家具其他开关错开；若房间存在 `DrinkFeature`，可按 Level43 补充饮品加热联动。
- **电梯门与跨层乘梯（elevator）**：电梯门/电梯按钮行 `matchedRules` 记 `elevator`（拆成两行时按钮合并进电梯预制件 `floorButtons`，不另建按钮空壳预制件）；本房间需有 `ElevatorFeature.cs` 与 `ElevatorRoomFeature.cs` 副本（无跨房间引用）；预制件根节点挂 `ElevatorFeature` + `DoorField`（`openRect=icon`、`closeRect=doorButton`），`mask` 排在 `doorButton` 和 `icon_1` 之前，承载节点路径固定 `mask/floor`（Layer 7，常驻启用），`doorButton` 自身 `Image.raycastTarget=0`、左右门扇用 `Filled` 横向自裁剪并在开门态关 `raycastTarget`、两侧 `leftEdge`/`rightEdge` 常驻 `raycastTarget=1`、`blockmask` Layer 7 随关门激活，门状态走独立 SQLite `doorStateKey`（不占 `statuses[0]`，可与顶灯 `LightFeature` 并存）；每层场景 `GameUI` 挂 `ElevatorRoomFeature`（`[DefaultExecutionOrder(-1000)]`，配同一套 `defaultElevators` 并与 `Level{N}_furnituredata.json` 一致）；`NewUIController{N}` 重写 `MoveLiftItem` 调 `MovePassengers` 并编排 `FocusArrivalElevator` + `OpenOnArrival` 到站开门与延后开箱引导。

## 5. 复检与联调（写操作后）

1. 重跑阶段 1 的 `plan_assets.py`，确认「缺少预制件」清零或全部有解释。
2. 重跑 `audit_check.py`，所有 FAIL 清零或说明。
3. 进 Play Mode，用 `Tools/房间测试/按 PRD 编号生成` 逐个生成、拖拽、存读档；必要时用它的清除按钮重置存档。
4. 确认没有跨房间引用：预制件里不应出现 `Level{M}`（M≠当前房间）的脚本或资源，命中就用同房间等价物替换。
5. 确认场景里没有内嵌本房间预制件（会造成跨包），固定家具走 `furnituredata.json`。
6. 核对 `manual-followup.md` 中命中功能的人工项均已写入交付说明。

## 6. 交付物

- 默认只读交付：`plan.json`（含 `matchedRules`、每行判定与问题）+ 缺失/待补清单，不动任何资产。
- 明确要求写操作时才追加：新增预制件清单（生成器 Console 输出）、被删除/覆盖的文件清单、`audit_check.py` 报告、人工待补清单。
