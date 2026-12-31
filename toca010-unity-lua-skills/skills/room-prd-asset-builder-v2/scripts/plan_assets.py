#!/usr/bin/env python3
"""把 PRD JSON 与房间实际资产对齐，产出可执行的生成计划。

输出 plan.json：每行给出 目录/预制件名/类型/Fixed/是否已存在/是否已入箱；
生成器按类型规范从零构建预制件，不再克隆现有模板。
同时打印缺失、多余、数量不一致等体检结果。

用法：
    python3 plan_assets.py --prd prd.json --room 35 --assets Assets --out plan.json
"""

import argparse
import glob
import json
import os
import re

TYPE_MAP = {'地板': 'Floor', '墙面': 'Wall', '天花板': 'Top', '贴地': 'Carpet'}
AUX_PREFIX = ('99', '199', '299')

# PRD「浮沉」列 -> DragToolFlotage.density；NA/空不挂组件
FLOTAGE_DENSITY = {'水面': 0.5, '水中': 0.8, '沉底': 2.0}
FLOTAGE_STATES = tuple(FLOTAGE_DENSITY)


def is_resource_item(pid):
    """PRD 编号为非数字前缀的资源名物品（clothes_/cloth_/glasses_/hat_/outfit_ 等）。

    这类物品不生成房间本地预制件：创建模式记为 smallBoxResource，只在小箱 pos 写同名空占位节点，
    运行时由 NewUIController 回退 yifu（toolcloth.prefab）模板自动生成 DragCloth。
    """
    return bool(pid) and not pid[0].isdigit()


# 「程序Notes」里的灯光描述：常规光：5 / 弱光：2.5 / 亮度：5 / 亮度：暖光灯、常规光5
# brightness 由模型侧根据 PRD 判断并填写（int，1/2/3）：
#   弱光 2.5 等值 -> 1，常规光 5 / 亮度 5 等值 -> 2，高于 5 -> 3
LIGHT_KEYWORDS = ('弱光', '低光', '常规光', '中光', '强光', '高光')
LIGHT_RE = re.compile(
    r'(?:亮度\s*[：:]?\s*)?(?:' + '|'.join(LIGHT_KEYWORDS) + r')\s*[：:、，,]?\s*(?:\d+(?:\.\d+)?)?'
    r'|亮度\s*[：:]?\s*\d+(?:\.\d+)?'
)


def parse_light(notes):
    """从程序Notes中识别灯光：返回 {'light','lighting','brightness','lightNote'}，无灯光返回 None。

    brightness 与 lighting（isLighting）默认分别为 None / False，由模型侧在生成计划时根据 PRD 描述判断后填写。
    """
    text = (notes or '').replace(' ', '')
    match = LIGHT_RE.search(text)
    if not match:
        return None
    return {
        'light': True,
        'lighting': False,
        'brightness': None,
        'lightNote': match.group(0),
    }



def scan_prefabs(folder, room):
    """返回 {预制件名: 路径}，排除箱体。"""
    result = {}
    if not os.path.isdir(folder):
        return result
    for path in glob.glob(os.path.join(folder, '*.prefab')):
        name = os.path.splitext(os.path.basename(path))[0]
        if f'_{room}_big_' in f'_{name}' or f'_{room}_small_' in f'_{name}':
            continue
        if '_big_' in name or '_small_' in name:
            continue
        result[name] = path
    return result


def read_json(path):
    if not os.path.isfile(path):
        return {'units': []}
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def box_contents(path, room):
    """读取箱体 pos 下的同名占位节点（含穿戴/资源名前缀类，如 clothes_/cloth_/glasses_）。"""
    if not os.path.isfile(path):
        return []
    with open(path, encoding='utf-8', errors='ignore') as f:
        text = f.read()
    pattern = re.compile(
        r'^  m_Name: (' + re.escape(room) + r'_\d+(?:_\d+)?'
        r'|[A-Za-z][A-Za-z0-9_]*_\d+)$', re.M)
    return pattern.findall(text)


def base_id(prefab_name, room):
    return prefab_name[len(room) + 1:].split('_')[0]


def classify(row):
    attr = row.get('attr', '')
    is_furniture = '家具' in attr
    if is_furniture:
        return 'furniture'
    return 'item'


def placement_of(row, kind):
    if kind == 'furniture':
        if row.get('attr', '').strip() == '固定家具':
            return 'roomData'
        if row.get('inFurnitureBox') == 'N' and row.get('inItemBox') == 'N':
            return 'roomData'  # 默认直接摆进房间（furnituredata 动态项）
        return 'bigBox'
    in_item = row.get('inItemBox') == 'Y'
    in_fur = row.get('inFurnitureBox') == 'Y'
    if in_item:
        return 'smallBox'
    if in_fur:
        return 'bigBox'
    return 'spawnOnly'


def main():
    parser = argparse.ArgumentParser(description='生成房间资产计划')
    parser.add_argument('--prd', required=True)
    parser.add_argument('--room', required=True)
    parser.add_argument('--assets', default='Assets')
    parser.add_argument('--out', default='plan.json')
    args = parser.parse_args()

    room = str(args.room)
    with open(args.prd, encoding='utf-8') as f:
        prd = json.load(f)['rows']

    furniture_dir = os.path.join(args.assets, f'Level{room}', 'Furniture')
    item_dir = os.path.join(args.assets, f'Level{room}', 'Item')
    furniture_prefabs = scan_prefabs(furniture_dir, room)
    item_prefabs = scan_prefabs(item_dir, room)
    all_prefabs = dict(furniture_prefabs)
    all_prefabs.update(item_prefabs)
    # 多层房间：二层资源只用于“是否已存在”的判断，不改变生成目录
    for extra in ('Furniture2', 'Item2'):
        all_prefabs.update(scan_prefabs(os.path.join(args.assets, f'Level{room}', extra), room))

    duplicate_ids = {}
    for row in prd:
        duplicate_ids[row['id']] = duplicate_ids.get(row['id'], 0) + 1

    furn_data = read_json(os.path.join(args.assets, 'StreamingAssets', f'Level{room}_furnituredata.json'))
    item_data = read_json(os.path.join(args.assets, 'StreamingAssets', f'Level{room}_itemdata.json'))
    room_fixed = {u['name'] for u in furn_data.get('units', []) if u.get('isFixed')}
    room_dynamic = {u['name'] for u in furn_data.get('units', [])}
    room_items = {u['name'] for u in item_data.get('units', [])}

    big_boxes = {}
    for path in glob.glob(os.path.join(furniture_dir, f'{room}_big_*.prefab')):
        big_boxes[os.path.basename(path)] = box_contents(path, room)
    small_boxes = {}
    for path in glob.glob(os.path.join(item_dir, f'{room}_small_*.prefab')):
        small_boxes[os.path.basename(path)] = box_contents(path, room)

    prd_ids = {row['id'] for row in prd}
    plan = []
    known = []
    nested_index = index_nested_names(all_prefabs)

    for row in prd:
        pid = row['id']
        kind = classify(row)
        place = placement_of(row, kind)
        resource_item = kind == 'item' and is_resource_item(pid)
        if resource_item:
            base = pid
            if base.lower().startswith('glass_'):
                base = 'glasses_' + base[len('glass_'):]
        else:
            base = f'{room}_{pid}'
        variants = sorted(n for n in all_prefabs if n == base or n.startswith(base + '_'))
        folder = furniture_dir if kind == 'furniture' else item_dir
        entry = {
            'id': pid,
            'name': row.get('name', ''),
            'attr': row.get('attr', ''),
            'kind': kind,
            'placement': place,
            'creationMode': 'smallBoxResource' if resource_item else 'prefab',
            'folder': folder,
            'prefabName': base,
            'expectedCount': int(row.get('count', 0) or 0),
            'type': TYPE_MAP.get(row.get('place', '')),
            'isFixed': kind == 'furniture' and row.get('attr', '').strip() == '固定家具',
            'canHand': row.get('canHand') == 'Y',
            # PRD「单击交互效果」原文，供模型判断柜门/抽屉开合、灯光等交互时直接读取
            'click': row.get('click') or '',
            'flip': row.get('flip') == 'Y',
            # PRD「浮沉」列：NA/空 不挂组件；水面/水中/沉底 由生成器 EnsureFlotation 挂 DragToolFlotage 并写 density
            'floatState': (row.get('float') or '').strip(),
            'density': FLOTAGE_DENSITY.get((row.get('float') or '').strip(), 0.0),
            # 程序特殊规则含「特殊_脱离水域」时起拖立即出水（dragInWater=false），其余一律 true
            'dragInWater': '特殊_脱离水域' not in (row.get('specialRule') or ''),
            'pickSound': '',
            'dropSound': '',
            # 保留 PRD 原始音效列文本，供阶段 2/3 给命中的各个 Feature 回填音效字段
            'sound1': row.get('sound1') or '',
            'sound2': row.get('sound2') or '',
            'sound3': row.get('sound3') or '',
            'sound4': row.get('sound4') or '',
            'interactSound': row.get('interactSound') or '',
            'light': False,
            'lighting': False,
            # 大箱出箱后默认点亮：模型读 PRD 后填写（大箱内家具且名称/说明明确【开箱后默认打开】填 true），
            # 生成器只读该字段写入箱体 initiallyLitFurnitureIds，不做关键词推断
            'initiallyLitAfterUnbox': False,
            'brightness': None,
            'lightNote': '',
            'drink': '通用_喝' in (row.get('commonRule') or ''),
            # 可饮用物品的分类与液体表现，由「生成计划时的模型」按 PRD 名称/说明填写：
            # drinkKind: cup（可接水/倒水的杯子）/ bottle（一次性饮料）/ infinite（无限续杯）；空串时生成器告警并按 cup 构建
            # drinkType: normal / hot / soda，空串按 normal
            # drinkColor: #RRGGBB 倒出颜色（允许读取贴图取颜色面积最宽的颜色），空串则沿用 DrinkFeature 默认取色规则
            'drinkKind': '',
            'drinkType': '',
            'drinkColor': '',
            # PRD「拖拽交互效果」「人类/怪物NPC 交互动画」原文，供模型判断手持后是否需要播一次性动作
            'dragEffect': row.get('dragEffect') or '',
            'npcAnim': row.get('npcAnim') or '',
            # 手持自动打开：dragEffect 含「拖拽到npc手上自动打开」时由模型填 true，生成器补 icon_1/icon_2 外观与 HandPaperVisualFeature
            'handOpen': False,
            # 屏幕循环切换：click 含「单击开机/切换屏幕/关机」时由模型填 true，生成器补 btn1/screens 与 ScreenCycleFeature
            'screenCycle': False,
            # 梳子类物品（名称含「梳」）：模型填 true，生成器补 DragEffectFeature(ITEM_Comb) + 本房间 CombFeature，拖拽接触头发/宠物区域时切换粒子颜色
            'comb': False,
            # 物品音响（通用_音响）：commonRule 含「通用_音响」自动识别；
            # 生成器 EnsureAudio 补 btn1/music 粒子/指示灯与 AudioItemFeature，并配置 DragItem 特殊物品参数
            'audio': '通用_音响' in (row.get('commonRule') or ''),
            # 音响音轨粒子资源名（默认从 particle1..3 提取 ITEM_xxx，缺失时用 ITEM_Music01/02/03）
            # 与 BGM 音轨名（默认 room{房间}_1..N，可由模型按实际音频名覆盖）
            'audioParticles': [],
            'audioSounds': [],
            'audioSwitchSound': 'object_door_open',
            # 拖拽触发粒子：仅当 dragEffect 含「拖拽时，触发粒子效果」类描述时，模型才读 particle1/2/3 提取粒子资源名（如 ITEM_DragPillow）；否则留空
            'dragParticle': '',
            # 拖拽循环音效名，可选；PRD 未要求时留空（通用_染发行留空时生成器默认 object_oil_pour_loop）
            'dragParticleSound': '',
            # 通用_染发染发色：#RRGGBB（允许读取贴图取颜色面积最宽的颜色）；空串保留粒子默认颜色
            'hairDyeColor': '',
            # 嘴唇变色（涂口红）：dragEffect 含「拖拽到npc脸上可以涂口红」类描述时由模型填 #RRGGBB；空串不挂 LipColorFeature
            'lipColor': '',
            # 美术复用别名：{编号}.png 不存在但 PRD artNote=复用且房间有可复用贴图时，由模型填写实际贴图名（如 2122）
            'artName': '',
            # 家具灯亮灯图贴图名：用户/美术指定了非默认「{编号}_1」亮灯图时由模型填写（如 46_1021 填 1021_2，
            # 变体 46_1021_1 填 1021_3）；空串时生成器按默认约定「{编号}_1」查找，找不到再用 icon 占位
            'lightArtName': '',
            # 灯具粒子：light=true 且 click 为打开/关闭灯具时，模型读 particle1/particle2 提取 ITEM_xxx；无则空串
            'lightOnParticle': '',
            'lightOffParticle': '',
            # 单击拆袋生成新物品：click 含「单击可拆袋掉落袋中物品（新物品生成），无法复原」时，
            # 模型必须先向用户确认产出物品的 PRD id（不得猜测）；用户未指出时需询问，确认后填入
            'clickUnwrapItemId': '',
            # 拆袋粒子资源名，可选；模型读 particle1 提取 ITEM_xxx
            'clickUnwrapParticle': '',
            # 单击生成物品：click 含「单击生成XX」/「单击可生成新物品【XX】」时，
            # 模型必须先向用户确认产出物品的 PRD id（不得猜测）；用户未指出时需询问，确认后填入
            'clickSpawnItemId': '',
            # 单击开关粒子与循环音效：click 含「单击可打开/关闭XX」且 particle1..3 有 ITEM_xxx 粒子时，
            # 模型读 click 与粒子列后填粒子预制体名（如 44_147 吹风机填 ITEM_Dryer）；空串不挂单击特效
            'clickParticle': '',
            # 单击打开时持续播放的循环音效名（如 object_hair_dryer_loop），PRD 明确要求时填写
            'clickParticleSound': '',
            # 手持后播放一次性动作（如举哑铃）：模型读 dragEffect 后填写，生成器只读这些字段
            # holdWorkout=true 时给物品挂 DumbbellWorkoutFeature；动作索引人形 22=22juyalin
            'holdWorkout': False,
            'workoutAnimIndex': 22,
            'workoutPlayCount': 1,
            'keepWorldRotation': True,
            # 拖拽朝向变化（DragItem.direct）：由「生成计划时的模型」判断后填写 1（原图朝右）/ -1（原图朝左）/ 0（无）
            'direct': 0,
            # 朝向变化特效旋转（FlipRotationFeature）：当 commonRule 含「通用_朝向变化」且有粒子效果或拖动时有粒子效果，
            # 由「生成计划时的模型」判断后填 true，生成器在特效子节点挂本房间 FlipRotationFeature
            'flipRotation': False,
            'flipRotationPositiveZ': 0,
            'flipRotationNegativeZ': 0,
            # 物品同时含「通用_堆叠」与「特殊_堆叠_盘子」时仅按 plate-stack 执行（参考 44_167），不置 stack
            'stack': ('通用_堆叠' in (row.get('commonRule') or '')) and not (kind == 'item' and '特殊_堆叠_盘子' in (row.get('specialRule') or '')),
            'specialRule': row.get('specialRule') or '',
            # 投放区节点名由「生成计划时的模型」判断后填写：trashroom / toiletroom / 空串（生成器只读这个字段）
            'specialArea': '',
            # 可坐家具的入座类型，同样由模型填写：stool / toilet / sofa / 空串（空串表示不需要 sitroom）
            'sitType': '',
            # 挂钟按当前时间显示：模型按 keywords/clock.md 判断后填写。
            # clock=true 时生成器 EnsureClock 自动补 icon/hour、icon/minute 并挂本房间 RoomClockFeature；
            # 几何/朝向由模型按实际贴图量取后写入：dialOffset 为指针轴心相对 icon 中心的 anchoredPosition [x,y]，
            # pivot 为指针贴图红色轴心归一化坐标 [x,y]；朝向补偿角贴图 0° 朝上填 0、朝右填 90。
            'clock': False,
            'clockDialOffset': [],
            'clockHourPivot': [],
            'clockMinutePivot': [],
            'clockHourAngleOffset': 0,
            'clockMinuteAngleOffset': 0,
            # 正面床被子开合 + 睡眠/清醒切换：模型按 keywords/bed-sleep.md 判断后填写。
            # bedSleepers 为人形睡眠区数量（1=单人床，2=双人床…；0 表示不生成）；bedPets=true 时同时补 petsleeproom 并参与切换。
            # 被子外观默认取 {编号}_1.png（盖好）/ {编号}_2.png（掀开），位置按 44_106 比例占位；
            # 如需精调，可填相对 icon 中心的偏移 [x,y]（bedOpenOffset 对应 icon_1、bedClosedOffset 对应 icon_2）。
            'bedSleepers': 0,
            'bedPets': True,
            'bedOpenOffset': [],
            'bedClosedOffset': [],
            # 柜门/抽屉开合：柜门填 cabinet、抽屉填 drawer、空串表示不补（生成器只读这两个字段）
            'openClose': '',
            'openCloseCount': 0,
            # 放置白名单/黑名单：接收方只能收纳指定物品时，模型按 notes 填写物品预制件名，多个用逗号分隔（如 44_96）
            'placementAllowedNames': '',
            'placementExcludedNames': '',
            # 长条物品容器：通用_收纳_敞口 时必须置 true（在 collider 上挂 LongItemPlacement 并勾选 LongItemContainer）；
            # keepLongItemVertical 仅在容器需要让细长物保持竖直时置 true（如 44_97 牙刷杯放 44_96 牙刷）
            'longItemContainer': '通用_收纳_敞口' in (row.get('commonRule') or ''),
            'keepLongItemVertical': False,
            'commonRule': row.get('commonRule') or '',
            # 阶段 3 命中并已装配的关键词规则卡 id（由模型填写，如 ["food","unwrap"]），用于验收闭环核对
            'matchedRules': [],
            'exists': bool(variants),
            'prefabs': variants,
            'box': None,
            'issues': [],
        }

        prefix = 'furniture_' if kind == 'furniture' else 'item_'
        pick = sound_suffix(row.get('sound1', ''))
        drop = sound_suffix(row.get('sound2', ''))
        if pick:
            entry['pickSound'] = prefix + 'pick_' + pick
        if drop:
            entry['dropSound'] = prefix + 'drop_' + drop

        light = parse_light(row.get('notes', ''))
        if light:
            entry.update(light)

        if entry['audio']:
            particles = []
            for key in ('particle1', 'particle2', 'particle3'):
                m = re.search(r'ITEM_[A-Za-z0-9_]+', row.get(key) or '')
                if m:
                    particles.append(m.group(0))
            if not particles:
                particles = ['ITEM_Music01', 'ITEM_Music02', 'ITEM_Music03']
            entry['audioParticles'] = particles
            entry['audioSounds'] = [f'room{room}_{i + 1}' for i in range(len(particles))]

        if not variants:
            if resource_item:
                entry['issues'].append('小箱资源名：不建预制件，后续在小箱 pos 添加同名空占位节点，运行时用 yifu 模板生成')
            elif pid[:3] in AUX_PREFIX:
                entry['issues'].append('辅助/系统编号，确认是否属于 PRD')
            elif base in nested_index:
                entry['issues'].append('由 ' + ', '.join(sorted(nested_index[base])) + ' 内嵌/生成，无需单独预制件')
            else:
                entry['issues'].append('缺少预制件')

        if place == 'roomData' and variants:
            present = set(variants) & (room_fixed if entry['isFixed'] else room_dynamic)
            if not present:
                entry['issues'].append('未写入 furnituredata.json（房间初始摆放）')
        elif place == 'bigBox':
            hits = [b for b, names in big_boxes.items() if any(n == base or n.startswith(base + '_') for n in names)]
            entry['box'] = hits
            if variants and not hits:
                if base in nested_index:
                    entry['issues'].append('由 ' + ', '.join(sorted(nested_index[base])) + ' 内嵌/生成')
                else:
                    entry['issues'].append('未放入任何大箱 pos')
            elif hits:
                inst = count_instances(big_boxes, base)
                if inst < entry['expectedCount']:
                    entry['issues'].append(f'大箱实例 {inst} < PRD {entry["expectedCount"]}')
        elif place == 'smallBox':
            hits = [b for b, names in small_boxes.items() if any(n == base or n.startswith(base + '_') for n in names)]
            entry['box'] = hits
            if (variants or resource_item) and not hits:
                if base in nested_index:
                    entry['issues'].append('由 ' + ', '.join(sorted(nested_index[base])) + ' 内嵌/生成')
                else:
                    entry['issues'].append('未放入任何小箱 pos')
            elif hits:
                inst = count_instances(small_boxes, base)
                if inst < entry['expectedCount']:
                    entry['issues'].append(f'小箱实例 {inst} < PRD {entry["expectedCount"]}')
        elif place == 'spawnOnly':
            entry['issues'].append('运行时生成，无需入箱（确认由哪个 Feature 生成）')

        if resource_item and place != 'smallBox':
            entry['issues'].append('资源名物品仅支持放入小箱 pos（大箱/房间数据不会按模板自动生成）')

        if duplicate_ids.get(pid, 0) > 1:
            entry['issues'].append(f'PRD 中该编号出现 {duplicate_ids[pid]} 次，按区域分别落位')

        plan.append(entry)
        known.append((base, variants))

    # 生成器按 kind/type 从零构建基线，不再选择或克隆房间现有预制体模板。

    referenced = set()
    for base, variants in known:
        referenced.update(variants)
    local_prefabs = set(furniture_prefabs) | set(item_prefabs)
    extras = sorted(n for n in local_prefabs if n not in referenced)

    result = {
        'room': room,
        'prdFile': os.path.abspath(args.prd),
        'rows': plan,
        'auxPrefabs': extras,
        'boxes': {'big': sorted(big_boxes), 'small': sorted(small_boxes)},
        'roomData': {'fixed': sorted(room_fixed), 'items': sorted(room_items), 'dynamicFurniture': sorted(room_dynamic)},
    }
    with open(args.out, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    missing = [e for e in plan if '缺少预制件' in e['issues']]
    wrong = [e for e in plan if any(not i.startswith(INFO_PREFIXES) for i in e['issues'])]
    print(f'[plan] 房间 {room}：PRD {len(plan)} 行，已有预制件 {sum(1 for e in plan if e["exists"])} 行')
    print(f'[plan] 缺少预制件：{len(missing)}')
    for e in missing:
        print(f'   - {e["id"]} {e["name"]} ({e["attr"]}, {e["placement"]})')
    print(f'[plan] 待处理问题：{len(wrong)}')
    for e in wrong:
        print(f'   - {e["id"]} {e["name"]}: ' + '; '.join(e['issues']))
    lights = [e for e in plan if e['light']]
    print(f'[plan] 灯光（isLight；brightness 与 lighting 由模型侧按 PRD 判定后填写）：{len(lights)} 行')
    for e in lights:
        print(f'   - {e["id"]} {e["name"]}: {e["lightNote"]} -> brightness={e["brightness"]}, isLighting={int(e["lighting"])}')
    flotage = [e for e in plan if e['floatState'] in FLOTAGE_STATES]
    print(f'[plan] 浮沉（DragToolFlotage + density + dragInWater）：{len(flotage)} 行')
    for e in flotage:
        print(f'   - {e["id"]} {e["name"]}: {e["floatState"]} -> density {e["density"]}, dragInWater={int(e["dragInWater"])}')
    if extras:
        print(f'[plan] 非 PRD 预制件 {len(extras)} 个（变体/辅助/历史遗留）：' + ', '.join(extras[:20]) + (' ...' if len(extras) > 20 else ''))
    print(f'[plan] 计划已写入 {args.out}')


INFO_PREFIXES = ('运行时生成', '小箱资源名', '由 ', '辅助/系统编号', 'PRD 中该编号出现')


def index_nested_names(prefabs):
    """预制件内部出现过的资源名（节点名或 rawId 之类的字段），用于识别内嵌/生成的道具。"""
    index = {}
    value = re.compile(r'^\s+[A-Za-z_][\w]*: (\S+)\s*$', re.M)
    for name, path in prefabs.items():
        with open(path, encoding='utf-8', errors='ignore') as f:
            text = f.read()
        for found in set(value.findall(text)):
            index.setdefault(found, set()).add(name)
    return index


def sound_suffix(sound):
    rules = [
        ('_light_', 'light_'), ('_heavy_', 'heavy_'), ('_metal_', 'metal_'), ('_mental_', 'mental_'),
        ('_gold_', 'gold_'), ('_glass_', 'glass_'), ('_ceramic_', 'ceramic_'), ('_wood_', 'wood_'),
        ('_paper_', 'paper_'), ('_plastic_', 'plastic_'), ('_soft_', 'soft_'), ('_rock_', 'rock_'),
        ('_crisp_', 'crisp_'),
    ]
    rules.sort(key=lambda kv: -len(kv[0]))
    for key, value in rules:
        if key in sound:
            return value
    return ''


def count_instances(boxes, base):
    total = 0
    for names in boxes.values():
        for name in names:
            if name == base or name.startswith(base + '_'):
                total += 1
    return total


if __name__ == '__main__':
    main()
