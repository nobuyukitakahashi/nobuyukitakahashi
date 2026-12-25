# Suno Premier Hybrid Control Brief (STUDIO): 飯田まちづくり電力のうた (CM30s Premier Arrangement)

## 0. Mandatory Safety, Commercial Rights & Quota Governance Rules
1. **NO CAPTCHA / ANTI-BOT BYPASS**: If Cloudflare Turnstile, hCaptcha, 'verify you are human', or a login screen appears, **STOP IMMEDIATELY** and report `BLOCKED_NEEDS_USER_ACTION` so the human operator can complete authentication directly in the visible browser window.
2. **2-STAGE SELECTION & PREMIER EXPORT GOVERNANCE**:
   - **Standard Library (`suno.com/create` / `suno.com/me`, 60 DL/month cap on Premier)**:
     - **Stage 1 (Generate & Preview ONLY)**: Generate/locate candidates and return titles, durations, creation tier, and Suno Web URLs. **DO NOT click Library Download WAV yet.**
     - **Stage 2 (Approved Export)**: Only download approved takes from Library, OR open the track in **Suno Studio (`suno.com/studio`)** where direct Studio exports are **uncapped on Premier**.

## 1. Layer 1 — Official Suno MCP Control (`https://api.suno.com/mcp`, Status: ON-DEMAND / ENABLE VIA customization://suno-mcp-plugin)
When `suno-mcp-plugin` is active, execute API-native steps via MCP first (zero DOM fragility):
- **Step M1 (Quota Check)**: Call `account-usage` to confirm remaining Premier credits (10,000/mo pool).
- **Step M2 (Library Lookup)**: Call `library-search` / `library-list` to locate clip ID `4cab268a-d588-4452-b046-6f06973321d7` and verify metadata & creation date.
- **Step M4 (Multi-Stem Extraction)**: Call `audio-stems-create` (`mode=12_stems` — 12-part Premier stem split preferred for CM midrange ducking).
- **Step M5 (Audio-to-MIDI)**: Call `audio-midi` to transcribe multitrack `.mid` notes for motif preservation & Studio MIDI-as-Prompt.
- **Step M6 (Persona / Voice Lock)**: Use `voices-list` / `voices-start` to apply or save official vocal persona `iiden_official_vocal`.

## 2. Layer 2 — Suno Studio 2.1 Browser DAW Control (`https://suno.com/studio`)
Use AGY built-in `browser` subagent for multitrack timeline operations that MCP API does not expose:
1. **Open Track in Studio**: Navigate to `https://suno.com/me`, find **`飯田まちづくり電力のうた`** (`4cab268a-d588-4452-b046-6f06973321d7`), open context menu (`...`) -> click **`Open in Studio`** (or open `https://suno.com/studio` and import from Library / upload local WAV).
2. **Tempo & Grid Lock**: Set/verify Studio global tempo around **`120 BPM`** (`G Major`) with Auto-Stretch enabled only where rhythmic alignment is needed.
3. **12-Part Stem Decomposition**: Trigger **Stems -> Extract All Stems (12-part)** onto discrete timeline tracks (`Lead Vocals`, `Backing Vocals`, `Drums`, `Percussion`, `Bass`, `Guitar`, `Keys/Piano`, `Strings`, `Brass`, `Synth`, `FX`, `Other`).
4. **MIDI Transcription**: Right-click the primary melody / chord / jingle stem -> **Convert Audio to MIDI** and export `.mid` so the exact brand motif notes are preserved.
5. **Studio 2.1 Video Track Scoring**: Drop reference video `G:/マイドライブ/git/nobuyukitakahashi/04_Delivery_Dept/outputs/davinci/20261225_iiden_wc30_kling_v1_mio/飯田まちづくり電力_水彩画版CM30秒_Kling_v45_Mio版_完パケ_1080p30.mp4` onto Studio's **Video Track** and align timeline markers to visual cuts `[0.0, 5.0, 11.0, 16.0, 21.0, 24.7, 30.0]` (target duration: `30.0s`).
6. **CM Narration Midrange Carving & Brand Jingle Lock**: During narration window `[0.35, 24.0]s`, mute/automate down busy 1–4kHz lead stems (`Lead Vocals` / busy `Guitar` or `Piano` melody) while keeping warm `Bass`, light `Percussion`, and airy `Strings` active. Restore full arrangement + Lead Vocal brand jingle cleanly at **`24.7s`** through natural ending.
7. **Vocal Tune (Japanese Pitch Accent Polish)**: Open **Vocal Tune** on `Lead Vocals` only if pitch-accent drift occurs on brand nouns, keeping natural human warmth (avoid robotic hard-snap).
8. **Uncapped Premier Studio Export**: From Studio Export menu, export **Full Mix WAV** + **All Stems (ZIP/WAV)** + **MIDI (`.mid`)** into Downloads.

## 3. Canonical Musical & Lyric Parameters
- **Title**: `飯田まちづくり電力のうた (CM30s Premier Arrangement)`
- **Target Duration**: `30.0s` | **BPM**: `120` | **Key**: `G Major`

### Style of Music (`Styles`)
```text
bright heartwarming Japanese TV commercial arrangement, 120 BPM, G Major, crisp acoustic guitar, joyful marimba & glockenspiel motif, warm upright piano, lush gentle strings, light snare brush & bouncy warm bass, uncluttered midrange for voiceover, friendly clear Japanese female vocal brand jingle climax, clean resolved major chord finale, polished Tokyo broadcast mix
```

### Exclude Styles (`Exclude styles`)
```text
harsh distortion, dark minor drone, heavy autotune, mumbled vocal, aggressive EDM, abrupt cut, lo-fi noise
```

### Lyrics (Suno Phonetic-Optimized Text)
```text
[Intro - Bright Acoustic Guitar, Marimba & Glockenspiel Motif]

[Instrumental Verse - Uplifting Warm Acoustic Groove, Open Midrange]

[Instrumental Bridge - Gentle Upright Piano & Warm Strings Build]

[Brand Jingle - Friendly Clear Japanese Female Vocal & Smile Harmony]
いいだ まちづくり でんりょく

[Outro - Clean Resolved Major Chord Finale, Natural Decay]
[End]
```

## 4. Layer 3 — Post-Export Local Mastering, 12-Stem Prep & Visual QA
- **Project Dir**: `G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261225_iiden_cm30_suno_premier_arrange`
- **Session Snapshot**: `G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261225_iiden_cm30_suno_premier_arrange\suno_session.json`
- **Ingest + 48kHz/24bit EBU R128 Mastering + Visual QA Command**:
  `python suno_studio.py ingest "G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261225_iiden_cm30_suno_premier_arrange\song_spec.json" --project "20261225_iiden_cm30_suno_premier_arrange" --genre "davinci" --from-downloads --master --master-stems --audit`
