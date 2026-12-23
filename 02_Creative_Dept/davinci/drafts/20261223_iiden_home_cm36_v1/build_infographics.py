# -*- coding: utf-8 -*-
"""Generate crisp transparent 1920x1080 PNG infographic layers for both
Paper-Clay and Watercolor 30s/36s residential CMs using headless Chrome
2-pass exact alpha matting (black + white background -> exact RGBA).
Also builds static layout audit boards composited over real mid-cut frames.
"""
from __future__ import annotations

import base64
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

WORK = Path(r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_home_cm36_v1")
LOGO_PNG = WORK / "assets" / "logo" / "logo_horizontal_4k.png"
OVERLAY_DIR = WORK / "overlays"
TMP_HTML = WORK / "_tmp_overlay_html"
PREVIEW_DIR = WORK / "previews"
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

OVERLAY_DIR.mkdir(parents=True, exist_ok=True)
TMP_HTML.mkdir(parents=True, exist_ok=True)
PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

W, H = 1920, 1080

CLAY_FRAMES = {
    1: r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_clay30_master\_frames_tmp\c1_1.png",
    2: r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_clay30_master\_frames_tmp\c2_1.png",
    3: r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_clay30_master\_frames_tmp\c3_1.png",
    4: r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_clay30_master\_frames_tmp\c4_1.png",
    5: r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_clay30_master\_frames_tmp\c5_1.png",
    6: None,  # extract from raw clip without old stacked logo
}
WC_FRAMES = {
    1: r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_wc30_dreamina_v2\_frames_tmp\c1_1.png",
    2: r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_wc30_dreamina_v2\_frames_tmp\c2_1.png",
    3: r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_wc30_dreamina_v2\_frames_tmp\c3_1.png",
    4: r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_wc30_dreamina_v2\_frames_tmp\c4_1.png",
    5: r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_wc30_dreamina_v2\_frames_tmp\c5_1.png",
    6: None,
}
CLAY_CUT6_RAW = r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_clay30_master\clips\dreamina_clay_cut6_v1_raw.mp4"
WC_CUT6_RAW = r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_wc30_dreamina_v2\clips\dreamina_cut6_v2_raw.mp4"

LOGO_DATA_URI = "data:image/png;base64," + base64.b64encode(LOGO_PNG.read_bytes()).decode("ascii")

# Small crisp <=24px UI SVG icons only (check, phone, search, arrow)
ICON_CHECK = '<svg width="24" height="24" viewBox="0 0 24 24" fill="none"><circle cx="12" cy="12" r="11" fill="#68A842"/><path d="M7.2 12.4L10.4 15.6L17.0 9.0" stroke="#FFFFFF" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg>'
ICON_PHONE = '<svg width="24" height="24" viewBox="0 0 24 24" fill="none"><path d="M6.6 10.8a15.2 15.2 0 006.6 6.6l2.2-2.2a1 1 0 011.02-.24c1.12.37 2.33.57 3.58.57a1 1 0 011 1V20a1 1 0 01-1 1C10.61 21 3 13.39 3 4a1 1 0 011-1h3.5a1 1 0 011 1c0 1.25.2 2.45.57 3.58a1 1 0 01-.25 1.02l-2.22 2.2z" fill="#008E98"/></svg>'
ICON_SEARCH = '<svg width="22" height="22" viewBox="0 0 24 24" fill="none"><circle cx="10.5" cy="10.5" r="7" stroke="#FFFFFF" stroke-width="2.6"/><path d="M16 16L21 21" stroke="#FFFFFF" stroke-width="2.6" stroke-linecap="round"/></svg>'

BASE_CSS = """
@charset "utf-8";
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body {
  width: 1920px; height: 1080px; overflow: hidden;
  font-family: "Noto Sans JP", "BIZ UDPGothic", "Yu Gothic", sans-serif;
  -webkit-font-smoothing: antialiased;
  font-feature-settings: "kern" 1;
}
.stage { position: relative; width: 1920px; height: 1080px; }

/* === CLAY THEME === */
.clay .card {
  background: rgba(255, 253, 249, 0.94);
  border: 2px solid rgba(255, 255, 255, 0.95);
  border-radius: 28px;
  box-shadow: 0 12px 32px rgba(58, 48, 36, 0.13);
}
.clay .card-soft {
  background: rgba(255, 253, 249, 0.90);
  border: 2px solid rgba(0, 165, 176, 0.22);
  border-radius: 24px;
  box-shadow: 0 10px 26px rgba(58, 48, 36, 0.11);
}
.clay .ink { color: #263036; }
.clay .muted { color: #56636B; }
.clay .teal { color: #008B94; }
.clay .green { color: #539534; }
.clay .gold { color: #C98B00; }
.clay .pill-teal { background: #0098A2; color: #FFFFFF; }
.clay .pill-green { background: #64A640; color: #FFFFFF; }
.clay .pill-gold { background: #E3A700; color: #FFFFFF; }

/* === WATERCOLOR THEME === */
.wc .card {
  background: rgba(253, 250, 244, 0.92);
  border: 2.5px solid rgba(154, 136, 118, 0.38);
  border-radius: 26px;
  box-shadow: 0 8px 24px rgba(92, 74, 56, 0.09);
}
.wc .card-soft {
  background: rgba(251, 248, 241, 0.90);
  border: 2px solid rgba(114, 158, 92, 0.42);
  border-radius: 22px;
  box-shadow: 0 6px 18px rgba(92, 74, 56, 0.08);
}
.wc .ink { color: #3D3128; }
.wc .muted { color: #6E5E52; }
.wc .teal { color: #16848C; }
.wc .green { color: #529138; }
.wc .gold { color: #C28708; }
.wc .pill-teal { background: #1E8F97; color: #FFFFFF; }
.wc .pill-green { background: #66A348; color: #FFFFFF; }
.wc .pill-gold { background: #D99F14; color: #FFFFFF; }

.tag {
  display: inline-flex; align-items: center; gap: 8px;
  padding: 8px 22px; border-radius: 999px;
  font-size: 26px; font-weight: 700; letter-spacing: 0.06em;
  line-height: 1.2;
}
.legal-bar {
  position: absolute; left: 96px; right: 96px; bottom: 58px;
  display: flex; justify-content: center;
}
.legal-pill {
  background: rgba(255, 253, 248, 0.90);
  border: 1px solid rgba(80, 72, 62, 0.16);
  border-radius: 999px;
  padding: 6px 24px;
  font-size: 19px; font-weight: 500; letter-spacing: 0.03em;
  color: #46403A;
  white-space: nowrap;
}
.logo-corner {
  position: absolute; left: 96px; top: 56px;
  background: rgba(255, 253, 249, 0.88);
  border-radius: 16px;
  padding: 10px 18px;
  box-shadow: 0 4px 14px rgba(50, 44, 36, 0.08);
  display: inline-flex; align-items: center;
}
.logo-corner img { width: 230px; height: auto; display: block; }
.num-hero {
  font-variant-numeric: tabular-nums;
  font-weight: 900;
  letter-spacing: 0.01em;
}
"""


def build_specs() -> list[dict]:
    """Return list of layer definitions: (style, cut, layer_id, html_body)."""
    layers: list[dict] = []

    def add(style: str, cut: int, lid: str, body: str):
        layers.append({"style": style, "cut": cut, "lid": lid, "body": body})

    # =========================================================
    # PAPER-CLAY LAYERS
    # =========================================================
    # Cut 01: Hook (Top-left subtle logo + Top-right hook badge, safe above mom's raised hands at t=4.88s)
    add("clay", 1, "a", f"""
    <div class="logo-corner"><img src="{LOGO_DATA_URI}"></div>
    <div class="card" style="position:absolute; right:96px; top:54px; width:740px; padding:24px 38px;">
      <div style="display:flex; align-items:center; gap:14px; margin-bottom:10px;">
        <span class="tag pill-teal" style="font-size:23px; padding:6px 18px;">戸建て住宅のみなさまへ</span>
      </div>
      <div class="ink" style="font-size:48px; font-weight:900; line-height:1.26; letter-spacing:0.03em;">
        おうちの電気代、<br><span class="green">基本料金が</span><span class="gold num-hero" style="font-size:62px; margin:0 4px;">0</span><span class="green">円</span><span class="ink">！？</span>
      </div>
    </div>
    """)

    # Cut 02: Merit 1 (Right half completely open: x=950..1824)
    add("clay", 2, "a", """
    <div class="card" style="position:absolute; left:956px; top:112px; width:868px; padding:42px 48px 38px;">
      <div style="display:flex; align-items:center; gap:16px; margin-bottom:20px;">
        <span class="tag pill-green">メリット ①</span>
        <span class="muted" style="font-size:26px; font-weight:700; letter-spacing:0.04em;">シンプルプラン</span>
      </div>
      <div class="ink" style="display:flex; align-items:baseline; gap:14px; line-height:1.1; margin-bottom:14px;">
        <span style="font-size:66px; font-weight:900; letter-spacing:0.03em;">基本料金</span>
        <span class="green num-hero" style="font-size:128px; line-height:0.95;">0</span>
        <span class="green" style="font-size:66px; font-weight:900;">円！</span>
      </div>
      <div class="muted" style="font-size:28px; font-weight:700; letter-spacing:0.04em;">
        毎月の固定費がかからないから、ずっとおトク。
      </div>
    </div>
    """)
    add("clay", 2, "b", """
    <div class="card-soft" style="position:absolute; left:956px; top:484px; width:868px; padding:34px 44px 36px;">
      <div class="ink" style="font-size:24px; font-weight:800; letter-spacing:0.05em; margin-bottom:22px;">毎月の電気料金のしくみ</div>
      <!-- Conventional -->
      <div style="margin-bottom:20px;">
        <div class="muted" style="font-size:22px; font-weight:700; margin-bottom:8px;">一般的な電気料金</div>
        <div style="display:flex; height:64px; border-radius:14px; overflow:hidden; font-size:24px; font-weight:800;">
          <div style="width:32%; background:#B8C0C6; color:#FFFFFF; display:flex; align-items:center; justify-content:center; letter-spacing:0.04em;">基本料金</div>
          <div style="width:68%; background:#DCE2E6; color:#4D5961; display:flex; align-items:center; justify-content:center; letter-spacing:0.04em;">使った分（段階単価）</div>
        </div>
      </div>
      <!-- Iiden -->
      <div>
        <div class="teal" style="font-size:24px; font-weight:900; margin-bottom:8px;">飯田まちづくり電力（シンプルプラン）</div>
        <div style="display:flex; height:74px; border-radius:14px; overflow:hidden; font-size:26px; font-weight:900; box-shadow:0 6px 16px rgba(0,152,162,0.18);">
          <div style="width:26%; background:#E5A800; color:#FFFFFF; display:flex; align-items:center; justify-content:center; letter-spacing:0.03em;">基本料金 0円</div>
          <div style="width:74%; background:#0098A2; color:#FFFFFF; display:flex; align-items:center; justify-content:center; letter-spacing:0.05em;">使った分だけお支払い！</div>
        </div>
      </div>
    </div>
    """)

    # Cut 03: Merit 2 (Top-left card + Top-right flat graph; mom & daughter are center x=820..1310, y=180..720)
    add("clay", 3, "a", """
    <div class="card" style="position:absolute; left:96px; top:84px; width:680px; padding:34px 40px;">
      <div style="margin-bottom:14px;">
        <span class="tag pill-teal">メリット ②</span>
      </div>
      <div class="ink" style="font-size:62px; font-weight:900; line-height:1.18; letter-spacing:0.03em; margin-bottom:10px;">
        <span class="teal">ワンプライス</span>
      </div>
      <div class="ink" style="font-size:32px; font-weight:800; letter-spacing:0.03em;">
        使った分だけお支払い
      </div>
    </div>
    """)
    add("clay", 3, "b", """
    <div class="card-soft" style="position:absolute; right:96px; top:84px; width:520px; padding:24px 30px 22px;">
      <div class="muted" style="font-size:21px; font-weight:800; letter-spacing:0.04em; margin-bottom:12px;">たくさん使っても単価がずっと一定</div>
      <!-- Minimal geometric stair vs flat diagram -->
      <div style="position:relative; height:186px; background:rgba(244,247,246,0.92); border-radius:16px; padding:16px 20px;">
        <div style="position:absolute; left:18px; top:12px; font-size:18px; font-weight:700; color:#7F8B92;">一般的：3段階で単価アップ</div>
        <div style="position:absolute; left:24px; bottom:28px; width:130px; height:26px; background:#C5CDD2; border-radius:6px 0 0 6px;"></div>
        <div style="position:absolute; left:154px; bottom:28px; width:130px; height:54px; background:#B3BDC4;"></div>
        <div style="position:absolute; left:284px; bottom:28px; width:130px; height:86px; background:#9EABB3; border-radius:0 6px 6px 0;"></div>
        <!-- Flat highlight line -->
        <div style="position:absolute; left:20px; bottom:62px; width:408px; height:12px; background:#64A640; border-radius:999px; box-shadow:0 3px 10px rgba(100,166,64,0.35);"></div>
        <div style="position:absolute; right:18px; top:42px; background:#64A640; color:#FFFFFF; font-size:20px; font-weight:900; padding:5px 15px; border-radius:999px; letter-spacing:0.03em;">一律フラット単価！</div>
        <div style="position:absolute; right:18px; bottom:5px; font-size:16px; font-weight:700; color:#6D787E;">使用量（kWh）→</div>
      </div>
    </div>
    """)
    add("clay", 3, "legal", """
    <div class="legal-bar"><div class="legal-pill">※契約容量により1kWh単価が異なります。燃料費調整額・電源調達調整費・再エネ賦課金が別途かかります。</div></div>
    """)

    # Cut 04: Merit 3 (Top sky completely open y=64..420; 3 staggered horizontal cards)
    add("clay", 4, "head", """
    <div style="position:absolute; left:96px; right:96px; top:66px; display:flex; align-items:center; justify-content:center; gap:18px;">
      <span class="tag pill-green" style="font-size:25px;">メリット ③</span>
      <div class="ink" style="font-size:44px; font-weight:900; letter-spacing:0.04em; background:rgba(255,253,249,0.92); padding:10px 34px; border-radius:999px; box-shadow:0 8px 20px rgba(45,62,72,0.10);">
        戸建ての切り替えも、かんたん・安心
      </div>
    </div>
    """)
    add("clay", 4, "c1", f"""
    <div class="card" style="position:absolute; left:96px; top:168px; width:554px; padding:28px 34px; display:flex; align-items:center; gap:20px;">
      <div style="transform:scale(1.6); flex-shrink:0; margin:0 8px;">{ICON_CHECK}</div>
      <div>
        <div class="ink" style="font-size:36px; font-weight:900; letter-spacing:0.03em;">切替費用 <span class="green num-hero" style="font-size:46px;">0</span><span class="green">円</span></div>
        <div class="muted" style="font-size:22px; font-weight:700; margin-top:4px;">お申し込み手続きもカンタン</div>
      </div>
    </div>
    """)
    add("clay", 4, "c2", f"""
    <div class="card" style="position:absolute; left:683px; top:168px; width:554px; padding:28px 34px; display:flex; align-items:center; gap:20px;">
      <div style="transform:scale(1.6); flex-shrink:0; margin:0 8px;">{ICON_CHECK}</div>
      <div>
        <div class="ink" style="font-size:36px; font-weight:900; letter-spacing:0.03em;"><span class="teal">原則 工事不要</span></div>
        <div class="muted" style="font-size:22px; font-weight:700; margin-top:4px;">そのまま切り替え完了</div>
      </div>
    </div>
    """)
    add("clay", 4, "c3", f"""
    <div class="card" style="position:absolute; left:1270px; top:168px; width:554px; padding:28px 34px; display:flex; align-items:center; gap:20px;">
      <div style="transform:scale(1.6); flex-shrink:0; margin:0 8px;">{ICON_CHECK}</div>
      <div>
        <div class="ink" style="font-size:36px; font-weight:900; letter-spacing:0.03em;">品質は<span class="gold">そのまま</span></div>
        <div class="muted" style="font-size:22px; font-weight:700; margin-top:4px;">これまで通り安心して使える</div>
      </div>
    </div>
    """)
    add("clay", 4, "legal", """
    <div class="legal-bar"><div class="legal-pill">※スマートメーター未設置時は一般送配電事業者による交換工事（原則無料）が必要です。</div></div>
    """)

    # Cut 05: Simulation + Inquiry CTA (Right half completely open x=1060..1824)
    add("clay", 5, "a", """
    <div class="card" style="position:absolute; left:1054px; top:126px; width:770px; padding:42px 46px 38px;">
      <div style="margin-bottom:18px;">
        <span class="tag pill-teal">まずはチェック！</span>
      </div>
      <div class="ink" style="font-size:54px; font-weight:900; line-height:1.25; letter-spacing:0.03em; margin-bottom:26px;">
        検針票で<br><span class="teal">無料料金シミュレーション</span>
      </div>
      <div style="display:flex; flex-direction:column; gap:14px;">
        <div style="display:flex; align-items:center; gap:16px; background:rgba(0,152,162,0.08); border-radius:16px; padding:16px 22px;">
          <span class="pill-teal" style="font-size:22px; font-weight:900; padding:6px 16px; border-radius:10px; letter-spacing:0.04em;">STEP 1</span>
          <span class="ink" style="font-size:28px; font-weight:800;">お手元に検針票を準備</span>
        </div>
        <div style="display:flex; align-items:center; gap:16px; background:rgba(100,166,64,0.10); border-radius:16px; padding:16px 22px;">
          <span class="pill-green" style="font-size:22px; font-weight:900; padding:6px 16px; border-radius:10px; letter-spacing:0.04em;">STEP 2</span>
          <span class="ink" style="font-size:28px; font-weight:800;">いくらおトクか無料で確認！</span>
        </div>
      </div>
    </div>
    """)
    add("clay", 5, "b", """
    <div style="position:absolute; left:1054px; top:706px; width:770px; background:#E3A700; color:#FFFFFF; border-radius:22px; padding:26px 36px; box-shadow:0 10px 26px rgba(180,126,0,0.28); text-align:center;">
      <div style="font-size:36px; font-weight:900; letter-spacing:0.05em;">まずはお気軽にお問い合わせください</div>
      <div style="font-size:22px; font-weight:700; opacity:0.95; margin-top:4px; letter-spacing:0.04em;">お電話・Webからカンタンにご相談いただけます</div>
    </div>
    """)
    add("clay", 5, "legal", """
    <div class="legal-bar"><div class="legal-pill">※ご契約内容・ご使用量により、従来の電気料金と異なる場合があります。</div></div>
    """)

    # Cut 06: Endcard (Right side x=760..1824 completely clean; horizontal official SVG logo + CTA aligned to exact 980px width)
    add("clay", 6, "a", f"""
    <div style="position:absolute; left:810px; top:220px; width:980px;">
      <div style="display:flex; justify-content:center; margin-bottom:26px;">
        <span class="tag pill-green" style="font-size:27px; padding:10px 30px;">基本料金0円・ワンプライス・使った分だけ</span>
      </div>
      <div class="card" style="padding:38px 44px; display:flex; align-items:center; justify-content:center;">
        <img src="{LOGO_DATA_URI}" style="width:880px; height:auto; display:block;">
      </div>
    </div>
    """)
    add("clay", 6, "b", f"""
    <div style="position:absolute; left:810px; top:606px; width:980px; display:flex; gap:24px;">
      <div class="card" style="flex:1; padding:24px 28px; display:flex; flex-direction:column; justify-content:center; align-items:center;">
        <div class="muted" style="font-size:21px; font-weight:800; letter-spacing:0.05em; margin-bottom:6px; display:flex; align-items:center; gap:8px;">
          {ICON_PHONE}<span>まずはお気軽にお電話ください</span>
        </div>
        <div class="teal num-hero" style="font-size:48px; letter-spacing:0.04em; line-height:1.1;">0265-53-0130</div>
      </div>
      <div class="card" style="flex:1; padding:24px 28px; display:flex; flex-direction:column; justify-content:center; align-items:center;">
        <div class="muted" style="font-size:21px; font-weight:800; letter-spacing:0.05em; margin-bottom:10px;">Webで無料料金シミュレーション</div>
        <div style="width:100%; display:flex; align-items:center; background:#FFFFFF; border:2.5px solid #0098A2; border-radius:999px; padding:6px 6px 6px 22px; justify-content:space-between;">
          <span class="ink" style="font-size:26px; font-weight:900; letter-spacing:0.03em;">飯田まちづくり電力</span>
          <span style="background:#0098A2; color:#FFFFFF; border-radius:999px; padding:8px 20px; font-size:22px; font-weight:800; display:inline-flex; align-items:center; gap:6px;">{ICON_SEARCH}検索</span>
        </div>
      </div>
    </div>
    """)

    # =========================================================
    # WATERCOLOR LAYERS (Tailored coordinates to match WC v2 framing!)
    # =========================================================
    # WC Cut 01: Mom & daughter left (x=220..920), green/red bars top-right (x=930..1620, y=130..330)
    # Safe area: Top-left small logo + Right middle-bottom (x=980..1824, y=380..860)
    add("wc", 1, "a", f"""
    <div class="logo-corner"><img src="{LOGO_DATA_URI}"></div>
    <div class="card" style="position:absolute; left:986px; top:404px; width:838px; padding:38px 44px;">
      <div style="margin-bottom:16px;">
        <span class="tag pill-teal" style="font-size:25px;">戸建て住宅の電気代</span>
      </div>
      <div class="ink" style="font-size:52px; font-weight:900; line-height:1.3; letter-spacing:0.03em; margin-bottom:16px;">
        毎月かかる<span class="gold">「基本料金」</span>、<br>見直しませんか？
      </div>
      <div class="muted" style="font-size:26px; font-weight:700; letter-spacing:0.04em;">
        飯田まちづくり電力なら、もっとシンプルにおトク。
      </div>
    </div>
    """)

    # WC Cut 02: Strict right safe area x=1248..1824 (width 576, right margin 96px, 0px overlap with girl's pigtail/hand)
    add("wc", 2, "a", """
    <div class="card" style="position:absolute; left:1248px; top:112px; width:576px; padding:32px 32px 28px;">
      <div style="display:flex; align-items:center; gap:10px; margin-bottom:14px;">
        <span class="tag pill-green" style="font-size:22px; padding:6px 18px;">メリット ①</span>
        <span class="muted" style="font-size:21px; font-weight:700;">シンプルプラン</span>
      </div>
      <div class="ink" style="display:flex; align-items:baseline; gap:8px; line-height:1.05; margin-bottom:12px;">
        <span style="font-size:44px; font-weight:900; letter-spacing:0.02em;">基本料金</span>
        <span class="green num-hero" style="font-size:94px; line-height:0.95;">0</span>
        <span class="green" style="font-size:44px; font-weight:900;">円！</span>
      </div>
      <div class="muted" style="font-size:22px; font-weight:700; letter-spacing:0.03em;">
        毎月の固定費ゼロでスッキリ。
      </div>
    </div>
    """)
    add("wc", 2, "b", """
    <div class="card-soft" style="position:absolute; left:1248px; top:456px; width:576px; padding:26px 28px 30px;">
      <div class="ink" style="font-size:21px; font-weight:800; letter-spacing:0.04em; margin-bottom:14px;">毎月の電気料金のしくみ</div>
      <div style="margin-bottom:14px;">
        <div class="muted" style="font-size:19px; font-weight:700; margin-bottom:6px;">一般的な電気料金</div>
        <div style="display:flex; height:52px; border-radius:12px; overflow:hidden; font-size:20px; font-weight:800;">
          <div style="width:36%; background:#B5ACA3; color:#FFFFFF; display:flex; align-items:center; justify-content:center;">基本料金</div>
          <div style="width:64%; background:#E5DFD7; color:#5A4E45; display:flex; align-items:center; justify-content:center;">使った分</div>
        </div>
      </div>
      <div>
        <div class="teal" style="font-size:20px; font-weight:900; margin-bottom:6px;">飯田まちづくり電力</div>
        <div style="display:flex; height:62px; border-radius:12px; overflow:hidden; font-size:20px; font-weight:900;">
          <div style="width:28%; background:#D99F14; color:#FFFFFF; display:flex; align-items:center; justify-content:center;">0円！</div>
          <div style="width:72%; background:#1E8F97; color:#FFFFFF; display:flex; align-items:center; justify-content:center; letter-spacing:0.02em;">使った分だけお支払い</div>
        </div>
      </div>
    </div>
    """)

    # WC Cut 03: Left mom/daughter (x=70..830), right-mid stairs & bulbs (x=850..1650, y=280..680)
    # Safe areas: Top-right (x=880..1824, y=68..255) & Bottom-right (x=880..1824, y=706..936)
    add("wc", 3, "a", """
    <div class="card" style="position:absolute; left:880px; top:68px; width:944px; padding:26px 40px; display:flex; align-items:center; justify-content:space-between;">
      <div>
        <div style="margin-bottom:8px;"><span class="tag pill-teal" style="font-size:23px; padding:6px 18px;">メリット ②</span></div>
        <div class="ink" style="font-size:52px; font-weight:900; letter-spacing:0.03em; line-height:1.15;">
          <span class="teal">ワンプライス</span>単価
        </div>
      </div>
      <div class="muted" style="font-size:26px; font-weight:800; line-height:1.45; text-align:right; letter-spacing:0.03em;">
        3段階アップなし！<br>ずっと変わらない1本単価
      </div>
    </div>
    """)
    add("wc", 3, "b", """
    <div class="card-soft" style="position:absolute; left:880px; top:716px; width:944px; padding:26px 40px; display:flex; align-items:center; justify-content:space-between;">
      <div>
        <div class="green" style="font-size:40px; font-weight:900; letter-spacing:0.03em; margin-bottom:6px;">使った分だけお支払い！</div>
        <div class="muted" style="font-size:24px; font-weight:700; letter-spacing:0.03em;">電気を多く使う季節も、計算しやすく安心です。</div>
      </div>
      <div style="background:#66A348; color:#FFFFFF; border-radius:16px; padding:14px 24px; font-size:24px; font-weight:900; letter-spacing:0.04em; white-space:nowrap;">
        ずっとフラット！
      </div>
    </div>
    """)
    add("wc", 3, "legal", """
    <div class="legal-bar"><div class="legal-pill">※契約容量により1kWh単価が異なります。燃料費調整額・電源調達調整費・再エネ賦課金が別途かかります。</div></div>
    """)

    # WC Cut 04: Strict right margin >=96px (x=1254..1824, width 570) and exact equal card heights (156px)
    add("wc", 4, "head", """
    <div style="position:absolute; left:1254px; top:96px; width:570px; display:flex; align-items:center; gap:12px;">
      <span class="tag pill-green" style="font-size:22px; padding:6px 16px;">メリット ③</span>
      <span class="ink" style="font-size:30px; font-weight:900; letter-spacing:0.03em;">切替かんたん・安心</span>
    </div>
    """)
    add("wc", 4, "c1", f"""
    <div class="card" style="position:absolute; left:1254px; top:176px; width:570px; height:156px; padding:0 28px; display:flex; align-items:center; gap:18px;">
      <div style="transform:scale(1.48); flex-shrink:0; margin:0 6px;">{ICON_CHECK}</div>
      <div>
        <div class="ink" style="font-size:34px; font-weight:900; letter-spacing:0.03em; line-height:1.15;">切替費用 <span class="green num-hero" style="font-size:40px;">0</span><span class="green">円</span></div>
        <div class="muted" style="font-size:20px; font-weight:700; margin-top:6px;">お申し込み手続きもカンタン</div>
      </div>
    </div>
    """)
    add("wc", 4, "c2", f"""
    <div class="card" style="position:absolute; left:1254px; top:376px; width:570px; height:156px; padding:0 28px; display:flex; align-items:center; gap:18px;">
      <div style="transform:scale(1.48); flex-shrink:0; margin:0 6px;">{ICON_CHECK}</div>
      <div>
        <div class="ink" style="font-size:34px; font-weight:900; letter-spacing:0.03em; line-height:1.15;"><span class="teal">原則 工事不要</span></div>
        <div class="muted" style="font-size:20px; font-weight:700; margin-top:6px;">そのままスムーズに切替完了</div>
      </div>
    </div>
    """)
    add("wc", 4, "c3", f"""
    <div class="card" style="position:absolute; left:1254px; top:576px; width:570px; height:156px; padding:0 28px; display:flex; align-items:center; gap:18px;">
      <div style="transform:scale(1.48); flex-shrink:0; margin:0 6px;">{ICON_CHECK}</div>
      <div>
        <div class="ink" style="font-size:34px; font-weight:900; letter-spacing:0.03em; line-height:1.15;">品質は<span class="gold">そのまま</span></div>
        <div class="muted" style="font-size:20px; font-weight:700; margin-top:6px;">これまで通り安心して使える</div>
      </div>
    </div>
    """)
    add("wc", 4, "legal", """
    <div class="legal-bar"><div class="legal-pill">※スマートメーター未設置時は一般送配電事業者による交換工事（原則無料）が必要です。</div></div>
    """)

    # WC Cut 05: Left-center family + phone + bill + check (x=220..1130) -> Right clean area x=1158..1824 (width 666)
    add("wc", 5, "a", """
    <div class="card" style="position:absolute; left:1158px; top:112px; width:666px; padding:36px 38px 34px;">
      <div style="margin-bottom:16px;">
        <span class="tag pill-teal" style="font-size:24px;">まずはチェック！</span>
      </div>
      <div class="ink" style="font-size:44px; font-weight:900; line-height:1.28; letter-spacing:0.02em; margin-bottom:24px;">
        検針票で<br><span class="teal">無料料金シミュレーション</span>
      </div>
      <div style="display:flex; flex-direction:column; gap:14px;">
        <div style="display:flex; align-items:center; gap:14px; background:rgba(30,143,151,0.08); border-radius:14px; padding:14px 18px;">
          <span class="pill-teal" style="font-size:20px; font-weight:900; padding:5px 14px; border-radius:9px;">STEP 1</span>
          <span class="ink" style="font-size:24px; font-weight:800;">お手元に検針票を準備</span>
        </div>
        <div style="display:flex; align-items:center; gap:14px; background:rgba(102,163,72,0.10); border-radius:14px; padding:14px 18px;">
          <span class="pill-green" style="font-size:20px; font-weight:900; padding:5px 14px; border-radius:9px;">STEP 2</span>
          <span class="ink" style="font-size:24px; font-weight:800;">いくらおトクか無料で確認！</span>
        </div>
      </div>
    </div>
    """)
    add("wc", 5, "b", """
    <div style="position:absolute; left:1158px; top:668px; width:666px; background:#D99F14; color:#FFFFFF; border-radius:20px; padding:24px 28px; box-shadow:0 8px 22px rgba(164,116,12,0.22); text-align:center;">
      <div style="font-size:31px; font-weight:900; letter-spacing:0.04em;">まずはお気軽にお問い合わせください</div>
      <div style="font-size:20px; font-weight:700; opacity:0.95; margin-top:4px;">お電話・Webからカンタンにご相談いただけます</div>
    </div>
    """)
    add("wc", 5, "legal", """
    <div class="legal-bar"><div class="legal-pill">※ご契約内容・ご使用量により、従来の電気料金と異なる場合があります。</div></div>
    """)

    # WC Cut 06: Endcard (Left family x=60..740 -> Right clean area x=810..1790, width 980)
    add("wc", 6, "a", f"""
    <div style="position:absolute; left:810px; top:220px; width:980px;">
      <div style="display:flex; justify-content:center; margin-bottom:26px;">
        <span class="tag pill-green" style="font-size:27px; padding:10px 30px;">基本料金0円・ワンプライス・使った分だけ</span>
      </div>
      <div class="card" style="padding:38px 44px; display:flex; align-items:center; justify-content:center;">
        <img src="{LOGO_DATA_URI}" style="width:880px; height:auto; display:block;">
      </div>
    </div>
    """)
    add("wc", 6, "b", f"""
    <div style="position:absolute; left:810px; top:606px; width:980px; display:flex; gap:24px;">
      <div class="card" style="flex:1; padding:24px 28px; display:flex; flex-direction:column; justify-content:center; align-items:center;">
        <div class="muted" style="font-size:21px; font-weight:800; letter-spacing:0.05em; margin-bottom:6px; display:flex; align-items:center; gap:8px;">
          {ICON_PHONE}<span>まずはお気軽にお電話ください</span>
        </div>
        <div class="teal num-hero" style="font-size:48px; letter-spacing:0.04em; line-height:1.1;">0265-53-0130</div>
      </div>
      <div class="card" style="flex:1; padding:24px 28px; display:flex; flex-direction:column; justify-content:center; align-items:center;">
        <div class="muted" style="font-size:21px; font-weight:800; letter-spacing:0.05em; margin-bottom:10px;">Webで無料料金シミュレーション</div>
        <div style="width:100%; display:flex; align-items:center; background:#FFFFFF; border:2.5px solid #1E8F97; border-radius:999px; padding:6px 6px 6px 22px; justify-content:space-between;">
          <span class="ink" style="font-size:26px; font-weight:900; letter-spacing:0.03em;">飯田まちづくり電力</span>
          <span style="background:#1E8F97; color:#FFFFFF; border-radius:999px; padding:8px 20px; font-size:22px; font-weight:800; display:inline-flex; align-items:center; gap:6px;">{ICON_SEARCH}検索</span>
        </div>
      </div>
    </div>
    """)

    return layers


def render_layer(spec: dict) -> Path:
    style, cut, lid, body = spec["style"], spec["cut"], spec["lid"], spec["body"]
    stem = f"{style}_cut{cut:02d}_{lid}"
    out_png = OVERLAY_DIR / f"{stem}.png"
    imgs = {}
    for tag, bg in (("black", "#000000"), ("white", "#ffffff")):
        html = (
            f"<!doctype html><html lang='ja'><head><meta charset='utf-8'>"
            f"<style>{BASE_CSS} html,body{{background:{bg};}}</style></head>"
            f"<body><div class='stage {style}'>{body}</div></body></html>"
        )
        hp = TMP_HTML / f"{stem}_{tag}.html"
        op = TMP_HTML / f"{stem}_{tag}.png"
        hp.write_text(html, encoding="utf-8")
        subprocess.run([
            CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
            f"--window-size={W},{H}", "--force-device-scale-factor=1",
            f"--screenshot={op}", hp.as_uri()
        ], check=True, capture_output=True)
        imgs[tag] = np.asarray(Image.open(op).convert("RGB"), dtype=np.float32)

    cb, cw = imgs["black"], imgs["white"]
    alpha = np.clip(1.0 - np.mean(cw - cb, axis=2) / 255.0, 0.0, 1.0)
    rgb = np.zeros_like(cb)
    mask = alpha > 1e-4
    rgb[mask] = np.clip(cb[mask] / alpha[mask, None], 0.0, 255.0)
    rgba = np.dstack([rgb, alpha * 255.0]).round().astype(np.uint8)
    Image.fromarray(rgba, "RGBA").save(out_png)
    print(f"Rendered: {out_png.name}")
    return out_png


def extract_mid_frame(video_path: str, out_png: Path, sec: float = 2.5) -> Path:
    subprocess.run([
        "ffmpeg", "-y", "-ss", f"{sec:.2f}", "-i", video_path,
        "-vf", "scale=1920:1080:flags=lanczos",
        "-frames:v", "1", "-q:v", "2", str(out_png)
    ], check=True, capture_output=True)
    return out_png


def build_layout_preview(style: str, frames_map: dict, cut6_raw: str, specs: list[dict]) -> Path:
    c6_bg = PREVIEW_DIR / f"{style}_cut06_raw_mid.png"
    extract_mid_frame(cut6_raw, c6_bg, 2.5)

    tw, th = 960, 540
    pad, lh, header = 16, 30, 52
    cols, rows = 2, 3
    board = Image.new("RGB", (pad + (tw + pad) * cols, header + pad + (lh + th + pad) * rows), (30, 33, 38))
    draw = ImageDraw.Draw(board)
    draw.text((pad, 16), f"LAYOUT MOCK AUDIT - {style.upper()} (All layers composited over real mid-cut frames)", fill=(242, 242, 242))

    for cut in range(1, 7):
        bg_path = c6_bg if cut == 6 else Path(frames_map[cut])
        base = Image.open(bg_path).convert("RGBA").resize((W, H), Image.Resampling.LANCZOS)
        for sp in specs:
            if sp["style"] == style and sp["cut"] == cut:
                ov = Image.open(OVERLAY_DIR / f"{style}_cut{cut:02d}_{sp['lid']}.png").convert("RGBA")
                base.alpha_composite(ov)
        comp_path = PREVIEW_DIR / f"{style}_cut{cut:02d}_mock.png"
        base.convert("RGB").save(comp_path)

        r, c = divmod(cut - 1, cols)
        x0 = pad + c * (tw + pad)
        y0 = header + pad + r * (lh + th + pad)
        draw.text((x0 + 4, y0 + 5), f"Cut {cut:02d} - {style.upper()} (Full Layers)", fill=(230, 235, 240))
        board.paste(base.convert("RGB").resize((tw, th), Image.Resampling.LANCZOS), (x0, y0 + lh))

    out_board = PREVIEW_DIR / f"layout_mock_board_{style}.png"
    board.save(out_board)
    print(f"Saved preview board: {out_board}")
    return out_board


def main():
    specs = build_specs()
    with ThreadPoolExecutor(max_workers=4) as ex:
        list(ex.map(render_layer, specs))
    build_layout_preview("clay", CLAY_FRAMES, CLAY_CUT6_RAW, specs)
    build_layout_preview("wc", WC_FRAMES, WC_CUT6_RAW, specs)


if __name__ == "__main__":
    main()
