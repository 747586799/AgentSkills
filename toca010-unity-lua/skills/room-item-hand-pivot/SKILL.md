---
name: room-item-hand-pivot
description: 按 PRD 批量检查并修正房间物品托物位置（Sprite Custom Pivot）。当用户要求调整物品手持/托物握点、批量校准物品 custom pivot、或按 PRD 检查托物物品时使用。默认只读产出建议清单，用户明确要求写回时才修改贴图 meta。
---

# 房间物品托物位置（Custom Pivot）批量修正

托物位置不是物品包围盒底边，而是**语义握点**：背包取背带、梳子取把手、杯子取杯柄、雨伞取伞柄、书取底部或书脊、灯具取底座或支架。必须看图判断，不能靠 alpha 边界自动决定。

## 原理与落点

- 运行时 NPC 手持物品时，`DragItem.TryGetHandPivotWorldPosition`（`Assets/Script/NewDecorate/DragItem.cs`）读取 `GetHandPivotImage()` 对应 Sprite 的 **Custom Pivot**，将其对齐手节点原点。
- `GetHandPivotImage()` 默认取根节点下 `icon` 的 Image；食物取当前食物节点 `overrideSprite`；房间 `DragItem` 子类可重写。`extract` 默认解析 `icon` 的 `m_Sprite` / `m_OverrideSprite`，解析失败会写入 skipped 清单，需人工确认特殊节点。
- 写回位置是贴图 `.png.meta`：
  - `alignment: 9`（Custom）
  - `spritePivot: {x, y}`（0~1 归一化，**左下角为原点**）
- 台面放置用的是 `RectTransform.pivot`（`Collider2DTool.cs`），与贴图 custom pivot 无关，**不要改预制件上的 `m_Pivot`**。

## 读取与写入边界

- **只读操作**：`extract`、`sheets`、`apply`（不带 `--write`）。
- **写操作**：`apply --write`。即使用户明确要求“改 / 写回 / 应用 / 校准 pivot”，也必须**先返回 preview 预览图等待用户确认，确认后才执行 `--write`**；只让“看看 / 检查 / 出建议”时停在 dry-run。
- 只处理 PRD 列「交互模式 (人物托物)」= `Y`（`canHand=Y`）的物品，不碰家具、不碰非手持物品、不碰贴图本身与预制件结构。
- **两段式确认流程**：先 `apply` dry-run + `sheets --preview` 返回预览图给用户 → 用户确认 → 按确认意见调整 `answers.json` 并重跑 dry-run + preview → 确认无误后 `--write` → 写回后再返回一次 preview 图。
- **预览图强制交付**：任何一次修改（无论测试模式、dry-run 还是 `--write` 写回后）都必须跑 `sheets --preview WORK/results.json` 生成带红点的预览图，并把预览图路径（`WORK/sheets/sheet_N_preview.png`）连同本次结果表返回给用户，方便用户查看修改结果。不得把无红点的 `sheet_N.png` 当作结果交付。
- **接近中心点不改**：吸附后的新 pivot 与图片中心点 (0.5, 0.5) 差距极小时（x、y 差值均 ≤ `--center-eps`，默认 0.01）视为无需调整，`apply` 会跳过该物品、不写入 `results.json`（预览图无红点、不写回 meta），并在输出中列出跳过清单；阈值可用 `--center-eps` 调整。
- **用户确认内容的处理**（用户确认时可能附带以下意见，须落回 `answers.json` 后重跑 `apply` dry-run）：
  - **全部确认**：直接进入 `--write`。
  - **指定跳过**（如“X、Y 不用改 / 跳过”）：从 `WORK/answers.json` 的 `items` 中删除这些 id；`apply` 会将其列入“缺少答案跳过”，既不进 `results.json` 也不会被写回。其余项照常。
  - **指定修改**（如“Z 的握点往左/右/上/下挪”“Z 改到把手处”）：修改 `answers.json` 中该 id 的 `x` / `y`（格子归一化坐标，左上原点）；如需精确指定源图位置，可给该条加 `"box": true` 并直接填源图归一化 `x` / `y`（0~1，左上原点）。改完重跑 dry-run + `--preview`，把新的预览图再次返回给用户确认，直至用户认可。
  - 跳过与修改可同时出现，按上述两条分别处理；修改后必须在预览图中确认跳过项无红点、修改项红点落在新握点。
- **测试模式**（用户说“测试 / 试跑 / 验证一下”等）：全程只读，不执行 `--write`；必须先跑 `apply` dry-run，再跑 `sheets --preview WORK/results.json` 生成带红点的拟改预览并返回预览图、结果表；如统计了 token，同时返回输入 / 输出 token 用量。

## 流程

设工作目录 `WORK=/tmp/pivot<房间>`。

### 1. 抽取物品

```bash
python3 .trae/skills/room-item-hand-pivot/scripts/pivot_pipeline.py extract \
  --prd <prd.xlsx 或 /tmp/prd<房间>.json> --room <房间> --assets Assets --out WORK
```

- xlsx 会调用同仓库 `room-prd-asset-builder/scripts/prd_extract.py` 抽取。
- 输出 `WORK/items.json`，每条含 `id/prefabName/prefab/texture/meta/width/height/oldPivot`。
- 可加 `--ids 44_3,44_16` 只处理指定物品（复核、补漏时用）。
- skipped 中的物品（预制件命名不符、特殊 overrideSprite 节点等）单独说明，不要猜着改。

### 2. 生成拼图总览（控制 token）

```bash
python3 .trae/skills/room-item-hand-pivot/scripts/pivot_pipeline.py sheets --work WORK
```

- 5×5、每格 256px，整张 1280×1280，每张 25 件；格内左上角是编号标签（`{房间}_{PRD编号}`），四边蓝色刻度对应 0.25 / 0.5 / 0.75。
- 输出 `WORK/sheets/sheet_N.png` 与 `WORK/manifest.json`。
- **禁止**把 100+ 张原图逐张读入模型；一律看拼图总览。普通物品 150~400px，拼图每格 244px 已足够辨认，且总览视觉 token 约为逐张的 1/4。

### 3. 识别语义握点

二选一：

**A. 模型直接看图（当前会话）**

用 Read 查看 `WORK/sheets/sheet_*.png`，对每件物品输出握点，写成 `WORK/answers.json`：

```json
{"items":[{"id":"44_3","x":0.42,"y":0.55},{"id":"44_16","x":0.5,"y":0.8}]}
```

- `id` 用拼图格子里左上角标签（`{房间}_{PRD编号}`）。
- `x` 从左到右、`y` 从上到下，以**该物品所在的 256×256 格子**为基准，范围 0~1。
- 只需粗略点（精度交给脚本按 alpha 吸附），但必须落在语义握点附近。

**B. DeepSeek 视觉 API 批量跑（可选，成本约几分钱）**

```bash
export DEEPSEEK_API_KEY=sk-xxx
python3 .trae/skills/room-item-hand-pivot/scripts/pivot_pipeline.py ask --work WORK [--sheet N] [--model deepseek-flash]
```

- 仅 `deepseek-flash` 支持 Vision（`deepseek-v4-pro` 不支持）；请求里已关闭 thinking 模式。
- 每张总览独立请求，不堆长上下文；结果合并写入 `WORK/answers.json`，并打印 token 用量。
- 参考量级（44 关 119 件）：5 张总览 ≈ 5.1k 图片 token + 文本/输出 ≈ 2~3k 输出 token，峰时约 ¥0.04、谷时约 ¥0.02。
- 个别识别不准的物品，用 `--ids` + `extract/sheets` 单独放大复核，不要重跑全量。

### 4. alpha 吸附、预览确认并写回

```bash
# 1) dry-run 生成 results.json（不改 meta），检查 old -> new 是否合理
python3 .trae/skills/room-item-hand-pivot/scripts/pivot_pipeline.py apply \
  --work WORK --answers WORK/answers.json

# 2) 生成带红点预览图，返回给用户确认（红点来自 results.json，不改 meta）
python3 .trae/skills/room-item-hand-pivot/scripts/pivot_pipeline.py sheets \
  --work WORK --preview WORK/results.json

# —— 此时停下，把预览图路径 + 结果表返回用户，等待确认；不得自行 --write ——

# 3) 按用户确认意见调整 answers.json（跳过项删除 / 修改项改 x,y），重跑 1)、2)
#    并把新的预览图再次返回用户确认，直到用户认可

# 4) 用户确认后再写回
python3 .trae/skills/room-item-hand-pivot/scripts/pivot_pipeline.py apply \
  --work WORK --answers WORK/answers.json --write

# 5) 写回后同样必须生成并返回带红点预览图
python3 .trae/skills/room-item-hand-pivot/scripts/pivot_pipeline.py sheets \
  --work WORK --preview WORK/results.json
```

- 脚本先把模型给的粗坐标映射回原图像素，再在附近搜索最近的不透明像素（alpha 阈值默认 32，可用 `--threshold` 调整），换算为左下原点归一化 pivot。
- 映射点本身已落在不透明像素内时保留连续坐标（不做像素中心半格量化），保证左右对称物品的 x 能保持 0.5；只有落在透明区域时才吸附到最近不透明像素中心。
- 用户确认时的“跳过某些图片 / 修改某些图片握点”按上文边界中的规则落回 `answers.json` 后重跑 dry-run + preview，确认无误再 `--write`；不要在未更新预览的情况下直接写回。
- 接近中心点（`|x-0.5| ≤ 0.01` 且 `|y-0.5| ≤ 0.01`）的结果会被 `apply` 自动跳过不改，例如握点几乎就在图片中心的物品（如 148 这类），不视为漏改，无需强行写回。
- `--write` 会修改 `texture + '.meta'`：`alignment: 9` 与 `spritePivot`，并先备份原 meta 到 `WORK/meta_backup/`。
- `spriteMode` 不是 1（多图 sprite sheet）的 meta 会被拒绝并打印 `[FAIL]`，需单独处理。

### 5. 复核

```bash
python3 .trae/skills/room-item-hand-pivot/scripts/pivot_pipeline.py sheets --work WORK --mark
```

查看 `WORK/sheets/sheet_N_mark.png`：红色十字是当前 meta 的 pivot，确认落在预期握点上。回滚可从 `WORK/meta_backup/` 拷回对应 `.meta`。

- `sheets` 不加参数生成的是无红点原图（供识别用）；`--preview results.json` 标记**拟改/已改** pivot（红点来自结果文件，写回前后都可用）；`--mark` 标记当前 meta 里的 pivot（写回后复核）。
- 无论是否执行 `--write`（含测试模式与正式写回），一律用 `--preview` 交付预览图并返回预览图路径；`--mark` 仅在 `--write` 之后作为补充复核，不能替代 `--preview` 交付。

## 硬约束

1. 托物位置按物品语义判断，不看包围盒底边；背包=背带、梳子=把手、杯子=杯柄等。
2. 只处理 PRD `canHand=Y` 的物品，范围外一律不动。
3. 只改贴图 `.png.meta` 的 `alignment` / `spritePivot`，不改 PNG 像素、不改预制件 `m_Pivot`、不改预制件结构。
4. 视觉输入一律用拼图总览；单张原图只在个别复核时使用。
5. 一律先 dry-run + `--preview` 返回预览图，用户确认后才执行 `--write`；用户确认中指定的跳过/修改意见必须落回 `answers.json` 并重跑 dry-run + preview 再返回确认。任何修改（测试模式、dry-run、`--write` 写回后）都必须返回 `--preview` 带红点预览图及本次结果表。
6. 房间 `DragItem` 重写了 `GetHandPivotImage()` 或使用动态 `overrideSprite` 的特殊物品（食物形态、特殊子节点），`extract` 结果可能不是实际显示贴图，需读该房间代码人工核实后处理。
7. 新 pivot 与中心点 (0.5, 0.5) 差距极小（x、y 差值均 ≤ `--center-eps`，默认 0.01）时不修改。
