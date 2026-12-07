import urllib.request, re, os

bgm_dir = r"h:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261115_nagano_ekiden_iida_op\bgm"
pages = [
    ("bring_me_the_sky", "https://www.scottbuckley.com.au/library/bring-me-the-sky/"),
    ("clear_skies", "https://www.scottbuckley.com.au/library/clear-skies/"),
    ("awakening", "https://www.scottbuckley.com.au/library/awakening/"),
    ("resolutions", "https://www.scottbuckley.com.au/library/resolutions/"),
    ("a_kind_of_hope", "https://www.scottbuckley.com.au/library/a-kind-of-hope/"),
]

headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
for name, url in pages:
    try:
        req = urllib.request.Request(url, headers=headers)
        html = urllib.request.urlopen(req, timeout=15).read().decode("utf-8", errors="ignore")
        mp3s = re.findall(r'https?://[^\s"\'<>]+\.mp3', html)
        mp3s = list(dict.fromkeys(mp3s))
        print(f"{name}: found {len(mp3s)} mp3s -> {mp3s[:2]}")
        if mp3s:
            out_path = os.path.join(bgm_dir, f"{name}.mp3")
            req2 = urllib.request.Request(mp3s[0], headers=headers)
            data = urllib.request.urlopen(req2, timeout=30).read()
            with open(out_path, "wb") as f:
                f.write(data)
            print(f"  Downloaded {out_path} ({len(data)/1024/1024:.2f} MB)")
    except Exception as e:
        print(f"{name}: ERROR {e}")
