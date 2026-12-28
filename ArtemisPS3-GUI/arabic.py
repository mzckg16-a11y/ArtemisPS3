# Arabic interface for Artemis PS3 (GPL; original by Dnawrkshp / bucanero). Run inside ArtemisPS3-GUI.
import re, glob, shutil, unicodedata as u
T = {"Start game":"تشغيل اللعبة","Cheats":"الأكواد","Online DB":"أكواد الإنترنت","Options":"الإعدادات","About":"عن البرنامج",
"User List":"قائمة المستخدم","Cheat Option":"خيارات الكود","Cheat View":"عرض الكود",
"Background Music":"موسيقى الخلفية","Sort Cheats":"ترتيب الأكواد","Menu Animations":"حركة القوائم",
"Version Update Check":"التحقق من التحديثات","Horizontal Margin":"المسافة الأفقية","Vertical Margin":"المسافة العمودية",
"Update Local Cheats":"تحديث الأكواد","Clear Local Cache":"مسح الملفات المؤقتة","Plugin Version":"إصدار الإضافة",
"PlayStation 3 Hacking System":"نظام أكواد PlayStation 3","version:":"الإصدار:","constant":"دائم","once":"مرة",
"Loading cheats...":"جاري تحميل الأكواد...","Loading online cheats...":"تحميل أكواد الإنترنت...",
"Scanning installed games...":"البحث عن الألعاب...","Thank You for using Artemis!":"شكرا لاستخدامك Artemis!",
"an open source hacking system":"نظام أكواد مفتوح المصدر","Project Artemis:":"مشروع Artemis:",
"Designer":"المصمم","Programmer":"المبرمج","Network code":"برمجة الشبكة","Project Founder":"مؤسس المشروع",
"Artemis Logo":"شعار البرنامج"}
BTN = {"Select":"اختيار","Back":"رجوع","Filter":"تصفية","Refresh":"تحديث","Enable":"تفعيل",
"Toggle Mode":"تغيير النوع","View Code":"عرض الكود"}
codes = ['\0' if i in (0x29, 0x2E) else None for i in range(128)]   # byte 0x80+i draws codes[i]

def forms(c):
    r = {}
    for k in ('ISOLATED', 'FINAL', 'INITIAL', 'MEDIAL'):
        try: r[k] = u.lookup(u.name(c) + ' ' + k + ' FORM')
        except KeyError: pass
    return r

def shape(s):
    o = []; i = 0; prev = False
    letter = lambda c: '\u0621' <= c <= '\u064a'
    while i < len(s):
        c = s[i]; f = forms(c) if letter(c) else {}
        if c == 'ل' and i + 1 < len(s) and s[i+1] in 'اأإآ':
            n = {'ا':'', 'أ':' WITH HAMZA ABOVE', 'إ':' WITH HAMZA BELOW', 'آ':' WITH MADDA ABOVE'}[s[i+1]]
            o.append(u.lookup('ARABIC LIGATURE LAM WITH ALEF%s %s FORM' % (n, 'FINAL' if prev else 'ISOLATED')))
            prev = False; i += 2; continue
        if not f: o.append(c); prev = False; i += 1; continue
        join = 'INITIAL' in f and i + 1 < len(s) and letter(s[i+1]) and 'FINAL' in forms(s[i+1])
        k = ('MEDIAL' if join else 'FINAL') if prev and 'FINAL' in f else ('INITIAL' if join else 'ISOLATED')
        o.append(f.get(k, c)); prev = join; i += 1
    return ''.join(o)

def visual(s):
    run = r'[A-Za-z0-9]+'
    return ''.join(re.findall(run + r'(?: ' + run + r')*|.', shape(s))[::-1])

def cstr(s):
    out = ''
    for c in s:
        if ord(c) < 128 and c >= ' ': out += c
        elif ord(c) < 32: out += '\\%03o' % ord(c)
        else:
            if c not in codes: codes[codes.index(None)] = c
            out += '\\%03o' % (128 + codes.index(c))
    return '"' + out + '"'

def footer(m):
    parts = re.findall(r'(\\x1[0-3]) ([A-Za-z]+(?: [A-Za-z]+)?)', m.group(0))
    if not parts or any(w not in BTN for _, w in parts): return m.group(0)
    items = [cstr(visual(BTN[w]))[1:-1] + ' ' + '\\%03o' % int(b[2:], 16) for b, w in parts]
    return '"' + '    '.join(items[::-1]) + '"'

if 'arabic_ttf' not in open('src/ttf_fonts.c', encoding='latin-1').read():
    done = 0
    for path in glob.glob('src/*.c') + glob.glob('include/menu*.h'):
        lines = open(path, encoding='latin-1').read().split('\n')
        for n, line in enumerate(lines):
            # system dialogs, logs and comparisons stay English (the PS3 font has no Arabic)
            if re.search(r'show_dialog|show_message|LOG|strcmp|strstr|#include', line): continue
            line = re.sub(r'"(?:[^"\\]|\\.)*\\x1[0-3](?:[^"\\]|\\.)*"', footer, line)
            for en, ar in T.items():
                q = '"%s"' % en
                if q in line: line = line.replace(q, cstr(visual(ar))); done += 1
            lines[n] = line
        open(path, 'w', encoding='latin-1').write('\n'.join(lines))
    pass
    f = open('src/ttf_fonts.c', encoding='latin-1').read()
    table = 'static const unsigned short ar_map[128] = {%s};\n' % ','.join(str(ord(c)) if c else '0' for c in codes)
    loader = '''static FT_Library ar_lib;
static FT_Face ar_face;
'''
    f = f.replace('void TTF_to_Bitmap(', '#include <ppu-types.h>\n#include "arabic_ttf.h"\n' + table + loader + 'void TTF_to_Bitmap(', 1)
    a = f.index('void TTF_to_Bitmap(uint8_t chr'); b = f.index('memset(bitmap', a)
    body = f[a:b]
    body = body.replace('int width = *w;', '''int width = *w;
    FT_Face fc = face;
    FT_ULong code = (unsigned char) chr;
    if (code >= 128 && ar_map[code - 128]) {
        if (!ar_face && !FT_Init_FreeType(&ar_lib))
            FT_New_Memory_Face(ar_lib, (const FT_Byte *) arabic_ttf, arabic_ttf_size, 0, &ar_face);
        if (ar_face) { fc = ar_face; code = ar_map[code - 128]; }
    }''', 1)
    body = body.replace('FT_Set_Pixel_Sizes(face,', 'FT_Set_Pixel_Sizes(fc,').replace('face->glyph', 'fc->glyph')
    body = body.replace('FT_Load_Char(face, (char) chr,', 'FT_Load_Char(fc, code,')
    assert 'FT_Load_Char(fc, code' in body
    open('src/ttf_fonts.c', 'w', encoding='latin-1').write(f[:a] + body + f[b:])
    shutil.copy('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 'data/arabic.ttf')
    # joined letters must touch: use the drawn width, not the Latin advance
    f = open('src/ttf_fonts.c', encoding='latin-1').read()
    joins = ','.join('1' if c and c != '\0' and ('FINAL' in u.name(c) or 'MEDIAL' in u.name(c)) else '0' for c in codes)
    f = f.replace('static FT_Library ar_lib;', 'static const char ar_join[128] = {%s};\nstatic FT_Library ar_lib;' % joins, 1)
    f = f.replace('int width = *w;', 'int width = *w;\n    int cell = *w;', 1)
    a = f.index('void TTF_to_Bitmap(uint8_t chr')
    end = f.index('\n}', a)
    fix = '''
    if (ar_face && fc == ar_face) {
        int bw = slot->bitmap.width;
        if (bw > cell) bw = cell;
        *w = bw + (ar_join[(unsigned char) chr - 128] ? -1 : 2);
        if (*w < 1) *w = 1;
    }'''
    open('src/ttf_fonts.c', 'w', encoding='latin-1').write(f[:end] + fix + f[end:])
    f = open('src/ttf_fonts.c', encoding='latin-1').read()
    old = 'if(FT_Load_Char(fc, code, FT_LOAD_RENDER )) {(*w) = 0; return;}'
    assert old in f
    new = '''if (ar_face && fc == ar_face) {
        if (FT_Load_Char(fc, code, FT_LOAD_NO_HINTING)) {(*w) = 0; return;}
        FT_Outline_Embolden(&slot->outline, 40);
        if (FT_Render_Glyph(slot, FT_RENDER_MODE_NORMAL)) {(*w) = 0; return;}
    } else if(FT_Load_Char(fc, code, FT_LOAD_RENDER )) {(*w) = 0; return;}'''
    f = f.replace(old, new, 1).replace('#include "arabic_ttf.h"', '#include "arabic_ttf.h"\n#include FT_OUTLINE_H', 1)
    open('src/ttf_fonts.c', 'w', encoding='latin-1').write(f)
    # Arabic glyphs: fixed 28px in the 32px cell, no shrinking
    f = open('src/ttf_fonts.c', encoding='latin-1').read()
    f = f.replace('FT_Set_Pixel_Sizes(fc, (width), (*h));', 'if (ar_face && fc == ar_face) FT_Set_Pixel_Sizes(fc, 28, 28);\n    else FT_Set_Pixel_Sizes(fc, (width), (*h));', 1)
    f = f.replace('if (slot->bitmap.width > *w && width == *w)', 'if (!(ar_face && fc == ar_face) && slot->bitmap.width > *w && width == *w)', 1)
    open('src/ttf_fonts.c', 'w', encoding='latin-1').write(f)
    # the menus add extra space after every letter: Arabic letters skip it and are drawn a bit larger
    g = open('src/libfont.c', encoding='latin-1').read()
    table = 'static const char ar_byte[128] = {%s};\n#define IS_AR(c) ((u8)(c) >= 128 && ar_byte[(u8)(c) - 128])\n' % ','.join('1' if c and c != '\0' else '0' for c in codes)
    g = g.replace('int WidthFromStr(u8 * str)', table + 'int WidthFromStr(u8 * str)', 1)
    old = '\t\tif (schr)\n\t\t\tw += ((font_datas.sx * schr->sx)'
    assert old in g
    g = g.replace(old, '''\t\tif (IS_AR(*str))
\t\t\tw += (font_datas.sx * 6 / 5) * font_datas.fonts[font_datas.current_font].fw[*str] / (float)font_datas.fonts[font_datas.current_font].w;
\t\telse if (schr)
\t\t\tw += ((font_datas.sx * schr->sx)''', 1)
    a = g.index('float DrawString(float x'); b = g.index('DrawChar(x, y, font_datas.Z, (u8) *str);', a)
    g = g[:b] + '''if (IS_AR(*str)) {
            int ox = font_datas.sx, oy = font_datas.sy;
            font_datas.sx = ox * 6 / 5; font_datas.sy = oy * 6 / 5;
            DrawChar(x, y - (font_datas.sy - oy) * 31.0f / 32.0f, font_datas.Z, (u8) *str);
            x += (float) font_datas.sx * font_datas.fonts[font_datas.current_font].fw[(u8) *str] / font_datas.fonts[font_datas.current_font].w;
            font_datas.sx = ox; font_datas.sy = oy;
            str++;
            continue;
        }

        ''' + g[b:]
    open('src/libfont.c', 'w', encoding='latin-1').write(g)
    print('translated places:', done, 'letter shapes:', len([c for c in codes if c]))
