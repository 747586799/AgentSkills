# 关键词规则卡：food（食物 / 食物堆叠 / 拆袋包装食物）

- 规则 id：`food`
- 触发来源：`commonRule`
- 触发词：`通用_吃`、`通用_食物堆叠`、`通用_拆袋`（食物包装行如 44_71~74、35_2031）、`通用_切`（切片扩展，人工）
- 适用：`kind=item`
- 产物摘要：`FoodComponent`（公共层）、`Raw`/`Cooked`/`Pack`/`RawPiece`/`CookedPiece`/`additive`/`foodCollider`、根节点底边 pivot + 底部薄条碰撞盒；`triggerType=Range` + `triggerPos` 子节点 + `dragOffset=(0,50)`（阶段 5 按最终组件重算）
- 参考实现：`Assets/Script/NewDecorate/FoodComponent.cs`（`[RequireComponent(typeof(UGUIDrag), typeof(DragItem))]`）；`Assets/Level8/Editor/Level8ProductionBuilder.cs` 的 `MakeFood` + `FoodComponent.InitLayout`（如 `8_1075.prefab`），以及 `35_2026.prefab`、`36_160.prefab`、`36_68.prefab`、`35_2031.prefab`（拆袋包装食物）。

## 触发与 plan 字段

- `plan_assets.py` 不自动置食物标记，模型在阶段 3 读 `commonRule` 判断；命中后把 `food` 加入 `matchedRules`。
- 若同一行 `click` 含拆袋描述，还需 `keywords/unwrap.md`，填 `clickUnwrapItemId`：产出物品的 PRD id **必须由用户明确指出；用户未给出时必须先询问，禁止猜测或留空直接生成**。

## 结构与字段要求

**基础结构由生成器自动处理**（`RoomPrdPrefabGenerator.EnsureFood`，在 `ApplyDragTrigger` 之前执行）。

| 项 | 要求 |
|---|---|
| 根节点 | `pivot=(0.5, 0)`（底边中心，FoodComponent 布局约定）；`Image` 透明（alpha=0、raycastTarget=1）；`BoxCollider2D` 为底部薄条 `size=(w,10)`、`offset=(0,5)`、`isTrigger=1`；`DragItem.ColLayers` 含 `0,3,4`；`DragTool.canEat` 同步 `通用_吃` |
| `icon` | 保留贴图但默认隐藏（`active=false`），仅作备用/兼容 `InitLayout` |
| `Raw`（当前显示状态） | 根节点子节点；锚点底边中心 `(0.5,0)`、`pivot=(0.5,0.5)`、`anchoredPosition=(0,h/2)`、`sizeDelta=(w,h)`；`Image` 用 `{编号}.png`、`color` 白色 alpha=1、raycastTarget=0；`active=true` |
| `Cooked` | 与 `Raw` 同尺寸同位置；`active=false`、`Image.color` alpha=0；贴图若有 `{编号}_1.png` 用之，否则复用 `{编号}.png` |
| `RawPiece` / `CookedPiece` / `Pack` | 只有 `通用_切`/加热切片、`通用_拆袋` 等规则才需要；基础食物可不建。`通用_切` 行在同一预制件内配置 `RawPiece`/`CookedPiece`（默认隐藏、`Image.color` 按生熟设置；若 PRD 另有切开形态独立编号如 `43_66`，完整形态 `43_65` 直接复用其贴图，切开时由 `FoodComponent.CutFood()` 切换状态节点并刷新根尺寸与 `foodCollider`，**不会销毁/生成另一个预制件**；刀具端配置见 [kitchen-knife.md](kitchen-knife.md)）。`通用_拆袋` 行由 `EnsureFood` 按 35_2031 建 `Pack`（`active=true`、整包图 `{编号}.png`、`sizeDelta=(根宽,根高)`），`Raw`/`Cooked` 改用 `{编号}_1.png` 的贴图尺寸且 `active=false`（拆袋点击仍由 `UnwrapFeature` 生成内容物并删除包装） |
| `additive` | 空 `RectTransform`，锚点底边 `(0.5,0)`、`pivot=(0.5,0)`、`sizeDelta=(0,0)`、`anchoredPosition=(0,0)`；堆叠上去的食物会挂在这里，按底层食物 `topFoodPositionRate` 决定高度 |
| `foodCollider` | 子节点，`BoxCollider2D`：`size=(w,h)`、`offset=(0,0)`、`isTrigger=1`、Layer 5；用于食物之间合成/堆叠命中，运行时 `RefreshFoodRootRectSize` 会按当前状态节点刷新尺寸与 offset |
| `triggerPos` 与 `UGUIDrag` | 子节点 `triggerPos`（1×1 @ (0,0)）；`triggerType=Range`、`triggerRange=(根宽,根高)×0.00244`、`triggerPos` 指向该节点、`dragOffset=(0,50)`（由「物品 triggerType 规则」自动生成） |
| `FoodComponent` | `canEat = 含通用_吃`、`canStack = 含通用_食物堆叠`、`isSameForm=true`、`topFoodPositionRate=0.5`、`stackAngle=0`、`customCombineArea=false`、`customEvent=false`、`rawId/cookedId=预制件名`、`rawPieceId/cookedPieceId/packId=""`；`通用_拆袋` 行参考 35_2031：`isSameForm=false`、`customEvent=true`、`packId=预制件名`、`rawId/cookedId=clickUnwrapItemId 对应预制件名`（如 44_71~74 填 `44_127`）；`primaryColor`/`secondColor`/`packPrimaryColor`/`packSecondColor` 用于堆叠烟雾与食用粒子，**默认白色；需要配色时允许读取食物对应贴图取颜色面积最宽的颜色（副色取次大或按美术微调）**（如 44_168 甜甜圈：主色棕 `#874221`、副色蓝 `#A9C2E7`） |

## 行为与存档

- **吃**：拖到角色 `Mouth` / `AnimalMouth` 松手 → `FoodComponent.TryEat` 播放缩小 1 秒、`character_eat_`、`PlayEatAnim` 与角色 `dropfood` 粒子（即 PRD `NPC_Eat` 吃粒子），随后销毁并上报删除；`DragTool.canEat` 仅保留给老的吃逻辑/统计。
- **食物堆叠**：食物拖到另一个食物的 `foodCollider` 上且双方 `canStack=true` → `AddFood` 把被拖食物挂到底层食物 `additive` 下，`localPosition.y = 底层高度 × topFoodPositionRate`；烟雾粒子 `ITEM_FoodStack` 不在预制件里固定，运行时从 `newUIController.transform.Find("Menu/UIParticle/ITEM_FoodStack")` 实例化（Level44 场景的 `Menu` 预制件已带该模板），预制件无需自带粒子节点；叠在上面的食物会跟随底层一起拖动/整组食用。
- **存档位**：`FoodComponent` 用 `statuses[1]` 存食物状态（`Pack/Raw/Cooked/RawPiece/CookedPiece`）、`statuses[2]` 存熟度 alpha；没有状态时默认 `Raw`。与饮品（`statuses[0]` 颜色、`statuses[1]` 液体类型）不同，两者一般不会在同一物品上同时出现。

## 生成器自动部分与人工项

- 生成器只自动做基础食物（`Raw`/`Cooked`/`additive`/`foodCollider` + `FoodComponent`，根节点布局按上表）与 `通用_拆袋` 的 `Pack` 状态（参考 35_2031），且**颜色字段默认写白色**。
- `通用_拆袋` 的拆袋点击由 `UnwrapFeature` 承担时无需 `FoodPackageFeature`；Pack 按钮/OpenPackage 与 `FoodPackageFeature`、加热变色、切割（`RawPiece`/`CookedPiece`，`通用_切`）、合成 `combinationList` 等扩展规则仍需按对应房间参考人工补。
- **取色并主动回写（必须执行）**：生成后对所有食物预制件读取贴图并回写 `primaryColor`/`secondColor`（Alpha 恒为 1）；统计像素占比时**必须过滤透明像素（`alpha <= 180`）与黑色描边/过暗像素（亮度 `< 45` 或 `max(r,g,b) < 55`）**，按色桶（如 16 阶）聚类取面积最大的颜色作为主色、与主色欧氏距离 ≥ 40 的次大聚类代表色作为副色。拆袋包装食物的 `packPrimaryColor`/`packSecondColor` 取包装贴图，`primaryColor`/`secondColor` 取对应内容物贴图（如有）。

## 组合与冲突（重点）

- **`通用_拆袋` + `通用_吃`（或同行含 `通用_食物堆叠`）**：源物品必须**同时**按食物处理：`FoodComponent` 的 `Pack` 状态 + `UnwrapFeature` 并存（参考 35_2031、44_71~74 咖啡袋/咖啡罐）。**不要因为 `clickUnwrapItemId` 非空就跳过食物结构**。拆袋点击由 `UnwrapFeature` 生成 `clickUnwrapItemId` 对应内容物并删除包装本体。
- `通用_拆袋` 行如果只有拆袋没有吃/食物堆叠，也要检查是否需要食物 `Pack` 结构：按原 skill 的 `EnsureFood` 对 `通用_拆袋` 建 `Pack`；若 PRD 行完全不是食物（如普通包装），按 `unwrap.md` 单独处理。
- 与 `通用_喝`：食物和饮品通常不同时出现；若 PRD 同时标注两者，先与策划/用户确认形态，不要硬叠两套根布局。
- `triggerType`：阶段 5 按最终组件重算为 `Range`，根尺寸 × 0.00244；长条食物按 `(高, 宽)` 对调；食物需 1×1 `triggerPos` 子节点和 `dragOffset=(0,50)`。

## 验收点

- [ ] 根 pivot 为 `(0.5, 0)`，根 `BoxCollider2D` 为底部薄条 `(w,10) @ (0,5)`（不能做成居中根）。
- [ ] `Raw`/`Cooked`/`additive`/`foodCollider` 齐全；`通用_拆袋` 行有 `Pack` 状态且 `Raw`/`Cooked` 改为 `_1.png`、隐藏。
- [ ] `FoodComponent` 字段 `canEat`/`canStack`/`rawId`/`cookedId`/`packId` 与 PRD 一致；拆袋行 `rawId/cookedId = clickUnwrapItemId` 对应预制件名。
- [ ] 命中 `通用_拆袋` 时已走 `unwrap.md`，`clickUnwrapItemId` 来自用户确认。
- [ ] `primaryColor`/`secondColor` 人工配色已列入待补清单。
- [ ] `triggerType=Range`、存在 `triggerPos` 子节点、`dragOffset=(0,50)`。
