#!/usr/bin/env bash
# Rebuild tables in a clean copy and compare every recorded output.
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1 LC_ALL=C.UTF-8
here="$PWD"
sha256sum --strict --quiet -c SHA256SUMS
for p in gate gs provenance;do (cd "$p" && sha256sum --strict --quiet -c SHA256SUMS);done
for p in parallel equiv;do (cd "$p" && sha256sum --strict --quiet -c MANIFEST.sha256);done
(cd truss && sha256sum --strict --quiet -c measurements.sha256)
(cd support && sha256sum --strict --quiet -c logs/measure.sha256)
echo 'Checksums agree.'
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export TMPDIR="$work"
cp -a checks common cut truss gate support equiv gs provenance parallel "$work/"
if [[ $# -gt 0 ]];then ln -s "$(realpath "$1")" "$work/base";fi
(
  cd "$work"
  python3 -B common/timecheck.py
  python3 -B common/processes.py
  python3 -B cut/tables.py
  (cd truss && python3 -B summarize.py && python3 -B explain.py)
  (cd gs && python3 -B summarize.py)
  (cd support && python3 -B tables.py)
  (cd equiv && python3 -B summarize.py)
  (cd gate && python3 -B summarize.py && python3 -B cost_summary.py && python3 -B early_summary.py && python3 -B pokec_cost/summarize.py)
  if test -d base;then
    (cd base && sha256sum --strict --quiet -c MANIFEST.sha256)
    python3 -B base/scripts/identities.py
    bash provenance/verify.sh ../base
    (cd equiv && python3 -B summarize.py ../base)
    (cd parallel && python3 -B verify.py)
    (cd gate && python3 -B check_plan.py > ../plan.json && python3 -B check_guard.py > ../guard.jsonl)
    cmp plan.json gate/logs/plan.json
    cmp guard.jsonl gate/logs/edge-cases.jsonl
  fi
)
for f in checks/{windows.csv,processes.csv,observations.json} cut/{summary.csv,TABLES.md} truss/{costs.csv,contrasts.csv,inventory.csv,amortization.csv,MEASUREMENTS.md,small.csv} gs/results/summary.json support/{logs/summary.json,TABLES.md} equiv/{nested.csv,summary.csv} gate/{*.csv,pokec_cost/*.csv};do
  cmp "$f" "$work/$f"
done
echo 'Recomputed tables agree with the recorded files.'

