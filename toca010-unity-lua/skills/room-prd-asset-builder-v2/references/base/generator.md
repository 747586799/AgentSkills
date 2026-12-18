# 生成器与资产落位工作流

## 1. 脚本入口

```bash
# 阶段 0：抽取 PRD
python3 .trae/skills/room-prd-asset-builder-v2/scripts/prd_extract.py <prd.xlsx> -o /tmp/prd<房间>.json

# 阶段 1：生成计划与体检
python3 .trae/skills/room-prd-asset-builder-v2/scripts/plan_assets.py \
  --prd /tmp/prd<房间>.json --room <房间> --assets Assets --out /tmp/plan<房间>.json
```

- `prd_extract.py` 输出统一字段（`id/name/area/attr/count/inFurnitureBox/inItemBox/place/flip/canHand/click/commonRule/...`）；编号去掉 `.0`，名称中的换行压成空格。
- `plan_assets.py` 输出 `plan.json` 并打印缺失、未入箱、数量不足等体检结果。先看脚本输出，再读 `plan.json`。
- 字段含义与填写阶段见 `references/base/plan-fields.md`。

## 2. 模板选择（脚本自动，阶段 1 确认）

- 同房间同类、优先同放置位置的现有预制件。
- 灯具：优先克隆同房间灯具基准（结构见 `keywords/lamp.md`）；非灯具不克隆灯具结构，优先找同房间非灯具外壳。
- 音响：优先同房间已有音响模板；没有时从普通物品模板补结构并提示仍需 `AudioItemFeature.cs` 副本。
- 可饮用：优先同房间可饮用模板；没有时提示生成后按 `keywords/drink.md` 补节点。
- 无同属性模板时回落到同房间同类外壳，提示需按 PRD 调整结构与 Feature。
- **目标预制件已存在时一律跳过生成**：不删除、不覆盖、不改名、不改字段；只有用户明确说「重新生成 / 覆盖 / 删除重建」时才允许替换，并且先列出受影响文件清单再执行。

## 3. 在 Unity 里生成预制件（写操作，仅明确要求时执行）

打开 `Tools/房间生成/按 PRD 计划生成预制件`（`Assets/Editor/RoomPrdPrefabGenerator.cs`），把阶段 3 填好的 `plan.json` 拖到字段上执行。

它做的事（按执行顺序）：

1. 克隆同房间模板 → 解包成独立预制件 → 改名 `{房间}_{编号}` → 写入 `data.name`/`type`/`isFixed`/`canHand`/音效/灯光。
2. 按 `drink` 裁剪模板的 `drink` 饮用区（非 `通用_喝` 的物品删掉 drink 节点与模板继承的 `DrinkFeature`/`WaterCupFeature`；`通用_喝` 的物品按 `keywords/drink.md` 补 drink 判定区、`DrinkFeature`，`drinkKind=cup` 时再补 `receiveWater` 与 `WaterCupFeature`）。
3. `holdWorkout=true` 时挂本房间 `DumbbellWorkoutFeature` 并回填动作参数；`handOpen=true` 时补 `icon_1`/`icon_2` 展开外观并挂本房间 `HandPaperVisualFeature`；`screenCycle=true` 时补透明 `btn1` + `screens`/`screen0..N` 并挂本房间 `ScreenCycleFeature`。
4. `dragParticle` 非空时补粒子子节点并挂本房间 `DragEffectFeature`（`commonRule` 含 `通用_染发` 时再由 `EnsureHairDye` 配置倾倒角度、料流粒子几何、`hairDyeArea`、本房间 `HairDyeFeature`、`hairDyeColor` 粒子染色与 `{编号}_1.png` 两态 `DragVisualFeature`，见 `keywords/hair-dye.md`；`lipColor` 非空时由 `EnsureLipstick` 挂本房间 `LipColorFeature` 并写入唇色，见 `keywords/lip-color.md`）。
5. 所有物品根节点自动挂本房间 `PlacementFilterFeature`；plan 配了 `placementAllowedNames`/`placementExcludedNames` 时在 `collider`（回退 `collider_1`）挂本房间 `PlacementTargetFilter`；配了 `longItemContainer`/`keepLongItemVertical` 时在 `collider`（回退 `collider_1`）挂公共层 `LongItemPlacement`（见 `keywords/placement-filter.md`）。
6. `commonRule` 含 `通用_素材变化01_拖拽` 或 `通用_素材变化02_拖拽+放置位置` 时挂本房间 `DragVisualFeature` 并回填 `targetImage`/`restingSprite`/`draggingSprite`（见 `keywords/drag-visual.md`）。
7. `clickUnwrapItemId` 非空时补 `btn1` 并挂本房间 `UnwrapFeature`；`clickSpawnItemId` 非空时补 `btn1` 并挂本房间 `ClickSpawnFeature`（见 `keywords/unwrap.md`、`keywords/click-spawn.md`）。
8. 有同名贴图（`{编号}.png`）时把根 `Image`/`icon`/`outline` 全换成该贴图并按贴图尺寸改根节点与 `BoxCollider2D`。
9. 删掉模板 `collider_*`（家具连 `hookup` 挂点也删）、`通用_堆叠` 时建默认 `collider_1`（含 `通用_收纳` 时 `isContainer=1`；物品同样适用）、物品仅含 `通用_收纳_敞口/封口` 不堆叠时建默认 `collider` 容器（`isContainer=1`）。
10. 灯具补 `LightFeature`+`btn1`/`open`（物品灯具还会按 `{编号}_k.png` 更新亮灯图/火焰层，并按 `lightOnParticle`/`lightOffParticle` 挂燃烧/熄灭粒子）。
11. `flip=Y` 补 `btnFlip`（默认 `active=false`；`flip=N` 删掉模板继承的）。
12. 可坐家具补 `sitroom`、`特殊_垃圾桶/马桶` 补 `trashroom`/`toiletroom`。
13. 名称含「书」的物品重建书籍结构（`close`/`open` + `collider`/`size` + `BookFeature`，`triggerRange` 自动按高×宽）。
14. `通用_旋转角度03_细长类` 的物品补 `LongItemFeature` + `HandHoldInfoFeature`（按 root 宽高判断横/纵向美术并回填角度）。
15. `特殊_堆叠_盘子` 的物品补 `collider` 叠放区与 `stackMutexGroup=plate`。
16. `通用_吃`/`通用_食物堆叠` 的物品补 `FoodComponent` + `Raw`/`Cooked`/`additive`/`foodCollider`。
17. 按根节点最终挂载的组件写物品 `UGUIDrag.triggerType`（普通物品 `Point`；食物/饮品根尺寸 `Range`；书籍/细长物 `(高,宽)` 对调 `Range`，见 `base/item-base.md`）。
18. 移除模板里的其他房间脚本 → 保存并打 `level<房间>_items.unity3d` 标签。没有贴图的再人工补美术。

> 具体每个 Feature 的产物、字段、组合规则、源码路径与人工项，一律查 `references/keywords/index.md` 对应的关键词规则卡；生成器方法与规则卡的对照见 `references/generator-map.md`。

## 4. 箱体与初始摆放（写操作，仅明确要求时执行）

- **固定家具**：把预制件临时拖到场景 `Content/{wall|floor|top|carpet}` 下摆好，用 `Tools/房间生成/房间家具数据生成` 烘焙成 `Level{N}_furnituredata.json`（可勾选生成后删除场景实例）。
- **数量**：`Tools/房间生成/读取Excel生成房间Prefab` 的「同步 Small 箱内普通节点数量」，或按 `plan.json` 的 `expectedCount` 手工增删 `pos` 下同名空节点；`creationMode=smallBoxResource` 的行同样按 `prefabName`（资源名）在小箱 `pos` 下补同名空占位节点，不走生成器。
- **排布**：选中箱体 `container` 用 `GameObject/Tools/一键整理箱子内物品`；需要按美术可视化摆位时，用 `Tools/箱子工具/预制体与 pos 占位互转` 先把 `pos` 转成预制件实例，排完再转回 `pos` 占位。
- **挪箱后**：用 `Tools/箱子工具/移动大箱子位置` 补偿 `pos` 子节点坐标。
- 记住：`pos` 下是**空占位节点**，不是预制件实例；运行期按节点名从 `level<房间>_items.unity3d` 加载。

## 5. 小箱资源名物品（`creationMode=smallBoxResource`）

不建预制件、不选模板；只在 PRD 指定的 `{房间}_small_*` 小箱预制件的 `pos` 下添加同名空占位节点（数量 = `expectedCount`，只保留位置/缩放/旋转，不放实例），运行时由 `yifu` 模板生成 `DragCloth`。完整规则见 `references/keywords/smallbox-resource.md`。

## 6. 脚本能识别的“不用建预制件”情形（不要当缺失处理）

- 小箱资源名物品（`creationMode=smallBoxResource`，见上）。
- 被别的预制件内嵌或作为 `rawId` 等字段引用（如包装→内容物）。
- PRD 数量为 0 的运行期生成物（抽纸、出货商品等）。
