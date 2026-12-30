# Sourced by run.sh after choosing the data and dependency paths.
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
