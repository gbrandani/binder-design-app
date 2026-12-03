#!/bin/bash
# RFD4 on the two largest official PPI benchmark targets (multi-chain): 35_H1 (123+159=282) and 38_TNFalpha (3x146=438).
B=/media/brandani/data/rfd4
export PYTHONNOUSERSITE=1 HF_HOME=$B/hf TMPDIR=$B/tmp DATA_PATH=$B/data_path DISABLE_CUEQUIVARIANCE=true
cd $B/src || exit 1
for name in 35_H1 38_TNFalpha; do
    R=$B/runs/size_$name
    mkdir -p "$R"
    ( while true; do echo "$(date +%T) $(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits)" >> "$R/gpu.log"; sleep 1; done ) &
    S=$!
    date +%T > "$R/start.txt"
    /usr/bin/time -v $B/env/bin/rfd4-generate \
        inference_experiment=quickstart \
        inputs=$B/src/data/benchmarks/ppi/ppi_bb_only/$name.cif.zst \
        out_dir="$R/out" precision=32 nn.tri_mult_backend=torch nn.attention_type=torch \
        num_replicates=2 batch_size=1 > "$R/run.log" 2> "$R/time.log"
    rc=$?
    kill $S
    echo "exit $rc" >> "$R/run.log"
    date +%T > "$R/end.txt"
done
echo ALL_DONE > $B/runs/size_tests2_done.txt
