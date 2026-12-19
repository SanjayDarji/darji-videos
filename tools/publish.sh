#!/bin/bash
# usage: tools/publish.sh <reel-name>   (draft at drafts/<name>, caption.txt inside)
set -e
cd /home/claude/darji-videos
N=$1; D=drafts/$N
mkdir -p reels/$N reels/$N-trial
cp $D/video.mp4 $D/cover.jpg $D/caption.txt reels/$N/
cp reels/$N/* reels/$N-trial/
cp reels/2026-12-11_friday-levels-trial/trial.json reels/$N-trial/
rm -f $D/_f_*.png
git add -A tools/ $D/build_spec.py $D/spec.json $D/caption.txt $D/voice $D/tts.json reels/$N reels/$N-trial
git commit -qm "Reel $N (normal + trial)

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01XphZYGd2TP3iaevfXNr1PT"
git pull -q --rebase --autostash origin main
git push -q origin HEAD:main 2>/dev/null
post(){ gh api -X POST repos/SanjayDarji/darji-videos/actions/workflows/post-reel.yml/dispatches -f ref=main -f "inputs[reel]=$1" -f "inputs[dry_run]=false"; sleep 10; R=$(gh run list --workflow post-reel.yml -L 1 --json databaseId -q '.[0].databaseId'); gh run watch $R --exit-status >/dev/null 2>&1; echo "$1 exit=$?"; gh run view $R --log 2>/dev/null | grep -E "Published|rror" | grep -v jsdelivr | tail -2; }
set +e
post $N; post $N-trial
