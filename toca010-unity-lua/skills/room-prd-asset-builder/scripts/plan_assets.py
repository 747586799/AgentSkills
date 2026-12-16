#!/usr/bin/env python3
"""把 PRD JSON 与房间实际资产对齐，产出可执行的生成计划。

输出 plan.json：每行给出 目录/预制件名/类型/Fixed/建议模板/是否已存在/是否已入箱；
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
WEARABLE_PREFIX = (
    'clothes', 'babyclothes', 'hat', 'hats', 'crown', 'hairpin', 'veil', 'glasses', 'glass', 'sunglasses',
    'facemask', 'mask', 'necklace', 'earring', 'bracelets', 'backdecoration', 'beard', 'pacifier',
    'hand', 'handheld', 'petcrown', 'petnecklace', 'outfit', 'colorcloth',
)


def is_wearable(pid):
    return pid.split('_')[0].lower() in WEARABLE_PREFIX


# 「程序Notes」里的灯光描述：常规光：5 / 弱光：2.5 / 亮度：暖光灯、常规光5
# brightness 写 DragFurniture/DragItem 的灯光档位（int，1/2/3）：2.5→1、5→2、7.5→3
LIGHT_LEVELS = {'弱光': 1, '低光': 1, '常规光': 2, '中光': 2, '强光': 3, '高光': 3}
LIGHT_VALUE_LEVELS = {2.5: 1, 5.0: 2, 7.5: 3}
LIGHT_RE = re.compile(r'(?:亮度\s*[：:]?\s*)?(' + '|'.join(LIGHT_LEVELS) + r')\s*[：:、，,]?\s*(\d+(?:\.\d+)?)?')


def parse_light(notes):
    """从程序Notes中识别灯光：返回 {'light','lighting','brightness','lightNote'}，无灯光返回 None。"""
    text = (notes or '').replace(' ', '')
    match = LIGHT_RE.search(text)
    if not match:
        return None
    word, value = match.group(1), match.group(2)
    # 有数值按数值换算档位，没数值时用关键词默认档位
    level = LIGHT_VALUE_LEVELS.get(float(value), LIGHT_LEVELS[word]) if value else LIGHT_LEVELS[word]
    return {
        'light': True,
        'lighting': True,
        'brightness': level,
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
    """读取箱体 pos 下的同名占位节点（含穿戴类）。"""
    if not os.path.isfile(path):
        return []
    with open(path, encoding='utf-8', errors='ignore') as f:
        text = f.read()
    pattern = re.compile(
        r'^  m_Name: (' + re.escape(room) + r'_\d+(?:_\d+)?'
        r'|(?:clothes|babyclothes|glasses|glass|hat|crown|necklace|handheld)_\d+)$', re.M)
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


def pick_template(rows_by_attr, row, kind):
    candidates = rows_by_attr.get(row.get('attr'), [])
    same_place = [c for c in candidates if c['place'] == row.get('place')]
    pool = same_place or candidates
    return pool[0]['prefab'] if pool else None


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
        wearable = kind == 'item' and is_wearable(pid)
        if wearable:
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
            'folder': folder,
            'prefabName': base,
            'expectedCount': int(row.get('count', 0) or 0),
            'type': TYPE_MAP.get(row.get('place', '')),
            'isFixed': kind == 'furniture' and row.get('attr', '').strip() == '固定家具',
            'canHand': row.get('canHand') == 'Y',
            # PRD「单击交互效果」原文，供模型判断柜门/抽屉开合、灯光等交互时直接读取
            'click': row.get('click') or '',
            'flip': row.get('flip') == 'Y',
            'pickSound': '',
            'dropSound': '',
            'light': False,
            'lighting': False,
            'brightness': None,
            'lightNote': '',
            'drink': '通用_喝' in (row.get('commonRule') or ''),
            # 可饮用物品的分类与液体表现，由「生成计划时的模型」按 PRD 名称/说明填写：
            # drinkKind: cup（可接水/倒水的杯子）/ bottle（一次性饮料）/ infinite（无限续杯）/ 空串（生成器按模板节点推断）
            # drinkType: normal / hot / soda，空串按 normal
            # drinkColor: #RRGGBB 倒出颜色，空串则沿用 DrinkFeature 默认取色规则
            'drinkKind': '',
            'drinkType': '',
            'drinkColor': '',
            # PRD「拖拽交互效果」「人类/怪物NPC 交互动画」原文，供模型判断手持后是否需要播一次性动作
            'dragEffect': row.get('dragEffect') or '',
            'npcAnim': row.get('npcAnim') or '',
            # 手持后播放一次性动作（如举哑铃）：模型读 dragEffect 后填写，生成器只读这些字段
            # holdWorkout=true 时给物品挂 DumbbellWorkoutFeature；动作索引人形 22=22juyalin
            'holdWorkout': False,
            'workoutAnimIndex': 22,
            'workoutPlayCount': 1,
            'keepWorldRotation': True,
            # 拖拽朝向变化（DragItem.direct）：由「生成计划时的模型」判断后填写 1（原图朝右）/ -1（原图朝左）/ 0（无）
            'direct': 0,
            'stack': '通用_堆叠' in (row.get('commonRule') or ''),
            'specialRule': row.get('specialRule') or '',
            # 投放区节点名由「生成计划时的模型」判断后填写：trashroom / toiletroom / 空串（生成器只读这个字段）
            'specialArea': '',
            # 可坐家具的入座类型，同样由模型填写：stool / toilet / sofa / 空串（空串表示不需要 sitroom）
            'sitType': '',
            # 柜门/抽屉开合：柜门填 cabinet、抽屉填 drawer、空串表示不补（生成器只读这两个字段）
            'openClose': '',
            'openCloseCount': 0,
            'commonRule': row.get('commonRule') or '',
            'exists': bool(variants),
            'prefabs': variants,
            'template': None,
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

        if not variants:
            if wearable:
                entry['issues'].append('穿戴类：不建预制件，箱内写资源名即可')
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
            if (variants or wearable) and not hits:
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

        if duplicate_ids.get(pid, 0) > 1:
            entry['issues'].append(f'PRD 中该编号出现 {duplicate_ids[pid]} 次，按区域分别落位')

        plan.append(entry)
        known.append((base, variants))

    # 模板只做“同类、优先同放置位置”的建议；灯具优先克隆同房间灯具基准（结构见 44_7）
    for entry in plan:
        if entry['exists'] or is_wearable(entry['id']):
            continue
        pool = [e for e in plan if e['exists'] and e['attr'] == entry['attr']]
        if entry['light']:
            lamp_pool = [e for e in pool if e['light']]
            if not lamp_pool:
                # 同房间可能只有固定家具形态的灯具基准，跨「道具属性」复用其结构
                lamp_pool = [e for e in plan if e['exists'] and e['light'] and e['kind'] == entry['kind']]
            if lamp_pool:
                pool = lamp_pool
        else:
            # 非灯具不克隆灯具结构，优先找同房间非灯具外壳
            non_lamp = [e for e in pool if not e['light']]
            if not non_lamp:
                non_lamp = [e for e in plan if e['exists'] and not e['light'] and e['kind'] == entry['kind']]
            if non_lamp:
                pool = non_lamp
        if entry['drink'] and pool:
            # 可饮用物品优先克隆同房间已有的可饮用模板，直接继承 drink/water/receiveWater 与饮品 Feature
            drink_pool = [e for e in pool if e['drink']]
            if drink_pool:
                pool = drink_pool
            else:
                entry['issues'].append('可饮用：房间内没有可饮用模板，生成后需按「可饮用物品」小节补 drink/water/receiveWater')
        if not pool:
            # 同属性没有可用模板时，回落到同房间同类外壳，结构与 Feature 需后续人工调整
            pool = [e for e in plan if e['exists'] and e['kind'] == entry['kind']]
            if pool:
                entry['issues'].append('非同属性模板：仅克隆外壳，需按 PRD 调整结构与 Feature')
        same_place = [e for e in pool if e['type'] == entry['type']]
        source = (same_place or pool)
        entry['template'] = source[0]['prefabs'][0] if source else None
        if not entry['template']:
            entry['issues'].append('房间内没有同类模板，需先手工建一个基准预制件')
        elif entry['light'] and not source[0]['light']:
            entry['issues'].append('灯具：房间内没有灯具模板，生成后需按 44_7 结构补 LightFeature')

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
        print(f'   - {e["id"]} {e["name"]} ({e["attr"]}, {e["placement"]}) 模板={e["template"]}')
    print(f'[plan] 待处理问题：{len(wrong)}')
    for e in wrong:
        print(f'   - {e["id"]} {e["name"]}: ' + '; '.join(e['issues']))
    lights = [e for e in plan if e['light']]
    print(f'[plan] 灯光（isLight/isLighting + brightness）：{len(lights)} 行')
    for e in lights:
        print(f'   - {e["id"]} {e["name"]}: {e["lightNote"]} -> brightness {e["brightness"]}')
    if extras:
        print(f'[plan] 非 PRD 预制件 {len(extras)} 个（变体/辅助/历史遗留）：' + ', '.join(extras[:20]) + (' ...' if len(extras) > 20 else ''))
    print(f'[plan] 计划已写入 {args.out}')


INFO_PREFIXES = ('运行时生成', '穿戴类', '由 ', '辅助/系统编号', 'PRD 中该编号出现')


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
