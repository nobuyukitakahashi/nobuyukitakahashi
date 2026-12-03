# -*- coding: utf-8 -*-
"""
木下建設株式会社 愛名会「2027企業案内」企業情報サイト
ページ構築イメージPDF 生成スクリプト（HTMLビルド＋Chrome Headless PDF出力）
"""
import base64
import os
import subprocess
import sys

WORKSPACE = r"g:\マイドライブ\git\nobuyukitakahashi"
IMG_DIR = os.path.join(
    WORKSPACE,
    "04_Delivery_Dept",
    "outputs",
    "photoshop",
    "2026-11-11_kinoshita_aimeikai_2027_images",
)
SCRATCH_DIR = r"C:\Users\nobuy\.gemini\antigravity\brain\329c3d37-753c-40b4-bfc2-1f80f47e136d\scratch"
DRAFT_HTML = os.path.join(
    WORKSPACE,
    "02_Creative_Dept",
    "writing",
    "drafts",
    "kinoshita_aimeikai_2027_page_image.html",
)
OUT_PDF = os.path.join(
    WORKSPACE,
    "04_Delivery_Dept",
    "outputs",
    "writing",
    "2026-11-11_kinoshita_aimeikai_2027",
    "kinoshita_2027_aimeikai_page_image.pdf",
)
CHROME_EXE = r"C:\Program Files\Google\Chrome\Application\chrome.exe"


def to_data_uri(path: str, mime: str) -> str:
    with open(path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def build_html() -> str:
    photos = [
        to_data_uri(os.path.join(IMG_DIR, f"kinoshita_photo0{i}.jpg"), "image/jpeg")
        for i in range(1, 7)
    ]
    voices = [
        {
            "img": to_data_uri(os.path.join(IMG_DIR, "voice01_hk.jpg"), "image/jpeg"),
            "title": "優しい先輩が多く、1年目から安心して現場を学べる環境です!",
            "dept": "名古屋支店 建築工事部(2025年入社)",
            "name": "H.K さん(先輩社員)",
            "body": "名古屋支店で高層マンションの建築施工管理を担当しています。入社前は「現場監督は厳しそう」という不安もありましたが、木下建設はとにかく優しい先輩が多く、分からないこともその場ですぐに聞ける温かい職場です。入社1〜2年目は先輩のもとで工程管理や写真記録、資材手配を一つずつ学べるので、無理なくステップアップできています。名古屋市内の現場で働きたい方にぴったりの環境です!(※掲載イラストはイメージです)",
        },
        {
            "img": to_data_uri(os.path.join(IMG_DIR, "voice02_rk.jpg"), "image/jpeg"),
            "title": "ここより良い職場はない!地図と街に残り続ける仕事を一緒にしましょう",
            "dept": "名古屋支店 建築工事部(2025年入社)",
            "name": "R.K さん(先輩社員)",
            "body": "自分が関わった15階建ての高層マンションが少しずつ立ち上がり、足場が外れて名古屋の空に姿を現したときの達成感は言葉にできません。タブレットやPCを使った図面・記録管理などデジタル化も進んでおり、若手の残業は月平均11時間とプライベートも充実しています。奨学金返還支援(月2.5万円以内)や資格取得費用の全額負担などサポートも手厚く、「ここより良い職場はない!」と胸を張って言えます。(※掲載イラストはイメージです)",
        },
        {
            "img": to_data_uri(os.path.join(IMG_DIR, "voice03_sk.jpg"), "image/jpeg"),
            "title": "チームで協力する明るい職場!資格を取得して頼られる土木技術者へ",
            "dept": "安曇野支店 工事係(土木施工管理)",
            "name": "S.K さん(先輩社員)",
            "body": "道路や橋梁、河川など地域のインフラを守る土木の仕事に携わっています。毎日明るくにぎやかで、チームで協力しながら仕事を進める社風なので、新しい方でもすぐに馴染めると思います。また、ドローン測量や3D点群データの活用などICT施工が進んでおり、性別を問わず活躍できるフィールドが広がっています。会社の資格支援制度を活かして施工管理技士の資格を取得し、頼られる先輩になることが目標です!(※掲載イラストはイメージです)",
        },
        {
            "img": to_data_uri(os.path.join(IMG_DIR, "voice04_ak.jpg"), "image/jpeg"),
            "title": "子育てと仕事を両立!ライフステージが変わっても長く安心して働けます",
            "dept": "建築事業本部",
            "name": "A.K さん(先輩社員)",
            "body": "現在、子育て真っ最中で働いています。アットホームでみんな優しく、妊娠中の体調不良や子どもの急な体調変化によるお休みにも周囲の理解が深く、本当に働きやすい職場です。産休・育休制度はもちろん、「社員の子育て応援宣言」や「健康経営優良法人2026」の認定通り、学校行事や長期休暇でも有給休暇が取りやすい雰囲気があります。男女問わず、将来を見据えて長くキャリアを築ける会社です。(※掲載イラストはイメージです)",
        },
        {
            "img": to_data_uri(os.path.join(IMG_DIR, "voice05_kono.jpg"), "image/jpeg"),
            "title": "愛工大出身の先輩も活躍中!5/30企業研究会・名古屋支店見学でお会いしましょう",
            "dept": "総務本部 総務部(採用担当)",
            "name": "向野 浩幸(こうの ひろゆき)",
            "body": "愛知工業大学(建築学科・社会基盤学科)および愛工大名電高のみなさん、こんにちは!創業113年を迎えた木下建設には、現在2名の愛工大OBも在籍し、名古屋都心の高層マンション建築や地域の大規模インフラ土木で活躍しています。初任給28.9万円(名古屋支店・R9.4基準)や賞与年3回、月2.5万円の奨学金返還支援など、「人が資本」の待遇を整えてお待ちしています。令和8年5月30日(土)午前の部の「愛名会 企業研究会」への参加はもちろん、名古屋支店(昭和区阿由知通1-12-3／TEL: 052-741-6220)での会社説明会・現場見学会も随時開催していますので、ぜひお気軽にお問い合わせください!",
        },
    ]

    live_pc_shot = to_data_uri(
        os.path.join(SCRATCH_DIR, "live_aimeikai_101592_pc.png"), "image/png"
    )

    voices_html = ""
    for idx, v in enumerate(voices, 1):
        voices_html += f"""
        <div class="voice-card">
          <div class="voice-img-wrap">
            <img src="{v['img']}" alt="{v['name']}">
          </div>
          <div class="voice-content">
            <div class="voice-title"><span class="voice-num">0{idx}</span>{v['title']}</div>
            <div class="voice-meta">{v['dept']} ／ <strong>{v['name']}</strong></div>
            <div class="voice-body">{v['body']}</div>
          </div>
        </div>
        """

    photos_html = ""
    photo_captions = [
        "01: kinoshita_photo01.jpg",
        "02: kinoshita_photo02.jpg",
        "03: kinoshita_photo03.jpg",
        "04: kinoshita_photo04.jpg",
        "05: kinoshita_photo05.jpg",
        "06: kinoshita_photo06.jpg",
    ]
    for p_uri, cap in zip(photos, photo_captions):
        photos_html += f"""
        <div class="photo-item">
          <img src="{p_uri}" alt="{cap}">
          <div class="photo-cap">{cap}</div>
        </div>
        """

    html = f"""<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="UTF-8">
<title>木下建設株式会社｜愛名会「2027企業案内」企業情報サイト ページ構築イメージ</title>
<style>
  @page {{
    size: A4 portrait;
    margin: 0;
  }}
  * {{
    box-sizing: border-box;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }}
  html, body {{
    margin: 0;
    padding: 0;
    background: #eef0f5;
    font-family: "BIZ UDPGothic", "Meiryo", "Yu Gothic", "Hiragino Kaku Gothic ProN", sans-serif;
    color: #222222;
    line-height: 1.5;
  }}
  .sheet {{
    width: 210mm;
    height: 297mm;
    background: #ffffff;
    margin: 0 auto;
    padding: 10mm 11mm 9mm 11mm;
    position: relative;
    overflow: hidden;
    page-break-after: always;
    break-after: page;
    display: flex;
    flex-direction: column;
  }}
  .sheet:last-child {{
    page-break-after: auto;
    break-after: auto;
  }}

  /* 上部ドキュメント管理バー */
  .doc-bar {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    border-bottom: 2px solid #593b7b;
    padding-bottom: 5px;
    margin-bottom: 7px;
  }}
  .doc-bar-left {{
    display: flex;
    align-items: center;
    gap: 8px;
  }}
  .doc-badge {{
    background: #593b7b;
    color: #fff;
    font-size: 8pt;
    font-weight: 700;
    padding: 2px 7px;
    border-radius: 3px;
    letter-spacing: 0.04em;
    white-space: nowrap;
  }}
  .doc-title {{
    font-size: 9.5pt;
    font-weight: 700;
    color: #2c1e3e;
    white-space: nowrap;
  }}
  .doc-meta {{
    font-size: 7.5pt;
    color: #666;
    text-align: right;
    white-space: nowrap;
  }}

  /* ブラウザ風フレーム */
  .browser-frame {{
    border: 1px solid #cfd4e0;
    border-radius: 6px;
    overflow: hidden;
    background: #fff;
    flex: 1;
    display: flex;
    flex-direction: column;
  }}
  .browser-chrome {{
    background: #f1f3f7;
    border-bottom: 1px solid #d9dde8;
    padding: 4px 10px;
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 7.5pt;
    color: #555;
  }}
  .dots {{
    display: flex;
    gap: 4px;
  }}
  .dot {{
    width: 7px;
    height: 7px;
    border-radius: 50%;
    display: inline-block;
  }}
  .dot.r {{ background: #ff5f56; }}
  .dot.y {{ background: #ffbd2e; }}
  .dot.g {{ background: #27c93f; }}
  .url-bar {{
    background: #ffffff;
    border: 1px solid #dcdde4;
    border-radius: 10px;
    padding: 1.5px 10px;
    flex: 1;
    font-family: Consolas, monospace;
    font-size: 7.5pt;
    color: #3a3f4b;
  }}
  .live-pill {{
    background: #e9f7ef;
    color: #157347;
    border: 1px solid #a3cfbb;
    font-size: 7pt;
    font-weight: 700;
    padding: 1px 6px;
    border-radius: 10px;
  }}

  /* 愛名会サイト ヘッダー再現 */
  .site-header {{
    background: linear-gradient(90deg, #ffffff 0%, #f8f5fb 100%);
    border-bottom: 1px solid #e4dfec;
    padding: 7px 14px;
    display: flex;
    justify-content: space-between;
    align-items: center;
  }}
  .site-brand-sub {{
    font-size: 6.2pt;
    color: #593b7b;
    font-weight: 700;
    letter-spacing: 0.04em;
  }}
  .site-brand-main {{
    font-size: 11.5pt;
    font-weight: 800;
    color: #593b7b;
    letter-spacing: 0.08em;
    font-style: italic;
  }}
  .site-nav {{
    display: flex;
    align-items: center;
    gap: 12px;
    font-size: 7.5pt;
    color: #333;
    font-weight: 700;
  }}
  .site-search-btn {{
    background: #593b7b;
    color: #fff;
    padding: 3px 10px;
    border-radius: 14px;
    font-size: 7.5pt;
  }}

  .site-body {{
    padding: 10px 14px 10px 14px;
    flex: 1;
    background: #faf9fc;
  }}
  .page-h2 {{
    text-align: center;
    font-size: 13pt;
    font-weight: 700;
    color: #593b7b;
    margin: 0 0 8px 0;
    letter-spacing: 0.1em;
  }}
  .main-card {{
    background: #ffffff;
    border: 1px solid #e5e0ec;
    padding: 11px 14px;
    border-radius: 3px;
  }}

  /* 会社名ヘッダー */
  .comp-head {{
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    border-bottom: 1px solid #ece8f2;
    padding-bottom: 6px;
    margin-bottom: 8px;
  }}
  .comp-industry {{
    font-size: 7.5pt;
    color: #555;
    font-weight: 700;
  }}
  .comp-name {{
    font-size: 14.5pt;
    font-weight: 800;
    color: #111;
    margin: 1px 0;
    letter-spacing: 0.03em;
  }}
  .comp-kana {{
    font-size: 7.5pt;
    color: #666;
    font-weight: 700;
  }}
  .recruit-flag-box {{
    text-align: right;
  }}
  .recruit-flag {{
    display: inline-block;
    border: 1.5px dashed #e64687;
    color: #e64687;
    font-size: 8pt;
    font-weight: 700;
    padding: 2px 10px;
    border-radius: 20px;
    background: #fff5f9;
  }}
  .recruit-flag-note {{
    font-size: 6.2pt;
    color: #888;
    margin-top: 2px;
  }}

  /* ラベル行 */
  .label-grid {{
    display: flex;
    flex-direction: column;
    gap: 4px;
    margin-bottom: 8px;
  }}
  .label-row {{
    display: flex;
    align-items: stretch;
    font-size: 7.8pt;
  }}
  .label-key {{
    width: 96px;
    min-width: 96px;
    background: #593b7b;
    color: #fff;
    font-weight: 700;
    text-align: center;
    padding: 3px 6px;
    display: flex;
    align-items: center;
    justify-content: center;
    border-radius: 2px;
    margin-right: 8px;
  }}
  .label-val {{
    flex: 1;
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 6px;
    color: #222;
    padding: 2px 0;
  }}
  .pink-accent {{
    color: #e54585;
    font-weight: 700;
  }}
  .chip {{
    display: inline-flex;
    align-items: center;
    gap: 4px;
    font-size: 7.5pt;
    color: #333;
    margin-right: 6px;
  }}
  .chip-dot {{
    width: 9px;
    height: 9px;
    border-radius: 50%;
    background: #593b7b;
    display: inline-block;
  }}

  /* キャッチコピー・PR */
  .catch-box {{
    margin: 7px 0 8px 0;
    padding: 6px 10px;
    background: #f9f7fc;
    border-left: 3.5px solid #593b7b;
  }}
  .catch-title {{
    font-size: 10.5pt;
    font-weight: 800;
    color: #222;
    margin-bottom: 3px;
  }}
  .catch-text {{
    font-size: 7.6pt;
    color: #333;
    line-height: 1.5;
    margin: 0;
  }}

  /* 愛名会セクション見出し（紫帯） */
  .sec-bar {{
    background: #593b7b;
    color: #ffffff;
    font-size: 8.5pt;
    font-weight: 700;
    text-align: center;
    padding: 3.5px 10px;
    margin: 8px 0 6px 0;
    letter-spacing: 0.08em;
    position: relative;
  }}
  .sec-tag {{
    position: absolute;
    right: 8px;
    top: 50%;
    transform: translateY(-50%);
    background: #e64687;
    color: #fff;
    font-size: 6.2pt;
    padding: 1px 5px;
    border-radius: 2px;
    letter-spacing: 0;
  }}

  /* 新着情報テーブル */
  .news-table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 7.5pt;
    margin-bottom: 6px;
  }}
  .news-table tr {{
    border-bottom: 1px solid #ece8f2;
  }}
  .news-table th {{
    width: 68px;
    text-align: left;
    padding: 4px 4px;
    color: #333;
    font-weight: 700;
    vertical-align: top;
  }}
  .news-table td {{
    padding: 4px 4px;
    color: #d63384;
    text-decoration: underline;
    font-weight: 700;
    line-height: 1.4;
  }}
  .pdf-badge {{
    display: inline-block;
    background: #c4161c;
    color: #fff;
    font-size: 6pt;
    font-weight: 700;
    padding: 0.5px 4px;
    border-radius: 2px;
    text-decoration: none;
    margin-left: 4px;
    vertical-align: middle;
  }}

  /* イメージ写真 3×2 グリッド */
  .photo-grid {{
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 7px;
    margin-top: 4px;
  }}
  .photo-item {{
    border: 1px solid #ddd;
    border-radius: 3px;
    overflow: hidden;
    background: #fff;
  }}
  .photo-item img {{
    width: 100%;
    aspect-ratio: 16 / 10;
    object-fit: cover;
    display: block;
  }}
  .photo-cap {{
    font-size: 6.2pt;
    color: #666;
    background: #f5f5f8;
    padding: 2px 5px;
    text-align: center;
    font-family: Consolas, monospace;
    border-top: 1px solid #e6e6ec;
  }}

  /* 先輩社員・採用担当者の声（P.2） */
  .voices-list {{
    display: flex;
    flex-direction: column;
    gap: 12px;
    margin-top: 8px;
  }}
  .voice-card {{
    display: flex;
    gap: 12px;
    border: 1px solid #e2dce9;
    border-radius: 4px;
    padding: 10px 11px;
    background: #ffffff;
    align-items: flex-start;
  }}
  .voice-img-wrap {{
    width: 98px;
    min-width: 98px;
    height: 98px;
    border: 1px solid #e0e0e0;
    border-radius: 3px;
    overflow: hidden;
    background: #fff;
  }}
  .voice-img-wrap img {{
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
  }}
  .voice-content {{
    flex: 1;
  }}
  .voice-title {{
    font-size: 9.2pt;
    font-weight: 700;
    color: #593b7b;
    margin-bottom: 3px;
    line-height: 1.32;
  }}
  .voice-num {{
    display: inline-block;
    background: #593b7b;
    color: #fff;
    font-size: 7pt;
    padding: 0 5px;
    border-radius: 2px;
    margin-right: 5px;
    vertical-align: 1px;
  }}
  .voice-meta {{
    font-size: 7.7pt;
    color: #555;
    margin-bottom: 4px;
    border-bottom: 1px dotted #ddd;
    padding-bottom: 3px;
  }}
  .voice-body {{
    font-size: 7.55pt;
    color: #2b2b2b;
    line-height: 1.48;
    text-align: justify;
  }}

  /* P.3 企業概要・勤務条件グリッド */
  .info-grid {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 5px 8px;
    margin-bottom: 6px;
  }}
  .info-cell {{
    border: 1px solid #e6e2ee;
    border-radius: 2px;
    overflow: hidden;
  }}
  .info-cell.full {{
    grid-column: 1 / -1;
  }}
  .info-th {{
    background: #f0edf6;
    color: #4a3366;
    font-size: 7pt;
    font-weight: 700;
    padding: 2.5px 7px;
    text-align: center;
    border-bottom: 1px solid #e6e2ee;
  }}
  .info-td {{
    background: #fff;
    font-size: 7.4pt;
    color: #222;
    padding: 4px 8px;
    line-height: 1.42;
  }}

  .fukidashi {{
    display: inline-block;
    border: 1.5px solid #593b7b;
    color: #593b7b;
    font-size: 7.5pt;
    font-weight: 700;
    padding: 2px 10px;
    border-radius: 14px;
    margin: 5px 0 5px 0;
    background: #fff;
  }}
  .school-grid {{
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 7px;
  }}
  .school-box {{
    border: 1px solid #d9d1e4;
    border-radius: 3px;
    overflow: hidden;
  }}
  .school-head {{
    background: #593b7b;
    color: #fff;
    font-size: 7.3pt;
    font-weight: 700;
    text-align: center;
    padding: 3px 5px;
  }}
  .school-body {{
    padding: 6px 8px;
    font-size: 7.2pt;
    background: #fff;
    line-height: 1.45;
  }}

  /* 愛名会フッター再現 */
  .site-footer {{
    margin-top: 8px;
    background: linear-gradient(90deg, #b8e2e6 0%, #c8b6df 50%, #e5b7d2 100%);
    padding: 8px 12px;
    text-align: center;
    color: #fff;
    border-radius: 3px;
  }}
  .site-footer-sub {{
    font-size: 6.5pt;
    opacity: 0.95;
  }}
  .site-footer-main {{
    font-size: 10pt;
    font-weight: 800;
    letter-spacing: 0.08em;
    margin: 1px 0;
  }}
  .site-footer-info {{
    font-size: 6.3pt;
    opacity: 0.92;
  }}

  /* P.4 全体俯瞰 ＆ 仕様サマリー */
  .p4-grid {{
    display: grid;
    grid-template-columns: 74mm 1fr;
    gap: 9px;
    flex: 1;
    min-height: 0;
  }}
  .fullview-panel {{
    border: 1px solid #cfd4e0;
    border-radius: 5px;
    background: #f8f9fc;
    padding: 6px;
    display: flex;
    flex-direction: column;
    align-items: center;
    overflow: hidden;
  }}
  .fullview-title {{
    font-size: 7.5pt;
    font-weight: 700;
    color: #593b7b;
    margin-bottom: 4px;
    text-align: center;
  }}
  .fullview-img-box {{
    flex: 1;
    width: 100%;
    display: flex;
    justify-content: center;
    align-items: flex-start;
    overflow: hidden;
    background: #fff;
    border: 1px solid #d5d9e4;
    padding: 3px;
  }}
  .fullview-img-box img {{
    height: 100%;
    width: auto;
    max-width: 100%;
    object-fit: contain;
    display: block;
  }}

  .spec-col {{
    display: flex;
    flex-direction: column;
    gap: 7px;
  }}
  .spec-card {{
    border: 1px solid #ddd6e8;
    border-radius: 4px;
    overflow: hidden;
    background: #fff;
  }}
  .spec-head {{
    background: #593b7b;
    color: #fff;
    font-size: 8pt;
    font-weight: 700;
    padding: 4px 8px;
  }}
  .spec-body {{
    padding: 6px 8px;
    font-size: 7.2pt;
    line-height: 1.45;
  }}
  .spec-table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 6.6pt;
  }}
  .spec-table th {{
    background: #f2eef8;
    color: #3d2757;
    padding: 3px 4px;
    border: 1px solid #dfd8ea;
    text-align: left;
    white-space: nowrap;
  }}
  .spec-table td {{
    padding: 2.8px 4px;
    border: 1px solid #e7e2ef;
  }}
  .spec-table td:first-child,
  .spec-table td:nth-child(3),
  .spec-table td:last-child {{
    white-space: nowrap;
  }}
  .pass-tag {{
    display: inline-block;
    background: #e6f4ea;
    color: #137333;
    font-weight: 700;
    padding: 0 4px;
    border-radius: 2px;
    font-size: 6.4pt;
  }}
  .note-box {{
    background: #fff8f0;
    border: 1px solid #f0d4b2;
    border-radius: 4px;
    padding: 6px 8px;
    font-size: 6.8pt;
    color: #5c4020;
    line-height: 1.45;
  }}

  /* ページフッター */
  .page-foot {{
    display: flex;
    justify-content: space-between;
    font-size: 6.8pt;
    color: #777;
    margin-top: 5px;
    padding-top: 3px;
    border-top: 1px solid #e4e4ec;
  }}
</style>
</head>
<body>

<!-- ===================== PAGE 1 ===================== -->
<section class="sheet">
  <div class="doc-bar">
    <div class="doc-bar-left">
      <span class="doc-badge">ページ構築イメージ 1/4</span>
      <span class="doc-title">木下建設株式会社｜愛名会「2027企業案内」企業情報サイト</span>
    </div>
    <div class="doc-meta">会員番号：101592 ／ 構成確認・アーカイブ資料</div>
  </div>

  <div class="browser-frame">
    <div class="browser-chrome">
      <span class="dots"><span class="dot r"></span><span class="dot y"></span><span class="dot g"></span></span>
      <span class="url-bar">https://aimeikai.net/detail/101592</span>
      <span class="live-pill">本番公開・反映済</span>
    </div>

    <div class="site-header">
      <div>
        <div class="site-brand-sub">法人会員皆様と、学生・生徒との未来をつなぐ</div>
        <div class="site-brand-main">COMPANY PROFILE</div>
      </div>
      <div class="site-nav">
        <span>トップページ</span>
        <span>愛名会ってどんな組織？</span>
        <span>学校案内</span>
        <span class="site-search-btn">企業検索</span>
      </div>
    </div>

    <div class="site-body">
      <h2 class="page-h2">企業情報</h2>
      <div class="main-card">
        <div class="comp-head">
          <div>
            <div class="comp-industry">建設業：総合（土木・建築）</div>
            <div class="comp-name">木下建設株式会社</div>
            <div class="comp-kana">キノシタケンセツ</div>
          </div>
          <div class="recruit-flag-box">
            <span class="recruit-flag">求人中（※3/1自動点灯）</span>
            <div class="recruit-flag-note">5/1以降「継続求人中」へ自動切替</div>
          </div>
        </div>

        <div class="label-grid">
          <div class="label-row">
            <div class="label-key">会員番号</div>
            <div class="label-val">101592</div>
          </div>
          <div class="label-row">
            <div class="label-key">愛名会企業研究会</div>
            <div class="label-val pink-accent">令和8年5月30日（土）午前の部に参加します</div>
          </div>
          <div class="label-row">
            <div class="label-key">求める人材</div>
            <div class="label-val">人と協力し、学ぶ姿勢を大切にしながら、地域に残るものづくりに挑戦したい人。</div>
          </div>
          <div class="label-row">
            <div class="label-key">採用職種</div>
            <div class="label-val"><span class="chip"><span class="chip-dot"></span>施工管理職</span></div>
          </div>
          <div class="label-row">
            <div class="label-key">PRポイント</div>
            <div class="label-val">
              <span class="chip"><span class="chip-dot"></span>創業50年以上</span>
              <span class="chip"><span class="chip-dot"></span>地域密着企業</span>
              <span class="chip"><span class="chip-dot"></span>資格取得支援</span>
              <span class="chip"><span class="chip-dot"></span>IS受入</span>
            </div>
          </div>
        </div>

        <div class="catch-box">
          <div class="catch-title">創業113年の信頼と最新技術で、未来を築く。</div>
          <p class="catch-text">創業113年、地域に根差した総合建設会社として、道路・橋梁・学校・病院・商業施設など、多くの社会インフラを築いてきました。近年はICT施工やデジタル技術を積極的に導入し、生産性向上と働きやすい職場づくりを推進しています。人々の暮らしを支え、地図に残る仕事に携わりながら、自分自身も大きく成長できる会社です。</p>
        </div>

        <div class="sec-bar">新着情報<span class="sec-tag">更新枠① PDF×2</span></div>
        <table class="news-table">
          <tr>
            <th>2026.11.11</th>
            <td>【愛工大(建築・社会基盤)・名電高生対象】名古屋支店勤務×初任給28.9万円×賞与年3回!会社説明会・現場見学会&amp;5/30企業研究会のご案内(1Pサマリー)<span class="pdf-badge">PDF 1.73MB</span></td>
          </tr>
          <tr>
            <th>2026.11.11</th>
            <td>【2027新卒採用ピッチブック(全28P)】あなたの図面が建つ街、未来をつなぐ道。― 名古屋高層マンション実績29件&amp;大規模インフラ土木・働き方ガイド<span class="pdf-badge">PDF 4.00MB</span></td>
          </tr>
        </table>

        <div class="sec-bar">イメージ写真<span class="sec-tag">更新枠② JPEG×6</span></div>
        <div class="photo-grid">
          {photos_html}
        </div>
      </div>
    </div>
  </div>

  <div class="page-foot">
    <span>学校法人名古屋電気学園 愛名会「2027企業案内」企業情報サイト（木下建設株式会社）</span>
    <span>Page 1 / 4</span>
  </div>
</section>

<!-- ===================== PAGE 2 ===================== -->
<section class="sheet">
  <div class="doc-bar">
    <div class="doc-bar-left">
      <span class="doc-badge">ページ構築イメージ 2/4</span>
      <span class="doc-title">先輩社員・採用担当者の声（全5枠 掲載イメージ）</span>
    </div>
    <div class="doc-meta">https://aimeikai.net/detail/101592（中盤セクション）</div>
  </div>

  <div class="browser-frame">
    <div class="browser-chrome">
      <span class="dots"><span class="dot r"></span><span class="dot y"></span><span class="dot g"></span></span>
      <span class="url-bar">https://aimeikai.net/detail/101592</span>
      <span class="live-pill">全5枠 掲載済</span>
    </div>

    <div class="site-body">
      <div class="main-card" style="height: 100%; display: flex; flex-direction: column;">
        <div class="sec-bar" style="margin-top: 0;">先輩社員・採用担当者の声<span class="sec-tag">更新枠③ 顔写真JPG×5＋本文</span></div>
        <div class="voices-list">
          {voices_html}
        </div>
      </div>
    </div>
  </div>

  <div class="page-foot">
    <span>学校法人名古屋電気学園 愛名会「2027企業案内」企業情報サイト（木下建設株式会社）</span>
    <span>Page 2 / 4</span>
  </div>
</section>

<!-- ===================== PAGE 3 ===================== -->
<section class="sheet">
  <div class="doc-bar">
    <div class="doc-bar-left">
      <span class="doc-badge">ページ構築イメージ 3/4</span>
      <span class="doc-title">企業概要・勤務条件・OB/OG・求人対象学部</span>
    </div>
    <div class="doc-meta">会員番号：101592（後半セクション）</div>
  </div>

  <div class="browser-frame">
    <div class="browser-chrome">
      <span class="dots"><span class="dot r"></span><span class="dot y"></span><span class="dot g"></span></span>
      <span class="url-bar">https://aimeikai.net/detail/101592</span>
      <span class="live-pill">事務局登録データ連動</span>
    </div>

    <div class="site-body">
      <div class="main-card">
        <div class="sec-bar" style="margin-top: 0;">企業概要</div>
        <div class="info-grid">
          <div class="info-cell"><div class="info-th">本社所在地</div><div class="info-td">長野県飯田市松尾町1-22</div></div>
          <div class="info-cell"><div class="info-th">HPアドレス</div><div class="info-td" style="color:#593b7b; text-decoration:underline;">https://www.kinoshitakensetsu.jp/</div></div>
          <div class="info-cell"><div class="info-th">TEL</div><div class="info-td">0265-22-2780</div></div>
          <div class="info-cell"><div class="info-th">FAX</div><div class="info-td">0265-23-8899</div></div>
          <div class="info-cell"><div class="info-th">代表者名 / 役職</div><div class="info-td">木下勝貴 / 代表取締役社長</div></div>
          <div class="info-cell"><div class="info-th">設立年</div><div class="info-td">1949年（創業：1913年）</div></div>
          <div class="info-cell"><div class="info-th">資本金</div><div class="info-td">7,500万円（2026年5月末現在）</div></div>
          <div class="info-cell"><div class="info-th">売上高</div><div class="info-td">82億5,998万円（2026年5月期）</div></div>
          <div class="info-cell"><div class="info-th">事業所名・営業所名</div><div class="info-td">名古屋支店(建築)　安曇野支店(土木・建築)　甲信支店(土木・建築)</div></div>
          <div class="info-cell"><div class="info-th">勤務地</div><div class="info-td">名古屋支店 / 愛知県名古屋市昭和区阿由知通1丁目12番地3 / TEL：052-741-6220</div></div>
          <div class="info-cell"><div class="info-th">全従業員数</div><div class="info-td">131名(2026年6月時点) うち男性115名 / 女性16名</div></div>
          <div class="info-cell"><div class="info-th">事業内容</div><div class="info-td">総合建設業</div></div>
        </div>

        <div class="sec-bar">勤務条件</div>
        <div class="info-grid">
          <div class="info-cell"><div class="info-th">昇給</div><div class="info-td">年1回</div></div>
          <div class="info-cell"><div class="info-th">賞与</div><div class="info-td"><strong>年3回（令和7年度実績）</strong></div></div>
          <div class="info-cell"><div class="info-th">休日・休暇</div><div class="info-td">週休2日制・有給休暇・特別休暇</div></div>
          <div class="info-cell"><div class="info-th">年間休日</div><div class="info-td">122日（令和8年度）※令和7年度実績 123日</div></div>
          <div class="info-cell full"><div class="info-th">福利厚生</div><div class="info-td">長野県奨学金代理返還法人取得済、インフルエンザワクチン(同居家族含む)・健康診断・資格取得補助、交通費全額支給、退職金制度、社員研修制度、各種社会保険完備、確定拠出年金制度、パソコン・作業着等貸与、産前産後休暇・育児休業制度、慶弔制度</div></div>
        </div>

        <div class="sec-bar">OB・OG在職者数 ／ OB・OG訪問についての問合せ先</div>
        <div class="info-grid">
          <div class="info-cell"><div class="info-th">愛知工業大学（院含む）卒</div><div class="info-td"><strong>2名</strong>（2026年3月時点）</div></div>
          <div class="info-cell"><div class="info-th">愛知工業大学名電高等学校卒</div><div class="info-td">0人（2026年3月時点）</div></div>
          <div class="info-cell"><div class="info-th">担当部署名 ／ 担当者名</div><div class="info-td">総務本部総務部 ／ 向野浩幸（こうのひろゆき）</div></div>
          <div class="info-cell"><div class="info-th">E-Mail ／ TEL</div><div class="info-td">hr@kinoken.co.jp ／ 0265-22-2780</div></div>
        </div>

        <div><span class="fukidashi">求人対象学部・学科</span></div>
        <div class="school-grid">
          <div class="school-box">
            <div class="school-head">愛知工業大学</div>
            <div class="school-body"><strong>&lt;工学部&gt;</strong><br>社会基盤学科（土木工学科）<br>建築学科</div>
          </div>
          <div class="school-box">
            <div class="school-head">愛知工業大学大学院</div>
            <div class="school-body">27卒募集なし</div>
          </div>
          <div class="school-box">
            <div class="school-head">愛知工業大学名電高等学校</div>
            <div class="school-body">科学技術科</div>
          </div>
        </div>

        <div class="site-footer">
          <div class="site-footer-sub">法人会員皆様と学生・生徒との未来をつなぐ</div>
          <div class="site-footer-main">αmk 名古屋電気学園愛名会</div>
          <div class="site-footer-info">https://www.nagoyadenki.jp/support_group/ ／ 〒470-0392 愛知県豊田市八草町八千草1247 TEL：0565-48-8711(代表)</div>
        </div>
      </div>
    </div>
  </div>

  <div class="page-foot">
    <span>学校法人名古屋電気学園 愛名会「2027企業案内」企業情報サイト（木下建設株式会社）</span>
    <span>Page 3 / 4</span>
  </div>
</section>

<!-- ===================== PAGE 4 ===================== -->
<section class="sheet">
  <div class="doc-bar">
    <div class="doc-bar-left">
      <span class="doc-badge">全体俯瞰・仕様書 4/4</span>
      <span class="doc-title">PC実画面フルビュー ＆ 投入アセット・運用仕様サマリー</span>
    </div>
    <div class="doc-meta">法務・コンプライアンス審査：APPROVED</div>
  </div>

  <div class="p4-grid">
    <div class="fullview-panel">
      <div class="fullview-title">PC実画面 フルページ俯瞰（本番キャプチャ）</div>
      <div class="fullview-img-box">
        <img src="{live_pc_shot}" alt="愛名会 本番PCフルページ">
      </div>
    </div>

    <div class="spec-col">
      <div class="spec-card">
        <div class="spec-head">1. 構築・公開済みアセット一覧（全13ファイル・規定100%適合）</div>
        <div class="spec-body">
          <table class="spec-table">
            <thead>
              <tr><th>掲載枠</th><th>ファイル名</th><th>仕様・実測容量</th><th>適合</th></tr>
            </thead>
            <tbody>
              <tr><td>新着情報①</td><td><code>kinoshita_2027_briefing_flyer.pdf</code></td><td>A4 1P / 1.73 MB</td><td><span class="pass-tag">PASS</span></td></tr>
              <tr><td>新着情報②</td><td><code>kinoshita_2027_recruit_pitchbook.pdf</code></td><td>16:9 全28P / 4.00 MB</td><td><span class="pass-tag">PASS</span></td></tr>
              <tr><td>イメージ①</td><td><code>kinoshita_photo01.jpg</code></td><td>1600×1000 / 207 KB</td><td><span class="pass-tag">PASS</span></td></tr>
              <tr><td>イメージ②</td><td><code>kinoshita_photo02.jpg</code></td><td>1600×1000 / 192 KB</td><td><span class="pass-tag">PASS</span></td></tr>
              <tr><td>イメージ③</td><td><code>kinoshita_photo03.jpg</code></td><td>1600×1000 / 265 KB</td><td><span class="pass-tag">PASS</span></td></tr>
              <tr><td>イメージ④</td><td><code>kinoshita_photo04.jpg</code></td><td>1600×1000 / 160 KB</td><td><span class="pass-tag">PASS</span></td></tr>
              <tr><td>イメージ⑤</td><td><code>kinoshita_photo05.jpg</code></td><td>1600×1000 / 292 KB</td><td><span class="pass-tag">PASS</span></td></tr>
              <tr><td>イメージ⑥</td><td><code>kinoshita_photo06.jpg</code></td><td>1600×1000 / 215 KB</td><td><span class="pass-tag">PASS</span></td></tr>
              <tr><td>先輩の声①〜④</td><td><code>voice01_hk.jpg</code>〜<code>voice04_ak.jpg</code></td><td>800×800 / 68〜80 KB</td><td><span class="pass-tag">PASS</span></td></tr>
              <tr><td>採用担当の声⑤</td><td><code>voice05_kono.jpg</code></td><td>800×800 / 149 KB</td><td><span class="pass-tag">PASS</span></td></tr>
            </tbody>
          </table>
        </div>
      </div>

      <div class="spec-card">
        <div class="spec-head">2. サイト設計の戦略ポイント（ターゲット：愛工大・名電高）</div>
        <div class="spec-body">
          <strong>① ファーストビュー直下の「新着情報PDF×2」で即アクション誘導</strong><br>
          1Pサマリーチラシで重要数字（初任給28.9万円・賞与年3回・奨学金月2.5万円支援・残業月11h）と5/30企業研究会を即提示し、詳細志向の学生へ全28Pピッチブックを提供。<br>
          <strong>② キャプション欄のないイメージ写真枠を「マガジン風カード6枚」化</strong><br>
          愛名会サイトは画像下の説明欄がないため、高層RC29棟・待遇・名古屋支店・奨学金・大規模土木DX・リクルートサイトQRを画像内に直接レイアウト。<br>
          <strong>③ 建築・土木・女性技術者・子育て両立・採用担当の5視点で不安払拭</strong><br>
          若手施工管理（名古屋支店）から土木女子・子育て世代・向野様メッセージまで網羅。
        </div>
      </div>

      <div class="spec-card">
        <div class="spec-head">3. 今後の運用スケジュール ＆ 管理画面情報</div>
        <div class="spec-body">
          ・<strong>公開URL</strong>：<code>https://aimeikai.net/detail/101592</code>（会員番号：101592）<br>
          ・<strong>更新URL</strong>：<code>https://aimeikai.net/application/edit/login</code><br>
          ・<strong>求人フラグ遷移</strong>：3月1日「求人中」自動点灯 → 5月1日「継続求人中」自動切替 → 募集終了時のみ管理画面から手動で「表示しない」へ変更。<br>
          ・<strong>愛名会企業研究会</strong>：令和8年5月30日（土）午前の部（事務局自動掲載済）。
        </div>
      </div>

      <div class="note-box">
        <strong>【法務・コンプライアンス免責表記（確認済：APPROVED）】</strong><br>
        ※初任給（289,000円／月額・手当込み）は名古屋支店勤務・令和9年4月入社予定者の基準額です。賞与（年3回・令和7年度実績）、年間休日（令和7年度123日／令和8年度122日）、平均残業時間（若手月平均11時間）等は実績値・予定値であり、配属部署や年度により変動する場合があります。詳細は正式な求人票をご確認ください。<br>
        ※先輩社員紹介の人物イラストはすべてイメージです（実写へ差替時は本人のWeb掲載同意を取得）。
      </div>
    </div>
  </div>

  <div class="page-foot">
    <span>学校法人名古屋電気学園 愛名会「2027企業案内」企業情報サイト（木下建設株式会社）</span>
    <span>Page 4 / 4</span>
  </div>
</section>

</body>
</html>
"""
    return html


def main():
    os.makedirs(os.path.dirname(DRAFT_HTML), exist_ok=True)
    os.makedirs(os.path.dirname(OUT_PDF), exist_ok=True)

    html = build_html()
    with open(DRAFT_HTML, "w", encoding="utf-8", newline="\n") as f:
        f.write(html)
    print(f"WROTE_HTML: {DRAFT_HTML} ({len(html)} chars)")

    profile_dir = os.path.join(SCRATCH_DIR, "chrome_pdf_prof")
    os.makedirs(profile_dir, exist_ok=True)
    file_url = "file:///" + DRAFT_HTML.replace("\\", "/")

    cmd = [
        CHROME_EXE,
        "--headless=new",
        "--disable-gpu",
        "--no-sandbox",
        f"--user-data-dir={profile_dir}",
        "--no-pdf-header-footer",
        f"--print-to-pdf={OUT_PDF}",
        file_url,
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    print(f"CHROME_EXIT: {proc.returncode}")
    if proc.returncode != 0:
        print("STDERR:", proc.stderr)
        sys.exit(proc.returncode)

    if not os.path.exists(OUT_PDF):
        print("ERROR: PDF not created")
        sys.exit(1)

    size_bytes = os.path.getsize(OUT_PDF)
    print(f"WROTE_PDF: {OUT_PDF} ({size_bytes} bytes / {size_bytes/1024/1024:.2f} MB)")


if __name__ == "__main__":
    main()
