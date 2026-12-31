---
name: smallbox-item-arranger
description: 按 PRD 房间号、用户指定的区域→小箱映射与物品 id 自动在小箱 smallbox 的 pos 下创建/摆放占位子节点，只处理手持物品/非手持物品，只读取图片宽高、不识别图片内容。用于给指定房间的小箱补摆物品节点或按 PRD 批量整理小箱 pos 排布。
---

# 小箱 pos 子节点自动摆放

给定 PRD 与房间号，把目标物品的占位节点写入 `{房间}_small_*` 小箱预制件的 `pos` 节点下，并按图片宽高自动排布。
只改被点名的物品节点（新建或调整位置），同箱其他 `pos` 子节点保持原样。

## 硬约束：只读图片宽高，不识别图片

- 获取贴图尺寸**只能**通过脚本读取 PNG 文件头（偏移 16..24 的宽高字段），详见 `scripts/arrange_smallbox.py` 的 `parse_png_size`。
- **禁止**用 Read/视觉工具打开 PNG 去“看图”或识别图片内容；输出里只需要宽高数值。

## 用法

```bash
python3 .trae/skills/smallbox-item-arranger/scripts/arrange_smallbox.py \
  --prd <PRD.xlsx> --room <房间号> --area-box "3,4=35_small_3" --ids <物品id1,物品id2,...>

# 先预览不写入
python3 .trae/skills/smallbox-item-arranger/scripts/arrange_smallbox.py \
  --prd <PRD.xlsx> --room 35 --area-box "3,4=35_small_3" --ids clothes_206 --dry-run
```

| 参数 | 说明 |
|---|---|
| `--prd` | PRD xlsx，或 `room-prd-asset-builder/scripts/prd_extract.py` 产出的 JSON |
| `--room` | 房间号，例如 `35` |
| `--ids` | 物品 id，逗号分隔，支持 PRD 原始 id（`clothes_206`、`1046`、`glass_24`）或带房间前缀的节点名（`35_1046`）。省略时取 PRD 中所有 `inItemBox=Y` 且道具属性为 `手持物品`/`非手持物品` 的行 |
| `--area-box` | **必填（或改用 `--box`）**：用户指定的区域→小箱映射。格式 `区域号[,区域号...]=小箱`，可重复或用 `;` 分隔，小箱可写完整名 `35_small_3`、编号 `3`（即 `35_small_3`）或路径。例：`--area-box "3,4=35_small_3"` |
| `--box` | 手动指定单一小箱名/路径，所有目标强制放入该箱（优先于区域映射） |
| `--clear-all` | 用户要求“清理所有节点”时使用：先清空目标小箱 `pos` 下所有现有子节点，再按本次目标物品重新创建摆放 |
| `--assets` | 资产根目录，默认 `Assets`（贴图与预制件都相对它定位） |
| `--dry-run` | 只计算并输出结果，不修改预制件 |
| `--report` | 可选，结果 JSON 输出路径 |
| `--exposed-px` | **最低露出像素**，默认 `100`；正常按物品高度的 `2/3` 露出，物品高度小于该值时全部露出 |

执行写操作前建议先 `--dry-run` 看清单；写完后可在 Unity 中打开小箱预制件核对。

**清理所有节点**：当用户提出“清理所有节点 / 先清空小箱再摆放”时，必须加 `--clear-all`：脚本会先清空本次涉及的目标小箱 `pos` 下全部现有子节点（含未点名的旧节点），再按本次目标物品重新创建并排布；未涉及的箱子不受影响。清空数量会写入结果 `cleared` 与 `warnings`。

## 摆放规则

### 0. 物品范围与小箱归属

- **只放手持物品与非手持物品**：只接受 PRD 道具属性为 `手持物品` 或 `非手持物品` 的行；其他属性（如固定家具、非固定家具、特殊物品）直接跳过，并在结果 `skipped` 中提醒。显式 `--ids` 传入 PRD 中不存在的编号时同样跳过并提醒。
- **小箱由用户指定区域→小箱映射，不再自动按区域推断**：
  1. 取 PRD「区域」文本中的区域编号（如 `3 Reception Desk` → 3、`区域3` → 3）。
  2. 用户必须通过 `--area-box` 指定哪个区域放入哪个小箱，例如 `--area-box "3,4=35_small_3"` 表示区域 3、4 的物品都放入 `35_small_3`；多条映射可用 `;` 或重复参数。`--box` 可把所有目标强制放入单一小箱。
  3. 目标物品的区域未出现在映射中时，暂不放入并在结果 `skipped` 中提醒。
  4. 目标物品已在目标小箱的节点参与排布，缺失数量在目标小箱补建；若只有其他小箱存在同名节点，不改动旧箱，在目标小箱新建并输出确认提醒。

### 1. 节点名与数量

- 普通物品节点名：`{房间}_{PRD编号}`（如 `35_1046`）；已有变体节点（`35_1062_1` 等）按名字前缀匹配后一起参与排布。
- 穿戴/资源名物品（编号非数字开头）：节点名取资源名，`glass_` 归一为 `glasses_`（`glass_24` → `glasses_24`），不生成房间预制件。
- 数量取 PRD 行「开箱后房间内道具的数量」`count`（至少 1）；已有节点数量不足才补建，多出的旧节点不自动删除。`pos` 下写的是空占位节点（只有 RectTransform），不是预制件实例。
- **数量 > 1 时的变体判断与分配**：
  - 扫描房间 `Item`/`Item2`/`Furniture`/`Furniture2` 下是否存在 `{base}.prefab` 与 `{base}_{数字}.prefab`（穿戴资源名物品视为无变体）。
  - **有变体**（变体数 > 1）：按变体顺序（基础名、`_1`、`_2`…）**平均分配**总数量（无法整除时余数依次分给排在前面的变体，并在 `warnings` 中提示）。已有节点保留不删，只按各变体缺口补建缺失数量；若已有节点总数已满足需求但分布不均，会在 `warnings` 中提醒。
  - **无变体**（变体数 ≤ 1）：按正常流程沿用基础名补建摆放，**并在返回结果中通知用户**（写入报告 `noVariantNotices`、`warnings` 及控制台提示）。

### 2. 图片宽高解析（只取宽高）

| 物品类型 | 尺寸来源 |
|---|---|
| 有预制体的普通物品 | 读 `{节点名}.prefab`（找不到时回退基础名）里 `icon` 节点 Image 的 `m_Sprite`，按 guid 映射到房间 `Texture*` 下的 PNG 读宽高；再兜底按编号找同名 PNG |
| 衣物（`clothes_*`，以及 `babyclothes`/`earring`/`backdecoration`/`outfit`/`top`/`bottom`/`coat`/`dress`/`skirt` 等可折叠类） | 按折叠态图片：`Assets/MainApp/UI/costume/clothes/folder/{index}.png`（其他类型按对应 `folder`/`folded` 目录） |
| 其他穿戴前缀（`glasses_*`、`hat_*`、`crown_*`、`necklace_*`、`hand_*` 等） | 按实际显示图：`Assets/MainApp/UI/costume/{type}/icon/{index}.png`，再回退 `{type}/{index}.png` 等；PRD 写 `hats_*` 时按目录 `hat` 查找 |

找不到穿戴目录图时不回退到房间 `Texture*` 查找，直接跳过该物品并在结果 `skipped` 与提示中提醒用户（如 `clothes_264/348/359`）。
找不到图片或预制件时不摆放，并写入结果提醒。

### 3. 纵向 y：露出 2/3 + 最低露出像素 + 不超出箱底（对齐物品真实 pivot）

占位节点的锚点统一为中心 `(0.5, 0.5)`，**轴心 `pivot` 与目标物品根节点保持一致**（普通/穿戴物品为 `(0.5, 0.5)`，`FoodComponent` 食物物品为 `(0.5, 0)`），尺寸写入图片宽高（运行时只复制 `localPosition/localScale/localEulerAngles`，占位节点 `sizeDelta` 仅影响编辑器占位显示）。
若 `container` 与 `pos` 共用同一父节点，纵向边界（及横向中心偏移）会按 `anchoredPosition` 与 `localScale` 折算到 `pos` 局部空间：

```
containerTop    = (c_pos.y + (1 - c.pivot.y) * c.height * c_scale.y - p_pos.y) / p_scale.y
containerBottom = (c_pos.y - c.pivot.y * c.height * c_scale.y - p_pos.y) / p_scale.y

exposed = min(itemHeight, max(itemHeight * 2 / 3, minExposedPx))
itemBottom = max(containerBottom, containerTop + exposed - itemHeight)
y = itemBottom + itemPivotY * itemHeight
```

- 正常露出物品高度的 `2/3`；`--exposed-px` 是最低露出像素（默认 100），物品高度小于该值时全部露出。
- 实际露出像素 `exposedPx = (itemBottom + itemHeight) - containerTop`，结果写入报告。

### 4. 横向 x：不越界、尽量平均

`container` 局部可放区间为 `left = -pivot.x * W`、`right = (1 - pivot.x) * W`（pivot 0.5 时即 `-W/2 .. W/2`）：

- 单个物品：居中 `x = (left + right) / 2`。
- 总宽（各物品宽之和）≤ 盒子宽：按目标节点顺序从左到右等间距铺开，左右外边距与物品间距相同：`gap = (W - sum(width)) / (n + 1)`。
- 总宽 > 盒子宽：无法完全不重叠，改为按覆盖密度均匀化放置（允许打破从左到右的节点顺序，用户已确认）：按物品宽度从大到小依次放置，每个物品在其允许范围 `[left + w/2, right - w/2]` 内选择让当前位置重叠层数最少（其次峰值最小）的 x，使整个盒子各处重叠数尽量一致、不出现中间堆积两侧空。同宽度按原节点顺序。
- **比盒子宽**（`图片宽 × 节点缩放 > container 宽`）：暂不放入/不调整，记录到 `skipped` 并在返回结果中提醒。

物品显示宽高 = 图片宽高 × 已有占位节点 `localScale` 绝对值（新建节点为 `1,1,1`）。

### 4.5 细长类物品旋转 90°

- 满足以下任一条件时，占位节点在放置时需要**绕 Z 轴旋转 90°**（`m_LocalRotation: {x: 0, y: 0, z: 0.7071068, w: 0.7071068}`、`m_LocalEulerAnglesHint: {x: 0, y: 0, z: 90}`）：
  1. PRD「程序_通用规则」包含 `通用_旋转角度03_细长类`（JSON 输入对应字段 `commonRule`）。
  2. 对应物品预制体上挂有 `LongItemFeature`（或文件名以 `LongItemFeature.cs` 结尾的同类组件，如 `RoomLongItemFeature`）。
- 旋转 90° 时，**排布计算的宽高对调**：`显示宽 = 原图高 × |scaleY|`、`显示高 = 原图宽 × |scaleX|`；有效轴心按逆时针 90° 映射（`eff_pivot = (1 - pivot.y, pivot.x)`）参与 `x/y` 与露高/越界计算。
- 预制件占位节点的 `m_SizeDelta` 与 `m_Pivot` 仍保持原图宽高与物品真实轴心，旋转只体现在 `m_LocalRotation` 与 `m_LocalEulerAnglesHint`。

### 5. 写回预制件

- 未加 `--clear-all` 时，已有目标节点仅更新其 RectTransform 的 `m_AnchoredPosition`、`m_SizeDelta`（并规范锚点/轴心为 0.5）。
- 加 `--clear-all` 时，先移除目标小箱 `pos` 下所有现有节点文档（GameObject 及其组件），再只创建本次目标节点。
- 新建目标节点：追加 GameObject + RectTransform 文档并挂到 `pos.m_Children` 末尾；fileID 小于 int64 上限且保证唯一。
- 未列为本轮目标小箱的其他小箱不修改。

## 返回结果

控制台与 `--report` JSON 输出每箱的 `placed`（节点、图片宽高、`x/y`、实际 `exposedPx`、`action=created/moved`）、`skipped`（原因，含“比盒子宽，暂不放入”、区域未映射、缺图/缺预制件）、`noVariantNotices`（数量 > 1 但未检测到变体的物品提醒）和 `warnings`。有跳过项或无变体多数量物品时，必须在最终回复中明确告知用户。
