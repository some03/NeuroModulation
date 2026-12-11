#!/bin/bash
set -euo pipefail
cd /work/a-uchida/research/NeuroModulation
cache=/tmp/reversal_gain5_scale500_frozen_20261207
mkdir -p "$cache"
for pair in A_control:none B_avr14:avr14 C_twk40:twk40 D_nmr1:nmr1 E_rim_state:rim_state F_all:avr14,twk40,nmr1,rim_state; do
 id=${pair%%:*}; modules=${pair#*:}
 args=(--input gentle_posterior_touch --duration-s 22 --allow-truncated-preset --seed 8202027 --field-mode smooth_boundary --field-width-native 2 --sensory-adapter odor_module --sensory-gain-pA 5 --sensory-current-scale 500 --allow-live-sensory-scale-diagnostic --sensory-threshold-mode include --m1-glr-adapter --record-sensory-pathway-currents --solver-backend gpu --gpu-vth-policy frozen --out "$cache/$id")
 if [[ "$modules" != none ]]; then args+=(--reversal-module-set "$modules"); fi
 printf 'RUN %s\n' "$id"
 fundamental/worm/run.sh "${args[@]}"
done
printf 'ALL_SIMULATIONS_COMPLETE\n'
