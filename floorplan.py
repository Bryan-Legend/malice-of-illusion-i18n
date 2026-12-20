"""Redraw the two floor-plan images with labels from ui/<lang>.json -> images/<lang>/*.webp
Usage: python floorplan.py [lang ...]"""
import json, pathlib, subprocess, sys, tempfile
R = pathlib.Path(__file__).parent
EDGE = r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'
ROOM, YARD, YARD_FINAL, WHITE, INK = '#dbedf5', '#5e929a', '#68999f', '#fcfbfb', '#06292c'
FONT = {'zh-Hant': "'Noto Serif TC','PMingLiU','MingLiU','Microsoft JhengHei',serif", 'th': "'Noto Serif Thai','Leelawadee UI','Tahoma',sans-serif", 'vi': "'Cambria','Times New Roman',serif", 'zh-Hans': "'Noto Serif SC','SimSun',serif", 'ko': "'Noto Serif KR','Batang','Malgun Gothic',serif"}
# x, y, w, h of the Japanese label | colour behind it | ui key | font px | max text width | text colour | rotate
L = [
    (598, 125, 84, 215, ROOM, 'plan_girls', 36, 134, INK, 0),
    (752, 125, 84, 215, ROOM, 'plan_boys', 36, 134, INK, 0),
    (1050, 190, 195, 80, ROOM, 'plan_records', 46, 380, INK, 0),
    (1420, 235, 84, 125, ROOM, 'plan_ward', 46, 205, INK, 0),
    (620, 560, 80, 180, ROOM, 'plan_staff', 46, 168, INK, 0),
    (975, 525, 155, 90, YARD, 'plan_yard', 54, 540, '#fff', 0),
    (1465, 605, 180, 80, ROOM, 'plan_study', 46, 235, INK, 0),
    (200, 795, 180, 75, ROOM, 'plan_library', 46, 500, INK, 0),
    (6, 624, 23, 78, WHITE, 'plan_entrance', 17, 74, INK, 90),
]
for lang in sys.argv[1:] or [f.stem for f in (R / 'ui').glob('*.json')]:
    ui = json.loads((R / 'ui' / f'{lang}.json').read_text('utf-8'))
    out = R / 'images' / lang
    out.mkdir(parents=True, exist_ok=True)
    tmp = pathlib.Path(tempfile.mkdtemp())
    for name in ('floor-plan', 'floor-plan-final'):
        base = tmp / f'{name}.png'
        # clear the old title from the transparent corner, keep the walls
        subprocess.run(['magick', str(R / f'source/assets/{name}.webp'), '-alpha', 'set', '(', '-size', '440x570', 'xc:black', ')',
                        '-compose', 'DstOut', '-composite', str(base)], check=True)
        h = f'<body><img src="{base.as_uri()}">'
        for x, y, w, hh, bg, key, fs, mw, col, rot in L:
            if bg == YARD and name.endswith('final'):
                bg = YARD_FINAL
            upright = ''
            if rot and lang in ('zh-Hans', 'zh-Hant', 'ko'):
                rot, upright = 0, 'writing-mode:vertical-rl;text-orientation:upright;'
            h += f'<i style="left:{x}px;top:{y}px;width:{w}px;height:{hh}px;background:{bg}"></i>'
            h += f'<b data-w="{mw}" style="{upright}left:{x+w/2}px;top:{y+hh/2}px;font-size:{fs}px;color:{col};transform:translate(-50%,-50%) rotate({rot}deg)">{ui[key]}</b>'
        h += f'<b data-w="375" style="left:225px;top:279px;font-size:50px;color:#0a3d40;transform:translate(-50%,-50%);border:solid #0a3d40;border-width:4px 0;padding:26px 6px">{ui["plan_title"]}</b>'
        h += '<script>document.querySelectorAll("b").forEach(b=>{let s=parseFloat(b.style.fontSize);while(b.offsetWidth>+b.dataset.w&&s>9)b.style.fontSize=(s-=.5)+"px"})</script>'
        page, png = tmp / f'{name}.html', tmp / f'{name}-out.png'
        page.write_text('<meta charset=utf-8><style>html,body{margin:0;background:transparent;overflow:hidden}img,i,b{position:absolute;left:0;top:0}'
                        f'b{{font-family:{FONT.get(lang, "Georgia,serif")};text-align:center;line-height:1.15;white-space:nowrap;width:max-content}}</style>' + h, 'utf-8')
        subprocess.run([EDGE, '--headless', '--disable-gpu', '--hide-scrollbars', '--force-device-scale-factor=1', '--allow-file-access-from-files',
                        '--default-background-color=00000000', '--window-size=1688,932', f'--screenshot={png}', page.as_uri()], check=True, capture_output=True)
        subprocess.run(['magick', str(png), '-quality', '92', str(out / f'{name}.webp')], check=True)
    print(lang, 'floor plans ok')
