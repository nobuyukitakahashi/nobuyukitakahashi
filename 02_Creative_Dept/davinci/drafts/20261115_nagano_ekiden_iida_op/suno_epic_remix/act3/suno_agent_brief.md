# Suno Pro Browser Agent Brief: Ekiden_Act3_Victory_Tape_Glory

## 0. Mandatory Safety & Quota Governance Rules
1. **NO CAPTCHA / ANTI-BOT BYPASS**: If Cloudflare Turnstile, hCaptcha, 'verify you are human', or a login screen appears, **STOP IMMEDIATELY** and report `BLOCKED_NEEDS_USER_ACTION` so the human operator can complete authentication directly in the visible browser window.
2. **2-STAGE SELECTION GATE (Pro Monthly Download Protection)**:
   - **Stage 1 (Generate & Preview ONLY)**: Submit the generation, wait for the 2 candidate tracks to finish, and return their titles, durations, and Suno Web URLs to the user. **DO NOT click Download WAV / MP3 / Stems yet.**
   - **Stage 2 (Approved Export ONLY)**: After the user approves a specific take, open the approved track menu (`...`) and click **Download -> WAV Audio**.

## 1. Target URL & Mode
- **URL**: `https://suno.com/create`
- **Mode**: Switch **Custom** mode **ON**.
- **Model**: Select **`v5.5`** (or latest available Pro model).
- **Vocal / Instrumental Toggle**: **Instrumental ON (CM / Video BGM)**

## 2. Exact Input Fields to Populate
- **Title**: `Ekiden_Act3_Victory_Tape_Glory`

### Style of Music (`Styles`)
```text
monumental triumphant orchestral finale instrumental, tear-jerking emotional victory anthem, majestic sweeping symphony strings, radiant soaring French horns and noble brass fanfare, grand cinematic tympani rolls and cymbal swells, tender heartfelt piano interlude, ultimate glory climax, luminous peaceful piano and high strings resolution, wide cinema hall acoustics, D major
```

### Exclude Styles (Advanced Options -> `Exclude styles`)
```text
vocals, singing, choir, spoken word, humming, voice, dark sad ending, electronic trap, distortion, abrupt cut
```

### Instrumental Structure Reference
*(Ensure `Instrumental` toggle is ON. If Suno Studio / Custom allows structural prompt cues alongside instrumental mode, keep structure aligned with below:)*
```text
[Intro - Majestic Strings & Radiant Horn Call, Anchor Approaching Stadium]
[Climax 1 - Triumphant Full Orchestra Victory Fanfare, Breaking the Finish Tape]
[Interlude - Tender Warm Felt Piano & Soft Strings, Heartfelt Reflection]
[Grand Finale - Monumental Orchestral Swell, Cymbal Crash & Ultimate Glory Chord]
[Outro - Luminous Piano Motif & Ethereal High Strings, Clean Natural Decay, End]
```

## 3. Session & Post-Download Ingest Metadata
- **Project Dir**: `G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261115_nagano_ekiden_iida_op\suno_epic_remix\act3`
- **Session Snapshot**: `G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261115_nagano_ekiden_iida_op\suno_epic_remix\act3\suno_session.json`
- **Next Command (after Stage 2 WAV download)**:
  `python suno_studio.py ingest "G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261115_nagano_ekiden_iida_op\suno_epic_remix\act3\song_spec.json" --project "Ekiden_Act3_Victory_Tape_Glory" --genre "davinci" --from-downloads --master --audit`
