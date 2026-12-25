# Suno Premier Hybrid Control Brief (STUDIO): 飯田まちづくり電力のうた (Premier Studio Suite)

## 0. Mandatory Safety, Commercial Rights & Quota Governance Rules
1. **NO CAPTCHA / ANTI-BOT BYPASS**: If Cloudflare Turnstile, hCaptcha, 'verify you are human', or a login screen appears, **STOP IMMEDIATELY** and report `BLOCKED_NEEDS_USER_ACTION` so the human operator can complete authentication directly in the visible browser window.
2. **2-STAGE SELECTION & PREMIER EXPORT GOVERNANCE**:
   - **Standard Library (`suno.com/create` / `suno.com/me`, 60 DL/month cap on Premier)**:
     - **Stage 1 (Generate & Preview ONLY)**: Generate/locate candidates and return titles, durations, creation tier, and Suno Web URLs. **DO NOT click Library Download WAV yet.**
     - **Stage 2 (Approved Export)**: Only download approved takes from Library, OR open the track in **Suno Studio (`suno.com/studio`)** where direct Studio exports are **uncapped on Premier**.

## 1. Layer 1 — Official Suno MCP Control (`https://api.suno.com/mcp`, Status: ON-DEMAND / ENABLE VIA customization://suno-mcp-plugin)
When `suno-mcp-plugin` is active, execute API-native steps via MCP first (zero DOM fragility):
- **Step M1 (Quota Check)**: Call `account-usage` to confirm remaining Premier credits (10,000/mo pool).
- **Step M2 (Library Lookup)**: Call `library-search` / `library-list` to locate query `"飯田まちづくり電力"` and verify metadata & creation date.
- **Step M4 (Multi-Stem Extraction)**: Call `audio-stems-create` (`mode=12_stems` — 12-part Premier stem split preferred for CM midrange ducking).
- **Step M5 (Audio-to-MIDI)**: Call `audio-midi` to transcribe multitrack `.mid` notes for motif preservation & Studio MIDI-as-Prompt.
- **Step M6 (Persona / Voice Lock)**: Use `voices-list` / `voices-start` to apply or save official vocal persona `iiden_official_vocal`.

## 2. Layer 2 — Suno Studio 2.1 Browser DAW Control (`https://suno.com/studio`)
Use AGY built-in `browser` subagent for multitrack timeline operations that MCP API does not expose:
1. **Open Track in Studio**: Navigate to `https://suno.com/me`, find **`飯田まちづくり電力`**, open context menu (`...`) -> click **`Open in Studio`** (or open `https://suno.com/studio` and import from Library / upload local WAV).
2. **Tempo & Grid Lock**: Set/verify Studio global tempo around **`116 BPM`** (`C Major`) with Auto-Stretch enabled only where rhythmic alignment is needed.
3. **12-Part Stem Decomposition**: Trigger **Stems -> Extract All Stems (12-part)** onto discrete timeline tracks (`Lead Vocals`, `Backing Vocals`, `Drums`, `Percussion`, `Bass`, `Guitar`, `Keys/Piano`, `Strings`, `Brass`, `Synth`, `FX`, `Other`).
4. **MIDI Transcription**: Right-click the primary melody / chord / jingle stem -> **Convert Audio to MIDI** and export `.mid` so the exact brand motif notes are preserved.
5. **Studio 2.1 Video Track Scoring**: Drop reference video `G:/マイドライブ/git/nobuyukitakahashi/04_Delivery_Dept/outputs/davinci/20261225_iiden_wc30_kling_v1_mio/飯田まちづくり電力_水彩画版CM30秒_Kling_v45_Mio版_完パケ_1080p30.mp4` onto Studio's **Video Track** and align timeline markers to visual cuts `[0.0, 5.0, 11.0, 16.0, 21.0, 24.7, 30.0]` (target duration: `30.0s`).
6. **CM Narration Midrange Carving & Brand Jingle Lock**: During narration window `[0.35, 24.0]s`, mute/automate down busy 1–4kHz lead stems (`Lead Vocals` / busy `Guitar` or `Piano` melody) while keeping warm `Bass`, light `Percussion`, and airy `Strings` active. Restore full arrangement + Lead Vocal brand jingle cleanly at **`24.7s`** through natural ending.
7. **Vocal Tune (Japanese Pitch Accent Polish)**: Open **Vocal Tune** on `Lead Vocals` only if pitch-accent drift occurs on brand nouns, keeping natural human warmth (avoid robotic hard-snap).
8. **Uncapped Premier Studio Export**: From Studio Export menu, export **Full Mix WAV** + **All Stems (ZIP/WAV)** + **MIDI (`.mid`)** into Downloads.

## 3. Canonical Musical & Lyric Parameters
- **Title**: `飯田まちづくり電力のうた (Premier Studio Suite)`
- **Target Duration**: `30.0s` | **BPM**: `116` | **Key**: `C Major`

### Style of Music (`Styles`)
```text
warm acoustic community pop, friendly clear Japanese female vocal, bright acoustic guitar, gentle upright piano, glockenspiel sparkle, light snare brush & warm bass, memorable brand sound logo ending, clean Tokyo broadcast mix, natural Japanese diction
```

### Exclude Styles (`Exclude styles`)
```text
harsh distortion, dark minor drone, heavy autotune, mumbled vocal, aggressive EDM, abrupt cut
```

### Lyrics (Suno Phonetic-Optimized Text)
```text
[Intro - Bright Acoustic Guitar & Glockenspiel]

[Verse 1 - Friendly Clear Japanese Female Vocal]
おひさま ピカピカ やまのうえ
きれいな かわから うまれる でんき
じもとで そだった やさしい ひかり
いつもの おうちに とどけるよ
みんなで つかう まちのチカラ
いいだ まちづくり でんりょく

[Interlude - Gentle Upright Piano & Strings]

[Verse 2]
きほんの りょうきん ずっとゼロ
つかった ぶんだけ わかりやすいね
きりかえ かんたん あんしんだね
まいにち えがおが ひろがるよ
くらしに うれしい いいおねだん
いいだ まちづくり でんりょく

[Interlude - Warm Acoustic Groove]

[Verse 3]
いつもの でんきが めぐりめぐり
このまち まるごと げんきにするよ
こどもの えがおと あしたのために
あかるい みらいを てらしてく
みんなで つなぐ まちのみらい

[Brand Jingle - Catchy Smile Harmony]
いいだ まちづくり でんりょく

[Outro - Clean Natural End]
```

## 4. Layer 3 — Post-Export Local Mastering, 12-Stem Prep & Visual QA
- **Project Dir**: `G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261225_iiden_suno_premier_studio`
- **Session Snapshot**: `G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261225_iiden_suno_premier_studio\suno_session.json`
- **Ingest + 48kHz/24bit EBU R128 Mastering + Visual QA Command**:
  `python suno_studio.py ingest "G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261225_iiden_suno_premier_studio\song_spec.json" --project "20261225_iiden_suno_premier_studio" --genre "davinci" --from-downloads --master --master-stems --audit`
