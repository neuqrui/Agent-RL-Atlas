#!/usr/bin/env bash
# The domain selects data, a runner and the recipe. Both share one trainer.
set -euo pipefail
root=$(cd "$(dirname "$0")" && pwd)
cd "$root"
usage(){ echo "Usage: bash run.sh {office|rua} {prepare|demos|sft|plan|config|rl} [overrides...]" >&2; exit 2; }
[[ $# -ge 2 ]] || usage
domain=$1; stage=$2; shift 2
case "$domain" in office|rua) ;; *) usage ;; esac
ua="$root/.deps/uni-agent"
export PYTHONPATH="$root:$ua:$ua/verl${PYTHONPATH:+:$PYTHONPATH}"
py="${PYTHON:-python3}"
work="${WORK_DATA:-$root/data/$domain}"
export PYRUA_ROOT="${PYRUA_ROOT:-$root/.deps/coder}"
pipeline="${DATA_SYNTHESIS:-$root/.deps/synthesis}/data-synthesis/office-task-pipeline"
export TOKENIZERS_PARALLELISM=false VLLM_USE_FLASHINFER_SAMPLER=0
export PYTORCH_CUDA_ALLOC_CONF="${PYTORCH_CUDA_ALLOC_CONF:-expandable_segments:True}"
case "$domain:$stage" in
  office:prepare) exec "$py" -m training.office.prepare "$work" "$@" ;;
  rua:prepare) exec "$py" -m training.rua.pro "$PYRUA_ROOT/eval/protocols/libero_pro.tsv" "$work/rl" ;;
  rua:demos) exec "$py" -m training.rua.sft --pyrua-root "$PYRUA_ROOT" --val-ratio 0.05 --output "$work/sft.parquet" --val-output "$work/sft-val.parquet" --input-dirs "$@" ;;
esac
sft_out="${SFT_OUT:-$root/runs/$domain/sft}"
if [[ "$domain" == office ]]; then
    init=168; batch=8; length=98304; workers=4; sft_workers=2
    thinking=True; fused=True; temp=1.0; freq=-1
    prompt_limit=8192; response_limit=88064; turn_limit=8192
    prompts=8; mini=8; epochs=3; steps=null; save_freq=1; mem=0.50; seqs=32
    task_root="$work/train"
    export ROLLOUT_CONCURRENCY="${ROLLOUT_CONCURRENCY:-32}" OPENCODE_DISABLE_PRUNE=1
    export GRPO_LENGTH_TURN_PENALTY_MAX="${GRPO_LENGTH_TURN_PENALTY_MAX:-0.10}"
    export GRPO_LENGTH_TURN_PENALTY_QUANTILE=0.25 GRPO_LENGTH_TURN_PENALTY_POS_THRESHOLD=0.50
    sft_opts=("data.custom_cls.path=$root/training/office/dataset.py" data.custom_cls.name=Qwen35MultiTurnSFTDataset model.use_fused_kernels=true)
else
    init=61; batch=16; length=36864; workers=2; sft_workers=4
    thinking=False; fused=False; temp=0.7; freq=5
    prompt_limit=12288; response_limit=24576; turn_limit=2048
    prompts=32; mini=16; epochs=5; steps=40; save_freq=5; mem=0.18; seqs=16
    export ROLLOUT_CONCURRENCY="${ROLLOUT_CONCURRENCY:-16}" GRPO_LENGTH_TURN_PENALTY_MAX=0
    sam3_endpoint="${SAM3_ENDPOINT:-127.0.0.1:8455}"
    libero_env="${LIBERO_ENV:-$PYRUA_ROOT/.envs/libero}"
    max_turns=30; max_replies=40; render_mode=cpu
    export VAL_FILE="${VAL_FILE:-$work/rl/val.parquet}"
    sft_opts=("data.val_files=$work/sft-val.parquet")
fi
if [[ "$stage" == sft ]]; then
    : "${MODEL_PATH:?Set MODEL_PATH to your base checkpoint}"
    [[ -s "$work/sft.parquet" && -f "$MODEL_PATH/config.json" ]] || { echo "Missing SFT data or checkpoint" >&2; exit 2; }
    exec "$py" -m torch.distributed.run --standalone --nnodes=1 --nproc_per_node="${GPUS:-$sft_workers}" -m verl.trainer.sft_trainer \
        "data.train_files=$work/sft.parquet" data.messages_key=messages data.tools_key=tools \
        data.enable_thinking_key=enable_thinking data.pad_mode=no_padding data.use_dynamic_bsz=true \
        data.max_length="$length" data.truncation=right data.max_token_len_per_gpu="$length" \
        data.train_batch_size="$batch" data.micro_batch_size_per_gpu=1 model.path="$MODEL_PATH" \
        model.trust_remote_code=true model.use_remove_padding=true model.enable_gradient_checkpointing=true \
        engine=fsdp engine.strategy=fsdp2 engine.dtype=bfloat16 engine.ulysses_sequence_parallel_size=1 \
        optim.lr="${LR:-1e-5}" optim.weight_decay=0.01 optim.lr_scheduler_type=cosine optim.lr_warmup_steps_ratio=0.05 \
        'checkpoint.save_contents=[model,optimizer,extra,hf_model]' trainer.default_local_dir="$sft_out" \
        trainer.project_name=harness-rl trainer.experiment_name="$domain-sft" 'trainer.logger=[console]' \
        trainer.total_epochs=3 trainer.save_freq=after_each_epoch trainer.test_freq=-1 \
        trainer.n_gpus_per_node="${GPUS:-$sft_workers}" "${sft_opts[@]}" "$@"
fi
case "$stage" in plan|config|rl) ;; *) usage ;; esac
gpus=${GPUS:-$workers}; prompts=${TRAIN_PROMPTS:-$prompts}; rollouts=${ROLLOUTS:-8}
mini=${MINI_BATCH:-$mini}; steps=${TOTAL_STEPS:-$steps}
((gpus>0 && prompts>0 && mini>0 && rollouts>=2 && prompts%mini==0 && mini*rollouts%gpus==0)) || { echo 'Invalid group or minibatch size' >&2;exit 2; }
checkpoint="${MODEL_PATH:-$sft_out/global_step_${init}/huggingface}"
train_file="$work/rl/train.parquet"
run_dir="${RUN_DIR:-$root/runs/$domain/rl-$(date +%Y%m%d-%H%M%S)}"
warmup_batches=1; resume_mode=disable; compile_fsdp=True; eager=False
context=$((prompt_limit+response_limit))
export TEMPERATURE="${TEMPERATURE:-$temp}"
args=(
    trainer.project_name=harness-rl trainer.experiment_name="$domain-grpo" "trainer.logger=${LOGGER:-[console]}"
    "trainer.test_freq=$freq" "+data.apply_chat_template_kwargs.enable_thinking=$thinking"
    algorithm.norm_adv_by_std_in_grpo=True "actor_rollout_ref.model.use_fused_kernels=$fused"
    "actor_rollout_ref.actor.ppo_mini_batch_size=$mini"
    'actor_rollout_ref.actor.checkpoint.save_contents=[model,optimizer,extra,hf_model]'
    'actor_rollout_ref.actor.checkpoint.load_contents=[model,optimizer,extra]'
    "actor_rollout_ref.rollout.gpu_memory_utilization=${GPU_MEM_UTIL:-$mem}"
    "actor_rollout_ref.rollout.max_num_seqs=$seqs" "actor_rollout_ref.rollout.max_num_batched_tokens=$((seqs*512))"
    "actor_rollout_ref.rollout.temperature=$TEMPERATURE" "actor_rollout_ref.rollout.top_p=${TOP_P:-1.0}"
)
source training/options.sh
source "training/$domain/options.sh"
if [[ "$stage" == plan ]]; then printf '%s\n' "${args[@]}" "$@";exit 0;fi
if [[ "$stage" == config ]]; then
    CUDA_VISIBLE_DEVICES="" exec "$py" -m verl.trainer.main_ppo --cfg job --resolve "${args[@]}" "$@"
fi
for f in "$checkpoint/config.json" "$train_file" "${VAL_FILE:-$train_file}";do
    [[ -s "$f" ]] || { echo "Missing $f" >&2;exit 2; }
done
if [[ "$domain" == office ]]; then
    [[ -f "$pipeline/infer.py" && -d "$task_root" ]] || { echo "Install Office runner and extract tasks first" >&2;exit 2; }
    "$py" -c 'from training.office.splits import training_ids; import sys,pathlib; training_ids(pathlib.Path(sys.argv[1]))' "$work"
else
    [[ -x "$libero_env/bin/python" ]] || { echo 'Set LIBERO_ENV first' >&2; exit 2; }
    "$py" -c 'import socket,sys; h,p=sys.argv[1].rsplit(":",1); socket.create_connection((h,int(p)),timeout=5).close()' "$sam3_endpoint"
fi
mkdir -p "$(dirname "$run_dir")"
mkdir "$run_dir"
"$py" -u -m verl.trainer.main_ppo "${args[@]}" "$@" 2>&1 | tee "$run_dir/train.log"
