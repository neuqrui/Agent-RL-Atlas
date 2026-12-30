# Uni-Agent for Office and RUA

Office and RUA share the [Uni-Agent Python package](uni_agent/). The [training launcher](../run.sh) puts this checkout and the local veRL workspace on `PYTHONPATH` for both tasks. Run [setup and training commands](../README.md) from `harness-rl/`.

| Component | Code | Role |
|---|---|---|
| Training integration | [entry.py](uni_agent/framework/entry.py) and [task_runner.py](uni_agent/framework/task_runner.py) | Dispatch rollouts to the [office runner](../training/office/runner.py) or the [robot runner](../training/rua/runner.py). |
| Model requests | [gateway](uni_agent/gateway/) | Route requests and track the conversation across tool calls. |
| Tool messages | [openai_chat.py](uni_agent/gateway/adapters/openai_chat.py) and [codec.py](uni_agent/gateway/session/codec.py) | Normalize reasoning fields and encode tool history for multi-turn requests. |
| Sampling | [session.py](uni_agent/gateway/session/session.py) and [framework.py](uni_agent/framework/framework.py) | Keep sampled token distributions aligned through rollbacks, then prepare the tensors used by [RUA Score Centering](../training/rua/sc_heads.py). |

## Source and changes

Based on [verl-project/uni-agent at fbed8b5](https://github.com/verl-project/uni-agent/tree/fbed8b542c190049ee8daab1dacb37eebaf83f1b), distributed under [Apache-2.0](LICENSE). This directory includes the upstream Python package, dependency metadata, lockfile and [gateway tests](tests/uni_agent/gateway/). The upstream examples, documentation site and unrelated test suites are omitted.

Agent-RL-Atlas modified the two tool message files and the two sampling files linked above, plus [the adapter regression test](tests/uni_agent/gateway/adapters/test_openai_adapter.py). Those changes are included in the source. Only veRL needs the [separate training patches](../training/patches/).

To run the gateway adapter tests after installing the training environment, run the following from this directory.

```bash
uv run --frozen --no-sync --with pytest python -m pytest tests/uni_agent/gateway/adapters/test_openai_adapter.py
```
