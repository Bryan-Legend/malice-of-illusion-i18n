"""Build localized sites: source/ + tr/<lang>/part*.txt + ui/<lang>.json -> site/<lang>/

Usage: python build.py [lang ...]     (default: every language that has a ui file)
Data ids (path, chapter, character) stay Japanese because the app uses them as keys;
everything the player sees is translated. In the templates below, §key§ is a ui string.
"""
import json, pathlib, re, shutil, sys
from extract import JA, LEAF

R = pathlib.Path(__file__).parent
S = R / 'source'
BASE = 'https://bryan-legend.github.io/malice-of-illusion-i18n/'  # public address of site/; change it if the site moves
ORIGINAL = 'https://malice.ibarayugi.com/'
KANA = re.compile(r'[\u3041-\u3096\u30a1-\u30fa\u30fc]+')
HAN = re.compile(r'[\u3041-\u3096\u30a1-\u30fa\u30fc\u3400-\u9fff]+')
SRC = json.loads((R / 'strings_ja.json').read_text('utf-8'))
NAME_KEYS = {'ハレ': 'hare', 'ユキ': 'yuki', 'ホシノ': 'hoshino', 'タイヨウ': 'taiyo'}
CH_KEYS = {'第一章': 'ch1', '第二章': 'ch2', '第三章': 'ch3', '最終章': 'ch_final', '終幕': 'ch_end'}
ZH = ('zh-Hans', 'zh-Hant')
FONTS = {'zh-Hant': ('Noto Sans TC', 'Noto Serif TC'), 'th': ('Noto Sans Thai', 'Noto Serif Thai'), 'zh-Hans': ('Noto Sans SC', 'Noto Serif SC'), 'ko': ('Noto Sans KR', 'Noto Serif KR')}
SHEET_NOTICE = re.compile(r'^あなたが(?:ハレ|ユキ|ホシノ|タイヨウ)で間違いなければ、下へスクロールして下さい。$')
QUOTES = ' \u00a0\u202f"“”„‟«»‹›「」『』《》〈〉:：'
ALLOWED = {*NAME_KEYS, *CH_KEYS, '星空のマリス', '荒廃のマリス', '幻想のマリス', '導入', 'マーダーミステリーを始める前に', 'の証拠品一覧'}

APP = [
    ("const KEY='gensou-malice-v1';", "const KEY='gensou-malice-§html_lang§-v1';\nconst NAMES=@NAMES@,CHAPTERS=@CHAPTERS@;\nconst nameOf=k=>NAMES[k]||k,chapterOf=k=>CHAPTERS[k]||k;"),
    ("age:'11歳 / 男',description:'病院で最年長。黒髪のくせっ毛が特徴。'", "age:'§age_hare§',description:'§desc_hare§'"),
    ("age:'10歳 / 女',description:'頭が良く、テストはいつも一番。'", "age:'§age_yuki§',description:'§desc_yuki§'"),
    ("age:'9歳 / 女',description:'一番年下だが、丁寧で大人びている。手先が器用。'", "age:'§age_hoshino§',description:'§desc_hoshino§'"),
    ("en:'TAIYOU',age:'9歳 / 男',description:'元気な男の子、手先が器用でモノ作りが趣味。'", "en:'TAIYO',age:'§age_taiyo§',description:'§desc_taiyo§'"),
    ("open?'メニューを閉じる':'メニューを開く'", "open?'§menu_close§':'§menu_open§'"),
    ("'aria-label','メニューを開く'", "'aria-label','§menu_open§'"),
    ("link.textContent=own()+'のシート'", "link.textContent='§x_sheet§'.replaceAll('%s',nameOf(own()))"),
    ("title:'カードを読み込めませんでした'", "title:'§card_fail_t§'"),
    ("通信環境を確認して、もう一度カードを開いてください。", "§card_fail§"),
    ("カードを小さくたたむ", "§card_min§"),
    ("page.kind==='sheet'?page.character:page.title;", "page.kind==='sheet'?nameOf(page.character):page.title;"),
    ("(page.chapter+' / キャラクターシート'):page.kind==='clue'?'調査情報':'ご案内'", "(chapterOf(page.chapter)+' / §char_sheet§'):page.kind==='clue'?'§investigation§':'§information§'"),
    ("${e(title)}のカードを移動", "${'§move_card§'.replaceAll('%s',e(title))}"),
    ("見出しをドラッグして移動できます。矢印キーでも移動できます。", "§move_hint§"),
    ("カードを閉じる", "§card_close§"), ("見出しをつかんで移動", "§drag§"), ("別タブで開く", "§other_tab§"), ("カードを広げる", "§card_max§"),
    ("document.title='幻想のマリス｜無料マーダーミステリー'", "document.title='§title§ | §free_mm§'"),
    ("続きから読む（${e(resumeMeta.chapter||resumeMeta.path)}）", "§continue_reading§ (${e(resumeMeta.chapter?chapterOf(resumeMeta.chapter):resumeMeta.title)})"),
    ('alt="${c.name}"', 'alt="${nameOf(c.name)}"'),
    ('<h3 class="character-name">${c.name}</h3>', '<h3 class="character-name">${nameOf(c.name)}</h3>'),
    ("copy(['この物語を生きるのは、','あなたたち。'],['担当するキャラクターを','四人で話し合って','決めてください。'])", "copy(['§chars_intro§'])"),
    ("copy(['以上の4人から、','それぞれ自分が担当するキャラクターを','話し合って決めてください。'],['決まりましたら、','次へ進んで下さい。'])", "copy(['§chars_note§'])"),
    ("copy(['はじめての方や初心者向けの','マーダーミステリーです。'],['スマートフォンだけでも','遊べます。'])", "copy(['§guide_intro§'])"),
    ("copy(['担当するキャラクターを','話し合って決めましょう。'],['ゲームマスターは不要です。'])", "copy(['§prep1§'])"),
    ("copy(['LINEやDiscordなどの','通話アプリをご用意ください。'],['プレイヤー全員がブラウザで','このページを開きます。'])", "copy(['§prep2§'])"),
    ("copy(['各ページの指示に従って','進めます。'],['初めて遊ぶ方は','「始める前に」も','お読みください。'])", "copy(['§prep3§'])"),
    ("キャラクターを確認してください。", "§confirm_char§"),
    ('alt="${e(c.name)}"', 'alt="${e(nameOf(c.name))}"'),
    ('<span class="sidebar-label">${e(page.chapter)}</span><br><strong>${e(c.name)}</strong>',
     '<span class="sidebar-label">${e(chapterOf(page.chapter))}</span><br><strong>${e(nameOf(c.name))}</strong>'),
    ("copy([`「${page.character}」の`,'キャラクターシートを開きます。'],['自分の担当が',`「${page.character}」で`,'間違いないか確認してください。'])",
     "copy(['§sheet_confirm§'.replaceAll('%s',nameOf(page.character))])"),
    ("`「${page.character}」のシートを開く`", "'§open_x_sheet§'.replaceAll('%s',nameOf(page.character))"),
    ("(/次へ進む|最終章へ進む/.test(b.label))", "!!b.next"),
    ("related.path+'のPVをYouTubeの別タブ・別窓で開く'", "'§trailer§'.replaceAll('%s',related.title)"),
    ("videoUrl?related.path:b.alt", "videoUrl?related.title:b.alt"),
    ("b.label==='？？？の床'", "b.floor"),
    ("b.text.includes('【第一章：証拠品一覧】')", "b.evidence"),
    ("label:chapter+'：証拠品一覧'", "label:'§evidence§'.replaceAll('%s',chapterOf(chapter))"),
    ("${/なし|？？？/.test(b.alt)?'見取り図':e(b.alt)}を拡大", "${'§enlarge§'.replaceAll('%s',e(b.alt))}"),
    ("タップして拡大", "§tap_enlarge§"), ("メディアを開く", "§open_media§"),
    ("page.kind==='sheet'?withoutSheetNotice(b.html):b.html", "b.html"),
    (" const chapter=page.kind==='stage'&&page.title.match(/^(第一章|第二章|第三章|最終章|終幕)「(.+)」$/);", " const chapter=page.kind==='stage'&&page.heading;"),
    ("紹介ページへ戻る", "§back_main§"), ('aria-label="ページ移動"', 'aria-label="§page_nav§"'), ("前のページへ", "§prev_page§"),
    (">次へ進む</a>`:lastLink", ">§next§</a>`:lastLink"),
    ("page.title+'｜幻想のマリス'", "page.title+' | §title§'"),
    ('aria-label="終幕のタイトル"', 'aria-label="§finale_title§"'),
    ("<small>終幕</small><span>幻想のマリス</span>", "<small>§ch_end§</small><span>§title§</span>"),
    ("{sheet:'キャラクターシート',stage:'物語を進める',clue:'調査情報',info:'ご案内'}", "{sheet:'§char_sheet§',stage:'§the_story§',clue:'§investigation§',info:'§information§'}"),
    ("あなたのキャラクター", "§your_char§"),
    ("${e(own())}のシート", "${'§x_sheet§'.replaceAll('%s',e(nameOf(own())))}"),
    ('aria-label="読むときの操作"', 'aria-label="§reading_controls§"'),
    ("${e(page.chapter||'幻想のマリス')}", "${e(page.chapter?chapterOf(page.chapter):'§title§')}"),
    ("<span>文字</span>", "<span>§text§</span>"), ("文字を小さく", "§smaller§"), ("文字を大きく", "§larger§"),
    ("この端末のタイマー", "§timer§"), ("残り時間", "§remaining§"),
    ('id="timer-toggle">開始<', 'id="timer-toggle">§t_start§<'), (">リセット<", ">§t_reset§<"),
    ("全員で時間を合わせて、開始してください。", "§t_note§"), ("紹介ページへ</a>", "§to_main§</a>"),
    ("読み終えたら、このタブを閉じて進行中のページへ戻ってください。", "§close_tab§"),
    ("state.until?'一時停止':'開始'", "state.until?'§t_pause§':'§t_start§'"),
    ("toggle.textContent='終了'", "toggle.textContent='§t_done§'"), ("時間になりました", "§t_up§"),
    ("ページが見つかりません。", "§err_404§"),
    ("ページを読み込めませんでした。通信環境を確認して、もう一度開いてください。", "§err_load§"),
    ("ページの準備ができませんでした。時間をおいて再読み込みしてください。", "§err_init§"),
]
SHARED = [  # in both the app's home view and the prerendered index.html
    ("青い光が差し込む病院の廊下と、一脚の車椅子。幻想のマリスのメインビジュアル。", "§hero_alt§"),
    ('<h1>幻想の<br><span>マリス</span></h1>', '<h1>§title_line1§§title_gap§<br><span>§title_line2§</span></h1>'),
    ('aria-label="幻想のマリス"', 'aria-label="§title§"'), ("無料マーダーミステリー</p>", "§free_mm§</p>"),
    ("―――子供たちの世界は、<br>それが全てだった。", "§lead1§<br>§lead2§"),
    ('href="#guide">ゲームをはじめる', 'href="#guide">§start_game§'), ("物語を知る", "§about_story§"),
    ("<dt>プレイ人数</dt><dd>4<small>人専用</small></dd>", "<dt>§fact_players§</dt><dd>§fact_players_v§</dd>"),
    ("<dt>プレイ時間</dt><dd>約2<small>時間</small>30<small>分</small></dd>", "<dt>§fact_time§</dt><dd>§fact_time_v§</dd>"),
    ("<dt>ゲームマスター</dt><dd>不要</dd>", "<dt>§fact_gm§</dt><dd>§fact_gm_v§</dd>"),
    ("<dt>プレイ料金</dt><dd>無料</dd>", "<dt>§fact_price§</dt><dd>§fact_price_v§</dd>"),
    ("STORY / 物語", "§eyebrow_story§"), ("白い壁と天井、<br>長い廊下。", "§story_h1§<br>§story_h2§"),
    ("CHARACTERS / 登場人物", "§eyebrow_chars§"), ("四人の子供たち。", "§four_children§"),
    ("HOW TO PLAY / 遊び方", "§eyebrow_how§"), ("四人がそろったら、<br>物語の中へ。", "§guide_h1§<br>§guide_h2§"),
    ("一緒に遊ぶ四人を集める", "§prep1_h§"), ("通話をつなぎ、このページを開く", "§prep2_h§"), ("誰かひとりが進行役を担当する", "§prep3_h§"),
    ("準備ができたので、はじめる", "§begin§"), (">マーダーミステリーを始める前に</a>", ">§before_mm§</a>"),
    ("ココフォリア版（BOOTH）", "§ccfolia§"), ("プレイの案内をすべて読む", "§full_guide§"),
]
INDEX = [
    ('<html lang="ja">', '<html lang="§html_lang§">'), ('data-content-group="幻想のマリス"', 'data-content-group="§title§"'),
    ("白い壁と天井、長い廊下。子供たちの世界は、それが全てだった。4人・GM不要・約2時間30分。無料マーダーミステリー『幻想のマリス』をブラウザで。", "§meta_desc§"),
    ("幻想のマリス｜無料マーダーミステリー", "§title§ | §free_mm§"),
    ("―――子供たちの世界は、それが全てだった。4人・GM不要・約2時間30分。", "§meta_short§"),
    ("4人・GM不要・約2時間30分。無料マーダーミステリー『幻想のマリス』をブラウザで。", "§meta_ld§"),
    ('content="ja_JP"', 'content="§og_locale§"'), ('"inLanguage":"ja"', '"inLanguage":"§html_lang§"'),
    ("本文へ移動", "§skip§"), ("幻想のマリス トップページ", "§main_page_label§"),
    ("幻想のマリス<span>MALICE OF ILLUSION</span>", "§title§<span>§wordmark_sub§</span>"),
    ("メインナビゲーション", "§main_nav§"), (">物語</a>", ">§nav_story§</a>"), (">登場人物</a>", ">§nav_chars§</a>"), (">遊び方</a>", ">§nav_how§</a>"),
    ("メニューを開く", "§menu_open§"),
    ("シナリオ：イバラユーギ", "§credit_scenario§"), ("イラスト：衿崎", "§credit_illust§"), ("協力：おれんじ", "§credit_coop§"),
    ("イバラユーギ", "§author§"), ("アクセス解析について", "§an_title§"),
    ('aria-label="閉じる"', 'aria-label="§close§"'), ("キャラクターの確認", "§dlg_title§"),
    ("自分が担当するキャラクターのシートだけを開いてください。", "§dlg_text§"), ("このキャラクターで開く", "§dlg_open§"), (">戻る<", ">§dlg_back§<"),
    ("画像を拡大表示しています。端末のピンチ操作でも拡大できます。", "§img_note§"), ("拡大画像を閉じる", "§img_close§"),
    ('aria-label="画像を拡大"', 'aria-label="§img_label§"'), ("開いているカード", "§open_cards§"),
    ("ゲームを遊ぶにはJavaScriptを有効にしてください。作品紹介・登場人物・遊び方は、このページでご覧いただけます。", "§noscript§"),
    ("幻想のマリス", "§title§"), ('"/analytics.js"', '"analytics.js"'), ('"/privacy.html"', '"privacy.html"'),
]
PRIVACY = [
    ('<html lang="ja">', '<html lang="§html_lang§">'), ("アクセス解析について｜イバラユーギ", "§an_title§ | §author§"), ("幻想のマリス", "§title§"),
    ("<h1>アクセス解析について</h1>", "<h1>§an_title§</h1>"),
    ("イバラユーギのトップHP・ポートフォリオ・無料マダミス一覧・各無料作品サイトでは、サイトの改善と作品・お店への案内をより分かりやすくするため、Google アナリティクス（GA4）を利用しています。", "§an_intro§"),
    ("収集する情報と利用目的", "§an_what_h§"),
    ("Cookieなどを利用し、閲覧ページ、アクセス元、端末・ブラウザの情報、作品の表示、ゲーム開始、付箋を開く操作やリンクのクリックなどを収集し、Googleに送信します。これらは訪問数や利用状況の集計・分析に使用します。氏名やメールアドレスを送信する設定はしていません。", "§an_what§"),
    ("このサイトの計測タグでは、広告のパーソナライズとGoogleシグナルを無効にしています。Googleによる情報の取り扱いは、", "§an_google§ "),
    ("partner-sites?hl=ja", "partner-sites?hl=§google_hl§"),
    ("Googleのサービスを使用するサイトやアプリから収集した情報のGoogleによる使用</a>をご覧ください。", "§an_google_link§</a>"),
    ("このブラウザでの設定", "§an_set_h§"),
    ("アクセス解析を停止しても、ホームページの機能はそのまま利用できます。設定はこのブラウザに保存され、ibarayugi.comとそのサブドメインにある上記サイトで共通して利用します。変更後は、開いている関連ページを再読み込みしてください。ブラウザの追跡拒否設定が有効な場合は、そちらを優先します。", "§an_set§"),
    ("設定を確認しています。", "§an_checking§"), ("アクセス解析を停止する", "§an_off_btn§"), ("アクセス解析を再開する", "§an_on_btn§"),
    ("お問い合わせは<a", "§an_contact§ <a"), ("NAGAKUTSUのお問い合わせフォーム</a>へお願いします。", "§an_contact_link§</a>"),
    ("元のサイトを開く", "§an_back§"), ('"/analytics.js"', '"analytics.js"'),
]
ANALYTICS = [
    ("'トップHP'", "'Main site'"),
    ("このブラウザではアクセス解析を停止しています。", "§an_is_off§"), ("このブラウザではアクセス解析が有効です。", "§an_is_on§"),
    ("ブラウザの追跡拒否設定が有効なため、アクセス解析は停止したままです。", "§an_dnt§"),
    ("設定を保存できませんでした。ブラウザのCookie・サイトデータ設定をご確認ください。", "§an_fail§"),
    ("/ゲームスタート|ゲームをはじめる|無料で物語をはじめる/", "/§start_game§/"),
]
CSS = """
/* localized editions */
.copy-phrase{display:inline;white-space:normal}
.copy-sentence{white-space:normal}
.timer-clock,.fact dd{font-variant-numeric:lining-nums}
.hero h1{font-size:clamp(2.6rem,6.2vw,5.6rem);letter-spacing:.01em;line-height:1.1;white-space:normal}
.reader-text,.story-body{overflow-wrap:break-word}
.linked-image,.reader-links a,.button{overflow-wrap:anywhere}
@media(max-width:760px){.wordmark{font-size:1.125rem;letter-spacing:.06em;line-height:1.3}}
.lang-switch{position:relative;margin-left:24px;font-size:.875rem;line-height:1.4;font-weight:400;letter-spacing:0}
.site-header nav{margin-left:auto}
.reader-mode .lang-switch{margin-left:auto}
.lang-switch summary{list-style:none;display:flex;align-items:center;gap:7px;min-height:44px;padding:0 8px;cursor:pointer;white-space:nowrap}
.lang-switch summary::-webkit-details-marker{display:none}
.lang-switch summary:hover{opacity:.65}
.lang-switch svg{width:19px;height:19px;flex:none}
.lang-switch ul{position:absolute;right:0;top:100%;z-index:40;margin:0;padding:6px 0;list-style:none;min-width:190px;max-height:min(70vh,460px);overflow:auto;background:#fff;color:#233f4a;border:1px solid #cbd9df;box-shadow:0 8px 24px #233f4a26}
.lang-switch li a{display:block;padding:9px 18px;color:inherit;text-decoration:none;white-space:nowrap}
.lang-switch li a:hover,.lang-switch li a:focus-visible{background:#e3edf2}
.lang-switch li a[aria-current]{font-weight:700}
@media(max-width:760px){.lang-switch{margin-left:auto}.lang-switch summary span{display:none}.lang-switch summary{justify-content:center;width:44px;padding:0}}
"""
GLOBE = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.7 3 2.7 15 0 18M12 3c-2.7 3-2.7 15 0 18"/></svg>'
SWITCH_JS = ("<script>(()=>{const d=document.currentScript.previousElementSibling;"
             "d.addEventListener('click',e=>{const a=e.target.closest('a');if(a)a.href=a.getAttribute('href').split('#')[0]+location.hash});"
             "document.addEventListener('click',e=>{if(!d.contains(e.target))d.open=false});"
             "document.addEventListener('keydown',e=>{if(e.key==='Escape')d.open=false})})()</script>")


def languages():
    """code -> the language's own name, for every edition"""
    return {'ja': '日本語', **{f.stem: json.loads(f.read_text('utf-8'))['native_name'] for f in sorted((R / 'ui').glob('*.json'))}}


def switcher(lang, page=''):
    """The language menu. A link keeps the #route, so the reader lands on the same page in the other language."""
    names = languages()
    rows = ''.join(f'<li><a lang="{c}" hreflang="{c}" href="../{c}/{page}"{' aria-current="true"' if c == lang else ''}>{n}</a></li>' for c, n in names.items())
    return f'<details class="lang-switch"><summary>{GLOBE}<span lang="{lang}">{names[lang]}</span></summary><ul>{rows}</ul></details>{SWITCH_JS}'


def alternates():
    """hreflang links. Japanese points at the author's own site, which our ja copy also names as its canonical."""
    return ''.join(f'<link rel="alternate" hreflang="{c}" href="{ORIGINAL if c == 'ja' else BASE + c + '/'}">\n  ' for c in languages()) + f'<link rel="alternate" hreflang="x-default" href="{BASE}">'


def add_switcher(name, text, lang):
    if name == 'index.html':
        a = '<button class="menu-toggle"'
        assert a in text
        return text.replace(a, switcher(lang) + a, 1)
    if name == 'privacy.html':
        a, b = '</style>', '<body><main>'
        assert a in text and b in text
        css = CSS.split('.lang-switch', 1)[1].split('@media')[0]
        return text.replace(a, '.lang-switch' + css.replace('margin-left:24px', 'margin:0 0 8px auto;width:max-content') + a, 1).replace(b, b + switcher(lang, 'privacy.html'), 1)
    return text


def esc(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def plain(html):
    t = re.sub(r'<[^>]+>', '', re.sub(r'</(p|h[1-6]|li|div)>', '\n', html))
    return t.replace('&lt;', '<').replace('&gt;', '>').replace('&amp;', '&').strip()


def load_tr(lang):
    out = {}
    for f in sorted((R / 'tr' / lang).glob('part*.txt')):
        for line in f.read_text('utf-8').splitlines():
            if line.strip() and not line.startswith('#'):
                n, t = line.split('|', 1)
                if int(n) in out:
                    raise SystemExit(f'{lang}: string {n} appears twice')
                out[int(n)] = re.sub('^・', '• ', t.strip().replace('\\n', '\n'))
    return out


class Build:
    def __init__(self, lang):
        self.lang, self.O, self.problems = lang, R / 'site' / lang, []
        self.ui = json.loads((R / 'ui' / f'{lang}.json').read_text('utf-8'))
        ref = json.loads((R / 'ui/en.json').read_text('utf-8'))
        for k in ref:
            if k not in self.ui:
                self.problems.append(f'ui: missing key {k}')
            elif ref[k].count('%s') != self.ui[k].count('%s') and k != 'sheet_confirm':
                self.problems.append(f'ui: %s count differs in {k}')
        for k, v in self.ui.items():
            if '"' in v or '`' in v or '\\' in v:
                self.problems.append(f'ui: straight double quote, backtick or backslash in {k}')
        # apostrophes become typographic so they are safe inside JS strings and attributes
        self.ui = {k: v.replace("'", '’') for k, v in self.ui.items()}
        self.ui['title_gap'] = '' if lang in ZH else ' '
        tr = load_tr(lang)
        missing = [x['n'] for x in SRC if not tr.get(x['n'])]
        extra = [n for n in tr if n >= len(SRC)]
        if missing: self.problems.append(f'missing strings: {missing[:40]}')
        if extra: self.problems.append(f'unknown string numbers: {extra[:20]}')
        self.tr = {x['ja']: self.render(x['n'], x['ja'], tr.get(x['n'], '')) for x in SRC}

    def render(self, n, ja, t):
        if lang_leftover(self.lang, t) and n not in (93, 126, 159, 189, 971):
            self.problems.append(f'string {n}: leftover Japanese')
        # numbers in the source must survive (words are fine for small ones)
        for d in set(re.findall(r'\d+', re.sub('<[^>]+>', '', ja))):
            if int(d) > 12 and d not in re.findall(r'\d+', re.sub(r'(?<=\d)[.,\u00a0\u202f ](?=\d{3})', '', t)) and '万' not in ja:
                self.problems.append(f'string {n}: number {d} missing')
        if '<' not in ja:
            return t
        out, spans = esc(t), re.findall(r'<span[^>]*>', ja)
        if len(spans) != out.count('{') or out.count('{') != out.count('}'):
            self.problems.append(f'string {n}: expected {len(spans)} {{...}} speech markers')
        for s in spans:
            out = out.replace('{', s, 1).replace('}', '</span>', 1)
        link = re.search(r'<a [^>]*>', ja)
        if link or '<u>' in ja:
            if out.count('[') != 1 or out.count(']') != 1:
                self.problems.append(f'string {n}: needs exactly one [...]')
            a, b = (link.group(0) + '<u>', '</u></a>') if link else ('<u>', '</u>')
            out = out.replace('[', a).replace(']', b)
        return f'<strong>{out}</strong>' if '<strong>' in ja else out

    def look(self, s):
        if s not in self.tr and JA.search(s):
            self.problems.append(f'source string not in strings_ja.json (length {len(s)})')
        return self.tr.get(s, s)

    def walk(self, d):
        if isinstance(d, list):
            return [self.walk(x) for x in d]
        if not isinstance(d, dict):
            return d
        o = {}
        for k, v in d.items():
            if k in ('id', 'path', 'kind', 'character', 'chapter', 'type', 'src', 'href', 'image', 'text'):
                o[k] = v
            elif k == 'html':
                def leaf(m):
                    if SHEET_NOTICE.match(re.sub(r'[\s\u200b]', '', re.sub('<[^>]+>', '', m[2]))):
                        return ''  # the app always hides this line
                    return m[0].replace(m[2], self.look(m[2]), 1) if m[2] else m[0]
                o[k] = LEAF.sub(leaf, v)
            elif isinstance(v, str):
                o[k] = self.look(v)
            else:
                o[k] = self.walk(v)
        if 'html' in o:
            o['text'] = plain(o['html'])
            if '【第一章：証拠品一覧】' in d.get('text', ''):
                o['evidence'] = True
        if d.get('type') == 'link':
            if re.search('次へ進む|最終章へ進む', d['label']): o['next'] = True
            if d['label'] == '？？？の床': o['floor'] = True
        if 'title' in d and 'path' in d:
            m = re.match(r'^(第一章|第二章|第三章|最終章|終幕)「(.+)」$', d['title'])
            if m:
                label = self.ui[CH_KEYS[m[1]]]
                if not o['title'].startswith(label):
                    self.problems.append('a chapter title does not start with its ui chapter name')
                o['heading'] = [None, label, o['title'][len(label):].strip(QUOTES)]
            for a, b in [(d, o)] + list(zip(*[(x.get('reader_pages') or x.get('ending_pages') or []) for x in (d, o)])):
                bs, bt = a.get('blocks') or [], b.get('blocks') or []
                if bs and bs[0].get('text') == d['title'] and bt[0]['type'] == 'text':
                    bt[0]['text'] = o['title']
        return o

    def fill(self, t):
        return re.sub('§(\\w+)§', lambda m: self.ui.get(m[1], ''), t)

    def sub(self, text, pairs, name):
        for a, b in pairs:
            if a not in text:
                self.problems.append(f'{name}: pattern not found: {a[:30]}')
            text = text.replace(a, self.fill(b))
        return text

    def run(self):
        O, ui = self.O, self.ui
        if O.exists():
            shutil.rmtree(O)
        (O / 'data').mkdir(parents=True)
        shutil.copytree(S / 'assets', O / 'assets')
        shutil.copy(S / 'favicon.svg', O)
        for n in ('floor-plan', 'floor-plan-final'):
            f = R / 'images' / self.lang / f'{n}.webp'
            if f.exists(): shutil.copy(f, O / 'assets')
            else: self.problems.append(f'{n}: image missing, run floorplan.py {self.lang}')
        for f in [*(S / 'data').glob('*.json'), S / 'home.json', S / 'routes.json']:
            d = self.walk(json.loads(f.read_text('utf-8')))
            (O / f.relative_to(S)).write_text(json.dumps(d, ensure_ascii=False, separators=(',', ':')), 'utf-8')
        home = json.loads((O / 'home.json').read_text('utf-8'))

        names = {k: ui[v] for k, v in NAME_KEYS.items()}
        app = self.sub((S / 'app.js').read_text('utf-8'), APP + SHARED, 'app.js')
        i, j = app.index('function withoutSheetNotice'), app.index('function chapterHeading')
        app = app[:i] + app[j:]
        app = app.replace('@NAMES@', json.dumps(names, ensure_ascii=False)).replace('@CHAPTERS@', json.dumps({k: ui[v] for k, v in CH_KEYS.items()}, ensure_ascii=False))

        html = re.sub(r"<script>\(function\(\)\{function c\(\).*?</script>", '', (S / 'index.html').read_text('utf-8'), flags=re.S)
        html = re.sub(r'(<div class="story-body">).*?(</div></section>)', lambda m: m[1] + home['blocks'][4]['html'] + m[2], html, count=1, flags=re.S)
        html = re.sub(r'(</summary>).*?(</details>)', lambda m: m[1] + home['blocks'][2]['html'] + m[2], html, count=1, flags=re.S)
        copies = {''.join(re.findall(r"'([^']*)'", a)): self.fill(b)[7:-3] for a, b in APP if a.startswith("copy(['") }
        def fix(m):
            key = ''.join(re.findall(r'<span class="copy-phrase">(.*?)</span>', m[0]))
            if key not in copies:
                self.problems.append('index.html: unmatched intro text'); return m[0]
            return f'<span class="copy-sentence"><span class="copy-phrase">{copies[key]}</span></span>'
        html = re.sub(r'(?:<span class="copy-sentence">(?:<span class="copy-phrase">[^<]*</span>)+</span>)+', fix, html)
        for n, en in names.items():
            html = html.replace(f'alt="{n}"', f'alt="{en}"').replace(f'<h3 class="character-name">{n}</h3>', f'<h3 class="character-name">{en}</h3>')
        html = html.replace('>TAIYOU<', '>TAIYO<')
        for a, b in APP:
            if "description:'" in a:
                for field in ('age', 'description'):
                    html = html.replace(re.search(field + ":'(.*?)'", a)[1], self.fill(re.search(field + ":'(.*?)'", b)[1]))
        html = self.sub(html, SHARED + INDEX, 'index.html')
        canon = f'<link rel="canonical" href="{ORIGINAL}">'
        if canon not in html:
            self.problems.append('index.html: canonical link not found')
        own = canon.replace(ORIGINAL, BASE + self.lang + '/')
        html = html.replace(ORIGINAL, BASE + self.lang + '/').replace(own, own + '\n  ' + alternates())
        sans, serif = FONTS.get(self.lang, ('Noto Sans', 'Noto Serif'))
        fam = lambda n, w: 'family=' + n.replace(' ', '+') + ':wght@' + w
        html = re.sub(r'css2\?[^"]*', f"css2?{fam(sans, '400;500;600;700')}&{fam(serif, '400;500;600')}&family=Noto+Sans+JP:wght@400;600&display=swap", html)
        css = (S / 'style.css').read_text('utf-8').replace("'Noto Sans JP'", f"'{sans}','Noto Sans JP'").replace("'Noto Serif JP'", f"'{serif}','Noto Serif JP'")
        privacy = re.sub(r"<script>\(function\(\)\{function c\(\).*?</script>", '', (S / 'privacy.html').read_text('utf-8'), flags=re.S)
        files = {'index.html': html, 'app.js': app, 'privacy.html': self.sub(privacy, PRIVACY, 'privacy.html'),
                 'analytics.js': self.sub((S / 'analytics.js').read_text('utf-8'), ANALYTICS, 'analytics.js'),
                 'style.css': css + CSS + ('body,body *{word-break:keep-all!important}\n' if self.lang == 'ko' else 'body,body *{letter-spacing:0!important}.hero h1{line-height:1.35}\n' if self.lang == 'th' else '.hero h1{line-height:1.2}\n' if self.lang == 'vi' else '')}
        for name, text in files.items():
            (O / name).write_text(add_switcher(name, text, self.lang), 'utf-8')
            if name != 'style.css':
                for i, line in enumerate(text.splitlines(), 1):
                    for hit in KANA.findall(line) if self.lang in ZH else HAN.findall(line):
                        whole = [w for w in HAN.findall(line) if hit in w]
                        if not (name == 'app.js' and any(w in ALLOWED for w in whole)):
                            self.problems.append(f'{name}:{i} leftover Japanese {hit[:12]}')
        print(f'{self.lang}: {len(SRC)} strings, {len(self.problems)} problems')
        for p in self.problems:
            print('  -', p)
        return len(self.problems)


def lang_leftover(lang, t):
    return (KANA if lang in ZH else HAN).search(t)


def original():
    """site/ja: the Japanese original, minus Cloudflare's injected script, with relative links and the language menu.
    Its canonical link still names the author's own site."""
    O = R / 'site/ja'
    if O.exists():
        shutil.rmtree(O)
    shutil.copytree(S, O)
    for n in ('index.html', 'privacy.html'):
        t = re.sub(r"<script>\(function\(\)\{function c\(\).*?</script>", '', (O / n).read_text('utf-8'), flags=re.S)
        (O / n).write_text(add_switcher(n, t.replace('"/analytics.js"', '"analytics.js"').replace('"/privacy.html"', '"privacy.html"'), 'ja'), 'utf-8')
    with (O / 'style.css').open('a', encoding='utf-8') as f:
        f.write('.lang-switch' + CSS.split('.lang-switch', 1)[1])
    print('ja: original copied')


def picker():
    """site/index.html: a plain list of the languages that have been built"""
    rows = '<li><a lang="ja" href="ja/">日本語<small>幻想のマリス</small></a></li>' if (R / 'site/ja/index.html').exists() else ''
    for f in sorted((R / 'ui').glob('*.json')):
        if (R / 'site' / f.stem / 'index.html').exists():
            u = json.loads(f.read_text('utf-8'))
            rows += f'<li><a lang="{f.stem}" href="{f.stem}/">{u["native_name"]}<small>{u["title"]}</small></a></li>'
    (R / 'site/index.html').write_text(
        '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Malice of Illusion</title>'
        '<meta name="description" content="Malice of Illusion, a free browser murder mystery for 4 players, in 19 languages. Choose your language.">'
        f'<link rel="canonical" href="{BASE}">' + alternates().replace('\n  ', '') +
        '<style>body{font:18px/1.6 system-ui,sans-serif;background:#f6f9fa;color:#233f4a;max-width:460px;margin:12vh auto;padding:0 24px}h1{font:500 2rem Georgia,serif}'
        'ul{list-style:none;padding:0}a{display:flex;justify-content:space-between;align-items:baseline;gap:16px;padding:14px 4px;border-bottom:1px solid #cbd9df;color:inherit;text-decoration:none}'
        'a:hover{background:#e3edf2}small{color:#5b717b}</style><h1>Malice of Illusion</h1><ul>' + rows + '</ul></html>', 'utf-8')

    # sitemap: the picker and every built edition whose canonical is its own address (so not ja)
    urls = [BASE] + [f'{BASE}{c}/' for c in languages() if c != 'ja' and (R / 'site' / c / 'index.html').exists()]
    (R / 'site/sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                        + ''.join(f'  <url><loc>{u}</loc></url>\n' for u in urls) + '</urlset>\n', 'utf-8')


if __name__ == '__main__':
    langs = sys.argv[1:] or ['ja'] + [f.stem for f in sorted((R / 'ui').glob('*.json'))]
    if 'ja' in langs:
        original()
    bad = sum(Build(l).run() for l in langs if l != 'ja')
    picker()
    sys.exit(bool(bad))
