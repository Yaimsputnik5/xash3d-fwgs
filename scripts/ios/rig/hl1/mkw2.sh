#!/bin/bash
# second game root sharing the data and binaries by hard link, own save dir and cfgs
cd /home/rig && rm -rf w2 && cp -al w-asan w2 && rm -rf w2/valve/save
find w2 -maxdepth 2 \( -name "*.cfg" -o -name "*.rc" -o -name "*.hpk" \) | while read f; do cp --remove-destination "w-asan/${f#w2/}" "$f"; done
chown -R rig:rig w2
