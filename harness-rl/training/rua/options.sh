args+=(
    actor_rollout_ref.actor.loss_agg_mode=seq-mean-token-mean
    ++actor_rollout_ref.rollout.custom.agent_framework.default_runner=robot
    ++actor_rollout_ref.rollout.custom.agent_framework.agent_runners.robot.runner_fqn=training.rua.runner.run_robot_episode
    ++actor_rollout_ref.rollout.custom.agent_framework.agent_runners.robot.dispatch_mode=ray_task
    ++actor_rollout_ref.rollout.custom.agent_framework.agent_runners.robot.trajectory_selection.custom_select_function.path=pkg://training.rua.runner
    ++actor_rollout_ref.rollout.custom.agent_framework.agent_runners.robot.trajectory_selection.custom_select_function.name=select_robot_work_trajectory
    "++actor_rollout_ref.rollout.custom.agent_framework.agent_runners.robot.max_concurrent_sessions=${ROLLOUT_CONCURRENCY:-$((gpus * 4))}"
    "++actor_rollout_ref.rollout.custom.agent_framework.agent_runners.robot.runner_kwargs.libero_env=$libero_env"
    "++actor_rollout_ref.rollout.custom.agent_framework.agent_runners.robot.runner_kwargs.sam3_endpoint=$sam3_endpoint"
    "++actor_rollout_ref.rollout.custom.agent_framework.agent_runners.robot.runner_kwargs.rollout_dir=$run_dir/rollouts"
    "++actor_rollout_ref.rollout.custom.agent_framework.agent_runners.robot.runner_kwargs.model_name=${MODEL_NAME:-PyRUA-Coder-1.0}"
    "++actor_rollout_ref.rollout.custom.agent_framework.agent_runners.robot.runner_kwargs.max_turns=$max_turns"
    "++actor_rollout_ref.rollout.custom.agent_framework.agent_runners.robot.runner_kwargs.max_replies=$max_replies"
    "++actor_rollout_ref.rollout.custom.agent_framework.agent_runners.robot.runner_kwargs.turn_tokens=$turn_limit"
    "++actor_rollout_ref.rollout.custom.agent_framework.agent_runners.robot.runner_kwargs.temperature=${TEMPERATURE:-1.0}"
    "++actor_rollout_ref.rollout.custom.agent_framework.agent_runners.robot.runner_kwargs.top_p=${TOP_P:-1.0}"
    "++actor_rollout_ref.rollout.custom.agent_framework.agent_runners.robot.runner_kwargs.top_k=${TOP_K:--1}"
    "++actor_rollout_ref.rollout.custom.agent_framework.agent_runners.robot.runner_kwargs.nudges=${NUDGES:-2}"
    "++actor_rollout_ref.rollout.custom.agent_framework.agent_runners.robot.runner_kwargs.timeout=${EPISODE_TIMEOUT:-600}"
    "++actor_rollout_ref.rollout.custom.agent_framework.agent_runners.robot.runner_kwargs.episode_end=${EPISODE_END:-finish}"
    "++actor_rollout_ref.rollout.custom.agent_framework.agent_runners.robot.runner_kwargs.render_mode=$render_mode"
    "++actor_rollout_ref.rollout.custom.agent_framework.agent_runners.robot.runner_kwargs.reward_mode=${REWARD_MODE:-strict}"
)

# Score centering requires the processed top-32 and sampled log probabilities.
args+=(
  actor_rollout_ref.rollout.top_k=-1
  actor_rollout_ref.ref.fsdp_config.param_offload=True
  actor_rollout_ref.model.enable_activation_offload=True
  "++actor_rollout_ref.rollout.engine_kwargs.vllm.kv_cache_memory_bytes=${KV_CACHE_BYTES:-16106127360}"
  actor_rollout_ref.actor.kl_loss_coef=0.0
  trainer.max_actor_ckpt_to_keep=8
  actor_rollout_ref.rollout.multi_turn.format=
  actor_rollout_ref.rollout.topk_log_probs=32
  algorithm.rollout_correction.bypass_mode=True algorithm.rollout_correction.loss_type=reinforce
  algorithm.rollout_correction.rollout_is=null algorithm.rollout_correction.score_centering=True
  actor_rollout_ref.actor.policy_loss.loss_mode=bypass_mode
  +actor_rollout_ref.actor.policy_loss.rollout_correction.bypass_mode=True
  +actor_rollout_ref.actor.policy_loss.rollout_correction.loss_type=reinforce
  +actor_rollout_ref.actor.policy_loss.rollout_correction.rollout_is=null
  +actor_rollout_ref.actor.policy_loss.rollout_correction.rollout_is_threshold=2.0
  +actor_rollout_ref.actor.policy_loss.rollout_correction.score_centering=True
  actor_rollout_ref.actor.entropy_from_logits_with_chunking=True actor_rollout_ref.ref.entropy_from_logits_with_chunking=True
)
