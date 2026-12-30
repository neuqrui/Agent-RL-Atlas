"""Keep processed sampler heads on generated tokens only, indexed by response position."""

import numpy as np


def append_turn(buffer, output, k):
    ids = np.asarray(output.extra_fields["response_topk_ids"], dtype=np.int32)
    lp = np.asarray(output.extra_fields["response_topk_log_probs"], dtype=np.float32)
    n = len(output.token_ids)
    if not n:
        return
    start = len(buffer.response_ids) - n
    if (
        start < 0
        or list(output.token_ids) != buffer.response_ids[start:]
        or not all(buffer.response_mask[start:])
    ):
        raise ValueError("SC continuous-token response is not an append")
    if (
        ids.shape != (n, k)
        or lp.shape != ids.shape
        or not np.isfinite(np.exp(lp)).all()
    ):
        raise ValueError(f"SC invalid head {ids.shape} vs {(n, k)}")
    if (ids < 0).any() or (np.diff(np.sort(ids, axis=-1), axis=-1) == 0).any():
        raise ValueError("SC malformed top-k IDs")
    keep = ids == np.asarray(output.token_ids)[:, None]
    chosen = np.asarray(output.log_probs)
    inside = keep.any(1)
    if not np.isfinite(chosen).all() or not np.allclose(
        np.where(keep, lp, -np.inf).max(1)[inside], chosen[inside], atol=0.003
    ):
        raise ValueError("SC head inconsistent with sampled logprob")
    mass = np.exp(lp).sum(1)
    if (mass > 1.005).any() or (mass <= 0).any():
        raise ValueError("SC malformed sampler head mass")
    lp = np.where(np.isneginf(lp), -1e9, lp)
    buffer.sc_chunks.append((start, ids, lp))


def materialize(trajectory, chunks, k):
    from verl.trainer.ppo.score_centering import dummy_rollout_topk
    import torch

    p = len(trajectory.prompt_ids)
    n = len(trajectory.response_ids)
    if p < 1:
        raise ValueError("SC requires a nonempty prompt")
    ids, lp = dummy_rollout_topk(p + n, k)
    covered = np.zeros(n, dtype=bool)
    for start, t, v in chunks:
        end = start + len(t)
        if start < 0 or end > n or covered[start:end].any():
            raise ValueError("SC stale chunk")
        ids[p - 1 + start : p - 1 + end] = torch.tensor(t)
        lp[p - 1 + start : p - 1 + end] = torch.tensor(v)
        covered[start:end] = True
    if not np.array_equal(covered, np.asarray(trajectory.response_mask, dtype=bool)):
        raise ValueError("SC sampler head alignment failed")
    return ids, lp
