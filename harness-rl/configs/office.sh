# Sourced by run.sh after choosing the data and dependency paths.
init=168; batch=8; length=98304; workers=4; sft_workers=2
thinking=True; fused=True; temp=1.0; freq=-1
prompt_limit=8192; response_limit=88064; turn_limit=8192
prompts=8; mini=8; epochs=3; steps=null; save_freq=1; mem=0.50; seqs=32
task_root="$work/train"
export ROLLOUT_CONCURRENCY="${ROLLOUT_CONCURRENCY:-32}" OPENCODE_DISABLE_PRUNE=1
export GRPO_LENGTH_TURN_PENALTY_MAX="${GRPO_LENGTH_TURN_PENALTY_MAX:-0.10}"
export GRPO_LENGTH_TURN_PENALTY_QUANTILE=0.25 GRPO_LENGTH_TURN_PENALTY_POS_THRESHOLD=0.50
sft_opts=("data.custom_cls.path=$root/training/office/dataset.py" data.custom_cls.name=Qwen35MultiTurnSFTDataset model.use_fused_kernels=true)
