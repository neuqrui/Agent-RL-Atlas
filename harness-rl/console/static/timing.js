const sec = (v) => (v == null ? '—' : v.toFixed(2) + ' s'),
  ms = (v) => (v == null ? '—' : v.toFixed(1) + ' ms');
const pair = (x, y) => (x == null ? '—' : x.toFixed(1) + ' / ' + ms(y));
let lastTimed = performance.now(),
  historyKey = null;
$('expandTime').onclick = () => {
  const panel = $('timingDetails');
  panel.hidden = !panel.hidden;
  $('expandTime').setAttribute('aria-expanded', String(!panel.hidden));
  txt('expandTime', panel.hidden ? '计时详情 ﹀' : '收起详情 ︿');
};
function timingMessage(s, t, stale) {
  if (s.phase === 'ending' && t.action === 'stop') {
    if (stale) return '仿真端已确认停止动作，正在等待本轮结束。收尾期间暂停计时估算，结束后校准。';
    if (!stale) return '仿真端已确认停止动作，正在等待本轮结束并保留现场。';
  }
  if (stale) return '已 ' + sec(t.silence_s) + ' 未收到仿真端的更新，策略计时暂缓，恢复后校准。';
  if (s.phase === 'ending') return '已发送停止指令，等待仿真端确认。';
  if (t.sleep_s > 0)
    return '本机休眠 ' + sec(t.sleep_s) + '，与远端任务可能重叠。本轮通信数据不适合用于测速。';
  if (t.edge_ms > 1000) return '任务首尾等待超过 1 秒，请检查通信往返和画面延迟的 P95。';
  return '';
}
function clocks() {
  const t = state.timing;
  if (!t) return;
  const d = t.counting ? Math.min(1, (performance.now() - lastTimed) / 1000) : 0;
  const total = t.total_s == null ? null : t.total_s + d,
    wait = t.wait_s == null ? null : t.wait_s + (t.waiting ? d : 0);
  const stale = t.counting && t.silence_s >= 2.5;
  const policy = t.policy_s == null ? null : t.policy_s + (t.live && !stale ? d : 0),
    hold = t.pause_s + (t.live && t.paused && !stale ? d : 0);
  const alertText = timingMessage(state, t, stale);
  $('timeWarning').hidden = !alertText;
  txt('timeWarning', alertText);
  const work = policy == null ? null : Math.max(0, policy - hold);
  txt('total', sec(total));
  txt('net', sec(work));
  txt('held', sec(policy == null ? null : hold));
  txt('warming', sec(wait));
  txt('sshLabel', (state.via_ssh ? 'SSH 往返' : '本机往返') + (t.run ? ' · 中位' : ''));
  txt('frameLabel', t.run ? '画面估计 · 中位' : '画面传输 · 估计');
  txt('rtt', ms(t.counting || t.total_s == null ? t.ssh_ms : t.ssh_p50_ms));
  txt('lag', ms(t.counting ? t.frame_ms : t.frame_p50_ms));
  txt('elapsed', t.counting ? '计时中' : total == null ? '' : '总耗时 ' + sec(total));
  txt(
    'timingPhase',
    t.counting
      ? '实时估算 · 结束后校准'
      : total == null
        ? '等待提交'
        : t.run
          ? '已结算 · 往返和画面显示中位数'
          : '未完整结束',
  );
  txt('policy', sec(policy));
  txt('setup', sec(t.setup_finish_s));
  txt('edge', ms(t.edge_ms));
  const widths = [wait || 0, work || 0, hold, t.setup_finish_s || 0, (t.edge_ms || 0) / 1000];
  for (let i = 0; i < widths.length; i++)
    $('parts').children[i].style.width = total ? Math.max(0, (100 * widths[i]) / total) + '%' : '0%';
}
for (const [name, color] of [
  ['等待下发', '#ffcb78'],
  ['策略扣暂停', '#69ebbb'],
  ['暂停', '#d0a2ff'],
  ['准备收尾', '#84adff'],
  ['首尾通信', '#ff8e92'],
]) {
  const el = document.createElement('span');
  el.title = name;
  el.style.background = color;
  $('parts').append(el);
  const key = document.createElement('span');
  key.textContent = name;
  key.style.setProperty('--part', color);
  $('timekey').append(key);
}
setInterval(clocks, 100);
function telemetry(s) {
  const t = s.timing;
  if (!t) return;
  lastTimed = performance.now();
  clocks();
  txt('asleep', sec(t.total_s == null ? null : t.sleep_s));
  txt('remoteTime', sec(t.remote_s));
  txt('firstMotion', sec(t.first_step_s));
  txt('preview', sec(t.preview_s));
  txt('write', ms(t.frame_write_s * 1000));
  txt('rttstats', pair(t.ssh_p50_ms, t.ssh_p95_ms));
  txt('lagstats', pair(t.frame_p50_ms, t.frame_p95_ms));
  txt(
    'cmdtime',
    ({ run: '下发 ', pause: '暂停 ', resume: '继续 ', redirect: '改令 ', stop: '结束 ' }[t.action] || '') +
      ms(t.last_cmd_ms),
  );
  txt('vol', t.wire_mib.toFixed(2) + ' MiB');
  txt('samples', ' 本轮采样 ' + t.rtt_samples + ' 次往返、' + t.frame_samples + ' 条画面消息。');
  const key = JSON.stringify(s.recent);
  if (key === historyKey) return;
  historyKey = key;
  const box = $('prev');
  box.replaceChildren();
  for (const r of [...s.recent].reverse()) {
    const row = document.createElement('tr');
    const verdict =
      {
        success: '成功',
        unsolved: '未达标',
        custom: '自定义',
        cancelled: '取消',
        aborted: '终止',
        error: '异常',
        model_error: '加载失败',
        model_exit: '服务退出',
        disconnect: '断开',
      }[r.result] || r.result;
    for (const val of [
      r.date.slice(5) + ' · ' + (r.planner || ''),
      catalog[r.scene]?.name || '—',
      verdict + (r.timing_note ? ' · 休眠' : ''),
      r.timing_note === 'legacy_sleep' ? '—' : sec(r.total_s),
      sec(r.active_s),
      sec(r.wait_s),
      ...(r.timing_note ? ['—', '—', '—'] : [ms(r.edge_ms), ms(r.ssh_p50_ms), ms(r.frame_p50_ms)]),
    ]) {
      const cell = document.createElement('td');
      cell.textContent = val;
      row.append(cell);
    }
    box.append(row);
  }
  if (!s.recent.length) {
    const row = box.insertRow();
    const cell = row.insertCell();
    cell.colSpan = 9;
    cell.textContent = '还没有已结束的任务';
  }
}
