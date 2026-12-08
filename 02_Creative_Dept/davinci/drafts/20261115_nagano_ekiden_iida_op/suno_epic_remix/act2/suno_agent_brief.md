# Suno Pro Browser Agent Brief: Ekiden_Act2_Overtake_and_Storm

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
- **Title**: `Ekiden_Act2_Overtake_and_Storm`

### Style of Music (`Styles`)
```text
grand epic heroic orchestral film score instrumental, thrilling dramatic overtake momentum, urgent rapid string ostinato, thundering cinematic drums and resonant Japanese taiko, powerful French horn and brass fanfare, soaring triumphant violin melody, mountain pass storm intensity, cinematic sports documentary climax, ultra wide concert hall soundstage, D minor to D major
```

### Exclude Styles (Advanced Options -> `Exclude styles`)
```text
vocals, singing, choir, spoken word, humming, voice, heavy metal guitar, dubstep, lo-fi static, sluggish
```

### Instrumental Structure Reference
*(Ensure `Instrumental` toggle is ON. If Suno Studio / Custom allows structural prompt cues alongside instrumental mode, keep structure aligned with below:)*
```text
[Intro - Tense Low Strings & Rising Percussion Swell, The Overtake]
[Drop - Urgent Rapid String Ostinato & Thundering Taiko Drums, Taking First Place]
[Section B - Powerful Brass Fanfare & Soaring Heroic Theme, Solo Lead Through Mist]
[Climax - Full Orchestra Unstoppable Surge, Record-Breaking Final Legs]
[Outro - Grand Crescendo Transition Into Anchor Leg]
```

## 3. Session & Post-Download Ingest Metadata
- **Project Dir**: `G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261115_nagano_ekiden_iida_op\suno_epic_remix\act2`
- **Session Snapshot**: `G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261115_nagano_ekiden_iida_op\suno_epic_remix\act2\suno_session.json`
- **Next Command (after Stage 2 WAV download)**:
  `python suno_studio.py ingest "G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261115_nagano_ekiden_iida_op\suno_epic_remix\act2\song_spec.json" --project "Ekiden_Act2_Overtake_and_Storm" --genre "davinci" --from-downloads --master --audit`
