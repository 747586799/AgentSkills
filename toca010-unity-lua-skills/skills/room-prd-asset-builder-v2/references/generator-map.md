# 规则卡 ↔ 生成器方法对照（改一边必须同步另一边）

> 硬规则：本表任一侧行为变化（skill 描述 / `Assets/Editor/RoomPrdPrefabGenerator.cs` / `scripts/plan_assets.py` / `scripts/audit_check.py`），同一轮必须同步另一侧并编译/验证；只改一边视为未完成。

| 规则卡 / 文件 | 对应生成器/脚本实现 |
|---|---|
| `keywords/storage-stack.md`（`collider` 自动部分：防御性清理 collider/hookup、`stack` 建 `collider_1`（物品含 `特殊_堆叠_盘子` 时跳过）、物品收纳规则建 `collider` 容器、`isContainer`） | `RoomPrdPrefabGenerator.ApplyFurnitureStructure` |
| `keywords/drink.md`（drink 裁剪、`drink`/`receiveWater`、`DrinkFeature`/`WaterCupFeature` 与液体配置；`afterDrinkFaces` 人工） | `EnsureDrink` + `EnsureCupStructure`（只读 `drink`/`drinkKind`/`drinkType`/`drinkColor`）；`afterDrinkFaces` 不自动写入 |
| `keywords/food.md`（`FoodComponent`、`Raw`/`Cooked`/`Pack`/`additive`/`foodCollider`、根底边 pivot 与底部薄条碰撞盒） | `EnsureFood`（读 `commonRule` 与 `clickUnwrapItemId`，在 `ApplyDragTrigger` 之前执行） |
| `keywords/kitchen-knife.md`（刀具切割食物，`KitchenKnifeFeature` + 可选 `blade` 区域） | 人工挂载/配置（当前生成器未自动生成；参考 `Level46` `KitchenKnifeFeature.cs` 与 `Level43` `43_119`） |
| `keywords/stove.md`（灶台/烤箱加热烹饪，`StoveFeature` + `CheckIsCooking`） | 人工挂载/配置（当前生成器未自动生成；参考 `Level43` `43_86` 与 `Level46` `StoveFeature.cs`） |
| `keywords/elevator.md`（电梯门滑动开关、阻挡同步与跨层乘梯，`ElevatorFeature` + `ElevatorRoomFeature`） | 人工挂载/配置（当前生成器未自动生成；参考 `Level35` `35_3062`、`ElevatorFeature.cs`、`ElevatorRoomFeature.cs`、`NewUIController35.cs`） |
| `keywords/unwrap.md`（单击拆袋生成新物品，不可复原，`UnwrapFeature`） | `EnsureClickUnwrap`（读 `clickUnwrapItemId`/`clickUnwrapParticle`，补 `btn1`，挂 `UnwrapFeature`；缺产出 id 只告警） |
| `keywords/click-spawn.md`（单击生成物品，`ClickSpawnFeature`） | `EnsureClickSpawn`（读 `clickSpawnItemId`，补 `btn1`，挂 `ClickSpawnFeature`；缺产出 id 只告警） |
| `keywords/screen-cycle.md`（屏幕循环切换） | `EnsureScreenCycle`（读 `screenCycle`；补 `btn1` + `screens`/`screen0..N`，挂 `ScreenCycleFeature` 并回填） |
| `keywords/click-toggle-effect.md`（单击开关粒子与循环音效） | `EnsureClickEffect`（读 `clickParticle`/`clickParticleSound`，补 `btn1` 与粒子，挂 `ClickToggleEffectFeature`） |
| `keywords/cabinet-open-close.md`（`FrameOpenCloseFeature` ×N + `CabinetFeature`） | `EnsureCabinetOpenClose`（只读 `openClose`/`openCloseCount`，不按 PRD 文本推断） |
| `keywords/lamp.md` 家具灯（`LightFeature`/`btn1`/`open`、`lightArtName` 亮灯图覆盖与 `open` 尺寸） | `EnsureLamp`（+ `StripLampStructure`；读 `lightArtName`，为空回退 `{编号}_1`；同步默认关闭、`isLighting`、清空 `statuses`） |
| `keywords/lamp.md` 大箱出箱默认点亮（`initiallyLitAfterUnbox` → 箱体 `initiallyLitFurnitureIds`） | `UpdateBigBoxInitiallyLitFurniture`（读 `plan.boxes.big`/行 `box` 与 `initiallyLitAfterUnbox`，清理别房间 ID 并增删本房间家具名） |
| `keywords/lamp.md` 手持物品灯具（从零补齐 `btn1`/`open`、亮灯图替换、`flame`、燃烧/熄灭粒子、`turnOffParticleRoot`） | `EnsureLamp` → `EnsureItemLamp`（读 `lightOnParticle`/`lightOffParticle`，按 `{编号}_k.png` 挑选亮灯图与小图火焰） |
| `keywords/drag-effect.md`（拖拽触发粒子 / 调料品旋转） | `EnsureDragEffect`（读 `dragParticle`/`dragParticleSound`/`commonRule`：实例化公共粒子并挂 `DragEffectFeature`；`旋转角度01_调料品` 默认 `icon / 150 / 0.1`（逆时针 150°，0.1s，可无粒子）；`通用_旋转角度04_洗护品` 默认 `icon / -45 / 0.2`；`comb=true` 时默认 `ITEM_Comb`/`object_comb_brush_loop`） |
| `keywords/flip-rotation.md`（朝向变化特效旋转） | `EnsureFlipRotation`（仅读 `flipRotation`/`flipRotationPositiveZ`/`flipRotationNegativeZ`，不做文本推断；在特效子节点挂本房间 `FlipRotationFeature`，`watchNode=根节点`） |
| `keywords/comb.md`（梳子类物品：接触头发/宠物切换粒子颜色） | `EnsureComb`（读 `comb=true`，在 `ITEM_Comb` 粒子节点上挂本房间 `CombFeature`，回填 `effectRoot` 与 `brushArea=根节点 RectTransform`） |
| `keywords/hand-open.md`（手持自动打开） | `EnsureHandOpen`（读 `handOpen`；补 `icon_1`/`icon_2`，挂 `HandPaperVisualFeature` 并回填） |
| `keywords/item-open-close.md`（通用物品开合 / 展开-合上） | `EnsureItemOpenClose`（读 `itemOpenClose`/`itemOpenArtName`/`itemOpenSound`/`itemCloseSound`/`itemOpenCloseResize`；补 `btn1`/`close`/`open`，挂本房间 `OpenCloseFeature` 及可选 `OpenCloseResizeFeature`） |
| `keywords/umbrella.md`（雨伞：开合尺寸 + 细长物手持 + 手持自动开合） | `EnsureUmbrella`（读 `umbrella`/`umbrellaOpenArtName`/`umbrellaAutoToggleOnHand`/`umbrellaOpenSound`/`umbrellaCloseSound`；补 `btn1`/`close`/`open`，挂 `LongItemFeature`/`HandHoldInfoFeature` 及本房间 `OpenCloseFeature`/`UmbrellaFeature`） |
| `keywords/hold-workout.md`（手持后播放一次性动作） | `EnsureHoldWorkout`（`holdWorkout=true` 时挂本房间 `DumbbellWorkoutFeature`，回填动作参数；缺 Feature 只告警） |
| `keywords/lip-color.md`（嘴唇变色 / 涂口红） | `EnsureLipstick`（读 `lipColor`，挂本房间 `LipColorFeature` 并回填，清 `DragItem.canDrink`；缺 Feature 只告警）+ `ApplyArt`（按 `artName` 复用贴图） |
| `keywords/hair-dye.md`（染发、料流粒子/`hairDyeArea`/染色/两态 `DragVisualFeature`） | `EnsureHairDye`（读 `commonRule` 含 `通用_染发`、`dragParticle`/`dragParticleSound`/`hairDyeColor`；缺本房间 `HairDyeFeature` 只告警） |
| `keywords/audio.md`（`通用_音响`） | `EnsureAudio`（读 `audio`/`audioParticles`/`audioSounds`/`audioSwitchSound`；补/回填 `outline`/`btn1`/`music`/`trackIndicators`/`AudioItemFeature`，写 `DragItem` 特殊物品参数；`plan_assets.py` 自动识别 `audio` 并提取 `audioParticles`/`audioSounds`） |
| `keywords/long-item.md`（`LongItemFeature` + `HandHoldInfoFeature`，按 root 宽高判横/纵向） | `EnsureLongItem`（在 `ApplyDragTrigger` 之前补组件，随后 triggerType 自动为对调 Range） |
| `keywords/plate-stack.md`（`collider` 叠放区、`stackMutexGroup=plate`） | `EnsurePlateStack`（读 `specialRule`，按 root 尺寸生成 collider/Box/`Collider2DTool{房间}` 并写 `DragItem` 互斥组） |
| `keywords/book.md`（书籍结构） | `EnsureBook`（名称含「书」+ 同名贴图，按 35_3108 比例重建） |
| `keywords/sitroom.md`（`sitroom`） | `EnsureSitRoom`（只读 `sitType`，不按名称推断） |
| `keywords/clock.md`（挂钟按当前时间显示、`icon/hour`/`icon/minute`、`RoomClockFeature`） | `EnsureClock`（读 `clock`/`clockDialOffset`/`clockHourPivot`/`clockMinutePivot`/`clockHourAngleOffset`/`clockMinuteAngleOffset`，补 `hour`/`minute` 节点并挂本房间 `RoomClockFeature`；缺 Feature 副本只告警） |
| `keywords/bed-sleep.md`（正面床被子开合 + 睡眠/清醒切换、`sleeproom`、`petsleeproom`、`SleepToggleFeature`） | `EnsureBedSleep`（读 `bedSleepers`/`bedPets`/`bedOpenOffset`/`bedClosedOffset`，补 `sleeproom*`/`petsleeproom`/`icon_1`/`icon_2`/`openBtn` 并挂本房间 `SleepToggleFeature`；缺 Feature 副本只告警） |
| `keywords/trash-toilet.md`（`trashroom`/`toiletroom`） | `EnsureSpecialAreas`（只读 `specialArea`，不按名称推断） |
| `keywords/placement-filter.md`（白名单与细长物容器） | `EnsurePlacementFilter`（所有生成物品挂 `PlacementFilterFeature`；读 `placementAllowedNames`/`placementExcludedNames` 挂 `PlacementTargetFilter`）+ `EnsureLongItemPlacement`（读 `longItemContainer`/`keepLongItemVertical` 挂 `LongItemPlacement`） |
| `keywords/drag-visual.md`（`通用_素材变化01/02`） | `EnsureDragVisual`（读 `commonRule`，自动挂本房间 `DragVisualFeature` 并回填 A/B 贴图；02 其余落点折叠/堆叠/锁定需人工补房间 Feature 参考 `YogaMatFeature`） |
| `keywords/btn-flip.md`（`btnFlip`） | `EnsureBtnFlip` |
| `keywords/flotation.md`（PRD「浮沉」→ 根节点 `DragToolFlotage` + `density`；`specialRule` 含 `特殊_脱离水域` 时 `dragInWater=false`，其余 `true`；`NA`/空不挂） | `EnsureFlotation`（读 `floatState`/`density`/`dragInWater`；`plan_assets.py` 自动输出 `floatState`/`density`/`dragInWater`） |
| `keywords/smallbox-resource.md`（小箱资源名物品不建预制件） | `plan_assets.py` 输出 `creationMode`/`prefabName`；`RoomPrdPrefabGenerator.Generate` 对 `prefabName` 不以 `{房间}_` 开头跳过；`NewUIController.InitBox` 回退 `yifu`（`toolcloth.prefab`）生成 `DragCloth` |
| `base/furniture-base.md` / `base/item-base.md` 贴图与根几何（含 `Top` 家具 `icon`/`outline` 及跟随节点上移 `42px`） | `ApplyArt` + `CreateBaseInstance` + `GetIconOffset` |
| `base/furniture-base.md` 家具基础/`UGUIDrag`/`DragItem` 字段、`data.name`/`type`/`isFixed`/`canHand` | `ApplyFurniture` / `ApplyItem` / `ApplyDragTrigger` |
| `base/item-base.md` `triggerType` 规则（Point/Range、`triggerPos`/`triggerRange`/`dragOffset`） | `ApplyDragTrigger` → `ApplyItemDragTrigger`（在所有 `Ensure*` 之后调用，按最终组件判定） |
| `base/furniture-base.md` / `base/item-base.md` collider 与 `isContainer` | `ApplyFurnitureStructure` + `CreateAutoCollider` |
| `base/generator.md` 从零基线/生成流程/入箱/固定家具 | `CreateBaseInstance`（`ConfigureBaseDrag`/`ConfigureBaseItem`/`ConfigureBaseFurniture`/`CreateBaseImageNode`）/ `Generate` / `ApplyFurniture` / `ApplyItem` / `UpdateBigBoxInitiallyLitFurniture` / `RemoveCrossRoomComponents` / `ApplyClickButtonIndex` |
| `base/plan-fields.md` 全字段（含 `matchedRules`） | `scripts/plan_assets.py` 行输出；模型填写 `lighting`/`initiallyLitAfterUnbox`/`specialArea`/`sitType`/`openClose`/`openCloseCount`/`clock`/`clockDialOffset`/`clockHourPivot`/`clockMinutePivot`/`clockHourAngleOffset`/`clockMinuteAngleOffset`/`bedSleepers`/`bedPets`/`bedOpenOffset`/`bedClosedOffset`/`drinkKind`/`drinkType`/`drinkColor`/`handOpen`/`screenCycle`/`comb`/`dragParticle`/`dragParticleSound`/`flipRotation`/`flipRotationPositiveZ`/`flipRotationNegativeZ`/`hairDyeColor`/`lipColor`/`lightOnParticle`/`lightOffParticle`/`lightArtName`/`keepOffIcon`/`clickUnwrapItemId`/`clickUnwrapParticle`/`clickSpawnItemId`/`clickParticle`/`clickParticleSound`/`holdWorkout`/`workoutAnimIndex`/`workoutPlayCount`/`keepWorldRotation`/`placementAllowedNames`/`placementExcludedNames`/`longItemContainer`/`keepLongItemVertical`/`direct`/`artName`/`floatState`/`density`/`dragInWater`/`matchedRules`（`lighting`/`initiallyLitAfterUnbox`/`flipRotation` 禁止脚本/生成器关键词推断） |
| `acceptance/checklist.md` 规则闭环与静态检查 | `scripts/audit_check.py`（需与关键词索引和字段规则同步） |

- 生成器新增/改名方法、增删 plan 字段或自动补齐项时：同步改本表、对应关键词卡、`acceptance/manual-followup.md`，并跑一次 `csc` 编译验证（DOTween 引 `Assets/Packages/GameKit/DoTween/DOTween/DOTween.dll`）。

## plan 字段与关键词规则 id 对照（供审计脚本/验收使用）

| 规则 id | 必查/主要 plan 字段 |
|---|---|
| `storage-stack` | `commonRule`、`stack` |
| `drink` | `drink`、`drinkKind`、`drinkType`、`drinkColor` |
| `food` | `commonRule`、`clickUnwrapItemId`（拆袋行） |
| `kitchen-knife` | `specialRule` / `commonRule` / `dragEffect` / `name`（人工挂载 `KitchenKnifeFeature`） |
| `stove` | `name` / `click` / `dragEffect` / `notes`（人工挂载 `StoveFeature`） |
| `elevator` | `name` / `click` / `dragEffect` / `notes`（人工挂载 `ElevatorFeature` + 场景 `GameUI` `ElevatorRoomFeature`） |
| `unwrap` | `clickUnwrapItemId`、`clickUnwrapParticle` |
| `click-spawn` | `clickSpawnItemId` |
| `screen-cycle` | `screenCycle` |
| `click-toggle-effect` | `clickParticle`、`clickParticleSound` |
| `cabinet-open-close` | `openClose`、`openCloseCount` |
| `lamp` | `light`、`brightness`、`lighting`、`initiallyLitAfterUnbox`、`lightOnParticle`、`lightOffParticle`、`lightArtName`、`keepOffIcon` |
| `drag-effect` | `dragParticle`、`dragParticleSound` |
| `flip-rotation` | `flipRotation`、`flipRotationPositiveZ`、`flipRotationNegativeZ` |
| `comb` | `comb`、`dragParticle`、`dragParticleSound` |
| `hand-open` | `handOpen` |
| `item-open-close` | `itemOpenClose`、`itemOpenArtName`、`itemOpenSound`、`itemCloseSound`、`itemOpenCloseResize` |
| `umbrella` | `umbrella`、`umbrellaOpenArtName`、`umbrellaAutoToggleOnHand`、`umbrellaOpenSound`、`umbrellaCloseSound` |
| `hold-workout` | `holdWorkout`、`workoutAnimIndex`、`workoutPlayCount`、`keepWorldRotation` |
| `lip-color` | `lipColor`、`artName` |
| `hair-dye` | `dragParticle`、`dragParticleSound`、`hairDyeColor` |
| `audio` | `audio`、`audioParticles`、`audioSounds`、`audioSwitchSound` |
| `long-item` | `commonRule` |
| `drag-visual` | `commonRule` |
| `trash-toilet` | `specialArea` |
| `plate-stack` | `specialRule` |
| `book` | `name` |
| `sitroom` | `sitType` |
| `clock` | `clock`、`clockDialOffset`、`clockHourPivot`、`clockMinutePivot`、`clockHourAngleOffset`、`clockMinuteAngleOffset` |
| `bed-sleep` | `bedSleepers`、`bedPets`、`bedOpenOffset`、`bedClosedOffset` |
| `placement-filter` | `placementAllowedNames`、`placementExcludedNames`、`longItemContainer`、`keepLongItemVertical` |
| `btn-flip` | `flip` |
| `flotation` | `floatState`、`density`、`dragInWater` |
| `smallbox-resource` | `creationMode`、`prefabName` |
