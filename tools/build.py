#!/usr/bin/env python3
"""
4M Studio — static site generator (Python 3 standard library only).

    python3 tools/build.py

Reads   content/site.json      site-wide strings (English + 中文)
        content/apps.json      one entry per app (English + 中文)
        content/privacy/<slug>(.zh).html, content/legal/terms(.zh).html
Writes  index.html, zh/index.html                    home (hero carousel)
        apps/<slug>/index.html, zh/apps/<slug>/...   one page per app
        privacy/, privacy/<slug>.html, terms/ (+ zh/)  legal pages
        404.html, sitemap.xml, robots.txt

Every page is plain static HTML — GitHub Pages serves the output as is.
Edit the JSON, run the script, commit. Never edit the generated HTML by hand.
"""
import hashlib
import html
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LANGS = ["en", "zh"]
HTML_LANG = {"en": "en", "zh": "zh-CN"}

with open(os.path.join(ROOT, "content", "site.json"), encoding="utf-8") as f:
    SITE = json.load(f)
with open(os.path.join(ROOT, "content", "apps.json"), encoding="utf-8") as f:
    APPS = json.load(f)
BASE = SITE["baseUrl"]
EULA = "https://www.apple.com/legal/internet-services/itunes/dev/stdeula/"
EMAIL = SITE["email"]


def ver(rel):
    """Short content hash for cache-busting: main.css?v=1a2b3c4d.
    Browsers cache CSS/JS (GitHub Pages sends max-age=600); without this a
    visitor can get new HTML with an old stylesheet and a broken layout."""
    with open(os.path.join(ROOT, rel), "rb") as f:
        return hashlib.md5(f.read()).hexdigest()[:8]


def T(key, lang, **kw):
    s = SITE["t"][key][lang]
    for k, v in kw.items():
        s = s.replace("{" + k + "}", str(v))
    return s


def L(obj, lang):
    """Pick one language out of an {en, zh} object (or return plain values)."""
    return obj[lang] if isinstance(obj, dict) and lang in obj else obj


def esc(s):
    return html.escape(s, quote=True)


# Every app has an English and a Chinese name. English pages show only the
# English name, Chinese pages only the Chinese one. NM() is plain text,
# NMH() the escaped markup version.
def NM(a, lang):
    return a["name"][lang]


def NMH(a, lang):
    return esc(a["name"][lang])


def month(date, lang):
    y, m = date.split("-")[:2]          # "2026-10" or "2026-10-19" (the day only orders posts)
    if lang == "zh":
        return f"{y} 年 {int(m)} 月"
    return f"{SITE['months']['en'][int(m) - 1]} {y}"


# ---------- paths ----------
# A "page path" is language-neutral: "" (home) or "apps/<slug>/".
def out_file(lang, path):
    prefix = "zh/" if lang == "zh" else ""
    p = prefix + path
    return p + "index.html" if (p == "" or p.endswith("/")) else p


def rel_root(lang, path):
    depth = (1 if lang == "zh" else 0) + path.count("/")
    return "../" * depth


def href(cur_lang, cur_path, lang, path):
    """Relative link from the current page to (lang, path)."""
    return rel_root(cur_lang, cur_path) + ("zh/" if lang == "zh" else "") + path


def abs_url(lang, path):
    return BASE + ("zh/" if lang == "zh" else "") + path


# ---------- shared bits ----------
APPLE = ('<svg width="15" height="15" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M16.4 12.7c0-2.3 1.9-3.4 2-3.5-1.1-1.6-2.8-1.8-3.4-1.9-1.4-.1-2.8.9-3.5.9s-1.8-.9-3-.8c-1.5 0-2.9.9-3.7 2.3-1.6 2.7-.4 6.8 1.1 9 .8 1.1 1.7 2.3 2.9 2.2 1.2 0 1.6-.7 3-.7s1.8.7 3 .7c1.3 0 2.1-1.1 2.8-2.2.9-1.2 1.3-2.5 1.3-2.5s-2.4-1-2.5-3.5zM14.2 5.2c.6-.8 1-1.9.9-3-.9 0-2 .6-2.7 1.4-.6.7-1.1 1.8-.9 2.9 1 .1 2-.5 2.7-1.3z"/></svg>')
ARROW = ('<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" '
         'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>')
CHEVRON = ('<svg class="chev" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" '
           'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg>')


def app_store_btn(app, lang, small=True):
    cls = "btn btn--primary" + (" btn--sm" if small else "")
    name = NM(app, lang)
    if app.get("appStore"):
        return (f'<a class="{cls}" href="{esc(app["appStore"])}" target="_blank" rel="noopener" '
                f'aria-label="{esc(name)} — App Store">{APPLE} {T("app_store", lang)}</a>')
    # No store link yet: an honest, non-clickable pill instead of href="#".
    return (f'<span class="btn btn--soon{" btn--sm" if small else ""}" aria-disabled="true">'
            f'{APPLE} {T("coming_soon", lang)}</span>')


def icon(app, root, size=76, cls="app-icon"):
    return (f'<img class="{cls}" src="{root}assets/img/{app["icon"]}" alt="" width="{size}" height="{size}" '
            f'style="--accent: var(--{app["accent"]})" loading="lazy" decoding="async">')


# ---------- phone mock-ups (HTML, no images) ----------
def mock(app, lang, cls=""):
    v = app["visual"]
    zh = lang == "zh"
    inner = ""
    if v == "storyreel":
        inner = f'''
            <div class="screen-ui__head">{"京都之旅" if zh else "Kyoto trip"}</div>
            <p class="screen-ui__sub">{"5 个章节 · 86 张照片" if zh else "5 chapters · 86 photos"}</p>
            <div class="route" aria-hidden="true"><svg viewBox="0 0 200 90" preserveAspectRatio="none">
              <path d="M16 70 C 60 10, 110 20, 130 44 S 176 72, 186 24" fill="none" stroke="rgba(255,255,255,.7)" stroke-width="2" stroke-dasharray="4 5"/>
              <circle cx="16" cy="70" r="5" fill="#ff6a3d"/><circle cx="130" cy="44" r="5" fill="#ff2e8b"/><circle cx="186" cy="24" r="5" fill="#a24bff"/></svg></div>
            <div class="tile tile--accent">▶ {"开场 → 路线总览 → 章节 → 结尾" if zh else "Opening → Route → Chapters → Ending"}</div>
            <div class="tile">🎬 {"主题：蓝色星球" if zh else "Theme: Blue Planet"}</div>
            <div class="tile">🎵 {"配乐：旅行 · 0:58" if zh else "Music: Travel · 0:58"}</div>
            <div class="bar"><i style="width:64%"></i></div>'''
    elif v == "meetlog":
        inner = f'''
            <div class="screen-ui__head">{"周会" if zh else "Weekly sync"}</div>
            <p class="screen-ui__sub">{"录音中 · 12:04 · 中英" if zh else "Recording · 12:04 · EN/中文"}</p>
            <div class="wave">{"".join(f'<i style="animation-delay:{i*0.12:.2f}s"></i>' for i in range(12))}</div>
            <div class="tile tile--accent">{"已生成总结 · 2 个决定" if zh else "Summary ready · 2 decisions"}</div>
            <div class="tile tile--tall">☐ {"发送方案" if zh else "Send the deck"}<br>☐ {"确认上线日期" if zh else "Confirm launch date"}<br>? {"定价谁来定？" if zh else "Who owns pricing?"}</div>'''
    elif v == "wearly":
        inner = f'''
            <div class="screen-ui__head">{"今天" if zh else "Today"}</div>
            <p class="screen-ui__sub">☀️ {"16° → 24°C · 10:00 团队会议" if zh else "61° → 76°F · Team meeting 10:00"}</p>
            <div class="outfit" aria-hidden="true">
              <span style="--c:#f4efe6">👚</span><span style="--c:#8fb0d8">👖</span>
              <span style="--c:#e3cfb0">🧥</span><span style="--c:#d8c1a0">👞</span>
            </div>
            <div class="tile tile--accent">{"白衬衫 · 直筒牛仔裤 · 米色乐福鞋" if zh else "White blouse · straight-leg jeans · beige loafers"}</div>
            <div class="tile tile--tall" style="opacity:.82">{"为什么这样穿：开会够得体，晚餐也轻松；天热了开衫可以脱下。" if zh else "Why this works — polished enough for your meeting, relaxed for dinner. The cardigan comes off as it warms up."}</div>
            <div class="tile">↻ {"换一套" if zh else "Show me another"}</div>'''
    elif v == "worthview":
        inner = f'''
            <div class="screen-ui__head">{"总览" if zh else "Overview"}</div>
            <p class="screen-ui__sub">{"净资产 · 演示数据" if zh else "NET WORTH · demo data"}</p>
            <div class="networth">$248,310<small>▲ 2.4% · {"近 30 天" if zh else "30 days"}</small></div>
            <svg class="spark" viewBox="0 0 200 56" preserveAspectRatio="none" aria-hidden="true">
              <path d="M0 44 L20 40 L40 42 L60 34 L80 36 L100 28 L120 30 L140 22 L160 24 L180 14 L200 10 L200 56 L0 56Z" fill="rgba(62,224,161,.18)"/>
              <path d="M0 44 L20 40 L40 42 L60 34 L80 36 L100 28 L120 30 L140 22 L160 24 L180 14 L200 10" fill="none" stroke="#3ee0a1" stroke-width="2.4" stroke-linejoin="round"/>
            </svg>
            <div class="tile">🏦 {"储蓄与支票账户 · 只读" if zh else "Checking & savings · Read only"}</div>
            <div class="tile tile--accent">📈 {"券商 · 14 个持仓" if zh else "Brokerage · 14 holdings"}</div>
            <div class="tile">🏠 {"房产" if zh else "Home"} · 🚗 {"汽车 · 手动" if zh else "Car · manual"}</div>'''
    elif v == "lingopal":
        # LingoPal's own UI is bilingual (Chinese first) whatever the site language, so the mock is too.
        book = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
                'stroke-linejoin="round"><path d="M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2z"/><path d="M4 21V5"/></svg>')
        clock = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">'
                 '<circle cx="12" cy="12" r="8"/><path d="M12 8v4l3 2"/></svg>')
        gear = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="3"/>'
                '<path d="M12 3v3M12 18v3M3 12h3M18 12h3M5.6 5.6l2.1 2.1M16.3 16.3l2.1 2.1M5.6 18.4l2.1-2.1M16.3 7.7l2.1-2.1"/></svg>')
        inner = f'''
            <div class="lp__nav">{book}<b>随译</b><span>{clock}{gear}</span></div>
            <div class="lp-card">
              <div class="lp-h"><b>原文</b>Original · 中文<span class="lp-dir">中 → 英 ⇄</span></div>
              <div class="lp-src">请问去机场坐哪路公交？</div>
            </div>
            <div class="lp-card">
              <div class="lp-h"><b>译文</b>Translation · English</div>
              <div class="lp-out">Which bus goes to the airport?</div>
              <span class="lp-btn">🔊 朗读 Read aloud</span>
              <div class="lp-row"><span>给对方看 Show</span><span>☆ 收藏 Save</span></div>
            </div>
            <div class="lp-bar">
              <span class="lp-speak lp-speak--zh"><b>说中文</b><small>Speak Chinese</small></span>
              <span class="lp-speak lp-speak--en"><b>Speak English</b><small>说英语</small></span>
            </div>'''
        return (f'<div class="phone phone--solo {cls}" style="--accent: var(--{app["accent"]})" aria-hidden="true">'
                f'<div class="phone__screen"><span class="phone__notch"></span><div class="screen-ui lp">{inner}'
                f'</div></div></div>')
    return (f'<div class="phone phone--solo {cls}" style="--accent: var(--{app["accent"]})" aria-hidden="true">'
            f'<div class="phone__screen"><span class="phone__notch"></span><div class="screen-ui">{inner}'
            f'</div></div></div>')


GESTURES = [("wave", "👋"), ("heart", "🫶"), ("bigheart", "💗"), ("peace", "✌️"), ("thumbs", "👍"),
            ("clap", "👏"), ("dance", "💃"), ("surprised", "✨"), ("shy", "😳")]


# Each language shows only its own names (no English on the zh pages): (id, {lang: button label}, {lang: full name}).
CAST = [("stick", {"en": "Stick", "zh": "火柴人"}, None),
        ("miemie", {"en": "MieMie", "zh": "咩咩"}, None),
        ("mika", {"en": "Mika", "zh": "米卡"}, None),
        ("mochi", {"en": "Mochi", "zh": "麻薯"}, None),
        ("taro", {"en": "Taro", "zh": "芋头"}, None),
        ("miemie3d", {"en": "MieMie", "zh": "咩咩"}, {"en": "MieMie 3D", "zh": "立体咩咩"}),
        ("zhuzhu", {"en": "Zhuzhu", "zh": "猪猪"}, None),
        ("sampleb", {"en": "Sample B", "zh": "贝贝"}, None)]
CAST_TAG = {"en": "3D", "zh": "立体"}
CAST_3D = {"mochi", "taro", "miemie3d", "zhuzhu", "sampleb"}
STICK_ICON = ('<svg viewBox="0 0 32 32" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round">'
              '<circle cx="16" cy="11" r="7" fill="#14141c"/><path d="M13.4 9.6v2.2M18.6 9.6v2.2M13.6 14q2.4 1.6 4.8 0'
              'M16 18v6M16 24l-4 5M16 24l4 5M10.5 20.5h11"/></svg>')


def cast_switcher(lang, root):
    """Stick · MieMie · Mika · Mochi · Taro · MieMie 3D · Zhuzhu · AvatarSample B under the live stage (assets/js/cast.js swaps them on the same stage)."""
    btns = []
    for cid, names, full in CAST:
        name = names[lang]
        full_name = (full or names)[lang]
        av = (f'<span class="mm-cast__av mm-cast__av--stick" aria-hidden="true">{STICK_ICON}</span>' if cid == "stick" else
              f'<img class="mm-cast__av" src="{root}assets/img/avatartracker/cast-{cid}.webp" alt="" width="28" height="28" decoding="async">')
        tag = f'<em class="mm-cast__tag">{CAST_TAG[lang]}</em>' if cid in CAST_3D else ""
        btns.append(f'<button type="button" role="radio" aria-checked="{"true" if cid == "miemie" else "false"}" data-char="{cid}" data-name="{esc(full_name)}">{av}<span>{name}</span>{tag}</button>')
        if cid == "mika":
            # 2D characters on the first row, 3D on the second. On phones the 3D row wears one "3D" label
            # at its start instead of a tag on every button (all four fit on one line that way).
            btns.append(f'<span class="mm-cast__br" aria-hidden="true"></span><em class="mm-cast__lbl" aria-hidden="true">{CAST_TAG[lang]}</em>')
    return f'<div class="mm-cast" data-cast role="radiogroup" aria-label="{esc(T("mm_cast", lang))}">{"".join(btns)}</div>'


def miemie(lang, root, width=420, short=False, cast=False):
    buttons = "".join(
        f'<button type="button" data-gesture="{g}" title="{esc(T("g_" + g, lang))}" '
        f'aria-label="{esc(T("g_" + g, lang))}" aria-pressed="false">{e}</button>' for g, e in GESTURES)
    # short: on phones (home slide) the stage crops her at the waist so the whole card fits on screen
    # cast: the 3D characters' WebGL bundle is fetched on demand, so its URL (with cache-busting hash) rides on the element.
    data3d = (f' data-3d="{root}assets/js/avatar3d.js?v={ver("assets/js/avatar3d.js")}"'
              f' data-vrm="{root}assets/models/avatarsample-b.vrm?v={ver("assets/models/avatarsample-b.vrm")}"') if cast else ""
    return f'''<div class="miemie" data-miemie{" data-short" if short else ""}{data3d} data-src="{root}assets/img/miemie/" data-frame-top="640" style="--mm-w:{width}px"
               data-hint-touch="{esc(T("mm_hint_touch", lang))}">
            <div class="mm-stage" tabindex="0" role="button" aria-label="{esc(T("mm_label", lang))}">
              <div class="mm-frame"><span class="mm-live"><i></i>{T("mm_live", lang)}</span></div>
              <span class="mm-bubble" aria-live="polite"></span>
            </div>
            {cast_switcher(lang, root) + chr(10) + " " * 12 if cast else ""}<div class="mm-actions" role="group" aria-label="{esc(T("mm_actions", lang))}">{buttons}</div>
            <p class="mm-hint">{T("mm_hint", lang)}</p>
          </div>'''


def nest(lang, root, width=440, compact=False):
    """Qiao Que's nest: the QQNest home screen, live (assets/js/qqnest.js).
    compact (home slide): only the room with Qiao Que and his giraffe, bigger; the app page gets the full nest."""
    if compact:
        return f'''<div class="qqn qqn--compact" data-qqnest data-compact data-src="{root}assets/img/qqnest/rig/" style="--qqn-w:{width}px">
            <div class="qqn-room" tabindex="0" role="button" aria-label="{esc(T("qq_label", lang))}">
              <span class="qqn-bubble" aria-live="polite"></span>
            </div>
            <p class="mm-hint">{T("qq_hint_short", lang)}</p>
          </div>'''
    return f'''<div class="qqn" data-qqnest data-src="{root}assets/img/qqnest/rig/" style="--qqn-w:{width}px">
            <div class="qqn-app">
              <div class="qqn-room" tabindex="0" role="button" aria-label="{esc(T("qq_label", lang))}">
                <span class="qqn-bubble" aria-live="polite"></span>
              </div>
              <div class="qqn-bond">
                <span class="qqn-bond__heart" aria-hidden="true"><svg viewBox="0 0 24 24" width="18" height="18"><circle cx="12" cy="12" r="11" fill="#FF8BA0"/><path d="M12 17.6s-4.6-2.8-5.9-5.6c-.9-2.1.4-4.4 2.6-4.4 1.4 0 2.3.7 3.3 1.8 1-1.1 1.9-1.8 3.3-1.8 2.2 0 3.5 2.3 2.6 4.4-1.3 2.8-5.9 5.6-5.9 5.6Z" fill="#fff"/></svg></span>
                <span class="qqn-bond__name"></span>
                <span class="qqn-bond__to"></span>
                <span class="qqn-bond__bar" role="progressbar" aria-label="{esc(T("qq_bond", lang))}" aria-valuemin="0" aria-valuemax="100"><i></i></span>
              </div>
              <div class="qqn-actions" role="group" aria-label="{esc(T("qq_actions", lang))}"></div>
            </div>
            <p class="mm-hint">{T("qq_hint", lang)}</p>
          </div>'''


# ---------- real screenshots ----------
def shot(app, img, lang, root, cls=""):
    """One real app screenshot in a phone frame, or an App Store image ("kind": "poster") as a card.
    `img` is {"src", optional "src_zh", "alt": {en, zh}, "w", "h"}; "island": false when the image already shows one."""
    poster = img.get("kind") == "poster"  # a finished App Store image: no phone frame
    island = '<span class="shot__island" aria-hidden="true"></span>' if img.get("island", True) and not poster else ""
    return (f'<figure class="shot{" shot--poster" if poster else ""} {cls}">{island}'
            f'<img src="{root}assets/img/{img.get("src_zh") if lang == "zh" and img.get("src_zh") else img["src"]}" alt="{esc(L(img["alt"], lang))}" '
            f'width="{img.get("w", 600)}" height="{img.get("h", 1304)}" loading="lazy" decoding="async"></figure>')


def trio(app, lang, root):
    """Three overlapping screenshots: left, centre (front), right."""
    left, centre, right = app["shots"]
    return (f'<div class="trio" style="--accent: var(--{app["accent"]})">'
            f'{shot(app, left, lang, root, "shot--left")}{shot(app, right, lang, root, "shot--right")}'
            f'{shot(app, centre, lang, root, "shot--centre")}</div>')


def tour(app, lang, root):
    """Screen-by-screen walkthrough that replaces the feature grid when an app has real screenshots."""
    rows = []
    for i, t in enumerate(app["tour"]):
        pts = "".join(f"<li>{esc(L(p, lang))}</li>" for p in t["points"])
        rows.append(f'''
      <div class="tour__row reveal">
        <div class="tour__media">{shot(app, t["img"], lang, root)}</div>
        <div class="tour__text">
          <p class="tour__step"><span>{i + 1:02d}</span>{esc(L(t["step"], lang))}</p>
          <h3>{esc(L(t["title"], lang))}</h3>
          <p class="lede">{esc(L(t["body"], lang))}</p>
          <ul class="feature-list">{pts}</ul>{f'{chr(10)}          <p class="tour__note">{esc(L(t["note"], lang))}</p>' if t.get("note") else ""}
        </div>
      </div>''')
    return f'<div class="tour">{"".join(rows)}\n    </div>'


def transitions_body(app, lang, path):
    """Body of /apps/<slug>/transitions/ — the photo-to-photo transition gallery (StoryReel).
    Content: "transitions" in apps.json. Markup only — assets/js/transitions.js draws the phone
    preview and the looping cards on canvas, from the JSON embedded at the end of the section."""
    tx = app["transitions"]
    moods = {m["id"]: m for m in tx["moods"]}
    options = "".join(
        f'<option value="{m["id"]}:{i}">{esc(L(t, lang))} · {esc(L(m["name"], lang))}</option>'
        for m in tx["moods"] for i, t in enumerate(m["themes"]))
    mood_cards = "".join(f'''
        <div class="tx-mood tx-mood--{m["id"]}">
          <h3>{esc(L(m["name"], lang))}</h3>
          <p>{esc(L(m["note"], lang))}</p>
          <ul class="tx-chips">{"".join(f'<li>{esc(L(e["name"], lang))}</li>' for e in tx["effects"] if m["id"] in e["moods"])}</ul>
          <p class="tx-themes"><span>{T("tx_themes", lang)}</span> {" · ".join(esc(L(t, lang)) for t in m["themes"])}</p>
        </div>''' for m in tx["moods"])
    cards = "".join(f'''
        <div class="tx-card reveal" style="--d: {0.04 * (i % 2):.2f}s">
          <canvas class="tx-card__canvas" width="184" height="328" data-fx="{e["id"]}" data-a="{(i * 2) % 6}" data-b="{(i * 2 + 3) % 6}" data-offset="{i * 0.37:.2f}" aria-hidden="true"></canvas>
          <div class="tx-card__body">
            <h3>{esc(L(e["name"], lang))}</h3>
            <p>{esc(L(e["desc"], lang))}</p>
            <p class="tx-card__meta"><span>{e["dur"]:.2f}s</span>{"".join(f'<span class="tx-tag tx-tag--{m}">{esc(L(moods[m]["name"], lang))}</span>' for m in e["moods"])}</p>
          </div>
        </div>''' for i, e in enumerate(tx["effects"]))
    data = {
        "lang": lang,
        "effects": [{"id": e["id"], "dur": e["dur"], "name": L(e["name"], lang)} for e in tx["effects"]],
        "palettes": {m["id"]: [e["id"] for e in tx["effects"] if m["id"] in e["moods"]] for m in tx["moods"]},
        "labels": {k: T("tx_" + k, lang) for k in ("pause", "play", "slow", "normal")},
    }
    data_json = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    app_path = f"apps/{app['slug']}/"
    return f'''
<section class="app-hero tx-hero" style="--accent: var(--{app["accent"]})">
  <div class="wrap">
    <nav class="crumbs" aria-label="Breadcrumb">
      <a href="{href(lang, path, lang, "")}">{T("breadcrumb_home", lang)}</a><span aria-hidden="true">/</span>
      <a href="{href(lang, path, lang, "")}#apps">{T("nav_apps", lang)}</a><span aria-hidden="true">/</span>
      <a href="{href(lang, path, lang, app_path)}">{esc(NM(app, lang))}</a><span aria-hidden="true">/</span>
      <span aria-current="page">{esc(L(tx["eyebrow"], lang))}</span>
    </nav>
    <p class="eyebrow">{esc(NM(app, lang))} · {esc(L(tx["eyebrow"], lang))}</p>
    <h1>{L(tx["title"], lang)}</h1>
    <p class="lede">{esc(L(tx["lede"], lang))}</p>
    <p class="tx-note">{esc(L(tx["note"], lang))}</p>
  </div>
</section>

<section class="section section--tight tx" id="transitions" style="--accent: var(--{app["accent"]})">
  <div class="wrap">
    <div class="tx-stage reveal">
      <div class="tx-phone"><canvas class="tx-player" width="540" height="960" role="img" aria-label="{esc(T("tx_player_label", lang))}"></canvas></div>
      <div class="tx-panel">
        <label class="tx-field">{T("tx_theme", lang)}
          <select class="tx-theme">{options}</select>
        </label>
        <p class="tx-now" aria-live="polite">{T("tx_now", lang)}: <strong class="tx-now__name">{esc(L(tx["effects"][0]["name"], lang))}</strong> <span class="tx-now__dur">{tx["effects"][0]["dur"]:.2f}s</span></p>
        <div class="tx-controls">
          <button class="btn btn--ghost btn--sm tx-play" type="button">{T("tx_pause", lang)}</button>
          <button class="btn btn--ghost btn--sm tx-slow" type="button" aria-pressed="false">{T("tx_slow", lang)}</button>
        </div>
        <div class="tx-moods">{mood_cards}
        </div>
      </div>
    </div>
    <h2 class="tx-library-title reveal">{esc(L(tx["library"], lang))}</h2>
    <div class="tx-grid">{cards}
    </div>
    <p class="tx-back"><a class="link-arrow" href="{href(lang, path, lang, app_path)}">{T("tx_back", lang, app=esc(NM(app, lang)))} {ARROW}</a></p>
  </div>
  <script type="application/json" class="tx-data">{data_json}</script>
</section>
'''


def transitions_page(a, lang):
    path = f"apps/{a['slug']}/transitions/"
    tx = a["transitions"]
    return page(lang, path, f'{L(tx["eyebrow"], lang)} — {NM(a, lang)} · 4M Studio', L(tx["lede"], lang),
                transitions_body(a, lang, path), scripts=("main", "transitions"), app=a)


def visual(app, lang, root, big=False, home=False):
    if app["visual"] == "nest":
        return nest(lang, root, 500 if home else 440, compact=home)
    if app.get("shots"):
        return trio(app, lang, root)
    if app["visual"] == "miemie":
        # The app page also gets the cast switcher; the home card stays MieMie only.
        return miemie(lang, root, 440 if big else 400, short=home, cast=not home)
    return f'<div class="solo-stage">{mock(app, lang)}</div>'


# ---------- per-app colour themes ----------
def theme_attrs(app):
    """App pages (and their privacy pages) take on the app's own colours.
    `theme` in apps.json: colors [main, light, deep]; mode "light" also sets bg, bg2 and ink (text)."""
    if not app or not app.get("theme"):
        return ""
    th = app["theme"]
    c1, c2, c3 = th["colors"]
    style = f'--brand:{c1};--brand-2:{c2};--brand-3:{c3};--brand-grad:var(--{app["accent"]})'
    cls = "app-theme"
    if th.get("mode") == "light":
        cls += " app-theme--light"
        style += f';--theme-bg:{th["bg"]};--theme-bg-2:{th["bg2"]};--theme-ink:{th["ink"]}'
    return f' class="{cls}" style="{style}"'


def theme_color(app):
    th = (app or {}).get("theme") or {}
    return th.get("bg", "#05060a") if th.get("mode") == "light" else "#05060a"


# ---------- chrome ----------
def nav(lang, path):
    root = rel_root(lang, path)
    home = href(lang, path, lang, "")
    other = "zh" if lang == "en" else "en"
    items = "".join(
        f'<a class="menu__item" role="menuitem" href="{href(lang, path, lang, "apps/" + a["slug"] + "/")}" '
        f'style="--accent: var(--{a["accent"]})">{icon(a, root, 40, "menu__icon")}'
        f'<span><b>{NMH(a, lang)}{" <em>" + T("hero_new", lang) + "</em>" if a.get("isNew") else ""}</b>'
        f'<small>{esc(L(a["tagline"], lang))}</small></span></a>' for a in APPS)
    return f'''<a class="skip" href="#main">{T("skip", lang)}</a>
<header class="nav">
  <div class="wrap nav__inner">
    <a class="brand" href="{home}" aria-label="4M Studio">
      <span class="brand__mark">4M</span><span>4M&nbsp;Studio</span>
    </a>
    <nav class="nav__links" aria-label="Primary">
      <div class="nav__item" data-menu>
        <a class="nav__apps" href="{home}#apps" aria-haspopup="true" aria-expanded="false">{T("nav_apps", lang)} {CHEVRON}</a>
        <div class="menu" role="menu">
          <div class="menu__grid">{items}</div>
          <a class="menu__all" href="{home}#apps">{T("nav_all_apps", lang)} {ARROW}</a>
        </div>
      </div>
      <a href="{home}#studio">{T("nav_studio", lang)}</a>
      <a href="{home}#updates">{T("nav_updates", lang)}</a>
      <a href="{home}#contact">{T("nav_contact", lang)}</a>
      <a class="lang" href="{href(lang, path, other, path)}" hreflang="{HTML_LANG[other]}" lang="{HTML_LANG[other]}"
         data-set-lang="{other}" aria-label="{esc(T("lang_label", lang))}">
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.5 2.6 3.8 5.6 3.8 9s-1.3 6.4-3.8 9c-2.5-2.6-3.8-5.6-3.8-9S9.5 5.6 12 3z"/></svg>
        {T("lang_switch", lang)}</a>
    </nav>
    <button class="nav__toggle" type="button" aria-label="{T("nav_menu", lang)}" aria-expanded="false">
      <span></span><span></span><span></span>
    </button>
  </div>
</header>'''


def footer(lang, path):
    root = rel_root(lang, path)
    home = href(lang, path, lang, "")
    apps = "".join(f'<li><a href="{href(lang, path, lang, "apps/" + a["slug"] + "/")}">{NMH(a, lang)}</a></li>' for a in APPS)
    legal = (f'<li><a href="{href(lang, path, lang, "privacy/")}">{T("legal_privacy", lang)}</a></li>'
             f'<li><a href="{href(lang, path, lang, "terms/")}">{T("legal_terms", lang)}</a></li>'
             f'<li><a href="{EULA}" target="_blank" rel="noopener">{T("legal_eula", lang)}</a></li>')
    return f'''<footer class="footer">
  <div class="wrap">
    <div class="footer__grid">
      <div>
        <a class="brand" href="{home}"><span class="brand__mark">4M</span><span>4M&nbsp;Studio</span></a>
        <p style="margin-top:14px;max-width:34ch;font-size:14.5px">{T("footer_blurb", lang)}</p>
      </div>
      <div><h5>{T("footer_apps", lang)}</h5><ul>{apps}</ul></div>
      <div><h5>{T("footer_studio", lang)}</h5><ul>
        <li><a href="{home}#studio">{T("footer_about", lang)}</a></li>
        <li><a href="{home}#updates">{T("nav_updates", lang)}</a></li>
        <li><a href="{home}#contact">{T("nav_contact", lang)}</a></li>
        <li><a href="{SITE["github"]}" target="_blank" rel="noopener">GitHub</a></li></ul></div>
      <div><h5>{T("footer_legal", lang)}</h5><ul>{legal}</ul></div>
    </div>
    <div class="footer__bottom">
      <span>© <span data-year>2026</span> 4M Studio. {T("footer_rights", lang)}</span>
      <span>{T("footer_made", lang)}</span>
    </div>
  </div>
</footer>'''


def page(lang, path, title, desc, body, scripts=("main",), alternates=True, head_extra="", og_image="og.jpg", app=None):
    root = rel_root(lang, path)
    canon = abs_url(lang, path)
    alt = ""
    if alternates:
        alt = "".join(f'\n<link rel="alternate" hreflang="{HTML_LANG[l]}" href="{abs_url(l, path)}">' for l in LANGS)
        alt += f'\n<link rel="alternate" hreflang="x-default" href="{abs_url("en", path)}">'
    js = "".join(f'\n<script src="{root}assets/js/{s}.js?v={ver("assets/js/" + s + ".js")}" defer></script>' for s in scripts)
    return f'''<!DOCTYPE html>
<html lang="{HTML_LANG[lang]}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="theme-color" content="{theme_color(app)}">
<link rel="icon" href="{root}assets/img/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="{root}assets/img/favicon.svg">
<link rel="canonical" href="{canon}">{alt}
<meta property="og:type" content="website">
<meta property="og:site_name" content="4M Studio">
<meta property="og:locale" content="{"zh_CN" if lang == "zh" else "en_US"}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{canon}">
<meta property="og:image" content="{BASE}assets/img/{og_image}">
<meta name="twitter:card" content="summary_large_image">
<link rel="stylesheet" href="{root}assets/css/main.css?v={ver("assets/css/main.css")}">
<script>document.documentElement.classList.add('js');</script>{head_extra}
</head>
<body{theme_attrs(app)}>
<div class="progress" aria-hidden="true"></div>
<div class="aurora" aria-hidden="true">
  <span class="aurora__blob aurora__blob--1"></span>
  <span class="aurora__blob aurora__blob--2"></span>
  <span class="aurora__blob aurora__blob--3"></span>
</div>
<div class="grain" aria-hidden="true"></div>
{nav(lang, path)}
<main id="main">
{body}
</main>
{footer(lang, path)}{js}
</body>
</html>
'''


# ---------- home ----------
def home(lang):
    path = ""
    root = rel_root(lang, path)
    n = len(APPS)
    slides, tabs = [], []
    for i, a in enumerate(APPS):
        name = esc(NM(a, lang))
        page_href = href(lang, path, lang, "apps/" + a["slug"] + "/")
        badge = (f'<span class="dot"></span> {T("hero_new", lang)} · {NMH(a, lang)}' if a.get("isNew")
                 else f'{icon(a, root, 22, "badge__icon")} {esc(L(a["category"], lang))} · {NMH(a, lang)}')
        slides.append(f'''
      <article class="news__slide" id="slide-{a["slug"]}" style="--accent: var(--{a["accent"]})" role="group"
               aria-roledescription="slide" aria-label="{esc(T("slide_of", lang, i=i + 1, n=n))}: {name}">
        <div class="news__text">
          <span class="badge">{badge}</span>
          <h2 class="news__title">{L(a["headline"], lang)}</h2>
          <p class="lede">{esc(L(a["lede"], lang))}</p>
          <div class="hero__cta">
            <a class="btn btn--primary" href="{page_href}">{T("learn_more", lang)} {ARROW}</a>
            {app_store_btn(a, lang, small=False).replace("btn--primary", "btn--ghost")}
          </div>
          <p class="news__meta">{esc(L(a["platform"], lang))}</p>
        </div>
        <div class="news__visual">{visual(a, lang, root, big=True, home=True)}</div>
      </article>''')
        tabs.append(f'<button class="news__tab" type="button" role="tab" aria-controls="slide-{a["slug"]}" '
                    f'aria-selected="{"true" if i == 0 else "false"}" style="--accent: var(--{a["accent"]})">'
                    f'{icon(a, root, 28, "news__tabicon")}<span>{NMH(a, lang)}</span></button>')

    cards = "".join(f'''
      <a class="app-tile reveal" href="{href(lang, path, lang, "apps/" + a["slug"] + "/")}" style="--accent: var(--{a["accent"]}); --d: {0.04 * i:.2f}s">
        {icon(a, root, 64)}
        <span class="tag">{esc(L(a["category"], lang))}{(" · " + T("hero_new", lang)) if a.get("isNew") else ""}</span>
        <h3>{NMH(a, lang)}</h3>
        <p>{esc(L(a["tagline"], lang))}</p>
        <span class="link-arrow">{T("learn_more", lang)} {ARROW}</span>
      </a>''' for i, a in enumerate(APPS))

    # An app's "news" is one post or a list of posts; every post is shown, newest first. A date may carry a day
    # ("2026-10-19") to order posts within a month; on the same date the app listed later in apps.json (the newer
    # app) comes first, and an app's own posts keep their order.
    posts_src = [(a, n) for i, a in enumerate(APPS)
                 for j, n in enumerate(a["news"] if isinstance(a["news"], list) else [a["news"]])]
    order = {id(n): (n["date"] + "-00" if len(n["date"]) == 7 else n["date"], i, -j)
             for i, a in enumerate(APPS)
             for j, n in enumerate(a["news"] if isinstance(a["news"], list) else [a["news"]])}
    posts_src.sort(key=lambda an: order[id(an[1])], reverse=True)
    # The newest POSTS_SHOWN are on the page; main.js folds the rest behind a "Show all" button (without JS, all show).
    POSTS_SHOWN = 9
    posts = "".join(f'''
      <article class="post reveal{" post--more" if i >= POSTS_SHOWN else ""}" style="--d: {0.05 * (i % 3):.2f}s">
        <div class="post__meta"><span class="chip">{esc(NM(a, lang))}</span><span>{month(n["date"], lang)}</span></div>
        <h3>{esc(L(n["title"], lang))}</h3>
        <p>{esc(L(n["body"], lang))}</p>
        <a class="link-arrow" href="{href(lang, path, lang, n.get("link") or "apps/" + a["slug"] + "/")}">{T("read_more", lang)} {ARROW}</a>
      </article>''' for i, (a, n) in enumerate(posts_src))

    posts_more = (f'''
    <div class="posts__more" hidden>
      <button class="btn btn--ghost" type="button" data-posts-more aria-controls="posts">{T("updates_more", lang, n=len(posts_src))}</button>
    </div>''' if len(posts_src) > POSTS_SHOWN else "")

    marquee_items = SITE["marquee"][lang]
    marquee = "".join(f'<span class="marquee__item">{esc(m)}</span>' for m in marquee_items * 2)

    values = "".join(f'''
        <div class="value reveal" style="--d: {0.05 + 0.07 * k:.2f}s">
          <div class="value__m">M</div><h4>{T(f"v{k + 1}_t", lang)}</h4><p>{T(f"v{k + 1}_b", lang)}</p>
        </div>''' for k in range(4))

    body = f'''
<section class="hero-news" aria-label="{esc(T("hero_label", lang))}">
  <h1 class="sr-only">4M Studio — {esc(T("title", lang).split("—")[-1].strip())}</h1>
  <div class="wrap">
    <div class="news" data-carousel data-autoplay="7000" aria-roledescription="carousel" aria-label="{esc(T("hero_label", lang))}">
      <div class="news__viewport">
        <div class="news__track">{"".join(slides)}
        </div>
      </div>
      <div class="news__controls">
        <button class="news__arrow" type="button" data-prev aria-label="{esc(T("hero_prev", lang))}">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 6l-6 6 6 6"/></svg></button>
        <div class="news__tabs" role="tablist" aria-label="{esc(T("hero_label", lang))}">{"".join(tabs)}</div>
        <button class="news__arrow" type="button" data-next aria-label="{esc(T("hero_next", lang))}">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 6l6 6-6 6"/></svg></button>
        <button class="news__play" type="button" data-toggle aria-pressed="false" hidden
                data-label-pause="{esc(T("hero_pause", lang))}" data-label-play="{esc(T("hero_play", lang))}" aria-label="{esc(T("hero_pause", lang))}">
          <svg class="i-pause" width="14" height="14" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><rect x="6" y="5" width="4" height="14" rx="1.2"/><rect x="14" y="5" width="4" height="14" rx="1.2"/></svg>
          <svg class="i-play" width="14" height="14" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M8 5.5v13a1 1 0 0 0 1.5.86l10.5-6.5a1 1 0 0 0 0-1.72L9.5 4.64A1 1 0 0 0 8 5.5z"/></svg></button>
      </div>
    </div>
  </div>
</section>

<div class="marquee" aria-hidden="true"><div class="marquee__track">{marquee}</div></div>

<section class="section" id="apps">
  <div class="wrap">
    <div class="reveal">
      <p class="eyebrow">{T("apps_eyebrow", lang)}</p>
      <h2>{T("apps_title", lang)}</h2>
      <p class="lede">{T("apps_lede", lang)}</p>
    </div>
    <div class="app-grid">{cards}
    </div>
  </div>
</section>

<section class="section" id="studio">
  <div class="wrap about__grid">
    <div class="reveal">
      <p class="eyebrow">{T("studio_eyebrow", lang)}</p>
      <h2>{T("studio_title", lang)}</h2>
      <p class="lede">{T("studio_lede", lang)}</p>
      <p>{T("studio_body", lang)}</p>
      <div class="hero__stats">
        <div class="stat"><div class="stat__num" data-count="{len(APPS)}">{len(APPS)}</div><div class="stat__label">{T("stat_apps", lang)}</div></div>
        <div class="stat"><div class="stat__num" data-count="2">2</div><div class="stat__label">{T("stat_lang", lang)}</div></div>
        <div class="stat"><div class="stat__num">0</div><div class="stat__label">{T("stat_ads", lang)}</div></div>
      </div>
      <a class="link-arrow" href="#contact" style="margin-top:26px">{T("studio_cta", lang)} {ARROW}</a>
    </div>
    <div class="values">{values}
    </div>
  </div>
</section>

<section class="section" id="updates">
  <div class="wrap">
    <div class="reveal">
      <p class="eyebrow">{T("updates_eyebrow", lang)}</p>
      <h2>{T("updates_title", lang)}</h2>
    </div>
    <div class="posts" id="posts">{posts}
    </div>{posts_more}
  </div>
</section>

{contact_block(lang)}
'''
    # First visit to the English home from a Chinese-language browser: go to /zh/ once.
    # An explicit choice (the language button) is remembered and always wins.
    redirect = ""
    if lang == "en":
        redirect = ("\n<script>try{var l=localStorage.getItem('4m-lang');"
                    "if(l==='zh'||(!l&&/^zh/i.test(navigator.language||''))){location.replace('zh/'+location.hash)}}catch(e){}</script>")
    ld = {
        "@context": "https://schema.org", "@type": "Organization", "name": "4M Studio",
        "url": BASE, "email": EMAIL, "description": T("description", lang),
    }
    head = redirect + f'\n<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>'
    return page(lang, path, T("title", lang), T("description", lang), body,
                scripts=("main", "carousel", "rig", "miemie", "qqnest"), head_extra=head)


def contact_block(lang, app=None):
    subject = "4M%20Studio" if not app else app["name"]["en"].replace(" ", "%20") + "%20support"
    if app:
        name = esc(NM(app, lang))
        eyebrow, title, lede = T("p_support", lang), T("p_support_t", lang, app=name), T("p_support_b", lang, app=name)
    else:
        eyebrow, title, lede = T("contact_eyebrow", lang), T("contact_title", lang), T("contact_lede", lang)
    return f'''<section class="section section--tight" id="contact">
  <div class="wrap">
    <div class="contact reveal">
      <p class="eyebrow" style="justify-content:center">{eyebrow}</p>
      <h2>{title}</h2>
      <p class="lede" style="max-width:52ch">{lede}</p>
      <a class="contact__mail" href="mailto:{EMAIL}?subject={subject}">{EMAIL}</a>
      <div class="contact__actions">
        <a class="btn btn--primary" href="mailto:{EMAIL}?subject={subject}">{T("contact_btn", lang)}</a>
        <a class="btn btn--ghost" href="{SITE["github"]}" target="_blank" rel="noopener">GitHub</a>
      </div>
    </div>
  </div>
</section>'''


# ---------- app pages ----------
def feature_link(f, lang, path):
    """Optional "link": {"path", "label"} on a feature card, e.g. StoryReel's themes card → its transitions page."""
    if not f.get("link"):
        return ""
    return (f'\n          <a class="link-arrow feature__link" href="{href(lang, path, lang, f["link"]["path"])}">'
            f'{esc(L(f["link"]["label"], lang))} {ARROW}</a>')


def app_page(a, lang):
    path = f"apps/{a['slug']}/"
    root = rel_root(lang, path)
    name = esc(NM(a, lang))
    feats = "".join(f'''
        <div class="feature reveal" style="--d: {0.05 * (i % 3):.2f}s">
          <div class="feature__icon" aria-hidden="true">{f["emoji"]}</div>
          <h3>{esc(L(f["title"], lang))}</h3>
          <p>{esc(L(f["body"], lang))}</p>{feature_link(f, lang, path)}
        </div>''' for i, f in enumerate(a.get("features", [])))
    grid_cls = "features features--after" if a.get("tour") else "features"
    feats = f'<div class="{grid_cls}">{feats}\n    </div>' if feats.strip() else ""
    if a.get("tour"):  # screen-by-screen tour first, then any remaining feature cards below it
        feats = tour(a, lang, root) + ("\n    " + feats if feats else "")
    priv = "".join(f"<li>{esc(L(p, lang))}</li>" for p in a["privacy"])
    others = "".join(f'''
        <a class="app-tile app-tile--sm" href="{href(lang, path, lang, "apps/" + o["slug"] + "/")}" style="--accent: var(--{o["accent"]})">
          {icon(o, root, 48)}<h3>{NMH(o, lang)}</h3><p>{esc(L(o["tagline"], lang))}</p>
        </a>''' for o in APPS if o is not a)
    if a.get("banner"):  # a wide App Store image under a centred headline
        b = a["banner"]
        hero_visual = (f'<figure class="banner-shot"><img src="{root}assets/img/{b.get("src_zh") if lang == "zh" and b.get("src_zh") else b["src"]}" alt="{esc(L(b["alt"], lang))}" '
                       f'width="{b["w"]}" height="{b["h"]}" decoding="async" fetchpriority="high"></figure>')
    else:
        hero_visual = visual(a, lang, root, big=True)
    body = f'''
<section class="app-hero{" app-hero--banner" if a.get("banner") else ""}" style="--accent: var(--{a["accent"]})">
  <div class="wrap app-hero__grid">
    <div class="app-hero__text">
      <nav class="crumbs" aria-label="Breadcrumb">
        <a href="{href(lang, path, lang, "")}">{T("breadcrumb_home", lang)}</a><span aria-hidden="true">/</span>
        <a href="{href(lang, path, lang, "")}#apps">{T("nav_apps", lang)}</a><span aria-hidden="true">/</span>
        <span aria-current="page">{name}</span>
      </nav>
      <div class="app-hero__id">{icon(a, root, 84)}<div><p class="tag">{esc(L(a["category"], lang))}</p><p class="app-hero__name">{NMH(a, lang)}</p></div></div>
      <h1>{L(a["headline"], lang)}</h1>
      <p class="lede">{esc(L(a["lede"], lang))}</p>
      <div class="hero__cta">
        {app_store_btn(a, lang, small=False)}
        <a class="btn btn--ghost" href="{href(lang, path, lang, "privacy/" + a["slug"] + ".html")}">{T("privacy", lang)}</a>
      </div>
      <p class="news__meta">{esc(L(a["platform"], lang))}</p>
    </div>
    <div class="app-hero__visual">{hero_visual}</div>
  </div>
</section>

<section class="section section--tight" id="features" style="--accent: var(--{a["accent"]})">
  <div class="wrap">
    <div class="reveal">
      <p class="eyebrow">{T("p_features", lang)}</p>
      <h2>{T("p_features_t", lang)}</h2>
    </div>
    {feats}
  </div>
</section>

<section class="section section--tight" style="--accent: var(--{a["accent"]})">
  <div class="wrap facts">
    <div class="fact-card reveal">
      <p class="eyebrow">{T("p_privacy", lang)}</p>
      <ul class="feature-list">{priv}</ul>
      <a class="link-arrow" href="{href(lang, path, lang, "privacy/" + a["slug"] + ".html")}">{T("p_privacy_link", lang)} {ARROW}</a>
    </div>
    <div class="fact-card reveal" style="--d:.08s">
      <p class="eyebrow">{T("p_details", lang)}</p>
      <dl class="specs">
        <div><dt>{T("p_category", lang)}</dt><dd>{esc(L(a["category"], lang))}</dd></div>
        <div><dt>{T("p_requires", lang)}</dt><dd>{esc(L(a["requirements"], lang))}</dd></div>
        <div><dt>{T("p_developer", lang)}</dt><dd>4M Studio</dd></div>
        <div><dt>{T("p_languages", lang)}</dt><dd>English · 中文</dd></div>
      </dl>
    </div>
  </div>
</section>

{contact_block(lang, a)}

<section class="section section--tight">
  <div class="wrap">
    <p class="eyebrow">{T("p_more", lang)}</p>
    <div class="app-grid app-grid--sm">{others}
    </div>
  </div>
</section>
'''
    ld = {"@context": "https://schema.org", "@type": "SoftwareApplication", "name": NM(a, lang),
          "operatingSystem": "iOS", "applicationCategory": L(a["category"], "en"),
          "description": L(a["lede"], lang), "url": abs_url(lang, path),
          "author": {"@type": "Organization", "name": "4M Studio", "url": BASE}}
    if a.get("appStore"):
        ld["downloadUrl"] = a["appStore"]
    head = f'\n<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>'
    scripts = ("main",) + {"miemie": ("rig", "miemie", "cast"), "nest": ("rig", "qqnest")}.get(a["visual"], ())
    return page(lang, path, f'{NM(a, lang)} — {L(a["tagline"], lang)} · 4M Studio',
                L(a["lede"], lang), body, scripts=scripts, head_extra=head, app=a)


# ---------- privacy + 404 ----------
def privacy_page(a, lang):
    path = f"privacy/{a['slug']}.html"
    root = rel_root(lang, path)
    src = a["slug"] + (".zh.html" if lang == "zh" else ".html")
    with open(os.path.join(ROOT, "content", "privacy", src), encoding="utf-8") as f:
        inner = f.read().replace("{root}", root).replace("{name}", NMH(a, lang))
    body = f'''<div class="wrap doc">
{inner}
  <p style="margin-top:34px"><a class="link-arrow" href="{href(lang, path, lang, "apps/" + a["slug"] + "/")}">
    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" style="transform:rotate(180deg)"><path d="M5 12h14M13 6l6 6-6 6"/></svg>
    {esc(T("privacy_back", lang, app=NM(a, lang)))}</a></p>
</div>'''
    return page(lang, path, f'{NM(a, lang)} — {T("privacy_title", lang)} · 4M Studio',
                T("privacy_desc", lang, app=NM(a, lang)), body, app=a)


def privacy_index(lang):
    """/privacy/ — the studio-wide promise, then one link per app."""
    path = "privacy/"
    root = rel_root(lang, path)
    rows = "".join(f'''
        <a class="app-tile app-tile--sm" href="{href(lang, path, lang, "privacy/" + a["slug"] + ".html")}" style="--accent: var(--{a["accent"]})">
          {icon(a, root, 48)}<h3>{NMH(a, lang)}</h3><p>{esc(L(a["privacy"][0], lang))}</p>
        </a>''' for a in APPS)
    points = "".join(f"<li>{T(k, lang)}</li>" for k in ("pi_1", "pi_2", "pi_3", "pi_4"))
    body = f'''<div class="wrap doc">
  <div class="doc__head">
    <p class="eyebrow">{T("legal_eyebrow", lang)}</p>
    <h1 style="font-size:clamp(34px,5vw,54px)">{T("legal_privacy", lang)}</h1>
    <p class="lede">{T("pi_lede", lang)}</p>
  </div>
  <div class="doc__body" style="max-width:none">
    <h2>{T("pi_promise", lang)}</h2>
    <ul>{points}</ul>
    <h2>{T("pi_per_app", lang)}</h2>
    <p>{T("pi_per_app_b", lang)}</p>
    <div class="app-grid app-grid--legal">{rows}
    </div>
    <h2>{T("nav_contact", lang)}</h2>
    <p>{T("pi_contact", lang)} <a href="mailto:support.4mstudio@gmail.com">support.4mstudio@gmail.com</a></p>
  </div>
</div>'''
    return page(lang, path, f'{T("legal_privacy", lang)} · 4M Studio', T("pi_lede", lang), body)


def terms_page(lang):
    path = "terms/"
    src = "terms.zh.html" if lang == "zh" else "terms.html"
    with open(os.path.join(ROOT, "content", "legal", src), encoding="utf-8") as f:
        inner = f.read()
    body = f'<div class="wrap doc">\n{inner}\n</div>'
    return page(lang, path, f'{T("legal_terms", lang)} · 4M Studio', T("terms_desc", lang), body)


def not_found(lang="en"):
    """One language per page: /404.html in English (GitHub Pages serves it for every missing URL, so links are
    root-absolute and a missing /zh/… URL hops to /zh/404.html), /zh/404.html in Chinese."""
    path = "404.html"
    home = "/" if lang == "en" else "/zh/"
    body = f'''<section class="section" style="min-height:70vh;display:grid;place-items:center;text-align:center">
  <div class="wrap">
    <p class="eyebrow" style="justify-content:center">404</p>
    <h1 style="font-size:clamp(40px,7vw,76px)">{T("nf_h", lang)}</h1>
    <p class="lede" style="margin-inline:auto">{T("nf_b", lang)}</p>
    <div class="hero__cta" style="justify-content:center">
      <a class="btn btn--primary" href="{home}">{T("nf_btn", lang)}</a>
    </div>
  </div>
</section>'''
    if lang == "en":
        body = ('<script>if (/^\\/zh(\\/|$)/.test(location.pathname) && location.pathname !== "/zh/404.html") '
                'location.replace("/zh/404.html");</script>\n') + body
    h = page(lang, path, T("nf_title", lang), T("nf_b", lang), body, alternates=False)
    if lang != "en":
        return h.replace('href="../404.html"', 'href="/"')
    # rel_root("en","404.html") is "" — turn relative asset/page links into root-absolute ones.
    for attr in ('href="', 'src="'):
        h = h.replace(attr + "assets/", attr + "/assets/").replace(attr + "apps/", attr + "/apps/") \
             .replace(attr + "privacy/", attr + "/privacy/").replace(attr + "zh/", attr + "/zh/")
    h = h.replace('href="#', 'href="/#').replace('href=""', 'href="/"').replace('data-src="assets/', 'data-src="/assets/')
    h = h.replace('href="/zh/404.html"', 'href="/zh/"')
    return h.replace('href="/#main"', 'href="#main"')


def write(rel, text):
    p = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(p) or ROOT, exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(text)
    return rel


def main():
    written = []
    for lang in LANGS:
        written.append(write(out_file(lang, ""), home(lang)))
        for a in APPS:
            written.append(write(out_file(lang, f"apps/{a['slug']}/"), app_page(a, lang)))
            if a.get("transitions"):
                written.append(write(out_file(lang, f"apps/{a['slug']}/transitions/"), transitions_page(a, lang)))
        for a in APPS:
            written.append(write(out_file(lang, f"privacy/{a['slug']}.html"), privacy_page(a, lang)))
        written.append(write(out_file(lang, "privacy/"), privacy_index(lang)))
        written.append(write(out_file(lang, "terms/"), terms_page(lang)))
    written.append(write("404.html", not_found()))
    written.append(write("zh/404.html", not_found("zh")))

    urls = []
    for path in ([""] + [f"apps/{a['slug']}/" for a in APPS]
                 + [f"apps/{a['slug']}/transitions/" for a in APPS if a.get("transitions")] + ["privacy/", "terms/"]
                 + [f"privacy/{a['slug']}.html" for a in APPS]):
        for lang in LANGS:
            alts = "".join(f'\n    <xhtml:link rel="alternate" hreflang="{HTML_LANG[l]}" href="{abs_url(l, path)}"/>' for l in LANGS)
            pr = "1.0" if path == "" else ("0.3" if path.startswith(("privacy/", "terms/")) else "0.8")
            urls.append(f'  <url><loc>{abs_url(lang, path)}</loc><priority>{pr}</priority>{alts}\n  </url>')
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
          'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "\n".join(urls) + "\n</urlset>\n")
    write("robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {BASE}sitemap.xml\n")
    print(f"Built {len(written)} pages + sitemap.xml + robots.txt")


if __name__ == "__main__":
    main()
