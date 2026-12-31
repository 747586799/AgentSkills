---
name: room-prd-asset-builder-v2
description: 按房间 PRD 分层装配家具与物品资产：按类型取基础结构/组件/参数，按 PRD 功能关键词查关键词规则卡并补齐组件与字段，最后走硬约束验收。当用户要求按 PRD 建房、批量生成预制件、核对房间家具物品、或按关键词装配交互功能时使用。默认只读，只有用户明确要求创建/修改/删除预制件时才写资产。不用于单个 Feature 的交互逻辑开发。
---

# 房间 PRD 资产构建（分层模式）

把一份 PRD sheet 变成可执行的资产计划并驱动 Unity 生成预制件。全程以“名字”为契约：`{房间}_{PRD编号}` 同时是预制件名、AB 内资源名、箱内占位节点名。

本 skill 采用**五阶段分层模式**：先由类型定基础，再由 PRD 关键词驱动功能装配，最后统一验收。不要跳过阶段顺序，不要凭印象直接写字段或节点。

## 默认只读（硬约束，优先级最高）

除非用户**明确**要求写操作，否则不得新增、修改、删除、重命名任何预制件/场景对象/配置：

- 允许（只读）：抽取 PRD、跑脚本体检、读预制件与场景、给缺失清单和建议、写 `plan.json`/审计报告。
- 视为「明确要求」：出现“生成 / 创建 / 新建 / 修改 / 删掉 / 重新生成 / 补 collider / 配置 XX 字段”等动词，或直接点名编号范围（如“生成 id 1-10 的物品”）。
- 不视为明确要求：只是给 PRD、只说“看看 / 核对 / 检查 / 差哪些 / 规划一下”。
- **补结构也算修改预制件**：只读模式下即使发现 PRD 要求而预制件缺少 `sitroom`、`collider`、`btn1`、`btnOpen`/`btnClose`+`CabinetFeature`、Feature 等结构，也只能写进待补清单，不得直接加节点/组件、改 Layer、尺寸或字段值。要动预制件必须用户明确点名。
- 写操作只做被点名的范围内对象；范围外的一律不动（不顺手改其他预制件、不批量重打 AB、不清理“多余”文件）。
- **目标预制件已存在时一律跳过生成**：不删除、不覆盖、不改名、不改字段。只有用户明确说“重新生成 / 覆盖 / 删除重建”时才允许替换，并且先列出受影响文件清单再执行。

## 装配约束：禁止根据图片内容修改/推断预制体结构

- 装配前/装配时只能依据本 skill 的结构、规则卡，以及按 id 获取的贴图路径、尺寸、是否存在等信息装配预制体；禁止通过读取图片画面内容、视觉识别、像素/alpha 分析来推断或修改预制体结构（节点、图层、组件、资源绑定等）。
- **取色例外**：当字段需要颜色值时（例如食物 `primaryColor`/`secondColor`/`packPrimaryColor`/`packSecondColor`、饮品 `drinkColor`、染发剂 `hairDyeColor`、口红 `lipColor` 等），允许读取对应贴图获取颜色；取色方式统一为**过滤透明像素（`alpha <= 180`）与黑色描边/过暗像素（亮度 `< 45` 或 `max(r,g,b) < 55`）后，取颜色面积最宽（像素占比最高）的颜色**，转 `#RRGGBB`（Alpha 恒为 1）。生成器对食物颜色默认写白色，**生成后必须主动回写取色结果，不得漏填或误取描边色 `#000000`**。该例外仅用于取色，不得用来修改或推断预制体结构。
- **取色依赖检查**：使用 Python 取色前检查是否已安装 PIL/Pillow（`import PIL`）；若环境未安装，**不得静默跳过取色**，需明确提示用户执行 `pip3 install pillow` 安装（或在用户确认后继续用纯 Python 解码 PNG）。

## 前置信息

向用户确认（缺失才问）：

1. PRD 文件路径（xlsx，工作表名默认 `PRD`）
2. 房间号，例如 `35`
3. 美术资源目录（贴图文件名以 PRD 编号开头，没有就先只生成空壳预制件）

## 阶段 0：抽取 PRD 与生成计划

下列脚本路径均**相对于本 skill 根目录（`SKILL.md` 所在目录）**，在 Trae、Antigravity 等不同目录结构下执行时以当前 skill 目录为基准解析：

```bash
python3 scripts/prd_extract.py <prd.xlsx> -o /tmp/prd<房间>.json

python3 scripts/plan_assets.py \
  --prd /tmp/prd<房间>.json --room <房间> --assets Assets --out /tmp/plan<房间>.json
```

- 先看脚本输出，再读 `plan.json`。
- `plan.json` 字段总表与阶段归属见 [references/base/plan-fields.md](references/base/plan-fields.md)。
- `click` 是 PRD「单击交互效果」原文，`dragEffect` 是「拖拽交互效果」原文，`commonRule`/`specialRule` 是程序规则原文；这些是阶段 2 的提取来源。

## 阶段 1：类型定型（基础结构 / 基础组件 / 基础参数）

按 `plan.json` 每行的 `kind` 读取基线，只填**基础参数**，暂不装配 PRD 功能：

- 物品：`kind=item` → [references/base/item-base.md](references/base/item-base.md)
  - 基础结构：根节点组件（Image/Rigidbody2D/BoxCollider2D/UGUIDrag/DragItem{N}）、root=icon=美术尺寸。
  - 基础参数：`isFixed=false`、`canHand`、`pickSound`/`dropSound`、`direct`（默认 0）、`artName`（复用美术时）、`triggerType` 先按默认 `Point` 记录（阶段 5 再按最终组件重算）。
  - `creationMode=smallBoxResource` 的行不建预制件、不走生成器，按 [references/keywords/smallbox-resource.md](references/keywords/smallbox-resource.md) 处理。
- 家具：`kind=furniture` → [references/base/furniture-base.md](references/base/furniture-base.md)
  - 基础结构：根节点组件（Image/UGUIDrag/DragFurniture{N}）、`outline`/`icon`、Floor/Wall/Top/Carpet 几何、家具 `UGUIDrag` 固定字段、`raycastTarget=true`。
  - 基础参数：`type`、`isFixed`、`canHand`、`pickSound`/`dropSound`、`placement`。
  - collider 通用判定（`isContainer`/`isAdsorption`、`通用_堆叠`/`通用_收纳` 行为）见家具基线，具体关键词装配在阶段 3 的 `storage-stack` 卡。
- **碰撞体 Layer 统一硬规则**：所有挂 `Collider2DTool` / `Collider2DTool{N}` 的节点（`collider`、`collider_1..N`、`storage/collider` 等，无论容器还是吸附台面）Layer 必须为 `7`（`ColiiderLayer`）；根节点、`icon`、`close`、`open` 等 UI 节点保持 Layer `5`。Layer `5` 会被物品 `UGUIDrag.rayCastMask=33`（Layer 0+5）命中，导致落位走 `OnDropColliderAction` 旧逻辑（如拖出后松手仍在原 collider 内时跳过归位/旋转/重新堆叠）并产生显示错误；Layer `7` 与 `DragLayer`(6) 碰撞，原生触发与预测吸附均正常。不挂 `Collider2DTool` 的专用交互区按各自规则保留 Layer `5`（`sitroom`/`sleeproom`/`petsleeproom`/`trashroom`/`toiletroom`、`drink`/`receiveWater`/`foodCollider`、`hookup` 挂点等）。

生成器按 `kind`/`type` 从零构建基线与工作流见 [references/base/generator.md](references/base/generator.md)（不再克隆房间现有模板）；**生成/入箱等写操作只在用户明确要求时执行**。

## 阶段 2：从 PRD 提取功能关键词

对本行 PRD **全量扫描**下列来源，收集所有命中的关键词（不要命中第一个就停）：

| 来源 | 典型内容 |
|---|---|
| `commonRule` | `通用_收纳_敞口/封口`、`通用_堆叠`、`通用_喝`、`通用_吃`、`通用_食物堆叠`、`通用_拆袋`、`旋转角度01_调料品`、`通用_旋转角度03_细长类`、`通用_旋转角度04_洗护品`、`通用_染发`、`通用_素材变化01/02`、`通用_音响`、`通用_朝向变化` 等 |
| `specialRule` | `特殊_垃圾桶/马桶`、`特殊_堆叠_盘子`、`特殊_液体混合`、`特殊_雪顶/纹理液体` 等 |
| `click` | 单击可打开/关闭柜门/抽屉、单击开机/切换屏幕/关机、单击可拆袋、单击生成、单击可打开/关闭XX（粒子）等 |
| `dragEffect` | 拖拽时触发粒子、拖到npc手上自动打开、拖到npc脸上涂口红、拖动到模特手持后触发动作等 |
| `npcAnim` | 手持动作等交互描述 |
| `notes`（读取 `/tmp/prd<房间>.json` 的 PRD「程序Notes」原文） | 灯光描述（常规光/弱光/强光 + 数值）、只能收纳XX/仅可放XX 等限定 |
| `name` | 含「书」、梳子类（含「梳」）、可坐家具（凳/椅/沙发/长凳/坐墩/马桶）、【开箱前打开】/【开箱后默认打开】等 |
| `flip` | 装修模式下能否翻转=Y |
| PRD「浮沉」（plan `floatState`：`NA` / `水面` / `水中` / `沉底`） | 非 `NA` 时在根节点挂公共层 `DragToolFlotage` 并按状态写 `density`（水面 0.5 / 水中 0.8 / 沉底 2）；`specialRule` 含 `特殊_脱离水域` 时 `dragInWater=false`，其余 `true`；`NA`/空不挂组件 |
| `particle1..3` | 参数来源，仅当对应动作关键词命中时才提取 `ITEM_xxx` |
| `sound1` / `sound2`（及可选 `sound3`/`sound4`/`interactSound`） | 参数来源，除映射 `pickSound`/`dropSound` 外，若对应 Feature 命中且 PRD 写了音效，必须提取并配到该 Feature 的音效字段（`click`/`dragEffect`/`notes` 中明确写出的音效名/描述同样适用） |
| PRD 编号 / `artNote` | 非数字前缀资源名 → `smallBoxResource`；`artNote=复用` → `artName` |

## 阶段 3：按关键词索引装配功能（核心）

**强制入口**：[references/keywords/index.md](references/keywords/index.md)。

1. 把阶段 2 收集的关键词对照索引表，得到规则 id 列表与对应关键词规则卡路径。
2. 逐张打开命中的规则卡（一个关键词可能对应多张卡/多个产物；多个关键词可能指向同一卡内不同小节，例如 `特殊_液体混合`、`特殊_雪顶/纹理液体` 在 `drink.md`，`通用_拆袋` 的食物形态在 `food.md`）。
3. **读实际功能源码/生成器方法确认字段**：规则卡给出产物、字段与参考实现；涉及本房间 Feature 时打开 `Assets/Level{N}/Script/Features/*.cs` 核对序列化字段名与语义，再补组件或勾选/填写字段。**若本房间缺少对应 Feature 脚本，需从其他房间复制到 `Assets/Level{N}/Script/Features/` 并改命名空间时，优先从 `Level44` 获取**（`Level44` 通常含较新功能与修复，如 `CabinetFeature.doorField`、`DragEffectFeature` 的 `Particle2DUGUI` 分支等）；仅当 `Level44` 不存在该脚本时，才回退到 `Level35` 等房间。
   - **新增/复制 Feature 时必须同步核对事件统计（埋点）**：详见 [references/acceptance/checklist.md](references/acceptance/checklist.md)「事件统计 / 埋点（新增 Feature 必查）」——带守卫或自报的点击 Feature 必须配合 `ClickEvent{N}.IsSkipEvent` 并检查同根节点混挂按钮；拖拽生效类 Feature 必须在真实生效后才调用 `item.UpdateFinishInfo(ItemActionType.Totarget, target)`，不得在 Tween 启动前登记。
4. 合并所有命中产物，应用规则卡里的「组合与冲突」小节（如 `通用_拆袋 + 通用_吃` 必须同时保留 `FoodComponent` 的 `Pack` 与 `UnwrapFeature`；`通用_收纳 + 通用_堆叠` 容器优先；物品同时存在 `通用_堆叠 + 特殊_堆叠_盘子` 时仅按 `plate-stack` 执行，不再额外建 `collider_1`，参考 `44_167`；`通用_喝 + 特殊_液体混合` 强制 `cup` 结构；`通用_染发` 覆盖普通拖拽粒子参数）。
5. 回填 `plan.json` 的功能字段（字段说明见 [references/base/plan-fields.md](references/base/plan-fields.md)），并把命中的规则 id 写入本行 `matchedRules`。
   - **PRD 音效必配规则**：各个命中的 Feature 只要 PRD（音效列或 `click`/`dragEffect`/`notes` 等交互说明）上有写音效，**必须把音效配到对应 Feature 的序列化音效字段**，不得只填 `pickSound`/`dropSound` 或静默保留硬编码默认占位音。优先填入 `plan.json` 对应音效字段（如 `dragParticleSound`、`clickParticleSound`、`itemOpenSound`/`itemCloseSound`、`umbrellaOpenSound`/`umbrellaCloseSound`、`audioSounds`/`audioSwitchSound` 等）；若当前生成器对该 Feature 仍硬编码默认音效或尚未自动生成该 Feature，在写资产阶段需主动回写预制件上对应组件的序列化字段（如 `openSound`/`closeSound`/`handOpenSound`/`switchSound`/`loopSound`/`turnOnSoundPrefix`/`turnOffSoundPrefix` 等），并写入人工待补清单。房间专属音效使用 `room{N}_x`，不得硬编码其他房间音名 `room{M}_x`；若项目暂无对应音频文件，先按 PRD 原名/约定占位并列入缺失清单提醒。
6. 需要产出物品 PRD id 的规则（`unwrap` 的 `clickUnwrapItemId`、`click-spawn` 的 `clickSpawnItemId`）若用户未给出 id，**先使用 AskUserQuestion/对话询问，禁止猜测或留空直接生成**。
7. 用户明确要求写操作时，用阶段 3 的 `plan.json` 执行 Unity 生成器（`Tools/房间生成/按 PRD 计划生成预制件`），并按 [references/base/generator.md](references/base/generator.md) 完成入箱/固定家具数据。

## 阶段 4：生成/入箱（仅用户明确要求写操作时）

- 按 [references/base/generator.md](references/base/generator.md) 执行生成、箱体 `pos` 排布、固定家具 `furnituredata.json` 烘焙、`itemdata.json` 初始摆放。
- 所有「生成后仍需人工补齐」项见 [references/acceptance/manual-followup.md](references/acceptance/manual-followup.md)。

## 阶段 5：验收（硬约束）

必须执行 [references/acceptance/checklist.md](references/acceptance/checklist.md)，并运行轻量校验脚本：

```bash
python3 scripts/audit_check.py \
  --plan /tmp/plan<房间>.json --assets Assets --out /tmp/audit<房间>.json
```

- 脚本会重新识别 PRD 关键词并与 `matchedRules` 对比（查漏配），检查各规则必需字段、基础字段一致性、本房间 Feature 副本、目标预制件跨房间引用。
- 同时人工核对清单中的硬约束：默认只读边界、命名/目录/固定家具/入箱、`triggerType` 按最终组件重算、存档位、`raycastTarget`、灯光 `lighting`/`initiallyLitAfterUnbox`、柜门/抽屉、垃圾桶常开、物品各 Feature 的房间副本与组合规则、粒子查找优先级、禁止跨房间引用、新增 Feature 的埋点（`move_item`/`move_finish` 与 `ClickEvent{N}.IsSkipEvent`）等。
- 所有 `FAIL` 必须修复或向用户说明；`WARN` 逐条确认；人工待补项逐条列入交付说明。
- 规则卡、生成器方法、脚本字段的同步维护见 [references/generator-map.md](references/generator-map.md)。**改了 skill 描述或生成器/脚本任一侧，必须同一轮同步另一侧并验证。**

## 交付物

- 默认只读交付：`plan.json`（含 `matchedRules`、每行判定与问题）+ 缺失/待补清单，不动任何资产。
- 明确要求写操作时才追加：新增预制件清单（生成器 Console 输出）、被删除/覆盖的文件清单、`audit_check.py` 报告、人工待补清单。
