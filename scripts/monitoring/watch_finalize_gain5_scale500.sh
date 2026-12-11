#!/bin/bash
set -euo pipefail
cd /work/a-uchida/research/NeuroModulation
log=results/reversal_revised_run_logs/gain5_scale500_frozen.log
while ! grep -q '^ALL_SIMULATIONS_COMPLETE' "$log"; do
  if grep -q 'Traceback\|^ERROR\|^srun: error' "$log"; then printf 'Simulation failure; finalization stopped.\n'; exit 1; fi
  sleep 30
done
exec .venv/bin/python -u scripts/monitoring/finalize_gain5_scale500_frozen.py
