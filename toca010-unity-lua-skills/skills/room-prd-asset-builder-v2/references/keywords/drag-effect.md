# 关键词规则卡：drag-effect（拖拽触发粒子）

- 规则 id：`drag-effect`
- 触发来源：`dragEffect` + `particle1`/`particle2`/`particle3`
- 触发条件：
  1. `dragEffect` 出现 **「拖拽时，触发粒子效果」** 类描述，且粒子列中给出形如 **`ITEM_xxx`** 的粒子预制体名（如 44_36/37 抱枕 `dragEffect=拖拽时，触发粒子效果`、`particle1=拖动枕头 ITEM_DragPillow`）。仅存在粒子列但 `dragEffect` 无拖拽粒子描述时不生成。
  2. `commonRule` 含 **`旋转角度01_调料品`** 或 **`旋转角度01_调味料`**（含 `通用_` 前缀）时也命中本卡，即使无 `dragParticle` 也要挂 `DragEffectFeature` 并配置默认旋转参数。
- 适用：`kind=item`
- 产物摘要：粒子子节点、本房间 `DragEffectFeature`、plan 的 `dragParticle`/`dragParticleSound`
- 参考实现：`Assets/Level35/Item/35_1089.prefab`（根节点 `DragEffectFeature` + 子节点粒子预制体 `effectRoot`）。

## plan 字段

`dragParticle` 由模型按两步填写：**先看 `dragEffect`（PRD「拖拽交互效果」）**，只有出现类似 **「拖拽时，触发粒子效果」** 的描述时，才去读 `particle1`/`particle2`/`particle3`，从中提取 **`ITEM_xxx`** 形式的粒子预制体名填入（如「拖动枕头 ITEM_DragPillow」→ `ITEM_DragPillow`，44_36/37 填 `ITEM_DragPillow`）；`通用_染发` 行的 `particle1` 常是 NPC 换色表现 `NPC_HairColor`，不是物品粒子，必须跳过它继续从后续列提取料流粒子（如 44_88~93/95 取 `particle2` 的 `ITEM_Cream`，44_94 取 `particle1` 的 `ITEM_SerumDrips`）；`dragEffect` 没有拖拽粒子描述时，即使粒子列有其他内容也保持空串，不生成拖拽粒子。

`dragParticleSound`：拖拽循环音效名，PRD 明确要求时填写；默认空串；`通用_染发` 行留空时生成器默认 `object_oil_pour_loop`。

`dragRotationZ` / `rotationDuration`：**由模型判断后显式写入 `plan.json`**（生成器只读字段，不做文本关键词推断），按以下优先级决定：
1. **显式旋转规则优先**：若 PRD `commonRule` 明确指定了旋转角度规则（如 `旋转角度01_调料品`/`旋转角度01_调味料` → `150 / 0.1`、`通用_旋转角度04_洗护品` → `-45 / 0.2` 或 `45 / 0.2`），严格按该规则填写。**`通用_旋转角度04_洗护品` 的 `dragRotationZ` 只能取 `45` 或 `-45`（按美术倾倒/使用方向选正负），禁止填 `-135` 等其他角度。**
2. **染发兜底**：未显式指定旋转角度但含 `通用_染发` → 使用洗护品默认 `-45 / 0.2`（可按倾倒方向改为 `45`）。
3. **调料品兜底**：未显式指定且不含染发，但物品属于调料品/调味料/油类 → 使用调料品默认 `150 / 0.1`。
4. **其余**：不填或填 `0 / 0`（不旋转）。

## 生成器自动部分（`EnsureDragEffect`）

读 plan 的 `dragParticle`，非空时把公共粒子预制体实例化到根节点下并挂本房间 `DragEffectFeature`。

| 项 | 要求 |
|---|---|
| 组件 | `DragEffectFeature`（`Assets/Level{N}/Script/Features/DragEffectFeature.cs`，命名空间 `Level{N}.Features`）挂物品根节点；缺文件时生成器只告警不挂组件，需从 Level35 复制并改命名空间，**不要放到公共层** |
| 粒子子节点 | 名字固定为 `dragParticle` 值（如 `ITEM_DragPillow`），从 `Assets/MainApp/Effect/ParticlePrefab` 公共层查找，**优先选择带 `UIParticle` 组件的预制体（`UIPrefabs` 优先，如 `ITEM_OpenBox`、`ITEM_Cream`、`ITEM_FreshSpray`、`ITEM_SoapFoam` 都有 UI 版）**，没有 UIParticle 版本时才回退 `Prefabs` 原生版本（如 `ITEM_Candle`、`ITEM_DragPillow`）；挂在根节点下、锚点居中、`(0,0)`、缩放 1、默认 `active=false` |
| `effectRoot` | 指向上述粒子子节点的 `Transform` |
| `rotationTarget` / `dragRotationZ` / `rotationDuration` | 拖拽旋转节点与角度；生成器只读取 `plan.json` 中的 `dragRotationZ` / `rotationDuration`（有非零角度或正时长时自动绑定 `rotationTarget = icon`，否则保持 `null` / `0` / `0`）；不再在生成器内按 `commonRule` 文本推断 |
| `effectStopMode` | 枚举 `0 StopEmission / 1 Deactivate / 2 Default`；生成器默认写 `2`（Default：按 `EffectController` 位置自动判断，局部特效立即隐藏，世界/房间特效停止发射保留残余粒子） |
| `loopSound` | 对应 plan 的 `dragParticleSound`，默认空串 |
| 行为 | `OnBeginDrag` 激活 `effectRoot` 并按类型播放：`UIParticle.Play()+StartEmission()`、`Particle2DUGUI.ResetParticle()+Play()`、原生 `ParticleSystem.Play(false)`；可选旋转到 `dragRotationZ` 并播放循环音效；`OnBeforeEndDrag` 停循环音效；`OnEndDrag` 停止发射/隐藏并按需归零旋转；`OnDisable` 立即停效、清粒子、停音效 |
| 朝向镜像补偿 | 拖拽时根节点会因 `DragItem.direct` 切换 `localScale.x` 正负；`LateUpdate` 中按根节点 `lossyScale.x` 符号反向补偿 `effectRoot` 的 `localScale.x` 与 `localPosition.x`，保持粒子世界位置/朝向不随物品朝向镜像（`rotationTarget`/带旋转的特效仍需按美术确认） |
| 存档 | 不占状态位 |

## 组合与冲突（重要）

- **粒子查找统一规则**：所有粒子查找（拖拽粒子、拆袋粒子、灯具亮灭粒子、单击粒子、音响粒子）共用同一优先级：`Assets/MainApp/Effect/ParticlePrefab` 下**优先带 `UIParticle` 的 `UIPrefabs` 版本**，无 UI 版才回退 `Prefabs` 原生版。
- `通用_染发` 行：本卡的基础 `EnsureDragEffect` 会先挂粒子；随后 `EnsureHairDye` 会写入倾倒角度、料流粒子几何、`hairDyeArea`、`HairDyeFeature` 等。染发行必须同时看 `hair-dye.md`，并按其中参数为准（不要只挂一个普通拖拽粒子就结束）。
- 点击开关粒子（「单击可打开/关闭XX」）走 `click-toggle-effect.md`，不要填到本卡的 `dragParticle`。
- 有 `{编号}_1.png` 且 PRD 说明两态变化时，可能同时命中 `drag-visual.md`；`DragVisualFeature` 与 `DragEffectFeature` 可并存。
- `通用_朝向变化`（`direct`）物品的粒子镜像由 `LateUpdate` 补偿；粒子子节点尽量保持居中 `(0,0)`；**若同时满足 `通用_朝向变化` 且有粒子效果/拖动粒子效果，还需按 [flip-rotation.md](flip-rotation.md) 由大模型判定并写入 `flipRotation=true`，在特效节点挂本房间 `FlipRotationFeature`**。

## 人工补齐

- 粒子子节点的位置/缩放/层级（`SetAsFirstSibling`/`SetAsLastSibling`）、偏移按美术与交互实测微调；`rotationTarget`/带旋转的特效需按美术确认。
- 本房间 `DragEffectFeature.cs` 副本（Level35 版只处理 `UIParticle` 与原生 `ParticleSystem`；Level44 副本补充了 `Particle2DUGUI` 分支，因此可直接驱动 `ITEM_DragPillow` 这类 2D UI 粒子预制体）。
- 生成器只保证把粒子预制体挂到根节点并接到 `effectRoot`；是否需要在松手后延迟隐藏等按美术微调。

## 验收点

- [ ] `matchedRules` 含 `drag-effect`；有粒子时 `dragParticle` 来自 `dragEffect` 命中后的 `ITEM_xxx` 提取，未误取 `NPC_HairColor`；仅命中 `旋转角度01_调料品` / `旋转角度01_调味料` 时允许 `dragParticle` 为空。
- [ ] 有粒子时根节点有粒子子节点（名字= `dragParticle`，默认 `active=false`，优先 UIParticle 版）与 `DragEffectFeature`，`effectRoot` 已回填；含 `旋转角度01_调料品` 或 `旋转角度01_调味料` 时 `rotationTarget=icon`、`dragRotationZ=150`（逆时针 150°）、`rotationDuration=0.1`。
- [ ] 若同行还有 `通用_染发`，`matchedRules` 同时含 `hair-dye` 且染发参数齐全。
- [ ] 粒子不直接引用公共层以外的其他房间资源；本房间 Feature 副本存在。
- [ ] 粒子偏移/缩放/层级已列入人工待补清单。
