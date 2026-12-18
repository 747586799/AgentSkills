# 关键词规则卡：btn-flip（装修模式翻转按钮）

- 规则 id：`btn-flip`
- 触发来源：`flip`（PRD「装修模式下能否翻转」= `Y`）
- 适用：`kind=furniture`
- 产物摘要：`icon/btnFlip`（默认隐藏）、`Button`、`ButtonScale`、`NightLight`、`DragFurniture{N}.btnFlip`
- 参考：`Assets/Level35/Furniture2/35_2096.prefab`。
- **已由生成器自动处理**（`RoomPrdPrefabGenerator.EnsureBtnFlip`）：`flip=Y` 时按下表建节点并回填引用，`flip=N` 时删掉模板继承来的 `btnFlip`。下表是生成结果与人工校验的基准。

## 结构要求

| 项 | 要求 |
|---|---|
| 节点 | `btnFlip`，挂在 **`icon` 下**（不是根节点子节点），名字固定；**默认 `active=false`**（`DragFurniture{N}` 在装修模式按 `isDecorate && !notDecorate && !notFlip` 自行打开） |
| RectTransform | `263×268`（固定尺寸），`x=0` 居中，`y = icon 高 / 2 + 206`（即 icon 顶部再往上 206） |
| 自身 `Image` | sprite 用公共资源 `Assets/MainApp/UI/Button/23.png`，`color.a ≈ 0.0039`（1/255，只做点击命中），`raycastTarget=1` |
| `Button` | `Transition = None`，`TargetGraphic = 自身 Image` |
| `ButtonScale` | `Assets/Packages/GameKit/Utils/ButtonScale.cs`：`type=0`、`baseScale=0`、`changeScale=0.1`、`during=0.5`、`on=1` |
| 子节点 `Image` | 必须有一层同名 `Image` 子节点：`263×268 @ (0,0)`、同 sprite（23.png）、`color.a=1`、`raycastTarget=0`，挂 `NightLight`（`Assets/Script/NightLight.cs`，夜间呼吸发光）——**真正显示翻转图标的是这一层**，父节点那层只是透明命中区 |
| 引用 | 必须回填 `DragFurniture{N}.btnFlip` 指向 `btnFlip` 节点 |

## 注意与人工校验

- **默认关闭**：预制件里 `btnFlip` 必须是 `active=false`，进入装修模式后由 `DragFurniture{N}` 打开；保持默认激活会在非装修模式下也露出翻转按钮（还可能挡住别的东西的点击）。
- **不要挂 `ClickButton`**：翻转由 `DragFurniture` 在 `Awake` 里自己绑 `Button.onClick`，多挂 ClickButton 会额外走 ClickEvent 分发。
- 生成器实测：44_84 `y=432.5`（453/2+206）、44_101 `y=657.5`（903/2+206）、44_106 `y=516.5`（621/2+206）、44_108 `y=430.5`（449/2+206），均已写入 23.png + ButtonScale + NightLight 并回填 `btnFlip`。
- 参考件 35_2096：美术 `442×733`（`icon @ (-85, 335)`）、`btnFlip 263×268 @ (0, 572)`＝`733/2 + 206`，其下 `Image` 层 `alpha=1` 并挂 `NightLight`。

## 组合与冲突

- `flip=N` 时必须删除模板继承的 `btnFlip` 并清空引用，避免残留。
- 与柜门/抽屉等其它 `icon` 子节点共用时保持 `btnFlip` 层级/位置在 icon 顶部之外，不遮挡内部交互。
- 与 `通用_朝向变化` 无关（`direct` 是物品拖拽朝向，不是翻转按钮）。

## 验收点

- [ ] `matchedRules` 含 `btn-flip`；`flip` 与 PRD「装修模式下能否翻转」一致。
- [ ] `flip=Y`：`btnFlip` 位于 `icon` 下、默认 `active=false`、尺寸/位置公式正确、有 `ButtonScale` 与子层 `NightLight`（alpha=1）、`DragFurniture.btnFlip` 已回填、未挂 `ClickButton`。
- [ ] `flip=N`：模板继承的 `btnFlip` 已删除且引用清空。
