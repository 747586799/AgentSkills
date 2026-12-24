#!/usr/bin/env python3
"""阶段 5 轻量验收脚本：按 plan.json 检查关键词规则闭环与硬约束静态项。

用法：
    python3 audit_check.py --plan /tmp/plan44.json --assets Assets [--out /tmp/audit44.json]

检查内容：
1. 从 PRD 字段（commonRule/specialRule/click/dragEffect/npcAnim/name/flip 等）重新识别关键词，
   与模型填写的 matchedRules 对比，报告漏记规则。
2. 按 matchedRules 检查各规则必需字段是否闭环（如拆袋产出 id、灯光布尔、抽屉方向等）。
3. 基础字段一致性（drink/audio/stack 与 commonRule、direct/specialArea/sitType 取值）。
4. 若提供 --assets：检查本房间 Feature 副本是否存在、目标预制件是否引用其他房间（Level{M}）。

脚本只读，不修改任何文件。FAIL 以退出码 1 结束，WARN 不影响退出码。
"""

import argparse
import glob
import json
import os
import re

VAL_HEX = re.compile(r'^#[0-9A-Fa-f]{6}$')
LEVEL_REF = re.compile(r'Level\s*(\d+)')

KNOWN_RULES = {
    'storage-stack', 'drink', 'food', 'unwrap', 'click-spawn', 'screen-cycle',
    'click-toggle-effect', 'cabinet-open-close', 'lamp', 'drag-effect', 'comb', 'hand-open',
    'hold-workout', 'lip-color', 'hair-dye', 'audio', 'long-item', 'drag-visual',
    'trash-toilet', 'plate-stack', 'book', 'sitroom', 'placement-filter', 'btn-flip',
    'smallbox-resource', 'clock', 'bed-sleep', 'flotation', 'stove', 'elevator',
    # 基础字段索引行（不要求必须写进 matchedRules，但允许出现）
    'base-direct', 'base-art-reuse',
}

FEATURE_FILES = {
    'drink': ['DrinkFeature.cs'],
    'hair-dye': ['HairDyeFeature.cs', 'DragEffectFeature.cs'],
    'lip-color': ['LipColorFeature.cs'],
    'hand-open': ['HandPaperVisualFeature.cs'],
    'hold-workout': ['DumbbellWorkoutFeature.cs'],
    'screen-cycle': ['ScreenCycleFeature.cs'],
    'click-toggle-effect': ['ClickToggleEffectFeature.cs'],
    'unwrap': ['UnwrapFeature.cs'],
    'click-spawn': ['ClickSpawnFeature.cs'],
    'drag-effect': ['DragEffectFeature.cs'],
    'comb': ['CombFeature.cs', 'DragEffectFeature.cs'],
    'audio': ['AudioItemFeature.cs'],
    'cabinet-open-close': ['FrameOpenCloseFeature.cs', 'CabinetFeature.cs'],
    'lamp': ['LightFeature.cs'],
    'placement-filter': ['PlacementFilterFeature.cs', 'PlacementTargetFilter.cs'],
    'drag-visual': ['DragVisualFeature.cs'],
    'clock': ['RoomClockFeature.cs'],
    'bed-sleep': ['SleepToggleFeature.cs'],
    'stove': ['StoveFeature.cs'],
    'elevator': ['ElevatorFeature.cs', 'ElevatorRoomFeature.cs'],
}


def detect_rules(row):
    """从 PRD 原始字段重新识别规则 id（独立于 matchedRules）。"""
    detected = set()
    common = row.get('commonRule') or ''
    special = row.get('specialRule') or ''
    click = row.get('click') or ''
    drag = row.get('dragEffect') or ''
    npc = row.get('npcAnim') or ''
    name = row.get('name') or ''
    kind = row.get('kind') or ''

    if ('通用_收纳' in common) or ('通用_堆叠' in common):
        detected.add('storage-stack')
    if '通用_喝' in common:
        detected.add('drink')
    if ('特殊_液体混合' in special) or ('特殊_雪顶/纹理液体' in special) or ('特殊_雪顶' in special):
        detected.add('drink')
    if any(tok in common for tok in ('通用_吃', '通用_食物堆叠', '通用_拆袋', '通用_切')):
        detected.add('food')
    if ('拆袋' in click) or ('无法复原' in click and '袋' in click):
        detected.add('unwrap')
    if '生成' in click and ('单击生成' in click or '可生成新物品' in click or '生成新物品' in click):
        detected.add('click-spawn')
    if ('屏幕' in click and any(tok in click for tok in ('开机', '关机', '切换'))):
        detected.add('screen-cycle')
    if any(tok in click for tok in ('柜门', '抽屉')) and any(tok in click for tok in ('打开', '关闭', '开关')) and kind == 'furniture':
        detected.add('cabinet-open-close')
    if any(tok in click for tok in ('打开/关闭', '关闭/打开', '开关')) and not any(tok in click for tok in ('柜门', '抽屉', '灯')):
        particles = ' '.join(row.get(k) or '' for k in ('particle1', 'particle2', 'particle3'))
        if 'ITEM_' in particles:
            detected.add('click-toggle-effect')
    if row.get('light') or ('光' in (row.get('lightNote') or '')) or ('灯' in name):
        if row.get('light') or row.get('lightNote'):
            detected.add('lamp')
    if '触发粒子' in drag:
        detected.add('drag-effect')
    if kind == 'item' and '梳' in name:
        detected.add('comb')
    if '自动打开' in drag:
        detected.add('hand-open')
    if any(tok in drag for tok in ('涂口红', '嘴唇变色')):
        detected.add('lip-color')
    if any(tok in (drag + ' ' + npc) for tok in ('回合',)) and '手持' in (drag + ' ' + npc):
        detected.add('hold-workout')
    if '通用_染发' in common:
        detected.add('hair-dye')
    if '通用_音响' in common:
        detected.add('audio')
    if '通用_旋转角度03_细长类' in common:
        detected.add('long-item')
    if ('通用_素材变化01_拖拽' in common) or ('通用_素材变化02_拖拽+放置位置' in common):
        detected.add('drag-visual')
    if '特殊_垃圾桶/马桶' in special:
        detected.add('trash-toilet')
    if '特殊_堆叠_盘子' in special:
        detected.add('plate-stack')
    if kind == 'item' and '书' in name:
        detected.add('book')
    if kind == 'furniture' and any(tok in name for tok in ('凳', '椅', '沙发', '长凳', '坐墩', '马桶')):
        detected.add('sitroom')
    if '钟' in name or any(tok in (click + ' ' + drag + ' ' + npc) for tok in ('当前时间', '实时时间')):
        detected.add('clock')
    if kind == 'furniture' and any(tok in name for tok in ('灶', '烤箱', '电磁炉', '燃气灶')):
        detected.add('stove')
    if kind == 'furniture' and (
            name in ('电梯', '电梯门', '电梯按钮')
            or ('电梯' in name and any(
                tok in (name + ' ' + click + ' ' + drag + ' ' + common + ' ' + special)
                for tok in ('电梯门', '电梯按钮', '开关门', '打开', '关闭', '楼层', '传送', '切层')))
            or '系统文档电梯' in (click + ' ' + drag)):
        detected.add('elevator')
    if kind == 'furniture' and '床' in name and any(
            tok in (click + ' ' + drag + ' ' + npc + ' ' + common + ' ' + special)
            for tok in ('睡眠', '清醒', '被子', '掀开')):
        detected.add('bed-sleep')
    if kind == 'furniture' and row.get('flip'):
        detected.add('btn-flip')
    if (row.get('floatState') or '') in ('水面', '水中', '沉底'):
        detected.add('flotation')
    if row.get('creationMode') == 'smallBoxResource':
        detected.add('smallbox-resource')
    return detected


def add(findings, severity, row, message):
    findings.append({
        'severity': severity,
        'id': row.get('id', ''),
        'name': row.get('name', ''),
        'message': message,
    })


def check_row(row, room, assets, findings):
    matched = row.get('matchedRules') or []
    if not isinstance(matched, list):
        add(findings, 'FAIL', row, 'matchedRules 不是数组')
        matched = []
    matched_set = set(str(x) for x in matched)

    for rid in matched_set:
        if rid not in KNOWN_RULES:
            add(findings, 'FAIL', row, f'matchedRules 含未知规则 id：{rid}')
    for rid in detect_rules(row):
        if rid not in matched_set:
            add(findings, 'FAIL', row, f'PRD 命中规则 {rid}，但 matchedRules 未记录（漏配风险）')

    kind = row.get('kind')
    common = row.get('commonRule') or ''
    special = row.get('specialRule') or ''
    click = row.get('click') or ''
    drag = row.get('dragEffect') or ''
    name = row.get('name') or ''

    # 基础字段一致性
    if ('通用_喝' in common) != bool(row.get('drink')):
        add(findings, 'FAIL', row, 'drink 与 commonRule 的 通用_喝 不一致')
    if ('通用_音响' in common) != bool(row.get('audio')):
        add(findings, 'WARN', row, 'audio 与 commonRule 的 通用_音响 不一致（重新跑 plan_assets.py）')
    if ('通用_堆叠' in common) != bool(row.get('stack')):
        add(findings, 'WARN', row, 'stack 与 commonRule 的 通用_堆叠 不一致（重新跑 plan_assets.py）')
    if row.get('direct') not in (-1, 0, 1):
        add(findings, 'FAIL', row, f'direct 取值非法：{row.get("direct")!r}（应为 -1/0/1）')
    if not isinstance(row.get('lighting'), bool):
        add(findings, 'FAIL', row, 'lighting 必须为 JSON 布尔值')
    if not isinstance(row.get('initiallyLitAfterUnbox'), bool):
        add(findings, 'FAIL', row, 'initiallyLitAfterUnbox 必须为 JSON 布尔值')
    if row.get('light') and row.get('brightness') not in (1, 2, 3):
        add(findings, 'FAIL', row, f'light=true 但 brightness 非法：{row.get("brightness")!r}')
    if not isinstance(row.get('lightArtName', ''), str):
        add(findings, 'FAIL', row, 'lightArtName 必须为字符串（亮灯图贴图名）')
    if row.get('specialArea') not in ('', 'trashroom', 'toiletroom'):
        add(findings, 'FAIL', row, f'specialArea 取值非法：{row.get("specialArea")!r}')
    if row.get('sitType') not in ('', 'stool', 'toilet', 'sofa'):
        add(findings, 'FAIL', row, f'sitType 取值非法：{row.get("sitType")!r}')
    float_state = row.get('floatState') or ''
    if float_state not in ('', 'NA', '水面', '水中', '沉底'):
        add(findings, 'WARN', row, f'floatState 取值未识别：{float_state!r}（PRD 浮沉应为 NA/水面/水中/沉底）')
    expected_drag_in_water = '特殊_脱离水域' not in special
    if row.get('dragInWater') is not expected_drag_in_water:
        add(findings, 'FAIL', row,
            f'dragInWater 应为 {expected_drag_in_water}（specialRule 含 特殊_脱离水域 时为 false，其余为 true），当前 {row.get("dragInWater")!r}')

    # 规则闭环检查
    def need(cond, msg, sev='FAIL'):
        if not cond:
            add(findings, sev, row, msg)

    if 'unwrap' in matched_set:
        need(bool(row.get('clickUnwrapItemId')), '命中 unwrap 但 clickUnwrapItemId 为空（必须先向用户确认产出 id）')
    if 'click-spawn' in matched_set:
        need(bool(row.get('clickSpawnItemId')), '命中 click-spawn 但 clickSpawnItemId 为空（必须先向用户确认产出 id）')
    if 'screen-cycle' in matched_set:
        need(bool(row.get('screenCycle')), '命中 screen-cycle 但 screenCycle 不为 true')
    if 'click-toggle-effect' in matched_set:
        need(bool(row.get('clickParticle')), '命中 click-toggle-effect 但 clickParticle 为空')
        need(row.get('clickParticle') != row.get('dragParticle'), 'clickParticle 不应与 dragParticle 相同（单击开关勿误填为拖拽粒子）')
    if 'cabinet-open-close' in matched_set:
        need(row.get('openClose') in ('cabinet', 'drawer'), '命中 cabinet-open-close 但 openClose 不是 cabinet/drawer')
        need(isinstance(row.get('openCloseCount'), int) and row.get('openCloseCount', 0) > 0, '命中 cabinet-open-close 但 openCloseCount 未填正整数')
        need(kind == 'furniture', 'cabinet-open-close 只适用于家具', 'WARN')
    if 'lamp' in matched_set:
        need(bool(row.get('light')), '命中 lamp 但 light 不为 true')
        if '灯' in click or '打开' in click or '关闭' in click:
            pass
    if 'drag-effect' in matched_set:
        need(bool(row.get('dragParticle')), '命中 drag-effect 但 dragParticle 为空')
    if 'comb' in matched_set:
        need(kind == 'item', 'comb 仅适用于物品', 'WARN')
        need(bool(row.get('comb')), '命中 comb 但 comb 不为 true')
        if not row.get('dragParticle'):
            add(findings, 'WARN', row, '梳子类物品未填 dragParticle，生成器将默认使用 ITEM_Comb')
    if 'hand-open' in matched_set:
        need(bool(row.get('handOpen')), '命中 hand-open 但 handOpen 不为 true')
    if 'hold-workout' in matched_set:
        need(bool(row.get('holdWorkout')), '命中 hold-workout 但 holdWorkout 不为 true')
        need(isinstance(row.get('workoutPlayCount'), int) and row.get('workoutPlayCount', 0) > 0, 'workoutPlayCount 必须为正整数')
        need(isinstance(row.get('keepWorldRotation'), bool), 'keepWorldRotation 必须为布尔值')
    if 'lip-color' in matched_set:
        need(bool(VAL_HEX.match(row.get('lipColor') or '')), '命中 lip-color 但 lipColor 不是合法 #RRGGBB')
    if 'hair-dye' in matched_set:
        need(bool(row.get('dragParticle')), '命中 hair-dye 但 dragParticle 为空')
        need('NPC_HairColor' not in (row.get('dragParticle') or ''), 'hair-dye 的 dragParticle 不能填 NPC_HairColor')
        if row.get('hairDyeColor'):
            need(bool(VAL_HEX.match(row.get('hairDyeColor'))), 'hairDyeColor 不是合法 #RRGGBB')
    if 'audio' in matched_set:
        need(bool(row.get('audio')), '命中 audio 但 audio 不为 true')
        need(len(row.get('audioParticles') or []) > 0, 'audioParticles 为空')
        need(len(row.get('audioParticles') or []) == len(row.get('audioSounds') or []), 'audioParticles 与 audioSounds 数量不一致')
    if 'long-item' in matched_set:
        need(kind == 'item', 'long-item 只适用于物品', 'WARN')
    if 'trash-toilet' in matched_set:
        area = row.get('specialArea')
        need(area in ('trashroom', 'toiletroom'), '命中 trash-toilet 但 specialArea 未填 trashroom/toiletroom')
        if '马桶' in name:
            need(area == 'toiletroom', '名称为马桶时 specialArea 应为 toiletroom')
        elif area == 'toiletroom':
            need(False, '非马桶名称却填了 toiletroom，请确认')
    if 'sitroom' in matched_set:
        need(row.get('sitType') in ('stool', 'toilet', 'sofa'), '命中 sitroom 但 sitType 未填 stool/toilet/sofa')
        if '马桶' in name:
            need(row.get('sitType') == 'toilet', '马桶 sitType 应为 toilet')
        if '沙发' in name:
            need(row.get('sitType') == 'sofa', '沙发 sitType 应为 sofa')
    if 'btn-flip' in matched_set:
        need(bool(row.get('flip')), '命中 btn-flip 但 flip 不为 true')
    if 'flotation' in matched_set:
        need(float_state in ('水面', '水中', '沉底'), '命中 flotation 但 floatState 不是 水面/水中/沉底')
        expected_density = {'水面': 0.5, '水中': 0.8, '沉底': 2.0}.get(float_state)
        if expected_density is not None:
            density = row.get('density')
            need(isinstance(density, (int, float)) and abs(float(density) - expected_density) < 1e-4,
                 f'flotation 的 density 应为 {expected_density}（PRD 浮沉={float_state}），当前 {density!r}')
    if 'smallbox-resource' in matched_set:
        need(row.get('creationMode') == 'smallBoxResource', '命中 smallbox-resource 但 creationMode 不是 smallBoxResource')
    if 'clock' in matched_set:
        need(bool(row.get('clock')), '命中 clock 但 plan.clock 不为 true')
        for field, label in (('clockDialOffset', '表盘圆心偏移 [x,y]'),
                             ('clockHourPivot', '时针红色轴心 pivot [x,y]'),
                             ('clockMinutePivot', '分针红色轴心 pivot [x,y]')):
            value = row.get(field)
            if not (isinstance(value, list) and len(value) == 2 and all(isinstance(v, (int, float)) for v in value)):
                add(findings, 'WARN', row, f'clock 的 {field} 未填（{label}），生成器会退化占位，需量取后补充')
    if 'bed-sleep' in matched_set:
        sleepers = row.get('bedSleepers')
        need(isinstance(sleepers, int) and sleepers > 0, '命中 bed-sleep 但 bedSleepers 未填正整数（人形睡眠区数量）')
        need(isinstance(row.get('bedPets'), bool), 'bed-sleep 的 bedPets 必须为 JSON 布尔值')
        need(kind == 'furniture', 'bed-sleep 只适用于家具', 'WARN')
    if 'drink' in matched_set or '通用_喝' in common:
        if row.get('drink') and not row.get('drinkKind'):
            add(findings, 'WARN', row, '可饮用物品 drinkKind 未填写（生成器会告警并按 cup 构建；建议显式填 cup/bottle/infinite）')
        if '特殊_液体混合' in special:
            need(row.get('drinkKind') == 'cup', '特殊_液体混合 必须填 drinkKind=cup')
        if row.get('drinkKind') and row.get('drinkKind') not in ('cup', 'bottle', 'infinite'):
            add(findings, 'FAIL', row, f'drinkKind 取值非法：{row.get("drinkKind")!r}')
        if row.get('drinkType') and row.get('drinkType') not in ('normal', 'hot', 'soda'):
            add(findings, 'FAIL', row, f'drinkType 取值非法：{row.get("drinkType")!r}')
        if row.get('drinkColor') and not VAL_HEX.match(row.get('drinkColor')):
            add(findings, 'FAIL', row, 'drinkColor 不是合法 #RRGGBB')
    if 'placement-filter' in matched_set:
        has_filter = bool(row.get('placementAllowedNames') or row.get('placementExcludedNames')
                          or row.get('longItemContainer') or row.get('keepLongItemVertical'))
        if not has_filter:
            add(findings, 'WARN', row, '命中 placement-filter 但名单/细长物容器字段均为空，请确认是否需要')

    # Feature 副本检查
    if assets:
        features_dir = os.path.join(assets, f'Level{room}', 'Script', 'Features')
        required = []
        for rid in matched_set:
            required.extend(FEATURE_FILES.get(rid, []))
        if 'drink' in matched_set and (row.get('drinkKind') == 'cup' or '特殊_液体混合' in special):
            required.append('WaterCupFeature.cs')
        for fn in sorted(set(required)):
            if not os.path.isfile(os.path.join(features_dir, fn)):
                add(findings, 'FAIL', row, f'缺少本房间 Feature 副本：{features_dir}/{fn}')

        # 跨房间引用检查（目标预制件）
        for prefab in row.get('prefabs') or []:
            path = find_prefab(assets, room, prefab)
            if not path:
                continue
            with open(path, encoding='utf-8', errors='ignore') as f:
                text = f.read()
            bad = sorted({int(m) for m in LEVEL_REF.findall(text) if int(m) != int(room)})
            # 过滤误报：仅当出现 Level{M} 且不是当前房间时提示
            if bad:
                add(findings, 'FAIL', row, f'预制件 {prefab} 引用其他房间 Level{bad}：{path}')
            if 'Assets/Level' in text:
                for m in re.finditer(r'Assets/Level(\d+)', text):
                    if int(m.group(1)) != int(room):
                        add(findings, 'FAIL', row, f'预制件 {prefab} 引用其他房间资源路径 Level{m.group(1)}')
                        break

    # 缺失预制件提示（脚本已给 issues）
    for issue in row.get('issues') or []:
        if issue == '缺少预制件':
            add(findings, 'WARN', row, '缺少预制件（如为点名生成范围外或有内嵌/生成解释请忽略）')


def find_prefab(assets, room, prefab):
    for sub in ('Furniture', 'Item', 'Furniture2', 'Item2'):
        p = os.path.join(assets, f'Level{room}', sub, prefab + '.prefab')
        if os.path.isfile(p):
            return p
    return None


def main():
    parser = argparse.ArgumentParser(description='阶段 5 轻量验收：规则闭环与硬约束静态检查')
    parser.add_argument('--plan', required=True, help='plan.json 路径')
    parser.add_argument('--assets', default='', help='Assets 目录（可选，用于检查 Feature 副本与跨房间引用）')
    parser.add_argument('--out', default='', help='可选：输出 JSON 报告路径')
    args = parser.parse_args()

    with open(args.plan, encoding='utf-8') as f:
        plan = json.load(f)
    room = str(plan.get('room', ''))
    assets = args.assets.rstrip('/') if args.assets else ''
    findings = []
    rows = plan.get('rows') or []
    for row in rows:
        check_row(row, room, assets, findings)

    fails = [x for x in findings if x['severity'] == 'FAIL']
    warns = [x for x in findings if x['severity'] == 'WARN']
    print(f'[audit] 房间 {room}：{len(rows)} 行，FAIL {len(fails)}，WARN {len(warns)}')
    for item in findings:
        print(f"  [{item['severity']}] {item['id']} {item['name']}: {item['message']}")
    if args.out:
        with open(args.out, 'w', encoding='utf-8') as f:
            json.dump({
                'room': room,
                'rows': len(rows),
                'fail': len(fails),
                'warn': len(warns),
                'findings': findings,
            }, f, ensure_ascii=False, indent=2)
        print(f'[audit] 报告已写入 {args.out}')
    if fails:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
