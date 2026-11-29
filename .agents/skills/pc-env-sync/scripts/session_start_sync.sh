#!/usr/bin/env bash
set -uo pipefail

COOLDOWN_SEC="${COOLDOWN_SEC:-7200}"
FAST_PULL_COOLDOWN_SEC="${FAST_PULL_COOLDOWN_SEC:-60}"
MEDIA_SYNC_COOLDOWN_SEC="${MEDIA_SYNC_COOLDOWN_SEC:-600}"

# Drain stdin JSON required by Antigravity hook contract
cat >/dev/null 2>&1 || true

STATE_DIR="$HOME/Library/Application Support/agy"
mkdir -p "$STATE_DIR"
STAMP_FILE="$STATE_DIR/last_auto_sync.txt"
FAST_PULL_STAMP="$STATE_DIR/last_fast_pull.txt"
MEDIA_STAMP="$STATE_DIR/last_media_sync.txt"
LOG_FILE="$STATE_DIR/auto_sync.log"

NOW_EPOCH="$(date +%s)"
NEED_FULL=1
if [ -f "$STAMP_FILE" ]; then
  LAST_RAW="$(cat "$STAMP_FILE" 2>/dev/null || echo 0)"
  if [[ "$LAST_RAW" =~ ^[0-9]+$ ]]; then
    DIFF=$((NOW_EPOCH - LAST_RAW))
    if [ "$DIFF" -lt "$COOLDOWN_SEC" ]; then
      NEED_FULL=0
    fi
  fi
fi

NEED_FAST=1
if [ -f "$FAST_PULL_STAMP" ]; then
  LAST_FAST="$(cat "$FAST_PULL_STAMP" 2>/dev/null || echo 0)"
  if [[ "$LAST_FAST" =~ ^[0-9]+$ ]]; then
    DIFF_FAST=$((NOW_EPOCH - LAST_FAST))
    if [ "$DIFF_FAST" -lt "$FAST_PULL_COOLDOWN_SEC" ]; then
      NEED_FAST=0
    fi
  fi
fi

NEED_MEDIA=1
if [ -f "$MEDIA_STAMP" ]; then
  LAST_MEDIA="$(cat "$MEDIA_STAMP" 2>/dev/null || echo 0)"
  if [[ "$LAST_MEDIA" =~ ^[0-9]+$ ]]; then
    DIFF_MEDIA=$((NOW_EPOCH - LAST_MEDIA))
    if [ "$DIFF_MEDIA" -lt "$MEDIA_SYNC_COOLDOWN_SEC" ]; then
      NEED_MEDIA=0
    fi
  fi
fi

if [ "$NEED_FULL" -eq 1 ] || [ "$NEED_FAST" -eq 1 ] || [ "$NEED_MEDIA" -eq 1 ]; then
  [ "$NEED_FAST" -eq 1 ] && echo "$NOW_EPOCH" > "$FAST_PULL_STAMP"
  [ "$NEED_FULL" -eq 1 ] && echo "$NOW_EPOCH" > "$STAMP_FILE"
  [ "$NEED_MEDIA" -eq 1 ] && echo "$NOW_EPOCH" > "$MEDIA_STAMP"
  SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
  SYNC_SCRIPT="$SCRIPT_DIR/sync_mac_env.sh"

  nohup bash -c "
    export PATH=\"\$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:\$PATH\"
    RUN_FULL=$NEED_FULL
    RUN_MEDIA=$NEED_MEDIA
    LOCAL_REPO=''
    for cand in \"\$HOME/dev/nobuyukitakahashi\" \"\$HOME/git/nobuyukitakahashi\" \"\$HOME/nobuyukitakahashi\"; do
      if [ -d \"\$cand/.git\" ]; then
        LOCAL_REPO=\"\$cand\"
        break
      fi
    done

    if [ -n \"\$LOCAL_REPO\" ] && [ ! -f \"\$LOCAL_REPO/.git/index.lock\" ]; then
      BEFORE_HEAD=\"\$(git -C \"\$LOCAL_REPO\" rev-parse HEAD 2>/dev/null || true)\"
      if ! git -C \"\$LOCAL_REPO\" pull --rebase --autostash origin main >/dev/null 2>&1; then
        [ -d \"\$LOCAL_REPO/.git/rebase-merge\" ] && git -C \"\$LOCAL_REPO\" rebase --abort >/dev/null 2>&1 || true
      fi
      AFTER_HEAD=\"\$(git -C \"\$LOCAL_REPO\" rev-parse HEAD 2>/dev/null || true)\"
      if [ -n \"\$BEFORE_HEAD\" ] && [ -n \"\$AFTER_HEAD\" ] && [ \"\$BEFORE_HEAD\" != \"\$AFTER_HEAD\" ]; then
        if [ -n \"\$(git -C \"\$LOCAL_REPO\" diff --name-only \"\$BEFORE_HEAD\" \"\$AFTER_HEAD\" -- .agents 2>/dev/null || true)\" ]; then
          RUN_FULL=1
        fi
      fi
    fi

    if [ \"\$RUN_FULL\" -eq 1 ]; then
      exec >'$LOG_FILE' 2>&1
      date +%s > '$STAMP_FILE'
      for bin in \"\$HOME/.local/bin/agy\" \"\$HOME/.gemini/bin/agy\" \"\$(command -v agy 2>/dev/null || true)\"; do
        if [ -n \"\$bin\" ] && [ -x \"\$bin\" ]; then
          \"\$bin\" update || true
          break
        fi
      done
      if [ -f '$SYNC_SCRIPT' ]; then
        bash '$SYNC_SCRIPT' --skip-media || true
      fi
    fi

    if [ \"\$RUN_MEDIA\" -eq 1 ] && [ -n \"\$LOCAL_REPO\" ]; then
      MEDIA_SCRIPT=\"\$LOCAL_REPO/.agents/skills/pc-env-sync/scripts/sync_media.js\"
      if command -v node >/dev/null 2>&1 && [ -f \"\$MEDIA_SCRIPT\" ]; then
        node \"\$MEDIA_SCRIPT\" sync --workspace \"\$LOCAL_REPO\" >/dev/null 2>&1 || true
      fi
    fi
  " >/dev/null 2>&1 &
fi

# Return valid empty hook JSON immediately without blocking session startup
echo "{}"
