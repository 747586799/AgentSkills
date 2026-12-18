# 关键词规则卡：hold-workout（手持后播放一次性动作，如举哑铃）

- 规则 id：`hold-workout`
- 触发来源：`dragEffect`（或 `npcAnim`）
- 触发条件：出现类似 **「拖动到模特手持后触发举哑铃，动作持续 1 个回合后，恢复普通手持状态」** 的描述。
- 适用：`kind=item`
- 产物摘要：本房间 `DumbbellWorkoutFeature`、plan 的 `holdWorkout`/`workoutAnimIndex`/`workoutPlayCount`/`keepWorldRotation`
- 参考实现：`Assets/Level44/Script/Features/DumbbellWorkoutFeature.cs` + `Assets/Level44/Item/44_4.prefab`。
- 实现方式：**物品侧 Feature**，挂在物品根节点，不改角色/NPC 预制件。

## plan 字段填写规则

`holdWorkout` 只在 `dragEffect`（或 `npcAnim`）出现上述描述时由模型置 `true`，其余行保持 `false`。

- 触发动作是举哑铃且 PRD 未给其他动画 → `workoutAnimIndex` 留默认 `22`；PRD 明确是别的动作时，按 `animationNames` 索引填写（`22 = 22juyalin`，`23 = 23manpao`；注意 `animationNames` 含 0 号空位）。
- PRD 写「持续一个回合」→ `workoutPlayCount = 1`；写两个回合 → `2`，以此类推。
- PRD 要求物品在动作期间保持水平/朝向不变 → `keepWorldRotation = true`（默认）；要求跟手旋转 → `false`。
- 其余行 `holdWorkout` 保持 `false`，生成器不会加任何手持动作组件。

## 组件与字段要求

| 配置 | 要求 |
|---|---|
| 所在程序集 | `Assets/Level{N}/Script/Features/DumbbellWorkoutFeature.cs`，命名空间 `Level{N}.Features`；缺文件时生成器只告警不挂组件，需从 Level44 复制并改命名空间 |
| 挂载位置 | 物品根节点（必须同时有 `DragItem{N}`），不要挂到手/角色上 |
| `workoutAnimIndex` | 人形 Body 动画 `22 = 22juyalin`（`animationNames` 含 0 号空位）；跑步类 `23 = 23manpao` |
| `playCount` | 播放回合数，PRD「1 个回合」= 1 |
| `settleDelay` | 进手后延迟，默认 `0.2s`，等普通手持姿势混合完成 |
| `keepWorldRotation` | 动作期间保持物品世界角度不随手部旋转，默认 `true`；通过 `[DefaultExecutionOrder(10000)]` 的 `LateUpdate` 反向抵消手骨旋转，结束平滑回正 |
| 事件 | `IDragItemEndDragHandler` 判断父节点 `HandL`/`HandR`；`IDragItemDropFromHandHandler`/`IDragItemBeginDragHandler` 取消 |

## 运行逻辑（Feature 内已实现，房间接入时不要重复写）

- 进手后延迟 `settleDelay`，再次校验仍在同一只手，才播放。
- 在 `HoldItem` 轨上**只对持物手臂骨骼**播 `workoutAnimIndex`（`HandL→LeftHand`、`HandR→RightHand`、双手持物→`TwoHand`）；另一只手继续走 Base 普通待机，避免空手也跟着举。
- 按 `动画时长 × playCount` 回调，调 `ChangeHandleAnim` 恢复 2/3/4 号普通手持姿势；可坐/睡眠、跑步机/自行车、宠物/婴儿、双手重复触发都会跳过。
- 读档恢复手持不触发；不在 `OnLoadStatus` 里播动作。

## 生成器自动部分（`EnsureHoldWorkout`）

只读 `holdWorkout` / `workoutAnimIndex` / `workoutPlayCount` / `keepWorldRotation`；`holdWorkout=true` 时补挂本房间 `DumbbellWorkoutFeature` 并回填字段，找不到类型时告警。不会替房间创建 Feature 源码，也不会改角色预制件。

## 人工补齐与硬约束

- 复制 Feature 到目标房间（改命名空间）；按 PRD 确认动画索引与回合数；分别测试左手/右手进手，必要时调 `settleDelay`。
- 只有 PRD 明确写了「拖动到模特手持后触发 XX 动作，持续 N 个回合后恢复普通手持」才把 `holdWorkout` 置 `true`；禁止改角色预制件或把动画写进 `DragItem{N}`。

## 组合与冲突

- `dragEffect` 同一句可能同时提到其它效果；按语义只把动作描述给本卡，颜色/粒子等参数不填到这里。
- 物品同时是饮品/食物等：按最终组件在阶段 5 重算 `triggerType`；本 Feature 本身不应把普通物品变成 `Range`（除非另有 Food/Drink/Book/LongItem 组件）。

## 验收点

- [ ] `matchedRules` 含 `hold-workout`；`holdWorkout=true`，`workoutAnimIndex`/`workoutPlayCount`/`keepWorldRotation` 与 PRD 一致。
- [ ] 根节点挂 `DumbbellWorkoutFeature`，字段已回填；不挂到角色/NPC。
- [ ] 本房间 Feature 副本存在；无跨房间引用。
- [ ] 左右手进手测试与 `settleDelay` 已列入联调项。
