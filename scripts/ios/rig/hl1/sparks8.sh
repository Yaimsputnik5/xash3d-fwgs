#!/bin/bash
# $1 tag: 8 runs, 2 at a time (w-asan, w2)
for i in 1 2 3 4; do
  for w in w-asan w2; do
    d=/home/rig/sp-$1-$w-$i; rm -rf $d; mkdir -p $d
    xvfb-run -a -s '-screen 0 852x393x24' python3 /home/rig/tools/sparks.py /home/rig/$w $d >/dev/null 2>&1 &
  done; wait
done
for d in /home/rig/sp-$1-*; do echo "$d $(grep -c 'Crash:' $d/console.log) $(grep SPARKS $d/events.log)"; done
