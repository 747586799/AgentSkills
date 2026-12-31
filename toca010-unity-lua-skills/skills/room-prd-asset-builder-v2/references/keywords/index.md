# 阶段 2/3：关键词索引（强制入口）

**用法**：对 `plan.json` 每一行，**全量扫描**下列来源列，收集所有命中的关键词（不要命中第一个就停），逐条打开对应规则卡，按卡里的产物清单与组合规则合并后，再填写 plan 字段/补组件，最后把命中的规则 id 写入该行 `matchedRules`。

## 扫描来源列

| 来源 | 说明 |
|---|---|
| `commonRule` | PRD「程序_通用规则」原文，精确词匹配（如 `通用_收纳_敞口`、`通用_喝`） |
| `specialRule` | PRD「程序_特殊规则」原文（如 `特殊_堆叠_盘子`、`特殊_垃圾桶/马桶`） |
| `click` | PRD「单击交互效果」原文，自然语言句式匹配（如「单击可打开/关闭柜门」） |
| `dragEffect` | PRD「拖拽交互效果」原文（如「拖拽时，触发粒子效果」「拖拽到npc手上自动打开」） |
| `npcAnim` | PRD「人类/怪物NPC 交互动画」原文（可触发手持动作等） |
| `notes`（读取 `/tmp/prd<房间>.json` 的 PRD「程序Notes」原文；plan 中保留 `lightNote`） | 灯光描述、接受方限定说明（如「只能收纳96-牙刷」）等 |
| `name` | 道具名称，用于名称约定类规则（含「书」、可坐家具、马桶/垃圾桶等） |
| `flip` | 装修模式下能否翻转=Y |
| `floatState`（PRD「浮沉」列） | `NA` / `水面` / `水中` / `沉底`；`水面`/`水中`/`沉底` 命中 `flotation`，由生成器挂 `DragToolFlotage` 并写 `density` |
| `particle1` / `particle2` / `particle3` | 粒子列，是功能参数来源（仅当对应动作关键词命中时才提取 `ITEM_xxx`） |
| `sound1` / `sound2`（及可选 `sound3` / `sound4` / `interactSound`） | 音效列，是功能参数来源：除基础 `pickSound`/`dropSound` 外，只要对应 Feature 命中且 PRD 上写了音效（含 `click`/`dragEffect`/`notes` 中的音效描述），必须把音效配到该 Feature 的音效字段，不得遗漏或仅留无关默认音 |
| PRD 编号 | 非数字前缀资源名（`clothes_`/`cloth_`/`glasses_` 等）→ `creationMode=smallBoxResource` |
| `artNote` | `artNote=复用` 且房间无 `{编号}.png` → 填 `artName` |

> 关键词判断由模型完成，生成器与脚本**不做文本关键词推断**。同义句式（如「单击打开柜门」「点击开关柜门」）按各规则卡「触发条件」判断；拿不准时按需要向用户确认。

## 索引表

| 规则 id | 关键词 / 句式 | 来源列 | 附加条件 | 规则卡 | 主要产物 |
|---|---|---|---|---|---|
| `storage-stack` | `通用_收纳_敞口`、`通用_收纳_封口`、`通用_堆叠`、`通用_收纳` | commonRule | 无 | [storage-stack.md](storage-stack.md) | 容器/台面 `collider`/`collider_1`、`Collider2DTool{N}`、`isContainer`/`isAdsorption`、`size` |
| `drink` | `通用_喝`；`特殊_液体混合`；`特殊_雪顶/纹理液体` | commonRule / specialRule | `kind=item` | [drink.md](drink.md) | `drink`/`water`/`receiveWater`/`icon`、`DrinkFeature`、`WaterCupFeature`、`drinkKind`/`drinkType`/`drinkColor`、`snowTopLiquid`、`afterDrinkFaces`（人工） |
| `food` | `通用_吃`、`通用_食物堆叠`、`通用_拆袋`（食物包装行）、`通用_切` | commonRule | `kind=item` | [food.md](food.md) | `FoodComponent`、`Raw`/`Cooked`/`Pack`/`RawPiece`/`CookedPiece`/`additive`/`foodCollider`、根底边 pivot、底部薄条碰撞盒、`triggerType=Range` |
| `kitchen-knife` | `特殊_食物切碎`、`特殊_切`、`特殊_切割`、`特殊_刀具`、拖拽切开食物（菜刀/水果刀等） | specialRule / commonRule / dragEffect / name | `kind=item` | [kitchen-knife.md](kitchen-knife.md) | 本房间 `KitchenKnifeFeature`（挂根节点，可选 `blade` 刀刃区域）；配套食物端 `RawPiece`/`CookedPiece`（人工挂载配置） |
| `stove` | 灶台、燃气灶、电磁炉、烤箱、加热/烹饪食物 | name / click / dragEffect / notes | `kind=furniture` | [stove.md](stove.md) | 本房间 `StoveFeature`、`DragItem{N}.CheckIsCooking()`、`ClickEvent{N}.IsSkipEvent()`、`ovenDoor`/`ovenStorage`/`hobSurface`/`burnerButton`/`flames`/`burnerKnobs`/`ovenAudio`（人工挂载配置） |
| `elevator` | 电梯、电梯门、电梯按钮、开关电梯门、点击楼层按钮传送/切层、「见系统文档电梯部分」 | name / click / dragEffect / notes | `kind=furniture` | [elevator.md](elevator.md) | 本房间 `ElevatorFeature` + `DoorField`（`mask/floor`、`doorButton` 左右 `Filled` 滑动门 + `leftEdge`/`rightEdge` + `blockmask`、`floorButtons`）、各层场景 `GameUI` 挂 `ElevatorRoomFeature`、`NewUIController{N}` 跨层搬运与到站开门（人工挂载配置，参考 `35_3062`） |
| `unwrap` | click 含「单击可拆袋掉落袋中物品（新物品生成），无法复原」类描述 | click | `kind=item` | [unwrap.md](unwrap.md) | `btn1`、`UnwrapFeature`、`clickUnwrapItemId`/`clickUnwrapParticle`（产出 id 必须先问用户） |
| `click-spawn` | click 含「单击生成XX」「单击可生成新物品【XX】」类描述 | click | `kind=item` | [click-spawn.md](click-spawn.md) | `btn1`、`ClickSpawnFeature`、`clickSpawnItemId`（必须先问用户） |
| `screen-cycle` | click 含「单击开机/切换屏幕/关机」 | click | `kind=item`（电视等家具参考同结构） | [screen-cycle.md](screen-cycle.md) | `btn1`、`screens`/`screen0..N`、`ScreenCycleFeature`、`screenCycle=true` |
| `click-toggle-effect` | click 含「单击可打开/关闭XX」等开关描述且粒子列有 `ITEM_xxx` | click + particle1..3 | 非柜门/抽屉/灯具开合 | [click-toggle-effect.md](click-toggle-effect.md) | `btn1`、粒子子节点、`ClickToggleEffectFeature`、`clickParticle`/`clickParticleSound` |
| `cabinet-open-close` | click 含「单击可打开/关闭柜门」「单击可打开/关闭抽屉」及同义表述 | click | `kind=furniture` | [cabinet-open-close.md](cabinet-open-close.md) | `cabinet`/`doorN`/`drawerN`、`storage/collider`、`frames`、`btnOpen`/`btnClose`、`FrameOpenCloseFeature` ×N、`CabinetFeature`、`openClose`/`openCloseCount` |
| `lamp` | notes 灯光描述（常规光/弱光/强光+数值）；click 含打开/关闭灯具（含手持灯具、蜡烛）；`【开箱后默认打开】`/「初始打开」等 | notes / click / name | `light=true` | [lamp.md](lamp.md) | `LightFeature`、`btn1`/`open`/`flame`、亮灯图、燃烧/熄灭粒子、`brightness`/`lighting`/`initiallyLitAfterUnbox`/`lightOnParticle`/`lightOffParticle` |
| `drag-effect` | dragEffect 含「拖拽时，触发粒子效果」类描述；或 commonRule 含 `旋转角度01_调料品`/`旋转角度01_调味料` | dragEffect + particle1..3 / commonRule | 非染发组合时单独命中 | [drag-effect.md](drag-effect.md) | 粒子子节点（按需）、`DragEffectFeature`、`dragParticle`/`dragParticleSound`、`dragRotationZ`/`rotationDuration`（由模型按「显式规则优先 → 染发用洗护品 → 调料品用 150°/0.1s」传入） |
| `flip-rotation` | `通用_朝向变化` 且有粒子效果（或拖动时有粒子效果） | commonRule + dragEffect / click / particle1..3 | `kind=item`，由大模型判断后填写 `plan.flipRotation` | [flip-rotation.md](flip-rotation.md) | 特效子节点挂本房间 `FlipRotationFeature`、`watchNode=根节点`、`flipRotation`/`flipRotationPositiveZ`/`flipRotationNegativeZ` |
| `comb` | 名称含「梳」的梳子类物品（梳子/木梳/发梳/气垫梳/梳篦等） | name | `kind=item` | [comb.md](comb.md) | `comb=true`、`DragEffectFeature` + `ITEM_Comb` 粒子、本房间 `CombFeature`（拖拽接触头发/宠物区域时切换粒子颜色，离开恢复）、`dragParticle`/`dragParticleSound` 默认值 |
| `hand-open` | dragEffect 含「拖拽到npc手上自动打开」 | dragEffect | `kind=item` | [hand-open.md](hand-open.md) | `icon_1`/`icon_2`、`HandPaperVisualFeature`、`handOpen=true` |
| `item-open-close` | click 含「展开/合上」「单击展开/合上」「打开/关闭」（非书/灯/屏幕/拆袋/雨伞） | click | `kind=item` | [item-open-close.md](item-open-close.md) | `btn1`/`close`/`open`、本房间 `OpenCloseFeature` + 可选 `OpenCloseResizeFeature`、`itemOpenClose=true` |
| `umbrella` | name 含「雨伞」或交互说明含「拖动到模特手上自动打开，从模特手上拖走自动折叠」 | name / npcAnim | `kind=item` | [umbrella.md](umbrella.md) | `btn1`/`close`/`open`（`-90°`）、`LongItemFeature`、`HandHoldInfoFeature`、本房间 `OpenCloseFeature` + `UmbrellaFeature`、`umbrella=true` |
| `hold-workout` | dragEffect/npcAnim 含「拖动到模特手持后触发 XX 动作，持续 N 个回合后恢复普通手持」 | dragEffect / npcAnim | `kind=item` | [hold-workout.md](hold-workout.md) | `DumbbellWorkoutFeature`、`holdWorkout`/`workoutAnimIndex`/`workoutPlayCount`/`keepWorldRotation` |
| `lip-color` | dragEffect 含「拖拽到npc脸上可以涂口红」等嘴唇变色描述 | dragEffect | `kind=item` | [lip-color.md](lip-color.md) | `LipColorFeature`、`lipColor`、`DragItem.canDrink=0` |
| `hair-dye` | `通用_染发`（常同时有 `通用_旋转角度04_洗护品`） | commonRule + dragEffect + particle1..3 | `kind=item` | [hair-dye.md](hair-dye.md) | `DragEffectFeature`（倾倒）、料流粒子几何、`hairDyeArea`、`HairDyeFeature`、粒子染色、两态 `DragVisualFeature`、`dragParticle`/`hairDyeColor` |
| `audio` | `通用_音响` | commonRule | `kind=item`（特殊物品） | [audio.md](audio.md) | `AudioItemFeature`、`btn1`、`music` 粒子、`trackIndicators`、`DragItem` 特殊物品参数、`itemdata.json` 初始摆放（人工） |
| `long-item` | `通用_旋转角度03_细长类` | commonRule | `kind=item` | [long-item.md](long-item.md) | `LongItemFeature` + `HandHoldInfoFeature`、`triggerType=Range` 对调 |
| `drag-visual` | `通用_素材变化01_拖拽`、`通用_素材变化02_拖拽+放置位置` | commonRule | `kind=item` | [drag-visual.md](drag-visual.md) | `DragVisualFeature`、A/B 贴图；02 另需人工补落点折叠/堆叠/锁定房间 Feature |
| `trash-toilet` | `特殊_垃圾桶/马桶` + 名称含「马桶」/其它 | specialRule + name | 生成计划时按名称填 `specialArea` | [trash-toilet.md](trash-toilet.md) | `trashroom`/`toiletroom` 投放区、`specialArea`；开合变体按需人工 |
| `plate-stack` | `特殊_堆叠_盘子` | specialRule | `kind=item` | [plate-stack.md](plate-stack.md) | `collider` 叠放基准条、`Collider2DTool{N}`、`DragItem.stackMutexGroup=plate` |
| `book` | 名称含「书」且 `kind=item` 且有同名贴图 | name | `kind=item` | [book.md](book.md) | `close`/`open`、`collider`/`size`、`BookFeature`、`triggerRange` 对调 |
| `sitroom` | 可坐家具：凳/椅/长凳/坐墩/沙发/马桶 | name | `kind=furniture`，生成计划时填 `sitType` | [sitroom.md](sitroom.md) | `sitroom` + `SitRoomProfile`、`sitType` |
| `clock` | 名称/说明含「挂钟」「时钟」「钟表」「座钟」「闹钟」等，或要求按当前时间显示指针 | name / notes | `kind=furniture`（物品钟表参考同结构） | [clock.md](clock.md) | `clock=true` + `clockDialOffset`/`clockHourPivot`/`clockMinutePivot`/朝向补偿；生成器 `EnsureClock` 自动补 `icon/hour`/`icon/minute` 与本房间 `RoomClockFeature`、侧栏预览固定 12 点 |
| `bed-sleep` | PRD 含「切换睡眠-清醒状态」「被子也会发生状态变化」「被子掀开时拖 npc 到床上是清醒状态」等 | click / dragEffect / notes / name | `kind=furniture`（正面床，人形 NPC 与宠物） | [bed-sleep.md](bed-sleep.md) | `bedSleepers`/`bedPets`（+可选 `bedOpenOffset`/`bedClosedOffset`）；生成器 `EnsureBedSleep` 自动补 `sleeproom`/`sleeproom_N`、`petsleeproom`、被子外观、`openBtn` 与本房间 `SleepToggleFeature`、`statusIndex=2`（避开 `statuses[0]`） |
| `placement-filter` | notes「只能收纳96-牙刷」「仅可放杂志和报纸」等接收方限定；容器需细长物收纳/保持竖直 | notes / 容器用途 | 无 | [placement-filter.md](placement-filter.md) | `PlacementTargetFilter`、`PlacementFilterFeature`、`LongItemPlacement`、`placementAllowedNames`/`placementExcludedNames`/`longItemContainer`/`keepLongItemVertical` |
| `multi-item-hook` | notes 含「可挂：……」列出多个物品编号，或家具带多个挂钩允许多种物品任意挂载 | notes / 美术挂钩 | `kind=furniture` + 对应物品 | [multi-item-hook.md](multi-item-hook.md) | `hook_1..N` + `PlacementTargetFilter`（+按需 `LongItemPlacement`）；物品端 `HangableItemFeature`（+毛巾类 `TowelFoldFeature`） |
| `btn-flip` | `flip=Y` | flip | `kind=furniture` | [btn-flip.md](btn-flip.md) | `icon/btnFlip`（默认隐藏）、`ButtonScale`、`NightLight`、`DragFurniture.btnFlip` |
| `flotation` | PRD「浮沉」= `水面` / `水中` / `沉底`（`NA`/空不命中） | PRD 浮沉（plan `floatState`） | 所有预制件 | [flotation.md](flotation.md) | 根节点 `DragToolFlotage`、`density`（水面 0.5 / 水中 0.8 / 沉底 2）、`dragInWater`（`特殊_脱离水域` 时 false，其余 true）、`floatState`/`density`/`dragInWater` |
| `smallbox-resource` | PRD 物品编号为非数字前缀资源名（`clothes_`/`cloth_`/`glass_`/`glasses_`/`hat_`/`outfit_` 等） | PRD 编号 | `kind=item` | [smallbox-resource.md](smallbox-resource.md) | `creationMode=smallBoxResource`、不建预制件、小箱 `pos` 同名空占位节点 |
| `base-direct` | `通用_朝向变化` 或说明要求拖拽朝向变化 | commonRule / name 说明 | `kind=item` | [../base/item-base.md](../base/item-base.md) 的 `direct` 节 | `direct=1/-1` |
| `base-art-reuse` | `artNote=复用` 且无 `{编号}.png` | artNote | 无 | [../base/item-base.md](../base/item-base.md) 的 `artName` 节 | `artName`、`ApplyArt` 复用贴图 |

## 多对多与组合处理规则

1. **一个关键词可能拉起多张卡或多个产物**：例如 `通用_喝 + 特殊_液体混合` 命中 `drink` 卡内两个分支；`单击拆袋` + `通用_吃` 同时命中 `unwrap` 与 `food`；`通用_染发` 常同时命中 `hair-dye` + `drag-effect` + `drag-visual`（卡内有组合说明）。全部应用，不得只做其中一个。
2. **一个结构只在主卡写细节**：`特殊_液体混合`、`特殊_雪顶/纹理液体` 的细节在 `drink.md` 内对应小节；`通用_拆袋` 的食物形态在 `food.md`「拆袋包装」节；`click` 的柜门/抽屉在 `cabinet-open-close.md`。
3. **先收集全部命中，再合并产物**：按索引自上而下扫描完整行，收集 id 列表 → 逐卡读取产物 → 按各卡「组合与冲突」小节求并集/优先级 → 一次性回填 plan 与赋值字段 → 把规则 id 写入 `matchedRules`。
4. **优先级**：`isContainer=1` 优先于 `isAdsorption`（容器）；物品（`kind=item`）同时存在 `通用_堆叠` 与 `特殊_堆叠_盘子`（无 `通用_收纳`）时，`plate-stack` 覆盖 `storage-stack`（`plan.stack=false`，不建 `collider_1`，参考 `44_167`）；`通用_染发` 的 `DragEffectFeature` 参数按染发卡覆盖普通拖拽粒子卡；`素材变化01` 与 `02` 的差异按 `drag-visual.md`；柜门/抽屉开合与普通 `click-toggle-effect` 互斥（柜门/抽屉优先）。
5. **缺参先问用户**：拆袋/单击生成的产出物品 PRD id 必须由用户明确给出，未给出时用 `AskUserQuestion`/对话询问，不得猜测或留空直接生成。
6. **每个命中规则都要有落点**：要么体现为 plan 字段，要么体现为节点/组件，要么进入人工待补清单；不允许“索引命中但什么都不做”。
