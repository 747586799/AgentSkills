# 关键词规则卡：click-toggle-effect（单击开关粒子与循环音效）

- 规则 id：`click-toggle-effect`
- 触发来源：`click` + `particle1..3`
- 触发句式：`click` 含 **「单击可打开/关闭XX」** 等开关描述，且 `particle1..3` 给出 `ITEM_xxx` 粒子预制体名（如 44_147 吹风机：`click=单击可打开/关闭吹风机`、`particle1=吹风机 ITEM_Dryer`）。
- 适用：`kind=item`
- 产物摘要：透明 `btn1`、粒子子节点、本房间 `ClickToggleEffectFeature`、plan 的 `clickParticle`/`clickParticleSound`
- 参考实现：`Assets/Level44/Item/44_147.prefab`。

## plan 字段

| 字段 | 要求 |
|---|---|
| `clickParticle` | 仅在 `click` 含「单击可打开/关闭XX」类开关描述、且 `particle1..3` 给出 `ITEM_xxx` 粒子预制体名时由模型填写（如 44_147 吹风机填 `ITEM_Dryer`）；其余行保持空串。**不要误填到拖拽用的 `dragParticle`。** |
| `clickParticleSound` | 单击打开时持续播放的循环音效名（如 `object_hair_dryer_loop`），PRD 明确要求时填写；默认空串 |

## 生成器自动部分（`EnsureClickEffect`）

读 plan 的 `clickParticle`/`clickParticleSound`，补透明 `btn1`、把公共粒子预制体实例化到根节点下（默认 `active=false`）并挂本房间 `ClickToggleEffectFeature`。

| 项 | 要求 |
|---|---|
| 组件 | `ClickToggleEffectFeature`（`Assets/Level{N}/Script/Features/ClickToggleEffectFeature.cs`，命名空间 `Level{N}.Features`）挂根节点；缺文件时生成器只告警不挂组件，需从 Level44 复制并改命名空间，**不要放到公共层** |
| `btn1` | 根节点直接子节点，透明 Image（`alpha=0`、`raycastTarget=1`）+ `Button(Transition=None)` + `ClickButton(index=预制件名)`，尺寸位置对齐 `icon`，并放在最后一位避免被粒子节点挡住点击 |
| 粒子子节点 | 名字固定为 `clickParticle` 值（如 `ITEM_Dryer`），从 `Assets/MainApp/Effect/ParticlePrefab` 公共层查找（**优先带 `UIParticle` 的 `UIPrefabs` 版本**，同 `drag-effect.md` 粒子查找规则），挂在根节点下、锚点居中、`(0,0)`、缩放 1、默认 `active=false` |
| 组件字段 | `toggleButton=btn1.Button`、`effectRoot=粒子节点`、`statusIndex=1`（占 `statuses[0]`，1 开 / 0 关）、`clickSound` 默认空、`loopSound=clickParticleSound` |
| 行为 | 点击切换开/关：开时激活 `effectRoot`、按粒子类型持续播放（`UIParticle.Play()+StartEmission()`、`Particle2DUGUI.ResetParticle()+Play()`、原生 `ParticleSystem.Play(false)`）并循环播放 `loopSound`；关时停止发射/清空/隐藏粒子并停止循环音；`OnDisable` 收尾并丢弃迟到的音效回调 |
| 存档 | 占 `statuses[0]`（`statusIndex=1`），1 开 / 0 关；`OnLoadStatus` 只恢复粒子持续发射，不爆破、不播音效、不写存档 |
| 差异 | 与 `DragEffectFeature` 不同：单击开关特效在**点击**时启停并持久保存状态，不随拖拽开始/结束启停；不要同时挂 `DragEffectFeature` 实现单击开关 |

## 组合与冲突

- 柜门/抽屉开合（`click` 含「单击可打开/关闭柜门/抽屉」）走 `cabinet-open-close.md`，不要用本卡。
- 灯具的打开/关闭（`light=true`）走 `lamp.md`，不要用本卡充当灯具粒子。
- 与 `screen-cycle`、`unwrap`、`click-spawn` 同时命中时按语义区分；若 `click` 同时提到开关粒子和其他点击行为，先确认主语义避免重复 `btn1` 冲突。
- 粒子查找优先级：`UIPrefabs`/带 `UIParticle` 版本优先；无 UI 版才回退 `Prefabs` 原生版。

## 人工补齐

- `btn1` 范围、粒子位置/缩放/层级按美术与交互实测微调。
- 本房间 `ClickToggleEffectFeature.cs` 副本。

## 验收点

- [ ] `matchedRules` 含 `click-toggle-effect`；`clickParticle` 非空且来自粒子列 `ITEM_xxx`，未误填 `dragParticle`。
- [ ] 根节点有 `btn1`（最后一位、对齐 icon）与粒子子节点、`ClickToggleEffectFeature` 字段回填。
- [ ] 存档位 `statuses[0]` 未被其它功能冲突占用。
- [ ] 本房间 Feature 副本存在；无跨房间引用。
- [ ] `btn1` 范围、粒子位置已列入人工待补清单。
