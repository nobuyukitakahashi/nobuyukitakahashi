# Suno Pro Browser Agent Brief: Ekiden_Act1_Dawn_of_Tasuki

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
- **Title**: `Ekiden_Act1_Dawn_of_Tasuki`

### Style of Music (`Styles`)
```text
epic cinematic film score instrumental, grand symphony orchestra, emotional felt piano opening, driving staccato cello ostinato, soaring violins, noble French horns, resonant Japanese taiko drums and cinematic percussion, heroic athletic determination, wide Hollywood theater mix, clean midrange for live commentary, dramatic rising momentum, D minor to F major
```

### Exclude Styles (Advanced Options -> `Exclude styles`)
```text
vocals, singing, choir, spoken word, humming, voice, pop beat, EDM, synthwave, jazz, lo-fi noise, abrupt cut
```

### Instrumental Structure Reference
*(Ensure `Instrumental` toggle is ON. If Suno Studio / Custom allows structural prompt cues alongside instrumental mode, keep structure aligned with below:)*
```text
[Intro - Emotional Felt Piano & Low Cello Pulse, Anticipation]
[Section A - Driving Staccato Strings & Subtle Taiko Heartbeat, Start & Chase]
[Section B - Noble French Horns & Soaring Violins, Passing the Tasuki]
[Climax - Sweeping Full Orchestra Momentum, Building Toward the Turnaround]
[Outro - Sustained Heroic Brass & Strings Bridge]
```

## 3. Session & Post-Download Ingest Metadata
- **Project Dir**: `G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261115_nagano_ekiden_iida_op\suno_epic_remix\act1`
- **Session Snapshot**: `G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261115_nagano_ekiden_iida_op\suno_epic_remix\act1\suno_session.json`
- **Next Command (after Stage 2 WAV download)**:
  `python suno_studio.py ingest "G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261115_nagano_ekiden_iida_op\suno_epic_remix\act1\song_spec.json" --project "Ekiden_Act1_Dawn_of_Tasuki" --genre "davinci" --from-downloads --master --audit`
