#!/usr/bin/env python3
"""从房间 PRD xlsx 中抽取「PRD」工作表，输出扁平 JSON。

不依赖第三方库，仅用标准库解析 xlsx（zip + xml）。
用法：
    python3 prd_extract.py <prd.xlsx> [-s PRD] [-o prd.json]
"""

import argparse
import json
import re
import sys
import zipfile
from xml.etree import ElementTree as ET

NS = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
REL_NS = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'

# PRD 表头 -> JSON 字段
COLUMNS = {
    '道具编号': 'id',
    '区域': 'area',
    '道具名称': 'name',
    '开箱后房间内道具的数量': 'count',
    '道具属性': 'attr',
    '浮沉': 'float',
    '道具类别（二级菜单）': 'cat2',
    '道具类别（三级菜单）': 'cat3',
    '放置在家具箱中': 'inFurnitureBox',
    '放置在物品箱中': 'inItemBox',
    '放置位置': 'place',
    '装修模式下能否翻转（视觉对称物品为N）': 'flip',
    '装修模式 (拖拽)': 'decoDrag',
    '交互模式 (拖拽)': 'interactDrag',
    '交互模式 (人物托物)': 'canHand',
    '人类/怪物NPC 交互动画': 'npcAnim',
    '单击交互效果': 'click',
    '拖拽交互效果': 'dragEffect',
    '程序_通用规则': 'commonRule',
    '程序_特殊规则': 'specialRule',
    '程序Notes': 'notes',
    '粒子效果1': 'particle1',
    '粒子效果2': 'particle2',
    '粒子效果3': 'particle3',
    '美术note': 'artNote',
    '音效1': 'sound1',
    '音效2': 'sound2',
    '音效3': 'sound3',
    '音效4': 'sound4',
    '交互音效': 'interactSound',
}

SKIP_IDS = {'', '道具编号', '空格自检'}


def col_index(ref):
    m = re.match(r'([A-Z]+)(\d+)', ref)
    if not m:
        return 0, 0
    idx = 0
    for ch in m.group(1):
        idx = idx * 26 + (ord(ch) - 64)
    return idx - 1, int(m.group(2)) - 1


def shared_strings(z):
    if 'xl/sharedStrings.xml' not in z.namelist():
        return []
    root = ET.fromstring(z.read('xl/sharedStrings.xml'))
    return [''.join(t.text or '' for t in si.iter(NS + 't')) for si in root.findall(NS + 'si')]


def sheet_path(z, wanted):
    wb = ET.fromstring(z.read('xl/workbook.xml'))
    rels = ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))
    rel_map = {r.get('Id'): r.get('Target') for r in rels}
    for sheet in wb.find(NS + 'sheets'):
        if sheet.get('name') != wanted:
            continue
        target = rel_map.get(sheet.get(REL_NS + 'id'), '')
        target = target.lstrip('/')
        return target if target.startswith('xl/') else 'xl/' + target
    raise SystemExit(f'找不到工作表 {wanted}')


def read_sheet(z, path):
    ss = shared_strings(z)
    root = ET.fromstring(z.read(path))
    grid = {}
    max_row = max_col = 0
    for row in root.iter(NS + 'row'):
        for cell in row.findall(NS + 'c'):
            ctype = cell.get('t')
            value = cell.find(NS + 'v')
            inline = cell.find(NS + 'is')
            text = ''
            if ctype == 's' and value is not None:
                text = ss[int(value.text)]
            elif ctype == 'inlineStr' and inline is not None:
                text = ''.join(t.text or '' for t in inline.iter(NS + 't'))
            elif value is not None:
                text = value.text or ''
            if not text.strip():
                continue
            ci, ri = col_index(cell.get('r'))
            grid[(ri, ci)] = text.strip()
            max_row, max_col = max(max_row, ri), max(max_col, ci)

    merges = root.find(NS + 'mergeCells')
    if merges is not None:
        for mc in merges.findall(NS + 'mergeCell'):
            start, end = mc.get('ref').split(':')
            c1, r1 = col_index(start)
            c2, r2 = col_index(end)
            src = grid.get((r1, c1))
            if not src:
                continue
            for r in range(r1, r2 + 1):
                for c in range(c1, c2 + 1):
                    grid.setdefault((r, c), src)
                    max_row, max_col = max(max_row, r), max(max_col, c)

    return [[grid.get((r, c), '') for c in range(max_col + 1)] for r in range(max_row + 1)]


def normalize_id(raw):
    return raw.split('.')[0].strip().strip('：:')


def normalize_text(raw):
    return ' '.join(raw.replace('\n', ' ').split())


def build(rows):
    header = rows[0]
    index = {}
    for i, title in enumerate(header):
        key = COLUMNS.get(title.strip())
        if key:
            index[key] = i
    if 'id' not in index:
        raise SystemExit('表头缺少「道具编号」，请确认选中的是 PRD 工作表')

    result = []
    for row in rows[1:]:
        def cell(key):
            i = index.get(key)
            return row[i].strip() if i is not None and i < len(row) else ''

        pid = normalize_id(cell('id'))
        if pid in SKIP_IDS or not pid:
            continue
        item = {'id': pid}
        for key in index:
            if key != 'id':
                item[key] = normalize_text(cell(key))
        item['count'] = parse_count(item.get('count', ''))
        result.append(item)
    return result


def parse_count(raw):
    try:
        return float(raw)
    except (TypeError, ValueError):
        return 0.0


def main():
    parser = argparse.ArgumentParser(description='抽取 PRD 工作表为 JSON')
    parser.add_argument('xlsx')
    parser.add_argument('-s', '--sheet', default='PRD')
    parser.add_argument('-o', '--out', default='prd.json')
    args = parser.parse_args()

    with zipfile.ZipFile(args.xlsx) as z:
        rows = read_sheet(z, sheet_path(z, args.sheet))
    data = build(rows)
    with open(args.out, 'w', encoding='utf-8') as f:
        json.dump({'sheet': args.sheet, 'rows': data}, f, ensure_ascii=False, indent=2)
    print(f'[prd_extract] {len(data)} 行 -> {args.out}')
    if not data:
        sys.exit('未解析到任何道具行')


if __name__ == '__main__':
    main()
