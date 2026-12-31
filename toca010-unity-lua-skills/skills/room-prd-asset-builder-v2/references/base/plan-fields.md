# plan.json 字段总表与阶段归属

`plan_assets.py` 输出 `plan.json`（`--out /tmp/plan<房间>.json`）。脚本只输出**基础字段与空占位**；交互/功能字段由模型在阶段 2/3 读 PRD 后填写。
每个字段都标明填写阶段与详细规则所在文档，**不要脱离对应文档凭印象填**。

## 1. 基础字段（阶段 1）

| 字段 | 含义 | 填写阶段 / 说明 |
|---|---|---|
| `kind` | `furniture` / `item`，由「道具属性」判定 | 脚本已给 |
| `placement` | `roomData`（写 furnituredata）/`bigBox`/`smallBox`/`spawnOnly` | 脚本已给 |
| `type` | `Floor/Wall/Top/Carpet`，来自「放置位置」 | 脚本已给 |
| `isFixed` | 「道具属性=固定家具」 | 脚本已给 |
| `creationMode` | `prefab`（默认，按类型规范从零构建本房间预制件）/ `smallBoxResource`（PRD 编号为非数字前缀的资源名，如 `clothes_`、`cloth_`、`glasses_`、`hat_`、`outfit_` 等：不建预制件、不走生成器，后续只在小箱 `pos` 添加同名空占位节点，运行时由 `yifu` 模板生成 `DragCloth`） | 脚本已给；详见 `keywords/smallbox-resource.md` |
| `prefabName` | `{房间}_{编号}`；`creationMode=smallBoxResource` 为 PRD 原始资源名（`glass_` 归一为 `glasses_`） | 脚本已给 |
| `canHand` | PRD 可手持 | 脚本已给 |
| `pickSound` / `dropSound` | 按 PRD 音效列后缀映射 | 脚本已给 |
| `sound1` / `sound2`（及可选 `sound3`/`sound4`/`interactSound`） | PRD 原始音效列文本 | 脚本已给，阶段 2/3 参数来源；除映射 `pickSound`/`dropSound` 外，命中的各个 Feature 若 PRD 写了音效，必须回填到对应 Feature 的音效字段 |
| `folder` / `expectedCount` / `exists` / `prefabs` / `box` / `issues` | 路径、数量、已有变体、入箱体检、问题清单 | 脚本已给 |
| `direct` | 拖拽朝向变化：`1`（原图朝右）/ `-1`（原图朝左）/ `0`（无朝向变化，默认） | 阶段 1 由模型读 `commonRule`（如 `通用_朝向变化`）和道具说明填写；规则见 `base/item-base.md` |
| `artName` | PRD `artNote=复用` 且房间内没有 `{编号}.png`、只有可复用贴图时填实际贴图名（如 `2122`）；空串按 `{编号}.png` 查找 | 阶段 1/3 由模型按美术判断填写；`ApplyArt` 优先用它取根/`icon` 贴图；见 `base/item-base.md` |
| `floatState` / `density` / `dragInWater` | PRD「浮沉」列原值（`NA`/`水面`/`水中`/`沉底`）、对应 `DragToolFlotage.density`（水面 `0.5`、水中 `0.8`、沉底 `2`、`NA`/空为 `0`）与 `dragInWater`（`specialRule` 含 `特殊_脱离水域` 为 `false`，其余 `true`） | 脚本已给；`水面`/`水中`/`沉底` 命中 `flotation` 规则卡，生成器自动挂组件并写 `density`/`dragInWater`，无需人工处理；见 `keywords/flotation.md` |
| `commonRule` / `specialRule` | PRD「程序_通用规则」/「程序_特殊规则」原文 | 脚本已给，阶段 2 关键词提取来源 |
| `click` | PRD「单击交互效果」原文 | 脚本已给，阶段 2 关键词提取来源；模型据此判断柜门/抽屉开合、屏幕循环、单击特效等，不看名称猜 |
| `dragEffect` | PRD「拖拽交互效果」原文 | 脚本已给，阶段 2 关键词提取来源 |
| `npcAnim` | PRD「人类/怪物NPC 交互动画」原文 | 脚本已给，可触发手持动作等 |
| `matchedRules` | 阶段 3 命中并已装配的关键词规则卡 id 列表（如 `["food","unwrap"]`） | 阶段 3 由模型填写，验收脚本据此核对闭环；见 `references/keywords/index.md` |

## 2. 功能字段（阶段 3，按命中的关键词规则卡填写）

| 字段 | 含义 | 详见 |
|---|---|---|
| `light` / `lightNote` / `brightness` | Notes 含灯光描述时 `light=true`，`lightNote` 保留原文；`brightness` **由模型侧按 PRD 判断填写**（脚本留空 `null`）：弱光 `2.5` 等值→`1`、常规光 `5`/亮度 `5` 等值→`2`、高于 `5`→`3` | `keywords/lamp.md` |
| `lighting` | 对应 `isLighting`：**由模型在计划阶段按 PRD 判断填写**（脚本不做文本关键词识别）：仅当该行为固定家具且 PRD 名称/单击交互效果/程序Notes 明确写「初始打开」「【开箱前打开】」「默认打开/默认开启」等初始点亮描述时才填 `true`，其余一律 `false` | `keywords/lamp.md` |
| `initiallyLitAfterUnbox` | 仅当该行为大箱内家具且 PRD 名称/说明明确标注【开箱后默认打开】时填 `true`，其余 `false`；写入大箱 `FurnitureBoxFeature.initiallyLitFurnitureIds` | `keywords/lamp.md` |
| `lightOnParticle` / `lightOffParticle` | 灯具燃烧/熄灭粒子名（`ITEM_xxx`），读 `particle1`/`particle2` | `keywords/lamp.md` |
| `lightArtName` / `keepOffIcon` | 家具灯亮灯图贴图名（默认 `{编号}_1`，指定别的贴图时填写）；`keepOffIcon=true` 表示亮灯图仅做局部叠加，保留 `icon` 常显且 `LightFeature.offIcon` 置空 | `keywords/lamp.md` |
| `drink` / `drinkKind` / `drinkType` / `drinkColor` | 可饮用物品开关与分类/液体类型/倒出颜色；`drinkKind`: `cup`/`bottle`/`infinite`（为空/非法时生成器告警并按 `cup` 构建）；`drinkType`: `normal`/`hot`/`soda`/空串；`drinkColor`: `#RRGGBB`/空串（允许读取贴图取颜色面积最宽的颜色） | `keywords/drink.md` |
| `dragParticle` / `dragParticleSound` / `dragRotationZ` / `rotationDuration` | 拖拽粒子资源名、循环音效名、拖拽旋转角度与时长（Z 轴度 / 秒）；旋转参数由模型按优先级判断后显式填写（① 显式旋转规则优先 → ② 染发默认 `-45°/0.2s` → ③ 调料品默认 `150°/0.1s` → ④ 不旋转 `0/0`），生成器不再做文本推断 | `keywords/drag-effect.md`、`keywords/hair-dye.md`、`keywords/comb.md` |
| `flipRotation` / `flipRotationPositiveZ` / `flipRotationNegativeZ` | 朝向变化特效旋转：当 `commonRule` 含 `通用_朝向变化` 且有粒子效果或拖动时有粒子效果时，由大模型填 `flipRotation=true`（生成器只读字段，不做文本推断），并按需填正/负 `localScale.x` 下的本地 Z 角度（默认 `0` / `0`） | `keywords/flip-rotation.md` |
| `comb` | 梳子类物品（名称含「梳」）：模型置 `true`，生成器补 `DragEffectFeature` + `ITEM_Comb` 粒子与本房间 `CombFeature`，拖拽接触头发/宠物区域时切换粒子颜色 | `keywords/comb.md` |
| `hairDyeColor` | `通用_染发` 染发色 `#RRGGBB`（允许读取贴图取颜色面积最宽的颜色） | `keywords/hair-dye.md` |
| `lipColor` | 涂口红唇色 `#RRGGBB`（允许读取贴图取颜色面积最宽的颜色） | `keywords/lip-color.md` |
| `handOpen` | 拖到 NPC 手上自动打开 | `keywords/hand-open.md` |
| `itemOpenClose` / `itemOpenArtName` / `itemOpenSound` / `itemCloseSound` / `itemOpenCloseResize` | 通用物品展开/合上：`itemOpenClose=true` 触发 `EnsureItemOpenClose`（`btn1`/`close`/`open` + `OpenCloseFeature` + 可选 `OpenCloseResizeFeature`） | `keywords/item-open-close.md` |
| `umbrella` / `umbrellaOpenArtName` / `umbrellaAutoToggleOnHand` / `umbrellaOpenSound` / `umbrellaCloseSound` | 雨伞：`umbrella=true` 触发 `EnsureUmbrella`（`btn1`/`close`/`open` + `LongItemFeature` + `HandHoldInfoFeature` + `OpenCloseFeature` + `UmbrellaFeature`） | `keywords/umbrella.md` |
| `screenCycle` | 单击开机/切换屏幕/关机 | `keywords/screen-cycle.md` |
| `clickParticle` / `clickParticleSound` | 单击开关粒子与循环音效 | `keywords/click-toggle-effect.md` |
| `clickUnwrapItemId` / `clickUnwrapParticle` | 单击拆袋产出物品 PRD id 与拆袋粒子；产出 id **必须先向用户询问，不得猜测** | `keywords/unwrap.md` |
| `clickSpawnItemId` | 单击生成的产出物品 PRD id；同样**必须先向用户询问** | `keywords/click-spawn.md` |
| `holdWorkout` / `workoutAnimIndex` / `workoutPlayCount` / `keepWorldRotation` | 手持后播放一次性动作 | `keywords/hold-workout.md` |
| `specialArea` | 投放区节点名 `trashroom` / `toiletroom` / 空串 | `keywords/trash-toilet.md` |
| `sitType` | 可坐家具入座类型 `stool` / `toilet` / `sofa` / 空串 | `keywords/sitroom.md` |
| `clock` / `clockDialOffset` / `clockHourPivot` / `clockMinutePivot` / `clockHourAngleOffset` / `clockMinuteAngleOffset` | 挂钟按当前时间显示：`clock=true` 触发 `EnsureClock` 自动补 `icon/hour`/`icon/minute` 与本房间 `RoomClockFeature`；`clockDialOffset` 指针轴心相对 icon 中心 `[x,y]`、两 pivot 为红色轴心归一化坐标 `[x,y]`、朝向补偿角贴图朝上 0/朝右 90 | `keywords/clock.md` |
| `bedSleepers` / `bedPets` / `bedOpenOffset` / `bedClosedOffset` | 正面床开合与睡眠/清醒切换：`bedSleepers` 人形睡眠区数量（>0 触发 `EnsureBedSleep`，1=单人、2=双人…）、`bedPets` 是否补 `petsleeproom` 并参与切换（默认 true）、可选被子外观相对 icon 中心偏移 `[x,y]` | `keywords/bed-sleep.md` |
| `openClose` / `openCloseCount` | 柜门/抽屉开合：`cabinet` / `drawer` / 空串；份数默认 1 | `keywords/cabinet-open-close.md` |
| `placementAllowedNames` / `placementExcludedNames` | 接收方白名单/黑名单物品预制件名，多个逗号分隔 | `keywords/placement-filter.md` |
| `longItemContainer` / `keepLongItemVertical` | 细长物容器与保持竖直 | `keywords/placement-filter.md` |
| `audio` / `audioParticles` / `audioSounds` / `audioSwitchSound` | 物品音响 | `keywords/audio.md` |
| `flip` | 装修模式能否翻转=Y | `keywords/btn-flip.md` |
| `stack` | `commonRule` 含 `通用_堆叠`（`kind=item` 且 `specialRule` 含 `特殊_堆叠_盘子` 时自动置 `false`，仅按 `plate-stack` 执行） | `keywords/storage-stack.md`、`keywords/plate-stack.md` |

> `plan_assets.py` 会自动给几个字段做初始识别：`light`/`lightNote`（从 notes 解析灯光标记与原文）、`drink`（`通用_喝`）、`audio`（`通用_音响`，并提取 `audioParticles`/`audioSounds`）、`stack`（`通用_堆叠`）。但**交互判断类字段**（`brightness`、`lighting`、`initiallyLitAfterUnbox`、`specialArea`、`sitType`、`openClose`、`clock`/`clockDialOffset`/`clockHourPivot`/`clockMinutePivot`/`clockHourAngleOffset`/`clockMinuteAngleOffset`、`bedSleepers`/`bedPets`/`bedOpenOffset`/`bedClosedOffset`、`drinkKind`/`drinkType`/`drinkColor`、`handOpen`、`screenCycle`、`dragParticle`、`hairDyeColor`、`lipColor`、`clickUnwrapItemId`、`clickSpawnItemId`、`clickParticle`、`holdWorkout`、`placementAllowedNames` 等）必须由模型按对应规则卡填写，生成器不做文本关键词推断。

## 3. 阶段 3 落盘要求

- 每命中一张关键词规则卡，把该卡的 id 加入本行 `matchedRules`（去重，按 `references/keywords/index.md` 的 id 填写）。
- **Feature 音效必配**：只要 PRD（`sound1`/`sound2` 等音效列或交互说明）上有写音效，各个命中的 Feature 必须优先填入本表对应的音效字段；若某 Feature 的音效字段当前未在 `plan.json` 暴露或生成器仍硬编码默认值，写资产阶段需主动回写预制件对应序列化字段并列入人工待补清单。
- 命中规则需要产出 id（`clickUnwrapItemId`/`clickSpawnItemId`）但用户未给出时，**停止填写并先询问用户**，禁止猜测或留空直接生成。
- 阶段 5 用 `scripts/audit_check.py` 检查字段闭环；未填/漏填项必须修正后再交付。
