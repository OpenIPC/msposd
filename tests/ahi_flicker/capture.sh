#!/bin/bash
# capture.sh <mode> <tag> [rate] : run the attitude feed, record the OSD window (cropped) 12 s at 60 fps
# and the shm frame probe at the same time, then analyze.
S=$(cd "$(dirname "$0")" && pwd)
MODE=$1; TAG=$2; RATE=${3:-30}
WIN=$(xwininfo -root -tree | awk '/1920x1080\+0\+0/ && !/GStreamer/ {print $1; exit}')
SHMID=$(ipcs -m | awk '$5==16588872{print $2; exit}')
pkill -f ahi_feed.py 2>/dev/null
python3 $S/ahi_feed.py --mode $MODE --rate $RATE --duration 22 --log $S/feed_$TAG.log > $S/feed_$TAG.out 2>&1 &
FEED=$!
sleep 4
[ -x $S/shmprobe ] || gcc -O2 -o $S/shmprobe $S/shmprobe.c; $S/shmprobe $SHMID 12 $S/shm_$TAG.log &
ffmpeg -hide_banner -loglevel error -y -f x11grab -framerate 60 -window_id $WIN -video_size 1920x1080 -i :0.0 -t 12 \
  -vf crop=700:560:620:200 -c:v libx264 -qp 0 -preset ultrafast -pix_fmt yuv444p $S/cap_$TAG.mkv
wait $FEED
echo "== analysis $TAG ($MODE @ $RATE Hz), window $WIN shm $SHMID"
python3 $S/analyze.py $S/cap_$TAG.mkv --crop 0,0,700,560 --out $S/cap_$TAG
echo "== shm frames"
awk '!/^#/ && NR>2 {d=$1-p; print d} !/^#/ {p=$1}' $S/shm_$TAG.log | sort -n | awk '{a[NR]=$1} END{print "presented "NR+1" frames; interval ms median="a[int(NR*0.5)]" p90="a[int(NR*0.9)]" p99="a[int(NR*0.99)]" max="a[NR]}'
echo "== feed"
awk 'NR>1{d=$1-p; if(d>0) print d} {p=$1}' $S/feed_$TAG.log | sort -n | awk '{a[NR]=$1} END{print "sent "NR+1" samples; gap ms median="a[int(NR*0.5)]" p90="a[int(NR*0.9)]" p99="a[int(NR*0.99)]" max="a[NR]}'
