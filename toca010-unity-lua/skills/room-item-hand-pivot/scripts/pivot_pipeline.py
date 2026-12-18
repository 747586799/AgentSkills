#!/usr/bin/env python3
"""房间物品托物位置（Sprite Custom Pivot）批量识别与修正工具。

流程：
  1. extract  从 PRD 筛出「交互模式 (人物托物) = Y」的物品，解析预制件 icon 节点贴图
  2. sheets   生成带编号与刻度线的 5x5 拼图总览（控制视觉 token）
  3. 由模型看图给出每个物品的语义握点（归一化坐标），写入 answers.json
     （可选 ask 子命令直接调用 DeepSeek 视觉 API 批量识别）
  4. apply    用 alpha 轮廓把粗坐标吸附到不透明像素，dry-run 后写回贴图 .meta
  5. sheets --mark  生成带新 pivot 十字标记的复核总览

仅依赖 Python 标准库。
"""

import argparse
import base64
import json
import math
import os
import re
import struct
import subprocess
import sys
import urllib.error
import urllib.request
import zlib

# ---------------------------------------------------------------------------
# PNG 读写（8-bit，非隔行）
# ---------------------------------------------------------------------------

PNG_SIG = b'\x89PNG\r\n\x1a\n'


def read_png(path):
    with open(path, 'rb') as f:
        data = f.read()
    if data[:8] != PNG_SIG:
        raise ValueError('%s: 不是 PNG 文件' % path)
    pos = 8
    idat = bytearray()
    plte = None
    trns = None
    w = h = bd = ct = interlace = None
    while pos + 8 <= len(data):
        ln, = struct.unpack('>I', data[pos:pos + 4])
        typ = data[pos + 4:pos + 8]
        chunk = data[pos + 8:pos + 8 + ln]
        pos += 12 + ln
        if typ == b'IHDR':
            w, h, bd, ct, _, _, interlace = struct.unpack('>IIBBBBB', chunk)
        elif typ == b'PLTE':
            plte = chunk
        elif typ == b'tRNS':
            trns = chunk
        elif typ == b'IDAT':
            idat += chunk
        elif typ == b'IEND':
            break
    if bd != 8:
        raise ValueError('%s: 仅支持 8-bit PNG（当前 bit depth=%s）' % (path, bd))
    if interlace != 0:
        raise ValueError('%s: 不支持隔行 PNG' % path)
    ch_map = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}
    if ct not in ch_map:
        raise ValueError('%s: 不支持的 PNG 颜色类型 %s' % (path, ct))
    ch = ch_map[ct]
    stride = w * ch
    raw = zlib.decompress(bytes(idat))
    out = bytearray(h * stride)
    prev = bytearray(stride)
    p = 0
    for y in range(h):
        f = raw[p]
        p += 1
        row = bytearray(raw[p:p + stride])
        p += stride
        if f == 1:
            for i in range(ch, stride):
                row[i] = (row[i] + row[i - ch]) & 255
        elif f == 2:
            for i in range(stride):
                row[i] = (row[i] + prev[i]) & 255
        elif f == 3:
            for i in range(stride):
                a = row[i - ch] if i >= ch else 0
                row[i] = (row[i] + ((a + prev[i]) >> 1)) & 255
        elif f == 4:
            for i in range(stride):
                a = row[i - ch] if i >= ch else 0
                b = prev[i]
                c = prev[i - ch] if i >= ch else 0
                pa = abs(b - c)
                pb = abs(a - c)
                pc = abs(a + b - 2 * c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                row[i] = (row[i] + pr) & 255
        elif f != 0:
            raise ValueError('%s: 未知 PNG 过滤类型 %s' % (path, f))
        out[y * stride:(y + 1) * stride] = row
        prev = row

    if ct == 6:
        return w, h, out
    rgba = bytearray(w * h * 4)
    if ct == 2:
        for i in range(w * h):
            o = i * 3
            rgba[i * 4:i * 4 + 4] = bytes((out[o], out[o + 1], out[o + 2], 255))
    elif ct == 0:
        for i in range(w * h):
            v = out[i]
            rgba[i * 4:i * 4 + 4] = bytes((v, v, v, 255))
    elif ct == 4:
        for i in range(w * h):
            v = out[i * 2]
            rgba[i * 4:i * 4 + 4] = bytes((v, v, v, out[i * 2 + 1]))
    elif ct == 3:
        for i in range(w * h):
            idx = out[i]
            r = plte[idx * 3]
            g = plte[idx * 3 + 1]
            b = plte[idx * 3 + 2]
            a = trns[idx] if trns and idx < len(trns) else 255
            rgba[i * 4:i * 4 + 4] = bytes((r, g, b, a))
    return w, h, rgba


def write_png(path, w, h, rgba):
    def chunk(typ, data):
        return struct.pack('>I', len(data)) + typ + data + struct.pack('>I', zlib.crc32(typ + data) & 0xFFFFFFFF)

    rows = bytearray()
    stride = w * 4
    for y in range(h):
        rows.append(0)
        rows += rgba[y * stride:(y + 1) * stride]
    png = PNG_SIG + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0))
    png += chunk(b'IDAT', zlib.compress(bytes(rows), 6)) + chunk(b'IEND', b'')
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(png)


def read_png_size(path):
    with open(path, 'rb') as f:
        head = f.read(24)
    if head[:8] != PNG_SIG:
        raise ValueError('%s: 不是 PNG 文件' % path)
    return struct.unpack('>II', head[16:24])


# ---------------------------------------------------------------------------
# 绘图基础
# ---------------------------------------------------------------------------

FONT_RAW = {
    '0': '01110 10001 10011 10101 11001 10001 01110',
    '1': '00100 01100 00100 00100 00100 00100 01110',
    '2': '01110 10001 00001 00010 00100 01000 11111',
    '3': '11111 00010 00100 00010 00001 10001 01110',
    '4': '00010 00110 01010 10010 11111 00010 00010',
    '5': '11111 10000 11110 00001 00001 10001 01110',
    '6': '00110 01000 10000 11110 10001 10001 01110',
    '7': '11111 00001 00010 00100 01000 01000 01000',
    '8': '01110 10001 10001 01110 10001 10001 01110',
    '9': '01110 10001 10001 01111 00001 00010 01100',
    'A': '01110 10001 10001 11111 10001 10001 10001',
    'B': '11110 10001 10001 11110 10001 10001 11110',
    'C': '01110 10001 10000 10000 10000 10001 01110',
    'D': '11100 10010 10001 10001 10001 10010 11100',
    'E': '11111 10000 10000 11110 10000 10000 11111',
    'F': '11111 10000 10000 11110 10000 10000 10000',
    'G': '01110 10001 10000 10111 10001 10001 01110',
    'H': '10001 10001 10001 11111 10001 10001 10001',
    'I': '01110 00100 00100 00100 00100 00100 01110',
    'J': '00111 00010 00010 00010 00010 10010 01100',
    'K': '10001 10010 10100 11000 10100 10010 10001',
    'L': '10000 10000 10000 10000 10000 10000 11111',
    'M': '10001 11011 10101 10101 10001 10001 10001',
    'N': '10001 11001 10101 10011 10001 10001 10001',
    'O': '01110 10001 10001 10001 10001 10001 01110',
    'P': '11110 10001 10001 11110 10000 10000 10000',
    'Q': '01110 10001 10001 10001 10101 10010 01101',
    'R': '11110 10001 10001 11110 10100 10010 10001',
    'S': '01111 10000 10000 01110 00001 00001 11110',
    'T': '11111 00100 00100 00100 00100 00100 00100',
    'U': '10001 10001 10001 10001 10001 10001 01110',
    'V': '10001 10001 10001 10001 10001 01010 00100',
    'W': '10001 10001 10001 10101 10101 10101 01010',
    'X': '10001 10001 01010 00100 01010 10001 10001',
    'Y': '10001 10001 01010 00100 00100 00100 00100',
    'Z': '11111 00001 00010 00100 01000 10000 11111',
    '_': '00000 00000 00000 00000 00000 00000 11111',
    '-': '00000 00000 00000 11111 00000 00000 00000',
    '.': '00000 00000 00000 00000 00000 01100 01100',
    ' ': '00000 00000 00000 00000 00000 00000 00000',
}
FONT = {k: v.split() for k, v in FONT_RAW.items()}


def blend_pixel(img, w, h, x, y, r, g, b, a):
    if x < 0 or y < 0 or x >= w or y >= h or a <= 0:
        return
    o = (y * w + x) * 4
    if a >= 255:
        img[o] = r
        img[o + 1] = g
        img[o + 2] = b
        img[o + 3] = 255
        return
    sa = a / 255.0
    img[o] = int(img[o] * (1 - sa) + r * sa)
    img[o + 1] = int(img[o + 1] * (1 - sa) + g * sa)
    img[o + 2] = int(img[o + 2] * (1 - sa) + b * sa)
    img[o + 3] = 255


def fill_rect(img, w, h, x, y, rw, rh, r, g, b, a=255):
    for yy in range(max(0, y), min(h, y + rh)):
        for xx in range(max(0, x), min(w, x + rw)):
            blend_pixel(img, w, h, xx, yy, r, g, b, a)


def draw_text(img, w, h, x, y, text, scale=2, r=255, g=255, b=255, bg=(0, 0, 0, 170)):
    text = text.upper()
    adv = 6 * scale
    tw = len(text) * adv
    if bg:
        fill_rect(img, w, h, x - 2, y - 2, tw + 3, 7 * scale + 3, bg[0], bg[1], bg[2], bg[3])
    for ci, ch in enumerate(text):
        glyph = FONT.get(ch, FONT[' '])
        gx = x + ci * adv
        for ry, row in enumerate(glyph):
            for rx, bit in enumerate(row):
                if bit == '1':
                    fill_rect(img, w, h, gx + rx * scale, y + ry * scale, scale, scale, r, g, b, 255)


def blit_image(dst, dw, dh, src, sw, sh, dx, dy, tw, th):
    """带 alpha 的 bilinear 缩放贴图，叠加到不透明画布 dst 上。"""
    if tw <= 0 or th <= 0 or sw <= 0 or sh <= 0:
        return
    xmap = []
    for i in range(tw):
        fx = (i + 0.5) * sw / tw - 0.5
        if fx < 0:
            fx = 0.0
        elif fx > sw - 1:
            fx = sw - 1.0
        x0 = int(fx)
        x1 = x0 + 1 if x0 + 1 < sw else sw - 1
        xmap.append((x0, x1, fx - x0))
    for j in range(th):
        fy = (j + 0.5) * sh / th - 0.5
        if fy < 0:
            fy = 0.0
        elif fy > sh - 1:
            fy = sh - 1.0
        y0 = int(fy)
        y1 = y0 + 1 if y0 + 1 < sh else sh - 1
        wy = fy - y0
        row0 = y0 * sw * 4
        row1 = y1 * sw * 4
        drow = (dy + j) * dw * 4
        for i in range(tw):
            x0, x1, wx = xmap[i]
            o00 = row0 + x0 * 4
            o10 = row0 + x1 * 4
            o01 = row1 + x0 * 4
            o11 = row1 + x1 * 4
            w00 = (1 - wx) * (1 - wy)
            w10 = wx * (1 - wy)
            w01 = (1 - wx) * wy
            w11 = wx * wy
            a00 = src[o00 + 3] * w00
            a10 = src[o10 + 3] * w10
            a01 = src[o01 + 3] * w01
            a11 = src[o11 + 3] * w11
            a = a00 + a10 + a01 + a11
            if a <= 0.5:
                continue
            rr = src[o00] * a00 + src[o10] * a10 + src[o01] * a01 + src[o11] * a11
            gg = src[o00 + 1] * a00 + src[o10 + 1] * a10 + src[o01 + 1] * a01 + src[o11 + 1] * a11
            bb = src[o00 + 2] * a00 + src[o10 + 2] * a10 + src[o01 + 2] * a01 + src[o11 + 2] * a11
            sa = a / 255.0
            do = drow + (dx + i) * 4
            dst[do] = int(dst[do] * (1 - sa) + (rr / a) * sa)
            dst[do + 1] = int(dst[do + 1] * (1 - sa) + (gg / a) * sa)
            dst[do + 2] = int(dst[do + 2] * (1 - sa) + (bb / a) * sa)
            dst[do + 3] = 255


# ---------------------------------------------------------------------------
# PRD / 预制件 / meta 解析
# ---------------------------------------------------------------------------

def load_prd_rows(prd_path, work_dir):
    if prd_path.endswith('.json'):
        with open(prd_path, encoding='utf-8') as f:
            data = json.load(f)
        return data['rows'] if isinstance(data, dict) else data
    sibling = os.path.join(os.path.dirname(os.path.realpath(__file__)), '..', '..',
                           'room-prd-asset-builder', 'scripts', 'prd_extract.py')
    out = os.path.join(work_dir, 'prd_extracted.json')
    subprocess.check_call([sys.executable, sibling, prd_path, '-o', out])
    with open(out, encoding='utf-8') as f:
        return json.load(f)['rows']


def build_guid_map(assets_dir):
    guid_map = {}
    for root, _, files in os.walk(assets_dir):
        for name in files:
            if not name.endswith('.png.meta'):
                continue
            p = os.path.join(root, name)
            try:
                with open(p, encoding='utf-8', errors='ignore') as f:
                    head = f.read(200)
            except OSError:
                continue
            m = re.search(r'guid: ([0-9a-f]{32})', head)
            if m:
                guid_map[m.group(1)] = p[:-5]
    return guid_map


def resolve_icon_texture(prefab_path, guid_map):
    """解析预制件 icon 节点（没有则回退根节点）Image 的 sprite guid → 贴图路径。"""
    with open(prefab_path, encoding='utf-8', errors='ignore') as f:
        text = f.read()
    matches = list(re.finditer(r'(?m)^--- !u!(\d+) &(-?\d+)[^\n]*\n', text))
    docs = {}
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        docs[int(m.group(2))] = (int(m.group(1)), text[m.end():end])

    icon_go = None
    fallback_go = None
    prefab_name = os.path.splitext(os.path.basename(prefab_path))[0]
    for fid, (cid, body) in docs.items():
        if cid != 1:
            continue
        mn = re.search(r'(?m)^  m_Name: (.+)$', body)
        if not mn:
            continue
        name = mn.group(1).strip()
        if name == 'icon':
            icon_go = (fid, body)
        if name == prefab_name:
            fallback_go = (fid, body)

    target = icon_go or fallback_go
    if target is None:
        raise ValueError('找不到 icon 节点，也找不到同名根节点')
    comp_ids = [int(x) for x in re.findall(r'component: \{fileID: (-?\d+)\}', target[1])]
    for cid in comp_ids:
        if cid not in docs:
            continue
        _, body = docs[cid]
        for field in ('m_Sprite', 'm_OverrideSprite'):
            m = re.search(field + r': \{fileID: (-?\d+)(?:, guid: ([0-9a-f]{32}))?', body)
            if m and m.group(2) and m.group(2) != '0' * 32:
                tex = guid_map.get(m.group(2))
                if tex:
                    return tex
    raise ValueError('icon 节点没有可解析的 Sprite 贴图（可能用了 overrideSprite 或特殊节点）')


def get_meta_pivot(meta_path):
    with open(meta_path, encoding='utf-8', errors='ignore') as f:
        text = f.read()
    m = re.search(r'spritePivot: \{x: ([-\d.]+), y: ([-\d.]+)\}', text)
    a = re.search(r'(?m)^\s*alignment: (\d+)', text)
    if not m:
        return None, None, None
    return float(m.group(1)), float(m.group(2)), (int(a.group(1)) if a else None)


def fmt_num(v):
    s = ('%.7f' % v).rstrip('0').rstrip('.')
    return s if s else '0'


def set_meta_pivot(meta_text, x, y):
    if not re.search(r'(?m)^  spriteMode: 1\s*$', meta_text):
        raise ValueError('spriteMode 不是单图模式(spriteMode: 1)，拒绝自动改写')
    new_text, n1 = re.subn(r'(?m)^(\s*)alignment: \d+', r'\g<1>alignment: 9', meta_text, count=1)
    if n1 != 1:
        raise ValueError('meta 中没有 alignment 字段')
    new_text, n2 = re.subn(
        r'(?m)^(\s*)spritePivot: \{x: [^}]+\}',
        lambda m: '%sspritePivot: {x: %s, y: %s}' % (m.group(1), fmt_num(x), fmt_num(y)),
        new_text, count=1)
    if n2 != 1:
        raise ValueError('meta 中没有 spritePivot 字段')
    return new_text


# ---------------------------------------------------------------------------
# 子命令：extract
# ---------------------------------------------------------------------------

def cmd_extract(args):
    work = args.out
    os.makedirs(work, exist_ok=True)
    rows = load_prd_rows(args.prd, work)
    guid_map = build_guid_map(args.assets)
    id_filter = None
    if args.ids:
        id_filter = {x.strip() for x in args.ids.split(',') if x.strip()}

    items = []
    skipped = []
    can_hand_total = 0
    for r in rows:
        can_hand = str(r.get('canHand', '')).strip().upper()
        if can_hand != 'Y':
            continue
        can_hand_total += 1
        rid = str(r.get('id', '')).strip()
        prefab_name = '%s_%s' % (args.room, rid)
        if id_filter and rid not in id_filter and prefab_name not in id_filter:
            continue
        prefab_path = os.path.join(args.assets, 'Level%s' % args.room, 'Item', prefab_name + '.prefab')
        if not os.path.exists(prefab_path):
            skipped.append({'id': rid, 'name': r.get('name', ''), 'reason': '预制件不存在: ' + prefab_path})
            continue
        try:
            tex = resolve_icon_texture(prefab_path, guid_map)
        except Exception as e:  # noqa: BLE001
            skipped.append({'id': rid, 'name': r.get('name', ''), 'reason': str(e)})
            continue
        meta = tex + '.meta'
        if not os.path.exists(meta):
            skipped.append({'id': rid, 'name': r.get('name', ''), 'reason': 'meta 不存在: ' + meta})
            continue
        try:
            w, h = read_png_size(tex)
        except Exception as e:  # noqa: BLE001
            skipped.append({'id': rid, 'name': r.get('name', ''), 'reason': str(e)})
            continue
        old = get_meta_pivot(meta)
        items.append({
            'id': rid,
            'prefabName': prefab_name,
            'name': r.get('name', ''),
            'prefab': prefab_path,
            'texture': tex,
            'meta': meta,
            'width': w,
            'height': h,
            'oldPivot': list(old[:2]) if old[0] is not None else None,
            'oldAlignment': old[2],
        })

    out = {
        'room': args.room,
        'prd': args.prd,
        'canHandTotal': can_hand_total,
        'items': items,
        'skipped': skipped,
    }
    path = os.path.join(work, 'items.json')
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print('PRD 托物物品(canHand=Y): %d' % can_hand_total)
    print('已解析贴图: %d，跳过: %d' % (len(items), len(skipped)))
    for s in skipped:
        print('  [SKIP] %s %s: %s' % (s['id'], s['name'], s['reason']))
    print('输出: %s' % path)


# ---------------------------------------------------------------------------
# 子命令：sheets
# ---------------------------------------------------------------------------

CHECKER_A = (236, 236, 236)
CHECKER_B = (208, 208, 208)


def build_sheet(items, room, sheet_index, cell, cols, rows, mark_pivot, pivot_override=None):
    sheet_w = cols * cell
    sheet_h = rows * cell
    img = bytearray(sheet_w * sheet_h * 4)
    # 棋盘格背景
    for y in range(sheet_h):
        for x in range(sheet_w):
            c = CHECKER_A if ((x // 16 + y // 16) % 2 == 0) else CHECKER_B
            o = (y * sheet_w + x) * 4
            img[o] = c[0]
            img[o + 1] = c[1]
            img[o + 2] = c[2]
            img[o + 3] = 255

    manifest_items = []
    pad = 6
    for idx, it in enumerate(items):
        col = idx % cols
        row = idx // cols
        cell_x = col * cell
        cell_y = row * cell

        # 格线
        for xx in range(cell_x, cell_x + cell):
            blend_pixel(img, sheet_w, sheet_h, xx, cell_y, 70, 70, 70, 255)
            blend_pixel(img, sheet_w, sheet_h, xx, cell_y + cell - 1, 70, 70, 70, 255)
        for yy in range(cell_y, cell_y + cell):
            blend_pixel(img, sheet_w, sheet_h, cell_x, yy, 70, 70, 70, 255)
            blend_pixel(img, sheet_w, sheet_h, cell_x + cell - 1, yy, 70, 70, 70, 255)
        # 蓝色刻度：0.25 / 0.5 / 0.75
        for frac in (0.25, 0.5, 0.75):
            tx = cell_x + int(round(frac * cell))
            ty = cell_y + int(round(frac * cell))
            for d in range(9):
                blend_pixel(img, sheet_w, sheet_h, tx, cell_y + d, 0, 120, 255, 255)
                blend_pixel(img, sheet_w, sheet_h, tx, cell_y + cell - 1 - d, 0, 120, 255, 255)
                blend_pixel(img, sheet_w, sheet_h, cell_x + d, ty, 0, 120, 255, 255)
                blend_pixel(img, sheet_w, sheet_h, cell_x + cell - 1 - d, ty, 0, 120, 255, 255)

        sw, sh, rgba = read_png(it['texture'])
        box_size = cell - pad * 2
        scale = min(box_size / sw, box_size / sh)
        bw = max(1, int(round(sw * scale)))
        bh = max(1, int(round(sh * scale)))
        lx = (cell - bw) // 2
        ly = (cell - bh) // 2
        blit_image(img, sheet_w, sheet_h, rgba, sw, sh, cell_x + lx, cell_y + ly, bw, bh)

        label = it.get('prefabName') or ('%s_%s' % (room, it['id']))
        draw_text(img, sheet_w, sheet_h, cell_x + 4, cell_y + 4, label, scale=2)

        if mark_pivot or pivot_override is not None:
            if pivot_override is not None:
                pv = pivot_override.get(label)
                pv = (pv[0], pv[1]) if pv else (None, None)
            else:
                pv = get_meta_pivot(it['meta'])
            if pv[0] is not None:
                px = cell_x + lx + pv[0] * bw
                py = cell_y + ly + (1.0 - pv[1]) * bh
                ix, iy = int(round(px)), int(round(py))
                for d in range(-8, 9):
                    blend_pixel(img, sheet_w, sheet_h, ix + d, iy, 255, 0, 0, 255)
                    blend_pixel(img, sheet_w, sheet_h, ix, iy + d, 255, 0, 0, 255)
                for d in range(-2, 3):
                    for e in range(-2, 3):
                        blend_pixel(img, sheet_w, sheet_h, ix + d, iy + e, 255, 0, 0, 255)

        canonical_id = it.get('prefabName') or ('%s_%s' % (room, it['id']))
        manifest_items.append({
            'id': canonical_id,
            'prdId': it['id'],
            'prefabName': it.get('prefabName'),
            'name': it.get('name', ''),
            'texture': it['texture'],
            'meta': it['meta'],
            'src_w': sw,
            'src_h': sh,
            'box_x': lx,
            'box_y': ly,
            'box_w': bw,
            'box_h': bh,
            'col': col,
            'row': row,
        })
    return img, sheet_w, sheet_h, manifest_items


def cmd_sheets(args):
    with open(os.path.join(args.work, 'items.json'), encoding='utf-8') as f:
        data = json.load(f)
    items = data['items']
    cell, cols, rows = args.cell, args.cols, args.rows
    per_sheet = cols * rows
    out_dir = os.path.join(args.work, 'sheets')
    os.makedirs(out_dir, exist_ok=True)
    preview_map = None
    if args.preview:
        with open(args.preview, encoding='utf-8') as f:
            raw = json.load(f)
        plist = raw['items'] if isinstance(raw, dict) else raw
        preview_map = {str(r['id']): r['newPivot'] for r in plist if 'id' in r and 'newPivot' in r}
    sheets = []
    total = len(items)
    for si in range(0, total, per_sheet):
        idx = si // per_sheet + 1
        if args.sheet and idx != args.sheet:
            continue
        chunk = items[si:si + per_sheet]
        img, sw, sh, mitems = build_sheet(chunk, data['room'], idx, cell, cols, rows, args.mark, preview_map)
        suffix = '_mark' if args.mark else ('_preview' if args.preview else '')
        filename = 'sheet_%d%s.png' % (idx, suffix)
        path = os.path.join(out_dir, filename)
        write_png(path, sw, sh, img)
        sheets.append({'index': idx, 'file': 'sheets/' + filename, 'cell': cell, 'items': mitems})
        print('生成 %s（%d 件）' % (path, len(chunk)))
    manifest_name = 'manifest_mark.json' if args.mark else ('manifest_preview.json' if args.preview else 'manifest.json')
    manifest_path = os.path.join(args.work, manifest_name)
    with open(manifest_path, 'w', encoding='utf-8') as f:
        json.dump({'room': data['room'], 'cell': cell, 'cols': cols, 'rows': rows, 'sheets': sheets},
                  f, ensure_ascii=False, indent=2)
    print('manifest: %s' % manifest_path)


# ---------------------------------------------------------------------------
# 子命令：ask（DeepSeek 视觉 API，可选）
# ---------------------------------------------------------------------------

ASK_SYSTEM = '你是游戏美术资产的握点标注助手，只输出要求的 JSON，不要输出解释。'
ASK_PROMPT = (
    '这是一张游戏道具拼图总览，每个 256×256 格子放一个道具，左上角有道具编号标签，'
    '格子四边的蓝色刻度对应 0.25 / 0.5 / 0.75。\n'
    '请判断每个道具被角色拿在手上（托物）时的握点/支撑点：手应该抓住或托住的位置，'
    '例如背包取背带中段、梳子取把手、杯子取杯柄、雨伞取伞柄、书取底部或书脊、灯具取底座或支架；'
    '没有明显握柄时取物品底部或重心附近可被手托住的位置。\n'
    '规则：\n'
    '1. 只标注以下编号：%s\n'
    '2. 坐标以该道具所在的 256×256 格子为基准：x 从左到右 0~1，y 从上到下 0~1。\n'
    '3. 点位尽量落在道具不透明部分上（不要落在棋盘格背景），允许粗略，后续会按 alpha 轮廓吸附。\n'
    '4. 只输出 JSON 对象：{"items":[{"id":"44_3","x":0.42,"y":0.58}]}'
)


def cmd_ask(args):
    api_key = os.environ.get('DEEPSEEK_API_KEY')
    if not api_key:
        print('缺少环境变量 DEEPSEEK_API_KEY', file=sys.stderr)
        sys.exit(1)
    manifest_path = os.path.join(args.work, 'manifest.json')
    with open(manifest_path, encoding='utf-8') as f:
        manifest = json.load(f)
    answers_path = os.path.join(args.work, 'answers.json')
    existing = {}
    if os.path.exists(answers_path):
        with open(answers_path, encoding='utf-8') as f:
            for it in json.load(f).get('items', []):
                existing[it['id']] = it
    total_usage = {'prompt_tokens': 0, 'completion_tokens': 0}
    for sheet in manifest['sheets']:
        if args.sheet and sheet['index'] != args.sheet:
            continue
        ids = [it['id'] for it in sheet['items']]
        with open(os.path.join(args.work, sheet['file']), 'rb') as f:
            b64 = base64.b64encode(f.read()).decode('ascii')
        payload = {
            'model': args.model,
            'messages': [
                {'role': 'system', 'content': ASK_SYSTEM},
                {'role': 'user', 'content': [
                    {'type': 'text', 'text': ASK_PROMPT % '、'.join(ids)},
                    {'type': 'image_url', 'image_url': {'url': 'data:image/png;base64,' + b64}},
                ]},
            ],
            'response_format': {'type': 'json_object'},
            'thinking': {'type': 'disabled'},
            'max_tokens': 4096,
        }
        req = urllib.request.Request(
            'https://api.deepseek.com/chat/completions',
            data=json.dumps(payload).encode('utf-8'),
            headers={'Content-Type': 'application/json', 'Authorization': 'Bearer ' + api_key})
        try:
            with urllib.request.urlopen(req, timeout=180) as resp:
                body = json.loads(resp.read().decode('utf-8'))
        except urllib.error.HTTPError as e:
            print('API 错误 %s: %s' % (e.code, e.read().decode('utf-8', 'ignore')), file=sys.stderr)
            sys.exit(1)
        usage = body.get('usage', {})
        for k in total_usage:
            total_usage[k] += usage.get(k, 0)
        content = body['choices'][0]['message'].get('content') or ''
        content = re.sub(r'^```(?:json)?\s*|\s*```$', '', content.strip())
        try:
            parsed = json.loads(content)
        except json.JSONDecodeError:
            print('无法解析模型输出: %s' % content, file=sys.stderr)
            sys.exit(1)
        got = parsed.get('items', parsed if isinstance(parsed, list) else [])
        valid = 0
        for it in got:
            if 'id' in it and 'x' in it and 'y' in it:
                existing[str(it['id'])] = {'id': str(it['id']), 'x': float(it['x']), 'y': float(it['y'])}
                valid += 1
        print('sheet %d: 解析到 %d/%d 个点位，usage=%s' % (sheet['index'], valid, len(ids), usage))
    merged = {'items': list(existing.values())}
    with open(answers_path, 'w', encoding='utf-8') as f:
        json.dump(merged, f, ensure_ascii=False, indent=2)
    print('answers: %s（累计 %d 条）' % (answers_path, len(existing)))
    print('token 合计: input=%d output=%d' % (total_usage['prompt_tokens'], total_usage['completion_tokens']))


# ---------------------------------------------------------------------------
# 子命令：apply
# ---------------------------------------------------------------------------

def snap_to_opaque(rgba, w, h, sx, sy, min_alpha):
    """在 (sx, sy) 附近找最近的不透明像素，返回 (x, y) 像素坐标。"""
    cx = min(max(int(sx), 0), w - 1)
    cy = min(max(int(sy), 0), h - 1)

    def scan_box(x0, x1, y0, y1):
        best = None
        best_d = None
        x0 = max(0, x0)
        y0 = max(0, y0)
        x1 = min(w - 1, x1)
        y1 = min(h - 1, y1)
        for y in range(y0, y1 + 1):
            base = (y * w) * 4 + 3
            for x in range(x0, x1 + 1):
                if rgba[base + x * 4] >= min_alpha:
                    d = (x - sx) * (x - sx) + (y - sy) * (y - sy)
                    if best_d is None or d < best_d:
                        best_d = d
                        best = (x, y)
        return best

    r = max(8, int(max(w, h) * 0.12))
    hit = scan_box(cx - r, cx + r, cy - r, cy + r)
    if hit:
        return hit
    return scan_box(0, w - 1, 0, h - 1)


def cmd_apply(args):
    with open(os.path.join(args.work, 'items.json'), encoding='utf-8') as f:
        data = json.load(f)
    with open(args.answers, encoding='utf-8') as f:
        ans_raw = json.load(f)
    ans_list = ans_raw['items'] if isinstance(ans_raw, dict) else ans_raw
    answers = {str(a['id']): a for a in ans_list}

    manifest_path = os.path.join(args.work, 'manifest.json')
    manifest = None
    if os.path.exists(manifest_path):
        with open(manifest_path, encoding='utf-8') as f:
            manifest = json.load(f)
    cell_size = manifest['cell'] if manifest else args.cell

    results = []
    missing = []
    near_center = []
    for it in data['items']:
        rid = it.get('prefabName') or ('%s_%s' % (data['room'], it['id']))
        ans = answers.get(rid) or answers.get(str(it['id']))
        if not ans:
            missing.append(rid)
            continue
        w, h, rgba = read_png(it['texture'])
        nx = min(max(float(ans['x']), 0.0), 1.0)
        ny = min(max(float(ans['y']), 0.0), 1.0)
        box = ans.get('box')  # 兼容直接给出源图归一化坐标
        if box:
            src_x, src_y = nx * w, ny * h
        else:
            bx, by, bw, bh = 0, 0, cell_size, cell_size  # 如果 answers 由外部直接填写，默认按整格
            # 优先用 manifest 中该物品在格子里的实际显示区域
            if manifest:
                for sh in manifest['sheets']:
                    for mi in sh['items']:
                        if str(mi['id']) == rid:
                            bx, by, bw, bh = mi['box_x'], mi['box_y'], mi['box_w'], mi['box_h']
                            break
            lx = nx * cell_size - bx
            ly = ny * cell_size - by
            src_x = min(max(lx / bw, 0.0), 1.0) * w
            src_y = min(max(ly / bh, 0.0), 1.0) * h
        # 映射点已落在不透明像素上时保留连续坐标，避免对称物品被像素中心半格量化带偏
        ix = min(max(int(src_x), 0), w - 1)
        iy = min(max(int(src_y), 0), h - 1)
        if rgba[(iy * w + ix) * 4 + 3] >= args.threshold:
            px, py = int(round(src_x)), int(round(src_y))
            new_x = src_x / w
            new_y = 1.0 - src_y / h
        else:
            px, py = snap_to_opaque(rgba, w, h, src_x, src_y, args.threshold)
            new_x = (px + 0.5) / w
            new_y = 1.0 - (py + 0.5) / h
        if abs(new_x - 0.5) <= args.center_eps and abs(new_y - 0.5) <= args.center_eps:
            near_center.append(rid)
            continue
        old = get_meta_pivot(it['meta'])
        results.append({
            'id': rid,
            'prefabName': it.get('prefabName'),
            'texture': it['texture'],
            'meta': it['meta'],
            'oldPivot': list(old[:2]) if old[0] is not None else None,
            'newPivot': [round(new_x, 7), round(new_y, 7)],
            'answer': [nx, ny],
            'snapPx': [px, py],
            'size': [w, h],
        })

    print('%-16s %-24s -> %-24s' % ('id', 'old pivot', 'new pivot'))
    for r in results:
        old_s = '(%.3f, %.3f)' % tuple(r['oldPivot']) if r['oldPivot'] else '(none)'
        new_s = '(%.4f, %.4f)' % tuple(r['newPivot'])
        print('%-16s %-24s -> %s' % (r['id'], old_s, new_s))
    if missing:
        print('缺少答案跳过: %s' % ','.join(missing))
    if near_center:
        print('接近中心点(±%.3f)跳过不改: %s' % (args.center_eps, ','.join(near_center)))
    print('共 %d 项待改' % len(results))

    results_path = os.path.join(args.work, 'results.json')
    with open(results_path, 'w', encoding='utf-8') as f:
        json.dump({'items': results}, f, ensure_ascii=False, indent=2)

    if not args.write:
        print('dry-run 完成，未修改任何文件。确认后追加 --write 写回 meta。')
        return

    backup_dir = os.path.join(args.work, 'meta_backup')
    os.makedirs(backup_dir, exist_ok=True)
    changed = 0
    for r in results:
        meta = r['meta']
        with open(meta, encoding='utf-8', errors='ignore') as f:
            text = f.read()
        try:
            new_text = set_meta_pivot(text, r['newPivot'][0], r['newPivot'][1])
        except Exception as e:  # noqa: BLE001
            print('[FAIL] %s: %s' % (r['id'], e))
            continue
        if new_text == text:
            continue
        bak = os.path.join(backup_dir, os.path.basename(meta))
        if not os.path.exists(bak):
            with open(bak, 'w', encoding='utf-8') as f:
                f.write(text)
        with open(meta, 'w', encoding='utf-8') as f:
            f.write(new_text)
        changed += 1
    print('已写回 %d 个贴图 meta（备份在 %s）' % (changed, backup_dir))
    print('复核：python3 pivot_pipeline.py sheets --work %s --mark' % args.work)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description='房间物品托物位置（Sprite Custom Pivot）批量识别与修正')
    sub = parser.add_subparsers(dest='cmd', required=True)

    p = sub.add_parser('extract', help='从 PRD 解析 canHand=Y 物品及其 icon 贴图')
    p.add_argument('--prd', required=True, help='PRD xlsx 或 prd_extract.py 输出的 json')
    p.add_argument('--room', required=True, help='房间号，如 44')
    p.add_argument('--assets', default='Assets', help='Assets 目录，默认 Assets')
    p.add_argument('--out', required=True, help='工作目录，如 /tmp/pivot44')
    p.add_argument('--ids', default='', help='只处理指定 PRD id，逗号分隔')
    p.set_defaults(func=cmd_extract)

    p = sub.add_parser('sheets', help='生成拼图总览')
    p.add_argument('--work', required=True)
    p.add_argument('--cell', type=int, default=256)
    p.add_argument('--cols', type=int, default=5)
    p.add_argument('--rows', type=int, default=5)
    p.add_argument('--sheet', type=int, default=0, help='只生成指定第几张')
    p.add_argument('--mark', action='store_true', help='在图上标记当前 meta 的 pivot（复核用）')
    p.add_argument('--preview', default='', help='按 apply 产出的 results.json 标记拟改 pivot（写回前预览，不依赖 meta）')
    p.set_defaults(func=cmd_sheets)

    p = sub.add_parser('ask', help='调用 DeepSeek 视觉 API 批量识别握点')
    p.add_argument('--work', required=True)
    p.add_argument('--sheet', type=int, default=0)
    p.add_argument('--model', default='deepseek-flash')
    p.set_defaults(func=cmd_ask)

    p = sub.add_parser('apply', help='alpha 吸附并写回贴图 meta')
    p.add_argument('--work', required=True)
    p.add_argument('--answers', required=True, help='answers.json')
    p.add_argument('--threshold', type=int, default=32, help='不透明判定 alpha 阈值，默认 32')
    p.add_argument('--center-eps', type=float, default=0.01,
                   help='新 pivot 与中心点 (0.5, 0.5) 的 x、y 差值都不超过该值时跳过不改，默认 0.01')
    p.add_argument('--cell', type=int, default=256)
    p.add_argument('--write', action='store_true', help='真正写回 meta（默认 dry-run）')
    p.set_defaults(func=cmd_apply)

    args = parser.parse_args()
    args.func(args)


if __name__ == '__main__':
    main()
