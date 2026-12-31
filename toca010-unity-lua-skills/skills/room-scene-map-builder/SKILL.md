---
name: room-scene-map-builder
description: 按房间背景切片与效果图拼接地图场景并布置 wall、floor、blockmask、floormask、bg/block/Image_x 以及 checkPointL/checkPointR、sunLeftX/sunRightX。当用户要求新建/重建房间场景底图、拼接背景切片、生成碰撞遮罩、或校准场景边界与日夜天空滑动范围时使用。
---

# 房间场景地图拼接与碰撞遮罩布置

用于将 `Assets/Level{N}/Texture/bg` 下的切片图与效果图组装为可交互的 Unity 房间场景（`Level{N}Page_1/2.unity`），完成：
- `bg/sun`、`bg/moon`、`bg/wallbg_01..N` 拼接
- `checkPointL`、`checkPointR` 与 `NewUIController.sunLeftX` / `sunRightX` 配置
- `wall`、`floor` 多边形碰撞体
- `bg/block` 下的 `Image_1..M`（顶部实体墙 `raycastTarget` 遮挡）、`blockmask`、`floormask`
- `WaterPool` 等特殊水体区域多边形（按需）

## 输入与隔离原则

- **主数据源**：`Assets/Level{N}/Texture/bg/{背景|白天|夜晚}/bg_01..N`（纯背景图，无家具/角色遮挡）。
- **辅助参考**：`Assets/Level{N}/效果图*.jpg`（仅用于判断门、窗、泳池、功能区语义；不得直接从效果图反推被家具挡住的踢脚线/插座坐标）。
- **房间隔离**：禁止直接复制其他房间（`Level{M}`）或其他楼层的坐标与多边形；仅复用通用结构与脚本约定（`NewUIController`、`DragItem`、`DragFurniture`、`Collider2DTool`）。
- **冗余切件处理**：`隔断/`、`墙角线/` 及零散编号图（如 `01_1`、`04_x`）先确认是否挂在家具预制件或合并进底图，不要盲目叠入场景。

## 场景层级与坐标约定

```
GameUI (NewUIController: sunLeftX, sunRightX)
└─ BG/Scroll View/Viewport/Content  (sizeDelta.x = N * tileW, height = 2048)
   ├─ bg                            (anchoredPosition = bgPos)
   │  ├─ sun_1 / moon_1
   │  ├─ sky
   │  ├─ sun/Wallbg_01..N           (白天切片)
   │  ├─ moon/Wallbg_01..N          (夜晚切片)
   │  ├─ WeatherBackRoot
   │  ├─ block                      (Image_1..M + blockmask + floormask)
   │  └─ wallbg_01..N               (背景切片，置于 block 之后)
   ├─ wall                          (PolygonCollider2D + Collider2DTool, colLayer="1")
   ├─ floor                         (PolygonCollider2D + Collider2DTool, colLayer="0")
   ├─ WaterPool                     (按需，PolygonCollider2D)
   ├─ checkPointL                   (左滚动边界)
   └─ checkPointR                   (右滚动边界)
```

### 坐标系换算

- 设切片共 `N` 张，单张尺寸 `tileW × 2048`，总宽 `totalW = N * tileW`。
- `wall`、`floor`、`bg` 通常共享相同 `anchoredPosition`（记为 `bgPos`），因此以下几何坐标统一使用 **`bg` 本地坐标**。
- 已知 `checkPointL = (-totalW / 2, 0)`、`checkPointR = (+totalW / 2, 0)`：
  - `bg` 本地左边界 `leftX = checkPointL.x - bgPos.x`
  - `bg` 本地右边界 `rightX = leftX + totalW`
  - 第 `i` 张（`0`-indexed）切片中心：`x = leftX + tileW / 2 + i * tileW`，`y = 0`，`sizeDelta = (tileW, 2048)`。
- `WaterPool` 等子节点若 `anchoredPosition` 与 `bgPos` 不同，写入顶点时需减去偏移 `nodePos - bgPos`。

## 关键参数填写

### 1. `checkPointL` / `checkPointR`

- 位于 `Content` 下，定义场景左右滚动与边界检查范围（`NewUIController.cs` 通过 `GameObject.Find("checkPointL/R")` 读取）。
- 设为对称覆盖全图宽度：
  - `checkPointL.anchoredPosition = (-totalW / 2f, 0f)`
  - `checkPointR.anchoredPosition = (+totalW / 2f, 0f)`
- 若有多楼层且宽度不同，需按当前楼层 `totalW` 各自校准。

### 2. `sunLeftX` / `sunRightX`

- 位于 `GameUI` 的 `NewUIController` 组件上，控制日夜太阳/月亮图标（`bg/sky`）随滚动视差移动：
  ```csharp
  float maxContentMove = cont.sizeDelta.x - gameUI.sizeDelta.x;
  sunMoveRatio = (sunRightX - sunLeftX) / maxContentMove;
  sky.SetLocalPosX(sunLeftX - sunMoveRatio * cont.anchoredPosition.x - sky.parent.anchoredPosition.x);
  ```
- 填写原则：
  - 滑到最左（`cont.x = 0`）时，太阳位于最左侧户外/开窗可见天区的目标 `x`（在 `Content` 坐标系下，通常略大于或接近 `checkPointL.x`）。
  - 滑到最右（`cont.x = -maxContentMove`）时，太阳位于最右侧开窗/户外可见天区的目标 `x`（通常略小于或接近 `checkPointR.x`）。
  - 写入后在 Unity PlayMode 左右拖动卷轴，确认太阳/月亮始终落在天空/窗户可视范围内且不穿帮。

## 执行流程

### 0. 先读取场景锚点参数（仅查 `Content` 子树）

- 在生成网格图之前，**先读取**目标场景中的关键参数：`Content.sizeDelta`、`bg/wall/floor` 的 `anchoredPosition`（即 `bgPos`）、`checkPointL/R`、`WaterPool.anchoredPosition`、`NewUIController.sunLeftX / sunRightX`。
- **禁止**导出整棵 `GameUI` 层级（`Menu`、`EmojiList`、`ActionScroll` 等无关节点会产生上百 KB 输出并导致截断）；检查层级时只遍历 `BG/Scroll View/Viewport/Content` 子树（必要时限制深度）。
- 若通过 Unity `execute_code`（`codedom`/C# 6）执行脚本，不要使用局部函数；Python 图像处理脚本默认只依赖标准库与 `PIL`，不要假设环境已安装 `numpy`。

### 1. 生成 `bg` 本地坐标网格参考图

- **必须先拿到步骤 0 的 `bgPos` 与 `totalW`**，按 `leftX = -totalW / 2 - bgPos.x` 计算后再画网格，避免坐标系错位导致重出整套网格图。
- 用 Python（纯 `PIL`）将 `白天/bg_01..N` 与 `背景/bg_01..N` 合成（1/4 缩放），叠加 `bg` 本地坐标网格（每 `500` / `1000` 画竖线，每 `200` / `400` 画横线），按每 3 张切为若干分段高清图逐张检查读点：
  - 记录每块区域的地面/墙面交界线、门柱、斜墙、窗口、门洞、泳池、凉亭柱子、踢脚线、插座与顶部管道坐标。

### 2. 拼接底图与日夜层

- 在 `bg/sun` 下创建 `Wallbg_01..N`（引用 `白天/bg_01..N`），在 `bg/moon` 下创建 `Wallbg_01..N`（引用 `夜晚/bg_01..N`）。
- 在 `bg` 下（`block` 节点之后）创建 `wallbg_01..N`（引用 `背景/bg_01..N`，注意 jpg/png 混合扩展名）。
- 所有 `Image` 关闭 `raycastTarget = false`，`sizeDelta = (tileW, 2048)`。
- 同步填写 `checkPointL`、`checkPointR` 与 `NewUIController.sunLeftX` / `sunRightX`。

### 3. 布置 `floor` 与 `wall`

- `floor`（`colLayer = "0"`）：沿墙地交界线、户外矮墙底、立柱凹口、隔断斜切口、玄关斜墙闭合到底边 `y = -1024`。
- `wall`（`colLayer = "1"`）：覆盖顶边 `y = 1024` 到墙地交界线的室内/可贴墙范围；细节禁区由 `blockmask` 挖除。

### 4. 布置 `bg/block`

#### 4.1 `Image_1..M`（顶部实体墙 `raycastTarget`）

- 作用：挡住室内实体墙顶部区域，避免点击穿透到后方 `sky`/天气层。
- 参数：`sprite = null`、`color = (1, 1, 1, 1/255)`、`raycastTarget = true`。
- 范围：常规室内墙 `y = 729, height = 600`（覆盖 `y ∈ [429, 1029]`）；门洞上方等矮墙按实际高度收窄。
- **避开**户外天空、落地窗、拱窗、门洞开窗处。

#### 4.2 `blockmask`（`colLayer = "1"`，名称必须精确为 `"blockmask"`）

- 代码按精确名 `tran.name == "blockmask"` 匹配（`DragItem.cs`、`DragFurniture.cs`），**禁止改名加后缀**（如 `blockmask_1`）。
- 推荐**按功能块拆分为简单凸多边形**（易维护、无自交风险；纯矩形可优先 `BoxCollider2D`），尽量减少相邻块大面积重叠以降低 `blockNum++ / --` 重复触发。
- 必查清单：
  1. 左右世界边界极窄防拖出墙（宽 ~10px）
  2. 户外天空、矮墙/围墙与推拉门外沿
  3. 落地窗、拱窗、门框（双开门注意左右门脚下探到门槛线）
  4. 房间隔断立柱
  5. 全屋墙面底部踢脚线窄条
  6. 墙面插座（逐个独立小矩形）
  7. 吊顶管道 / 特殊装饰障碍
  8. 右侧/左侧斜墙与室外花园不可挂物区

#### 4.3 `floormask`（`colLayer = "0"`，名称必须精确为 `"floormask"`）

- 代码按精确名 `tran.name == "floormask"` 匹配，**禁止改名加后缀**。
- 必查清单：
  1. 泳池 / 水池透视区域（同步更新 `WaterPool` 多边形，注意本地坐标偏移）
  2. 入户门 / 双开门门槛下沿窄条（防止家具堵死门洞）
  3. 室外出口台阶缝隙

### 5. 叠加渲染自检与微调

- 保存场景后，用 Python 从 `.unity` YAML 中解析 `floor`、`wall`、`WaterPool`、`floormask`、`blockmask` 顶点，叠加回合成背景图输出分段预览图（绿=floor、蓝=wall、红=blockmask、黄=floormask、青=WaterPool）。
- 逐段核查并修平：
  - 门框脚、立柱底部是否对齐地板线
  - 踢脚线、插座是否紧贴实际贴图
  - 泳池、斜墙、凉亭柱凹口是否留白合理
- 修正后再次 `SaveScene`；复核图只需裁剪发生修改的分段或局部区域（并可适当降低查看分辨率以减少上下文消耗），最后提示用户在 Unity PlayMode 中拖家具/角色验收边缘手感与日夜太阳滚动位置。

## 预期精度与边界

- **底图 / 日夜拼接**：95%~100%（等距像素对齐）
- **`floor` / `wall` 大轮廓**：85%~90%
- **`blockmask` / `floormask`**：初版 75%~85%；2.5D 透视留白、极细门槛与最终拖拽手感建议在 Unity Scene 中人工微调收尾。
