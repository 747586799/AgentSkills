#!/usr/bin/env python3
"""按 PRD 房间号与物品 id 自动在小箱 smallbox 的 pos 下创建/摆放占位子节点。

规则：
- 只处理 PRD 道具属性为「手持物品」或「非手持物品」的行。
- 小箱由用户通过 --area-box 指定区域到小箱的映射（如 3,4=35_small_3）。
- 有预制体的普通物品：读取该物品预制件 icon 对应 PNG 的宽高（只读文件头，不做图像识别）。
- 穿戴资源名物品：衣物（clothes 等可折叠类）读 fold/folder 折叠图宽高；其他穿戴读实际 icon 图宽高。
- y：正常露出物品高度的 2/3；--exposed-px 为最低露出像素（默认 100），高度小于该值时全部露出；
     若物品底部超出 container 底部，则整体往上移到底边贴齐 container 底部。
- x：在不超出 container 左右边缘的前提下横向尽量平均分配；比 container 还宽的不放入并记入提醒。
- 只修改目标 id 对应的 pos 占位节点，不改动同箱其他节点。

用法：
    python3 arrange_smallbox.py --prd prd.xlsx --room 35 --area-box "3,4=35_small_3" --ids clothes_206,35_1046
    python3 arrange_smallbox.py --prd prd.xlsx --room 35 --box 35_small_2 --ids clothes_206 --dry-run
"""

import argparse
import glob
import hashlib
import json
import os
import re
import struct
import zipfile
from xml.etree import ElementTree as ET

EXPOSURE_RATIO = 2.0 / 3.0
MIN_EXPOSED_PX = 100.0
ALLOWED_ATTRS = ('手持物品', '非手持物品')
ROTATE_90_RULE = '通用_旋转角度03_细长类'
ROTATE_90_QUAT = '{x: 0, y: 0, z: 0.7071068, w: 0.7071068}'
ROTATE_90_EULER = '{x: 0, y: 0, z: 90}'

NS = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
REL_NS = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
COLUMNS = {
    '道具编号': 'id',
    '区域': 'area',
    '道具名称': 'name',
    '开箱后房间内道具的数量': 'count',
    '道具属性': 'attr',
    '放置在物品箱中': 'inItemBox',
    '程序_通用规则': 'commonRule',
}


# ---------------------------------------------------------------- PRD 读取

def _col_index(ref):
    m = re.match(r'([A-Z]+)(\d+)', ref)
    if not m:
        return 0, 0
    idx = 0
    for ch in m.group(1):
        idx = idx * 26 + (ord(ch) - 64)
    return idx - 1, int(m.group(2)) - 1


def _shared_strings(z):
    if 'xl/sharedStrings.xml' not in z.namelist():
        return []
    root = ET.fromstring(z.read('xl/sharedStrings.xml'))
    return [''.join(t.text or '' for t in si.iter(NS + 't')) for si in root.findall(NS + 'si')]


def _sheet_path(z, wanted):
    wb = ET.fromstring(z.read('xl/workbook.xml'))
    rels = ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))
    rel_map = {r.get('Id'): r.get('Target') for r in rels}
    for sheet in wb.find(NS + 'sheets'):
        if sheet.get('name') != wanted:
            continue
        target = rel_map.get(sheet.get(REL_NS + 'id'), '').lstrip('/')
        return target if target.startswith('xl/') else 'xl/' + target
    raise SystemExit(f'找不到工作表 {wanted}')


def _read_sheet(z, path):
    ss = _shared_strings(z)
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
            ci, ri = _col_index(cell.get('r'))
            grid[(ri, ci)] = text.strip()
            max_row, max_col = max(max_row, ri), max(max_col, ci)
    merges = root.find(NS + 'mergeCells')
    if merges is not None:
        for mc in merges.findall(NS + 'mergeCell'):
            start, end = mc.get('ref').split(':')
            c1, r1 = _col_index(start)
            c2, r2 = _col_index(end)
            src = grid.get((r1, c1))
            if not src:
                continue
            for r in range(r1, r2 + 1):
                for c in range(c1, c2 + 1):
                    grid.setdefault((r, c), src)
                    max_row, max_col = max(max_row, r), max(max_col, c)
    return [[grid.get((r, c), '') for c in range(max_col + 1)] for r in range(max_row + 1)]


def _parse_count(raw):
    try:
        return int(float(raw))
    except (TypeError, ValueError):
        return 1


def load_prd(path, sheet='PRD'):
    if path.lower().endswith('.json'):
        data = json.load(open(path, encoding='utf-8'))
        rows = data.get('rows', data if isinstance(data, list) else [])
        return [{
            'id': str(r.get('id', '')).split('.')[0].strip(),
            'area': str(r.get('area', '') or '').strip(),
            'name': str(r.get('name', '') or '').strip(),
            'attr': str(r.get('attr', '') or '').strip(),
            'inItemBox': str(r.get('inItemBox', '') or '').strip(),
            'commonRule': str(r.get('commonRule') or r.get('generalRule') or r.get('rule') or '').strip(),
            'count': _parse_count(r.get('count', 1)),
        } for r in rows if str(r.get('id', '')).strip()]
    with zipfile.ZipFile(path) as z:
        rows = _read_sheet(z, _sheet_path(z, sheet))
    if not rows:
        raise SystemExit('PRD 工作表为空')
    header = rows[0]
    index = {}
    for i, title in enumerate(header):
        key = COLUMNS.get(title.strip())
        if key:
            index[key] = i
    if 'id' not in index:
        raise SystemExit('表头缺少「道具编号」，请确认 --sheet 是 PRD 工作表')
    result = []
    for row in rows[1:]:
        def cell(key):
            i = index.get(key)
            return row[i].strip() if i is not None and i < len(row) else ''
        pid = cell('id').split('.')[0].strip().strip('：:')
        if not pid or pid in ('道具编号', '空格自检'):
            continue
        result.append({
            'id': pid,
            'area': ' '.join(cell('area').split()),
            'name': ' '.join(cell('name').split()),
            'attr': ' '.join(cell('attr').split()),
            'inItemBox': cell('inItemBox'),
            'commonRule': ' '.join(cell('commonRule').split()),
            'count': _parse_count(cell('count')),
        })
    return result


# ---------------------------------------------------------------- 通用工具

def is_resource_id(pid):
    """PRD 编号以非数字开头（clothes_/cloth_/glasses_/hat_/outfit_ 等）视为穿戴资源名。"""
    return bool(pid) and not pid[0].isdigit()


def normalize_resource_base(pid):
    # 与 room-prd-asset-builder/plan_assets.py 保持一致
    if pid.lower().startswith('glass_'):
        return 'glasses_' + pid[len('glass_'):]
    return pid


def parse_png_size(path):
    """只读取 PNG 文件头中的宽高，不解析图像内容。"""
    with open(path, 'rb') as f:
        head = f.read(24)
    if len(head) < 24 or head[:8] != b'\x89PNG\r\n\x1a\n':
        raise ValueError(f'不是有效 PNG 文件：{path}')
    return struct.unpack('>II', head[16:24])


def fmt_num(v):
    if abs(v) < 5e-5:
        return '0'
    s = f'{v:.4f}'.rstrip('0').rstrip('.')
    return s if s not in ('', '-0') else '0'


def parse_vec2(text):
    m = re.search(r'\{x:\s*([-\d.eE]+),\s*y:\s*([-\d.eE]+)', text or '')
    if not m:
        return 0.0, 0.0
    return float(m.group(1)), float(m.group(2))


def parse_vec3(text):
    m = re.search(r'\{x:\s*([-\d.eE]+),\s*y:\s*([-\d.eE]+),\s*z:\s*([-\d.eE]+)', text or '')
    if not m:
        return 1.0, 1.0, 1.0
    return float(m.group(1)), float(m.group(2)), float(m.group(3))


def find_line_vec(body, key):
    m = re.search(r'^  ' + re.escape(key) + r': (\{[^\n]*\})', body, re.M)
    return m.group(1) if m else ''


# ---------------------------------------------------------------- 预制件 YAML 读写

DOC_RE = re.compile(r'^--- !u!(\d+) &(-?\d+)(?: stripped)?\n', re.M)


class Prefab:
    def __init__(self, path):
        self.path = path
        with open(path, encoding='utf-8', errors='ignore') as f:
            self.text = f.read()
        matches = list(DOC_RE.finditer(self.text))
        self.preamble = self.text[:matches[0].start()] if matches else self.text
        self.docs = []      # [{'cls': int, 'id': int, 'raw': str}]
        self.by_id = {}
        for i, m in enumerate(matches):
            end = matches[i + 1].start() if i + 1 < len(matches) else len(self.text)
            doc = {'cls': int(m.group(1)), 'id': int(m.group(2)), 'raw': self.text[m.start():end]}
            self.docs.append(doc)
            self.by_id[doc['id']] = doc
        self.used_ids = set(self.by_id)
        self.dirty = False
        self._go_names = {}
        self._go_components = {}
        for doc in self.docs:
            if doc['cls'] == 1:
                m = re.search(r'^  m_Name: (.*)$', doc['raw'], re.M)
                self._go_names[doc['id']] = m.group(1).strip() if m else ''
                self._go_components[doc['id']] = [int(x) for x in re.findall(
                    r'- component: \{fileID: (\d+)\}', doc['raw'])]

    def go_id_for_name(self, name):
        for gid, nm in self._go_names.items():
            if nm == name:
                return gid
        return None

    def go_ids_for_name(self, name):
        return [gid for gid, nm in self._go_names.items() if nm == name]

    def rt_id_for_go(self, go_id):
        for cid in self._go_components.get(go_id, []):
            doc = self.by_id.get(cid)
            if doc and doc['cls'] == 224:
                return cid
        return None

    def rt_for_node(self, name):
        gid = self.go_id_for_name(name)
        if gid is None:
            return None, None
        return gid, self.rt_id_for_go(gid)

    def rt_body(self, rt_id):
        return self.by_id[rt_id]['raw']

    def children_of(self, rt_id):
        body = self.rt_body(rt_id)
        m = re.search(r'^  m_Children:(?: \[\])?\n((?:  - \{fileID: \d+\}\n)*)', body, re.M)
        ids = []
        if m:
            ids = [int(x) for x in re.findall(r'- \{fileID: (\d+)\}', m.group(1))]
        result = []
        for cid in ids:
            if cid not in self.by_id:
                continue
            raw = self.by_id[cid]['raw']
            gm = re.search(r'm_GameObject: \{fileID: (\d+)\}', raw)
            gid = int(gm.group(1)) if gm else None
            result.append({
                'rt_id': cid,
                'go_id': gid,
                'name': self._go_names.get(gid, ''),
                'rt_raw': raw,
            })
        return result

    def container_geometry(self):
        gid, rtid = self.rt_for_node('container')
        if rtid is None:
            raise SystemExit(f'{self.path} 缺少 container 节点')
        raw = self.rt_body(rtid)
        w, h = parse_vec2(find_line_vec(raw, 'm_SizeDelta'))
        px, py = parse_vec2(find_line_vec(raw, 'm_Pivot'))
        left = -px * w
        right = (1.0 - px) * w
        top = (1.0 - py) * h
        bottom = -py * h
        # 若 container 与 pos 共用同一父节点，将纵向边界（及横向中心偏移）折算到 pos 局部空间
        # 水平宽保持 sizeDelta.x，避免模板 scale≈0.9 导致临界宽度物品被误跳过
        _pos_gid, pos_rtid = self.rt_for_node('pos')
        if pos_rtid is not None:
            pos_raw = self.rt_body(pos_rtid)
            cf = re.search(r'm_Father: \{fileID: (\d+)\}', raw)
            pf = re.search(r'm_Father: \{fileID: (\d+)\}', pos_raw)
            if cf and pf and cf.group(1) == pf.group(1):
                c_pos_x, c_pos_y = parse_vec2(find_line_vec(raw, 'm_AnchoredPosition'))
                c_sx, c_sy, _c_sz = parse_vec3(find_line_vec(raw, 'm_LocalScale'))
                p_pos_x, p_pos_y = parse_vec2(find_line_vec(pos_raw, 'm_AnchoredPosition'))
                p_sx, p_sy, _p_sz = parse_vec3(find_line_vec(pos_raw, 'm_LocalScale'))
                c_sx = c_sx if abs(c_sx) > 1e-6 else 1.0
                c_sy = c_sy if abs(c_sy) > 1e-6 else 1.0
                p_sx = p_sx if abs(p_sx) > 1e-6 else 1.0
                p_sy = p_sy if abs(p_sy) > 1e-6 else 1.0
                dx = (c_pos_x - p_pos_x) / p_sx
                left += dx
                right += dx
                top = (c_pos_y + top * c_sy - p_pos_y) / p_sy
                bottom = (c_pos_y + bottom * c_sy - p_pos_y) / p_sy
        return {
            'width': w,
            'height': h,
            'pivot_x': px,
            'pivot_y': py,
            'left': left,
            'right': right,
            'top': top,
            'bottom': bottom,
        }

    def alloc_id(self, seed):
        n = int(hashlib.sha1(seed.encode('utf-8')).hexdigest()[:15], 16)
        if n <= 0:
            n = 1
        while n in self.used_ids:
            n += 1
        self.used_ids.add(n)
        return n

    def add_placeholder(self, name, x, y, w, h, pivot_x=0.5, pivot_y=0.5, rotate_z=0):
        pos_gid, pos_rtid = self.rt_for_node('pos')
        if pos_rtid is None:
            raise SystemExit(f'{self.path} 缺少 pos 节点')
        go_id = self.alloc_id(f'{self.path}|{name}|go|{len(self.docs)}')
        rt_id = self.alloc_id(f'{self.path}|{name}|rt|{len(self.docs)}')
        rot_q = ROTATE_90_QUAT if rotate_z == 90 else '{x: 0, y: 0, z: 0, w: 1}'
        rot_e = ROTATE_90_EULER if rotate_z == 90 else '{x: 0, y: 0, z: 0}'
        go_raw = (
            f'--- !u!1 &{go_id}\n'
            'GameObject:\n'
            '  m_ObjectHideFlags: 0\n'
            '  m_CorrespondingSourceObject: {fileID: 0}\n'
            '  m_PrefabInstance: {fileID: 0}\n'
            '  m_PrefabAsset: {fileID: 0}\n'
            '  serializedVersion: 6\n'
            '  m_Component:\n'
            f'  - component: {{fileID: {rt_id}}}\n'
            '  m_Layer: 5\n'
            f'  m_Name: {name}\n'
            '  m_TagString: Untagged\n'
            '  m_Icon: {fileID: 0}\n'
            '  m_NavMeshLayer: 0\n'
            '  m_StaticEditorFlags: 0\n'
            '  m_IsActive: 1\n'
        )
        rt_raw = (
            f'--- !u!224 &{rt_id}\n'
            'RectTransform:\n'
            '  m_ObjectHideFlags: 0\n'
            '  m_CorrespondingSourceObject: {fileID: 0}\n'
            '  m_PrefabInstance: {fileID: 0}\n'
            '  m_PrefabAsset: {fileID: 0}\n'
            f'  m_GameObject: {{fileID: {go_id}}}\n'
            f'  m_LocalRotation: {rot_q}\n'
            '  m_LocalPosition: {x: 0, y: 0, z: 0}\n'
            '  m_LocalScale: {x: 1, y: 1, z: 1}\n'
            '  m_ConstrainProportionsScale: 0\n'
            '  m_Children: []\n'
            f'  m_Father: {{fileID: {pos_rtid}}}\n'
            f'  m_LocalEulerAnglesHint: {rot_e}\n'
            '  m_AnchorMin: {x: 0.5, y: 0.5}\n'
            '  m_AnchorMax: {x: 0.5, y: 0.5}\n'
            f'  m_AnchoredPosition: {{x: {fmt_num(x)}, y: {fmt_num(y)}}}\n'
            f'  m_SizeDelta: {{x: {fmt_num(w)}, y: {fmt_num(h)}}}\n'
            f'  m_Pivot: {{x: {fmt_num(pivot_x)}, y: {fmt_num(pivot_y)}}}\n'
        )
        self.docs.append({'cls': 1, 'id': go_id, 'raw': go_raw})
        self.docs.append({'cls': 224, 'id': rt_id, 'raw': rt_raw})
        self.by_id[go_id] = self.docs[-2]
        self.by_id[rt_id] = self.docs[-1]
        self._go_names[go_id] = name
        self._go_components[go_id] = [rt_id]
        # 追加到 pos.m_Children
        pos_doc = self.by_id[pos_rtid]
        m = re.search(r'^  m_Children:(?: \[\])?\n((?:  - \{fileID: \d+\}\n)*)', pos_doc['raw'], re.M)
        old_block = m.group(0)
        ids = [int(v) for v in re.findall(r'- \{fileID: (\d+)\}', old_block)]
        ids.append(rt_id)
        new_block = '  m_Children:\n' + ''.join(f'  - {{fileID: {v}}}\n' for v in ids)
        pos_doc['raw'] = pos_doc['raw'].replace(old_block, new_block, 1)
        self.dirty = True
        return rt_id

    def remove_node(self, rt_id):
        """移除 pos 下的一个子节点（GameObject 及其组件文档）并从父节点 m_Children 摘除。"""
        doc = self.by_id.get(rt_id)
        if not doc:
            return False
        gm = re.search(r'm_GameObject: \{fileID: (\d+)\}', doc['raw'])
        go_id = int(gm.group(1)) if gm else None
        remove_ids = {rt_id}
        if go_id is not None and go_id in self.by_id:
            remove_ids.add(go_id)
            remove_ids.update(self._go_components.get(go_id, []))
            for d in self.docs:
                if re.search(r'm_GameObject: \{fileID: ' + str(go_id) + r'\}', d['raw']):
                    remove_ids.add(d['id'])
        fm = re.search(r'm_Father: \{fileID: (\d+)\}', doc['raw'])
        parent_id = int(fm.group(1)) if fm else None
        if parent_id is not None and parent_id in self.by_id:
            parent_doc = self.by_id[parent_id]
            m = re.search(r'^  m_Children:(?: \[\])?\n((?:  - \{fileID: \d+\}\n)*)', parent_doc['raw'], re.M)
            if m:
                ids = [int(v) for v in re.findall(r'- \{fileID: (\d+)\}', m.group(0))]
                ids = [v for v in ids if v != rt_id]
                new_block = ('  m_Children:\n' + ''.join(f'  - {{fileID: {v}}}\n' for v in ids)) if ids else '  m_Children: []\n'
                parent_doc['raw'] = parent_doc['raw'].replace(m.group(0), new_block, 1)
        self.docs = [d for d in self.docs if d['id'] not in remove_ids]
        for rid in remove_ids:
            self.by_id.pop(rid, None)
        if go_id is not None:
            self._go_names.pop(go_id, None)
            self._go_components.pop(go_id, None)
        self.dirty = True
        return True

    def clear_pos_children(self, pos_rt_id):
        """清空 pos 下所有现有子节点（用于用户要求清理所有节点后重新添加）。"""
        children = self.children_of(pos_rt_id)
        for child in children:
            self.remove_node(child['rt_id'])
        pos_doc = self.by_id.get(pos_rt_id)
        if pos_doc:
            m = re.search(r'^  m_Children:(?: \[\])?\n((?:  - \{fileID: \d+\}\n)*)', pos_doc['raw'], re.M)
            if m:
                pos_doc['raw'] = pos_doc['raw'].replace(m.group(0), '  m_Children: []\n', 1)
        self.dirty = True
        return len(children)

    @staticmethod
    def _replace_rt_line(rt_raw, key, value):
        pattern = re.compile(r'^  ' + re.escape(key) + r': .*$', re.M)
        line = f'  {key}: {value}'
        if pattern.search(rt_raw):
            return pattern.sub(lambda _m: line, rt_raw, count=1)
        return rt_raw

    def update_placeholder(self, rt_id, x, y, w, h, pivot_x=0.5, pivot_y=0.5, rotate_z=None):
        doc = self.by_id[rt_id]
        raw = doc['raw']
        raw = self._replace_rt_line(raw, 'm_AnchorMin', '{x: 0.5, y: 0.5}')
        raw = self._replace_rt_line(raw, 'm_AnchorMax', '{x: 0.5, y: 0.5}')
        raw = self._replace_rt_line(
            raw, 'm_Pivot', f'{{x: {fmt_num(pivot_x)}, y: {fmt_num(pivot_y)}}}')
        raw = self._replace_rt_line(
            raw, 'm_AnchoredPosition', f'{{x: {fmt_num(x)}, y: {fmt_num(y)}}}')
        raw = self._replace_rt_line(raw, 'm_SizeDelta', f'{{x: {fmt_num(w)}, y: {fmt_num(h)}}}')
        if rotate_z == 90:
            raw = self._replace_rt_line(raw, 'm_LocalRotation', ROTATE_90_QUAT)
            raw = self._replace_rt_line(raw, 'm_LocalEulerAnglesHint', ROTATE_90_EULER)
        doc['raw'] = raw
        self.dirty = True

    def serialize(self):
        return self.preamble + ''.join(d['raw'] for d in self.docs)

    def save(self):
        tmp = self.path + '.tmp_smallbox'
        with open(tmp, 'w', encoding='utf-8', newline='\n') as f:
            f.write(self.serialize())
        os.replace(tmp, self.path)


# ---------------------------------------------------------------- 图片尺寸解析

CLOTHING_FOLD_TYPES = {
    'clothes', 'cloth', 'babyclothes', 'earring', 'backdecoration',
    'outfit', 'colorcloth', 'top', 'bottom', 'coat', 'dress', 'skirt',
}


class ImageResolver:
    def __init__(self, assets, room):
        self.assets = assets
        self.room = str(room)
        self.costume = os.path.join(assets, 'MainApp', 'UI', 'costume')
        self._guid_map = None
        self._texture_index = None
        self._long_item_guids = None

    def _build_long_item_guids(self):
        guids = set()
        search_roots = [
            os.path.join(self.assets, 'Script'),
            os.path.join(self.assets, f'Level{self.room}'),
        ]
        for base in search_roots:
            if not os.path.isdir(base):
                continue
            for root, _dirs, files in os.walk(base):
                for fn in files:
                    if not fn.lower().endswith('longitemfeature.cs.meta'):
                        continue
                    meta = os.path.join(root, fn)
                    try:
                        with open(meta, encoding='utf-8', errors='ignore') as f:
                            head = f.read(400)
                    except OSError:
                        continue
                    m = re.search(r'^guid: ([0-9a-f]{32})', head, re.M)
                    if m:
                        guids.add(m.group(1))
        self._long_item_guids = guids
        return guids

    def _prefab_has_long_item_feature(self, prefab_path):
        if self._long_item_guids is None:
            self._build_long_item_guids()
        if not self._long_item_guids:
            return False
        try:
            prefab = Prefab(prefab_path)
        except OSError:
            return False
        for doc in prefab.docs:
            if doc['cls'] != 114:
                continue
            m = re.search(r'm_Script: \{fileID: [^}]*guid: ([0-9a-f]{32})', doc['raw'])
            if m and m.group(1) in self._long_item_guids:
                return True
        return False

    def _build_guid_map(self):
        mapping = {}
        base = os.path.join(self.assets, f'Level{self.room}')
        if not os.path.isdir(base):
            self._guid_map = mapping
            return mapping
        for root, _dirs, files in os.walk(base):
            for fn in files:
                if not fn.endswith('.png.meta'):
                    continue
                meta = os.path.join(root, fn)
                try:
                    with open(meta, encoding='utf-8', errors='ignore') as f:
                        head = f.read(400)
                except OSError:
                    continue
                m = re.search(r'^guid: ([0-9a-f]{32})', head, re.M)
                if m:
                    mapping[m.group(1)] = meta[:-5]
        self._guid_map = mapping
        return mapping

    def _build_texture_index(self):
        index = {}
        base = os.path.join(self.assets, f'Level{self.room}')
        for path in glob.glob(os.path.join(base, 'Texture*', '**', '*.png'), recursive=True):
            index.setdefault(os.path.basename(path), []).append(path)
        self._texture_index = index
        return index

    def _find_png_by_guid(self, guid):
        if not guid:
            return None
        if self._guid_map is None:
            self._build_guid_map()
        path = self._guid_map.get(guid)
        if path and os.path.isfile(path):
            return path
        # 少数预制件引用公共层贴图时，不外扫 MainApp 全目录，直接返回失败走兜底
        return None

    def _prefab_icon_png(self, prefab_path):
        prefab = Prefab(prefab_path)
        # 优先取 icon 节点上的 Image.m_Sprite
        candidates = []
        icon_go = prefab.go_id_for_name('icon')
        if icon_go is not None:
            candidates.extend(prefab._go_components.get(icon_go, []))
        # 再取根节点上的 Image
        root_gid = None
        for doc in prefab.docs:
            if doc['cls'] == 224 and re.search(r'm_Father: \{fileID: 0\}', doc['raw']):
                gm = re.search(r'm_GameObject: \{fileID: (\d+)\}', doc['raw'])
                if gm:
                    root_gid = int(gm.group(1))
                    break
        if root_gid is not None:
            candidates.extend(prefab._go_components.get(root_gid, []))
        # 最后取 prefab 内任意 Sprite 引用
        for cid in candidates:
            doc = prefab.by_id.get(cid)
            if not doc or doc['cls'] != 114:
                continue
            m = re.search(r'm_Sprite: \{fileID: [^}]*guid: ([0-9a-f]{32})', doc['raw'])
            if m:
                png = self._find_png_by_guid(m.group(1))
                if png:
                    return png
        for m in re.finditer(r'm_Sprite: \{fileID: [^}]*guid: ([0-9a-f]{32})', prefab.text):
            png = self._find_png_by_guid(m.group(1))
            if png:
                return png
        # 兜底：按编号在房间 Texture* 下找同名 PNG
        if self._texture_index is None:
            self._build_texture_index()
        stem = os.path.basename(prefab_path)[:-len('.prefab')]
        if stem.startswith(self.room + '_'):
            stem = stem[len(self.room) + 1:]
        hits = self._texture_index.get(stem + '.png')
        return hits[0] if hits else None

    def _prefab_dirs(self):
        return [
            os.path.join(self.assets, f'Level{self.room}', 'Item'),
            os.path.join(self.assets, f'Level{self.room}', 'Item2'),
            os.path.join(self.assets, f'Level{self.room}', 'Furniture'),
            os.path.join(self.assets, f'Level{self.room}', 'Furniture2'),
        ]

    def _find_prefab(self, node_name, base):
        dirs = self._prefab_dirs()
        for name in (node_name, base):
            for folder in dirs:
                p = os.path.join(folder, name + '.prefab')
                if os.path.isfile(p):
                    return p
        return None

    def find_variants(self, base):
        """返回房间内 {base}.prefab 及 {base}_{数字}.prefab 的变体名列表，按基础名在前、编号升序排列。"""
        pattern = re.compile(rf'^{re.escape(base)}(?:_(\d+))?\.prefab$')
        found = {}
        for folder in self._prefab_dirs():
            if not os.path.isdir(folder):
                continue
            for fn in os.listdir(folder):
                m = pattern.match(fn)
                if not m:
                    continue
                stem = fn[:-len('.prefab')]
                order = int(m.group(1)) if m.group(1) is not None else -1
                found.setdefault(stem, order)
        return [stem for stem, _ in sorted(found.items(), key=lambda kv: (kv[1], kv[0]))]

    def resource_image(self, base):
        if '_' not in base:
            return None, f'穿戴资源名缺少下划线，无法解析：{base}'
        typ, index = base.split('_', 1)
        typ_l = typ.lower()
        normalized = 'clothes' if typ_l == 'cloth' else typ
        if typ_l == 'hats':
            # PRD 中帽子存在 hats_XX 写法，实际目录为 hat
            typ_l = 'hat'
        cands = []
        if typ_l in ('clothes', 'cloth'):
            # 衣物按 fold 文件夹（实际目录名 folder）下的折叠图宽高
            cands.append(os.path.join(self.costume, 'clothes', 'folder', f'{index}.png'))
            cands.append(os.path.join(self.costume, typ, 'folder', f'{index}.png'))
        elif typ_l == 'babyclothes':
            cands.append(os.path.join(self.costume, 'baby', 'clothes', 'folded', f'{index}.png'))
            cands.append(os.path.join(self.costume, 'baby', 'clothes', 'folder', f'{index}.png'))
        elif typ_l == 'petnecklace':
            cands.append(os.path.join(self.costume, 'pet', 'necklace', 'icon', f'{index}.png'))
            cands.append(os.path.join(self.costume, 'pet', 'necklace', 'folder', f'{index}.png'))
        elif typ_l == 'petcrown':
            cands.append(os.path.join(self.costume, 'pet', 'crown', 'icon', f'{index}.png'))
            cands.append(os.path.join(self.costume, 'pet', 'crown', 'folder', f'{index}.png'))
        elif typ_l in CLOTHING_FOLD_TYPES:
            # 其他可折叠穿戴同样以小箱折叠态展示，读 fold/folder 图
            cands.append(os.path.join(self.costume, typ, 'folder', f'{index}.png'))
            cands.append(os.path.join(self.costume, typ, 'folded', f'{index}.png'))
        else:
            # 其他穿戴按实际显示图（icon）
            cands.append(os.path.join(self.costume, typ_l, 'icon', f'{index}.png'))
            cands.append(os.path.join(self.costume, typ_l, f'{index}.png'))
            cands.append(os.path.join(self.costume, typ_l, 'folder', f'{index}.png'))
            cands.append(os.path.join(self.costume, typ_l, 'folded', f'{index}.png'))
        # 去掉重复候选，保持顺序
        seen = set()
        for p in cands:
            if p in seen:
                continue
            seen.add(p)
            if os.path.isfile(p):
                return p, None
        return None, f'找不到穿戴资源图片：{normalized}_{index}'

    @staticmethod
    def _prefab_root_pivot(prefab_path):
        """读取预制件根节点 RectTransform 的 m_Pivot，找不到时回退 (0.5, 0.5)。"""
        try:
            prefab = Prefab(prefab_path)
        except OSError:
            return 0.5, 0.5
        for doc in prefab.docs:
            if doc['cls'] == 224 and re.search(r'm_Father: \{fileID: 0\}', doc['raw']):
                return parse_vec2(find_line_vec(doc['raw'], 'm_Pivot'))
        return 0.5, 0.5

    def item_image(self, node_name, base):
        prefab_path = self._find_prefab(node_name, base)
        if not prefab_path:
            return None, (0.5, 0.5), False, f'找不到物品预制件：{node_name}'
        png = self._prefab_icon_png(prefab_path)
        if not png:
            return None, (0.5, 0.5), False, f'预制件 {os.path.basename(prefab_path)} 未找到对应图片'
        pivot = self._prefab_root_pivot(prefab_path)
        has_long = self._prefab_has_long_item_feature(prefab_path)
        return png, pivot, has_long, None

    def resolve(self, is_resource, base, node_name):
        if is_resource:
            png, err = self.resource_image(base)
            pivot = (0.5, 0.5)
            has_long = False
        else:
            png, pivot, has_long, err = self.item_image(node_name, base)
        if err:
            return None, err
        try:
            w, h = parse_png_size(png)
        except Exception as exc:
            return None, str(exc)
        return {
            'path': png.replace('\\', '/'),
            'width': int(w),
            'height': int(h),
            'pivot_x': float(pivot[0]),
            'pivot_y': float(pivot[1]),
            'has_long_item_feature': bool(has_long),
            'kind': 'wearable' if is_resource else 'prefab',
        }, None


# ---------------------------------------------------------------- 布局计算

def _balanced_xs(items, left, right):
    """总宽超出盒子时的均匀化横向排布：按物品宽度从大到小依次放置，
    每个物品在自己的允许范围内选择让当前重叠覆盖最低的位置，使整个盒子各处的重叠密度尽量一致。
    不再要求 x 与节点顺序一致。"""
    width = right - left
    bins = max(1, int(round(width)))
    grid = [0] * bins
    xs = [0.0] * len(items)
    order = sorted(range(len(items)), key=lambda i: (-items[i]['w'], i))
    for i in order:
        w = items[i]['w']
        lo = left + w / 2.0
        hi = right - w / 2.0
        step = 1.0
        candidates = []
        c = lo
        while c <= hi + 1e-9:
            candidates.append(c)
            c += step
        if not candidates or candidates[-1] < hi - 1e-9:
            candidates.append(hi)
        best_c = lo
        best_key = None
        for c in candidates:
            a = max(0, int((c - w / 2.0 - left) / width * bins))
            b = min(bins - 1, int((c + w / 2.0 - left) / width * bins) - 1)
            if b < a:
                b = a
            seg = grid[a:b + 1]
            key = (sum(seg), max(seg))
            if best_key is None or key < best_key:
                best_key = key
                best_c = c
        xs[i] = best_c
        a = max(0, int((best_c - w / 2.0 - left) / width * bins))
        b = min(bins - 1, int((best_c + w / 2.0 - left) / width * bins) - 1)
        if b < a:
            b = a
        for k in range(a, b + 1):
            grid[k] += 1
    return xs


def layout_items(items, geom, min_exposed_px):
    """items: [{'w': visible_w, 'h': visible_h, ...}] -> [(x, y, exposedPx), ...]
    y：按高度 2/3 露出；--exposed-px 为最低露出像素，物品高度小于该值时全部露出；
       若物品底部超出 container 底部，则整体上移到底边贴齐 container 底部。
    x：总宽不超过盒子时按等间距（含左右外边距）铺开；超过时按整体重叠密度均匀化放置，
       保证不越界，且盒子各区域物品重叠数尽量一致。
    """
    width = geom['width']
    left = geom['left']
    right = geom['right']
    top = geom['top']
    bottom = geom['bottom']
    n = len(items)
    if n == 0:
        return []
    ys = []
    exposures = []
    for it in items:
        h = it['h']
        py = it.get('pivot_y', 0.5)
        exposure = min(h, max(h * EXPOSURE_RATIO, min_exposed_px))
        item_bottom = top + exposure - h
        if item_bottom < bottom:
            # 物品底部超出 container 底部，整体往上移
            item_bottom = bottom
        y = item_bottom + py * h
        actual_exposure = (item_bottom + h) - top
        ys.append(y)
        exposures.append(actual_exposure)
    xs = []
    if n == 1:
        xs = [(left + right) / 2.0]
    else:
        total_w = sum(it['w'] for it in items)
        if total_w <= width + 1e-4:
            gap = max(0.0, (width - total_w) / (n + 1))
            cursor = left + gap
            for it in items:
                xs.append(cursor + it['w'] / 2.0)
                cursor += it['w'] + gap
        else:
            # 总宽超出：横向无法完全不重叠，按重叠密度均匀化排布
            xs = _balanced_xs(items, left, right)
    xs = [cx + (it.get('pivot_x', 0.5) - 0.5) * it['w'] for cx, it in zip(xs, items)]
    return list(zip(xs, ys, exposures))


# ---------------------------------------------------------------- 主流程

def discover_boxes(assets, room):
    dirs = [
        os.path.join(assets, f'Level{room}', 'Item'),
        os.path.join(assets, f'Level{room}', 'Item2'),
        os.path.join(assets, f'Level{room}', 'Furniture'),
        os.path.join(assets, f'Level{room}', 'Furniture2'),
    ]
    paths = []
    for d in dirs:
        if os.path.isdir(d):
            paths.extend(glob.glob(os.path.join(d, f'{room}_small_*.prefab')))
    return sorted(paths, key=lambda p: (os.path.basename(p), p))


def node_matches(name, base):
    return name == base or name.startswith(base + '_')


def allocate_variant_jobs(base, quantity, existing_names, variants):
    """按变体平均分配待新建节点名。

    返回 (new_node_names, warnings, no_variant_notice)：
    - quantity <= 1：沿用基础名补齐，不做变体判断。
    - quantity > 1 且 len(variants) > 1：按变体平均分配目标总数（余数依次分给排在前面的变体），
      已有节点保留不删，只补齐缺失的变体数量。
    - quantity > 1 且无变体（len(variants) <= 1）：按基础名正常补齐，并返回 no_variant_notice 通知用户。
    """
    total_need = max(0, quantity - len(existing_names))
    if quantity <= 1:
        return [base] * total_need, [], None

    if len(variants) <= 1:
        notice = f'{base} 数量为 {quantity} 但未检测到变体，已按基础名 {base} 摆放，请确认。'
        return [base] * total_need, [notice], {
            'node': base,
            'quantity': quantity,
            'reason': notice,
        }

    warnings = []
    k = len(variants)
    q, rem = divmod(quantity, k)
    want = {v: q + (1 if i < rem else 0) for i, v in enumerate(variants)}
    if rem != 0:
        dist = ', '.join(f'{v}×{want[v]}' for v in variants if want[v] > 0)
        warnings.append(f'{base} 共 {quantity} 个，{k} 种变体无法完全均分，已按 {dist} 分配')

    existing_counts = {}
    for nm in existing_names:
        existing_counts[nm] = existing_counts.get(nm, 0) + 1

    if total_need == 0:
        actual = {v: existing_counts.get(v, 0) for v in variants}
        if actual != want:
            act_str = ', '.join(f'{v}×{actual[v]}' for v in variants)
            want_str = ', '.join(f'{v}×{want[v]}' for v in variants)
            warnings.append(
                f'{base} 已有 {len(existing_names)} 个节点（已满足需求 {quantity}），'
                f'但变体分布不均：当前 {act_str}，均分目标为 {want_str}')
        return [], warnings, None

    deficits = {v: max(0, want[v] - existing_counts.get(v, 0)) for v in variants}
    new_names = []
    for _ in range(total_need):
        # 优先补缺口最大的变体，缺口相同时按变体顺序（基础名、_1、_2...）
        candidates = [v for v in variants if deficits[v] > 0]
        if candidates:
            pick = max(candidates, key=lambda v: (deficits[v], -variants.index(v)))
            deficits[pick] -= 1
        else:
            pick = min(variants, key=lambda v: (existing_counts.get(v, 0), variants.index(v)))
        existing_counts[pick] = existing_counts.get(pick, 0) + 1
        new_names.append(pick)
    return new_names, warnings, None


def normalize_input_id(raw, room):
    raw = raw.strip()
    if not raw:
        return None, None
    prefix = str(room) + '_'
    if raw.startswith(prefix):
        rest = raw[len(prefix):]
        if rest and rest[0].isdigit():
            pid = rest
            if '_' in pid:
                # 例如 35_1055_1 是变体节点名，PRD 行号取前段
                lookup_pid = pid.split('_')[0]
                return pid, lookup_pid
            return pid, pid
    if is_resource_id(raw):
        return raw, raw
    return raw, raw


def area_number(area):
    m = re.match(r'\s*(\d+)', area or '')
    if m:
        return int(m.group(1))
    m = re.search(r'区域\s*(\d+)', area or '')
    return int(m.group(1)) if m else None


def resolve_box_spec(box_spec, boxes, room):
    spec = (box_spec or '').strip()
    if not spec:
        return None, '小箱名为空'
    cands = [
        b for b in boxes
        if b['name'] == spec or b['name'] == spec + '.prefab'
        or os.path.normpath(b['path']) == os.path.normpath(spec)
    ]
    if not cands and re.fullmatch(r'\d+', spec):
        cands = [b for b in boxes if b['name'] == f'{room}_small_{spec}']
    if not cands:
        cands = [b for b in boxes if b['name'].endswith('_small_' + spec)]
    if not cands:
        return None, f'找不到小箱「{box_spec}」'
    return cands[0], None


def parse_area_box_mapping(entries, boxes, room):
    """解析 --area-box：区域号[,区域号...]=小箱；entries 内各项可用分号分隔多条映射。"""
    mapping = {}
    for entry in entries or []:
        for seg in str(entry).split(';'):
            seg = seg.strip()
            if not seg:
                continue
            if '=' not in seg:
                raise SystemExit(f'--area-box 格式错误：{seg}，应为 区域号[,区域号...]=小箱')
            areas_part, box_spec = seg.split('=', 1)
            box, err = resolve_box_spec(box_spec, boxes, room)
            if box is None:
                raise SystemExit(f'--area-box {seg}：{err}')
            for part in areas_part.split(','):
                part = part.strip()
                if not part:
                    continue
                num = area_number(part)
                if num is None:
                    raise SystemExit(f'--area-box 区域号无效：{part}')
                mapping[num] = box
    return mapping


def main():
    parser = argparse.ArgumentParser(description='按 PRD 房间号与物品 id 自动摆放 smallbox pos 占位子节点')
    parser.add_argument('--prd', required=True, help='PRD xlsx 或 prd_extract 输出的 JSON')
    parser.add_argument('--room', required=True, help='房间号，例如 35')
    parser.add_argument('--ids', default='', help='物品 id，逗号分隔；省略时取 PRD 中所有入小箱的手持物品/非手持物品行')
    parser.add_argument('--box', default='', help='手动指定单一小箱名/路径（所有目标强制放入该箱）')
    parser.add_argument('--area-box', action='append', default=[], metavar='AREAS=BOX',
                        help='区域号到小箱的映射，可重复或用分号分隔；如 --area-box "3,4=35_small_3"')
    parser.add_argument('--clear-all', action='store_true',
                        help='先清理目标小箱 pos 下所有现有节点，再按目标物品重新创建摆放')
    parser.add_argument('--assets', default='Assets', help='资产根目录，默认 Assets')
    parser.add_argument('--sheet', default='PRD', help='xlsx 工作表名，默认 PRD')
    parser.add_argument('--exposed-px', type=float, default=MIN_EXPOSED_PX,
                        help='最低露出像素（默认 100）：正常按高度 1/3 露出，高度小于该值时全部露出')
    parser.add_argument('--dry-run', action='store_true', help='只计算并输出结果，不写入预制件')
    parser.add_argument('--report', default='', help='可选：把结果 JSON 写入该路径')
    args = parser.parse_args()

    room = str(args.room)
    prd_rows = load_prd(args.prd, args.sheet)
    rows_by_id = {}
    for r in prd_rows:
        rows_by_id.setdefault(r['id'], []).append(r)

    # 目标物品行：只处理 手持物品 / 非手持物品
    pre_skips = []
    targets = []
    seen_target_keys = set()
    if args.ids.strip():
        for raw in [x.strip() for x in args.ids.split(',') if x.strip()]:
            pid, lookup_pid = normalize_input_id(raw, room)
            base = normalize_resource_base(pid) if is_resource_id(pid) else (
                pid if raw.startswith(room + '_') else f'{room}_{pid}')
            matches = rows_by_id.get(lookup_pid) or rows_by_id.get(pid) or []
            if not matches:
                # 兼容 PRD 的 glass_xx 与节点名 glasses_xx 两种写法
                if base.startswith('glasses_'):
                    alt_id = 'glass_' + base[len('glasses_'):]
                elif base.startswith('glass_'):
                    alt_id = 'glasses_' + base[len('glass_'):]
                else:
                    alt_id = None
                if alt_id:
                    matches = rows_by_id.get(alt_id) or []
            if not matches:
                pre_skips.append({
                    'id': raw, 'node': base,
                    'reason': 'PRD 中未找到该物品，无法确认道具属性为「手持物品」或「非手持物品」，跳过',
                })
                continue
            allowed_rows = [r for r in matches if (r.get('attr') or '').strip() in ALLOWED_ATTRS]
            if not allowed_rows:
                attrs = '/'.join(sorted({(r.get('attr') or '').strip() or '空' for r in matches}))
                pre_skips.append({
                    'id': raw, 'node': base,
                    'reason': f'道具属性「{attrs}」不是手持物品/非手持物品，跳过',
                })
                continue
            for row in allowed_rows:
                key = (base, row['id'], row.get('area', ''))
                if key in seen_target_keys:
                    continue
                seen_target_keys.add(key)
                qty = row.get('count', 1) or 1
                targets.append({
                    'id': raw, 'prd_id': row['id'], 'name': row.get('name', ''),
                    'area': row.get('area', ''), 'attr': row.get('attr', ''),
                    'commonRule': row.get('commonRule', ''),
                    'base': base, 'is_resource': is_resource_id(pid),
                    'quantity': max(1, int(qty)),
                })
    else:
        for row in prd_rows:
            if (row.get('attr') or '').strip() not in ALLOWED_ATTRS:
                continue
            if row.get('inItemBox') != 'Y':
                continue
            pid = row['id']
            base = normalize_resource_base(pid) if is_resource_id(pid) else f'{room}_{pid}'
            key = (base, pid, row.get('area', ''))
            if key in seen_target_keys:
                continue
            seen_target_keys.add(key)
            targets.append({
                'id': pid, 'prd_id': pid, 'name': row.get('name', ''),
                'area': row.get('area', ''), 'attr': row.get('attr', ''),
                'commonRule': row.get('commonRule', ''),
                'base': base, 'is_resource': is_resource_id(pid),
                'quantity': max(1, int(row.get('count', 1) or 1)),
            })

    if not targets and not pre_skips:
        raise SystemExit('没有可摆放的目标物品（检查 --ids、PRD 入小箱标记与道具属性）')

    box_paths = discover_boxes(args.assets, room)
    if not box_paths:
        raise SystemExit(f'Level{room} 下未找到 {room}_small_*.prefab 小箱')
    forced_box_path = None
    if args.box:
        matches = [p for p in box_paths if os.path.basename(p) == args.box
                   or os.path.basename(p) == args.box + '.prefab'
                   or os.path.normpath(p) == os.path.normpath(args.box)]
        if not matches:
            raise SystemExit(f'找不到小箱：{args.box}')
        forced_box_path = matches[0]

    boxes = []
    for p in box_paths:
        prefab = Prefab(p)
        pos_gid, pos_rtid = prefab.rt_for_node('pos')
        if pos_rtid is None:
            raise SystemExit(f'{p} 缺少 pos 节点')
        boxes.append({
            'path': p,
            'name': os.path.basename(p)[:-len('.prefab')],
            'room': room,
            'prefab': prefab,
            'pos_rtid': pos_rtid,
            'children': prefab.children_of(pos_rtid),
            'geom': prefab.container_geometry(),
        })
    forced_box = next((b for b in boxes if b['path'] == forced_box_path), None) if forced_box_path else None
    if forced_box is None and not args.area_box:
        raise SystemExit('请用 --area-box 指定区域到小箱的映射（如 --area-box "3,4=35_small_3"），或用 --box 指定单一小箱')
    area_box_map = parse_area_box_mapping(args.area_box, boxes, room)

    resolver = ImageResolver(args.assets, room)
    report = {'room': room, 'dryRun': bool(args.dry_run), 'boxes': {}, 'skipped': [], 'warnings': [],
              'noVariantNotices': [],
              'areaBox': {str(k): v['name'] for k, v in sorted(area_box_map.items())}}
    report['skipped'].extend(pre_skips)
    # box name -> {'jobs': [job], 'prefab': Prefab, ...}
    box_jobs = {}

    def add_job(box, target, node_name, is_new, rt_id=None):
        bucket = box_jobs.setdefault(box['name'], {'box': box, 'jobs': [], 'seen_rt': set()})
        if not is_new:
            if rt_id in bucket['seen_rt']:
                return
            bucket['seen_rt'].add(rt_id)
        bucket['jobs'].append({
            'target': target,
            'node_name': node_name,
            'is_new': is_new,
            'rt_id': rt_id,
        })

    # 解析每个目标的目标小箱；若用户要求清理所有节点，先清空涉及小箱的 pos 再重新添加
    pending_targets = []
    for target in targets:
        if forced_box is not None:
            target_box = forced_box
        else:
            target_area_num = area_number(target['area'])
            target_box = area_box_map.get(target_area_num) if target_area_num is not None else None
            if target_box is None:
                reason = (f"{target['base']}：区域「{target['area'] or '空'}」未在 --area-box 映射中"
                          f"指定小箱，暂不放入")
                entry = {'id': target['id'], 'node': target['base'], 'reason': reason}
                pre_skips.append(entry)
                report['skipped'].append(dict(entry))
                continue
        target['_box'] = target_box
        pending_targets.append(target)

    report['cleared'] = {}
    if args.clear_all:
        for target in pending_targets:
            box = target['_box']
            if box['name'] in report['cleared']:
                continue
            cleared_count = box['prefab'].clear_pos_children(box['pos_rtid'])
            box['children'] = []
            report['cleared'][box['name']] = cleared_count
            report['warnings'].append(
                f"{box['name']} 已清理 pos 下 {cleared_count} 个现有节点，仅保留本次目标物品")

    # 按目标小箱补齐数量
    for target in pending_targets:
        target_box = target['_box']
        existing = [c for c in target_box['children'] if node_matches(c['name'], target['base'])]
        for child in existing:
            add_job(target_box, target, child['name'], False, child['rt_id'])
        other_boxes = [
            b['name'] for b in boxes
            if b is not target_box and any(node_matches(c['name'], target['base']) for c in b['children'])
        ]
        if other_boxes and not existing:
            report['warnings'].append(
                f"{target['base']} 按区域「{target['area'] or '空'}」应放入 {target_box['name']}，"
                f"但 {', '.join(other_boxes)} 也存在同名节点；已在 {target_box['name']} 新建，"
                f"旧箱节点未自动删除，请确认是否需要清理")
        variants = [] if target['is_resource'] else resolver.find_variants(target['base'])
        existing_names = [c['name'] for c in existing]
        new_names, alloc_warnings, no_variant_notice = allocate_variant_jobs(
            target['base'], target['quantity'], existing_names, variants)
        report['warnings'].extend(alloc_warnings)
        if no_variant_notice is not None:
            no_variant_notice['id'] = target['id']
            no_variant_notice['box'] = target_box['name']
            report['noVariantNotices'].append(no_variant_notice)
        for vname in new_names:
            add_job(target_box, target, vname, True, None)

    if not box_jobs:
        report['warnings'].append('没有需要摆放的物品')

    # 计算并写回各小箱
    for box_name, bucket in box_jobs.items():
        box = bucket['box']
        geom = box['geom']
        prefab = box['prefab']
        box_report = {
            'path': box['path'],
            'container': {
                'width': geom['width'], 'height': geom['height'],
                'left': geom['left'], 'right': geom['right'],
                'top': geom['top'], 'bottom': geom['bottom'],
            },
            'placed': [],
            'skipped': [],
        }
        valid = []
        for job in bucket['jobs']:
            target = job['target']
            image, err = resolver.resolve(target['is_resource'], target['base'], job['node_name'])
            if err:
                entry = {'id': target['id'], 'node': job['node_name'], 'reason': err}
                box_report['skipped'].append(entry)
                report['skipped'].append(dict(entry, box=box_name))
                continue
            scale_x = scale_y = 1.0
            if not job['is_new'] and job['rt_id'] is not None:
                rt_raw = prefab.rt_body(job['rt_id'])
                sx, sy, _sz = parse_vec3(find_line_vec(rt_raw, 'm_LocalScale'))
                if sx:
                    scale_x = abs(sx)
                if sy:
                    scale_y = abs(sy)
            rotate_90 = (
                ROTATE_90_RULE in (target.get('commonRule') or '')
                or image.get('has_long_item_feature', False)
            )
            rotate_z = 90 if rotate_90 else 0
            if rotate_90:
                visible_w = image['height'] * scale_y
                visible_h = image['width'] * scale_x
                # 逆时针旋转 90°：(lx, ly) -> (-ly, lx)，有效轴心随之映射
                eff_pivot_x = 1.0 - image['pivot_y']
                eff_pivot_y = image['pivot_x']
            else:
                visible_w = image['width'] * scale_x
                visible_h = image['height'] * scale_y
                eff_pivot_x = image['pivot_x']
                eff_pivot_y = image['pivot_y']
            if visible_w > geom['width'] + 1e-4:
                dim_note = (f"旋转90°后显示宽 {fmt_num(visible_w)}（原图高 {image['height']}）"
                            if rotate_90 else
                            f"图片宽 {image['width']}（显示宽 {fmt_num(visible_w)}）")
                entry = {
                    'id': target['id'], 'node': job['node_name'],
                    'imageWidth': image['width'], 'imageHeight': image['height'],
                    'rotationZ': rotate_z,
                    'reason': f"{dim_note}大于盒子宽 {fmt_num(geom['width'])}，比盒子宽，暂不放入",
                }
                box_report['skipped'].append(entry)
                report['skipped'].append(dict(entry, box=box_name))
                continue
            job.update({
                'image': image,
                'scale_x': scale_x,
                'scale_y': scale_y,
                'rotate_z': rotate_z,
                'pivot_x': eff_pivot_x,
                'pivot_y': eff_pivot_y,
                'raw_pivot_x': image['pivot_x'],
                'raw_pivot_y': image['pivot_y'],
                'w': visible_w,
                'h': visible_h,
            })
            valid.append(job)

        positions = layout_items(valid, geom, args.exposed_px)
        for job, (x, y, exposed_px) in zip(valid, positions):
            target = job['target']
            image = job['image']
            if job['is_new']:
                prefab.add_placeholder(
                    job['node_name'], x, y, image['width'], image['height'],
                    job['raw_pivot_x'], job['raw_pivot_y'], rotate_z=job['rotate_z'])
                action = 'created'
            else:
                prefab.update_placeholder(
                    job['rt_id'], x, y, image['width'], image['height'],
                    job['raw_pivot_x'], job['raw_pivot_y'],
                    rotate_z=(90 if job['rotate_z'] == 90 else None))
                action = 'moved'
            box_report['placed'].append({
                'id': target['id'],
                'node': job['node_name'],
                'action': action,
                'kind': image['kind'],
                'image': image['path'],
                'imageWidth': image['width'],
                'imageHeight': image['height'],
                'rotationZ': job['rotate_z'],
                'pivotX': job['raw_pivot_x'],
                'pivotY': job['raw_pivot_y'],
                'scaleX': job['scale_x'],
                'scaleY': job['scale_y'],
                'x': round(x, 4),
                'y': round(y, 4),
                'exposedPx': round(exposed_px, 4),
            })
        if box_report['placed'] or box_report['skipped']:
            report['boxes'][box_name] = box_report

    if not args.dry_run:
        for box in boxes:
            if box['prefab'].dirty:
                box['prefab'].save()

    if args.report:
        with open(args.report, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)

    # 控制台输出
    tag = '[smallbox][dry-run]' if args.dry_run else '[smallbox]'
    for box_name, br in report['boxes'].items():
        c = br['container']
        print(f"{tag} {box_name} container={fmt_num(c['width'])}x{fmt_num(c['height'])} "
              f"top={fmt_num(c['top'])}")
        for p in br['placed']:
            rot = f" rot={p['rotationZ']}" if p.get('rotationZ') else ''
            print(f"   + {p['node']} [{p['action']}] img={p['imageWidth']}x{p['imageHeight']}{rot} "
                  f"pos=({fmt_num(p['x'])}, {fmt_num(p['y'])}) exposed={fmt_num(p['exposedPx'])}px")
        for s in br['skipped']:
            print(f"   ! 跳过 {s['node']}: {s['reason']}")
    for s in pre_skips:
        print(f"{tag} ! 跳过 {s['node']}: {s['reason']}")
    for w in report['warnings']:
        print(f'{tag} 提示：{w}')
    if report['noVariantNotices']:
        nodes = '、'.join(f"{n['node']}×{n['quantity']}" for n in report['noVariantNotices'])
        print(f"{tag} 注意：以下物品数量大于 1 但无变体，已按基础名摆放：{nodes}")
    if report['skipped']:
        print(f"{tag} 共 {len(report['skipped'])} 个物品未放入，请留意上方提醒。")
    total_placed = sum(len(br['placed']) for br in report['boxes'].values())
    print(f"{tag} 完成：摆放 {total_placed} 个，跳过 {len(report['skipped'])} 个"
          + ('（未写入）' if args.dry_run else ''))


if __name__ == '__main__':
    main()
