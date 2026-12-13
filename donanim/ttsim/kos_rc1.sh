#!/bin/bash
# kullanim: kos.sh AD ADIM BLOK BOYUT BAS DIZI BATCH TOHUM
D=$HOME/odak/ttsim_deneme; R=$D/kosu/$1; rm -rf "$R"; mkdir -p $R; . $D/duman_testi/ortam_bh.sh
cat > $R/model.yaml <<M
transformer_config:
  model_type: "gpt2"
  num_heads: $5
  embedding_dim: $4
  dropout_prob: ${DROP:-0.0}
  num_blocks: $3
  max_sequence_length: $6
  positional_embedding_type: trainable
  model_path: "$R/agirlik"
  experimental:
    use_composite_layernorm: false
M
cat > $R/egitim.yaml <<M
training_config:
  project_name: "ttsim"
  seed: $8
  model_save_interval: 1000
  batch_size: $7
  max_steps: $2
  use_clip_grad_norm: false
  clip_grad_norm_max_norm: 1.0
  data_path: "$D/tt-metal-rc1/data/shakespeare.txt"
  model_config: "$R/model.yaml"
  optimizer: {type: AdamW, lr: 0.0003, beta1: 0.9, beta2: 0.999, epsilon: 1.0e-8, weight_decay: 0.01, amsgrad: false, stochastic_rounding: false}
device_config: {enable_ddp: false, mesh_shape: [1,1]}
eval_config: {repetition_penalty: 1.0, temperature: 0.7, top_k: 50, top_p: 1.0}
M
export TT_METAL_SIMULATOR=$D/sim_v3/${ARCH}/libttsim.so TT_METAL_CACHE=$D/onbellek/rc1_${ARCH} TT_METAL_RUNTIME_ROOT=$D/tt-metal-rc1 TT_METAL_HOME=$D/tt-metal-rc1
cd $D/tt-metal-rc1
( time timeout ${SURE:-540} nice -n 19 ionice -c3 ${PIN-taskset -c 0,1} ./build_Release/tt-train/sources/examples/nano_gpt/nano_gpt --config $R/egitim.yaml ) > $R/log 2>&1; echo "$1 cikis=$?"
grep -aE 'Step:|Steps training|ERROR|TT_THROW|TT_FATAL|terminate|what\(\)|^real|parameters|Seed' $R/log | cut -c1-220
find $R -path '*agirlik*' -type f -exec sha256sum {} + | sed "s#$R/##" | sort -k2 | head -5; echo "TUM: $(find $R -path '*agirlik*' -type f | sort | xargs -r cat | sha256sum | cut -c1-64) $(find $R -path '*agirlik*' -type f | wc -l) dosya"
