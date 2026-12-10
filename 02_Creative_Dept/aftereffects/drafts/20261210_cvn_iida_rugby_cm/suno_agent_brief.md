# Suno Pro Browser Agent Brief: cvn_iida_rugby_sports_cm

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
- **Title**: `cvn_iida_rugby_sports_cm`

### Style of Music (`Styles`)
```text
high-energy sports broadcast theme instrumental, stadium rugby hype anthem, driving crunchy electric guitar riff, punchy modern rock drums, heroic brass stabs, tight pulsing synth bass, dynamic energy, open midrange for male announcer voiceover, broadcast commercial mix
```

### Exclude Styles (Advanced Options -> `Exclude styles`)
```text
vocals, singing, lyrics, choir, spoken word, voice, cheering crowd, slow ballad, acoustic folk, lo-fi noise, muddy bass
```

### Instrumental Structure Reference
*(Ensure `Instrumental` toggle is ON. If Suno Studio / Custom allows structural prompt cues alongside instrumental mode, keep structure aligned with below:)*
```text
[Intro - Heavy Sub Impact & Driving Guitar Riff, Instant Sports Energy]
[Main Groove - Punchy Rock Drums, Epic Brass Stabs & Pulsing Bass, Space for MC]
[Climax - Soaring Triumphant Brass & Guitar Lift, High Stadium Excitement]
[Outro - Sharp Broadcast Sting Chord & Clean Punchy Hit, End]
```

## 3. Session & Post-Download Ingest Metadata
- **Project Dir**: `G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\aftereffects\drafts\20261210_cvn_iida_rugby_cm`
- **Session Snapshot**: `G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\aftereffects\drafts\20261210_cvn_iida_rugby_cm\suno_session.json`
- **Next Command (after Stage 2 WAV download)**:
  `python suno_studio.py ingest "G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\aftereffects\drafts\20261210_cvn_iida_rugby_cm\song_spec.json" --project "20261210_cvn_iida_rugby_cm" --genre "aftereffects" --from-downloads --master --audit`
