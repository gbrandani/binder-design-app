#!/bin/bash
# Run one RFD4 binder-design job under a safety guard, so a too-large job is stopped before it can freeze the desktop.
#
# Usage:  run_guarded.sh <run_name> <input .cif.zst or .yaml> [extra rfd4-generate key=value args, e.g. num_replicates=1]
# Output: $B/runs/<run_name>/{out,run.log,time.log,guard.log}   (B = tool folder, default /media/brandani/data/tools/rfd4)
# Config: default is the quickstart preset. To use another config set CONFIG_ARGS, e.g. for the RFD4 nanobody example
#   CONFIG_ARGS="--config-path $SRC/examples/antibody_design --config-name vhh"  run_guarded.sh <name> <input> compile_lengths=null '~metrics'
# Layout (storage convention of the machine that wrote this): environment, weights and runs in $B; the RFD4-Proteina code is a
# pinned clone in $SRC (default /media/brandani/data/third_party/RFD4-Proteina). Override with  B=... SRC=... run_guarded.sh ...
#
# The guard polls twice a second and kills the job (SIGTERM, then SIGKILL after 8 s) if ANY of these happens:
#   - whole-GPU memory in use (incl. the desktop) > GPU_LIMIT_MIB   (card has 8192 MiB; default 7900)
#   - available host RAM < MIN_AVAIL_MIB                            (default 3000)
#   - runtime > MAX_SECONDS                                         (default 3000)
#   - nvidia-smi stops answering 3 times in a row                   (GPU or driver stuck)
#   - the file $B/STOP exists                                       (manual kill switch: `touch` it from any terminal)
# The job runs at lowered CPU priority (nice 10). A CUDA out-of-memory error inside the job is a normal clean exit
# and is the most likely way a too-large target fails; the guard is the second line of defence.
B=${B:-/media/brandani/data/tools/rfd4}
SRC=${SRC:-/media/brandani/data/third_party/RFD4-Proteina}
GPU_LIMIT_MIB=${GPU_LIMIT_MIB:-7900}
MIN_AVAIL_MIB=${MIN_AVAIL_MIB:-3000}
MAX_SECONDS=${MAX_SECONDS:-3000}

name=$1; input=$2
[ -n "$name" ] && [ -n "$input" ] || { echo "usage: $0 <run_name> <input> [args...]"; exit 2; }
shift 2
R=$B/runs/$name
[ -e "$R" ] && { echo "run dir exists, not overwriting: $R"; exit 2; }
mkdir -p "$R"
rm -f "$B/STOP"

export PYTHONNOUSERSITE=1 HF_HOME=$B/hf TMPDIR=$B/tmp DATA_PATH=$B/data_path DISABLE_CUEQUIVARIANCE=true
cd "$SRC" || exit 1
nice -n 10 /usr/bin/time -v "$B/env/bin/rfd4-generate" \
    ${CONFIG_ARGS:-inference_experiment=quickstart} inputs="$input" out_dir="$R/out" \
    precision=32 nn.tri_mult_backend=torch nn.attention_type=torch batch_size=1 "$@" \
    > "$R/run.log" 2> "$R/time.log" &
PID=$!

start=$(date +%s); reason=""; misses=0
while kill -0 "$PID" 2>/dev/null; do
    used=$(timeout 5 nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits 2>/dev/null | head -1)
    avail=$(awk '/MemAvailable/ {print int($2/1024)}' /proc/meminfo)
    el=$(( $(date +%s) - start ))
    echo "$(date +%T) t=${el}s gpu_mib=${used:-NA} ram_avail_mib=$avail" >> "$R/guard.log"
    if [ -z "$used" ]; then misses=$((misses+1)); else misses=0; fi
    [ "$misses" -ge 3 ] && reason="nvidia-smi not answering"
    [ -n "$used" ] && [ "$used" -gt "$GPU_LIMIT_MIB" ] && reason="GPU memory $used MiB > $GPU_LIMIT_MIB MiB"
    [ "$avail" -lt "$MIN_AVAIL_MIB" ] && reason="host RAM available $avail MiB < $MIN_AVAIL_MIB MiB"
    [ "$el" -gt "$MAX_SECONDS" ] && reason="runtime > $MAX_SECONDS s"
    [ -e "$B/STOP" ] && reason="STOP file present"
    if [ -n "$reason" ]; then
        echo "GUARD KILL: $reason" | tee -a "$R/guard.log" >> "$R/run.log"
        pkill -TERM -f "out_dir=$R/out"; sleep 8; pkill -KILL -f "out_dir=$R/out"
        break
    fi
    sleep 0.5
done
wait "$PID"; rc=$?
echo "exit $rc ${reason:+(killed by guard: $reason)}" >> "$R/run.log"
echo "GPU compute processes still alive after the run:" >> "$R/guard.log"
nvidia-smi --query-compute-apps=pid,name,used_memory --format=csv,noheader >> "$R/guard.log" 2>&1
echo "DONE rc=$rc reason=${reason:-none}" | tee "$R/DONE" >/dev/null
