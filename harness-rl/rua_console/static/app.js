const $ = (id) => document.getElementById(id);
const put = (id, text) => {
  $(id).textContent = text;
};

const txt = put;
let state = {},
  catalog = [],
  swapped = false,
  recording,
  lastChat = '',
  lastTools = '',
  flashTimer;
const phases = {
  ready: '场景就绪',
  loading: '正在初始化场景',
  running: '任务执行中',
  paused: '已暂停',
  ending: '正在停止',
  error: '运行异常',
};
const active = () => ['running', 'paused'].includes(state.phase);
function flash(x) {
  txt('toast', x);
  clearTimeout(flashTimer);
  flashTimer = setTimeout(() => txt('toast', ''), 5300);
}
async function post(path, body) {
  const res = await fetch(path, { method: 'POST', headers: { 'X-RUA': 'console' }, body });
  if (!res.ok) throw Error((await res.json()).error);
  return res.json();
}
async function send(cmd, extra = {}) {
  try {
    await post('/cmd', JSON.stringify({ cmd, generation: state.generation, ...extra }));
    return true;
  } catch (err) {
    flash(err.message);
    return false;
  }
}
async function submit(text) {
  if (!text.trim()) return;
  if (await send(state.phase === 'ready' ? 'run' : 'redirect', { text })) $('text').value = '';
}
$('pipToggle').onclick = () => {
  $('swap').hidden = !$('swap').hidden;
  txt('pipToggle', $('swap').hidden ? '显示小窗' : '隐藏小窗');
  $('pipToggle').setAttribute('aria-pressed', String(!$('swap').hidden));
};
$('big').onload = () =>
  txt(
    'sensor',
    (swapped ? 'WRIST' : 'HEAD') + ' · ' + $('big').naturalWidth + '×' + $('big').naturalHeight,
  );
function showImages() {
  const s = state;
  if (!s.xyz?.length) {
    $('big').removeAttribute('src');
    $('small').removeAttribute('src');
    return;
  }
  $('big').src = (swapped ? '/wrist' : '/head') + '?v=' + s.seq;
  $('small').src = (swapped ? '/head' : '/wrist') + '?v=' + s.seq;
  txt('other', swapped ? '主相机 ⇄' : '腕部相机 ⇄');
  txt('mainCam', swapped ? '腕部相机' : '主相机');
}
function tag(c) {
  return (
    c.suite.replace('libero_', '').toUpperCase() +
    ' / ' +
    String(c.task).padStart(2, '0') +
    ' · SEED ' +
    c.seed
  );
}
async function reset(i) {
  $('scene').value = state.scene;
  if (state.count && !confirm('将重置场景和当前对话，历史轨迹仍可回看。继续吗？')) return;
  stopMic();
  await send('load', { scene: i });
}
function gallery(key = '全部') {
  for (const b of $('filters').children) b.setAttribute('aria-pressed', String(b.dataset.key === key));
  $('tiles').replaceChildren();
  catalog.forEach((c, i) => {
    if (key !== '全部' && key !== c.category) return;
    const button = document.createElement('button'),
      image = new Image(),
      label = document.createElement('strong'),
      desc = document.createElement('small');
    image.src = '/scenes/' + c.tag + '.jpg';
    image.alt = c.name;
    label.textContent = c.name + (i === state.scene ? ' · 当前' : '');
    desc.textContent = tag(c);
    button.append(image, label, desc);
    if (i === state.scene) button.className = 'selected';
    button.onclick = () => {
      $('gallery').close();
      if (i !== state.scene) reset(i);
    };
    $('tiles').append(button);
  });
}
$('browse').onclick = () => {
  gallery();
  $('gallery').showModal();
};
$('dismiss').onclick = () => $('gallery').close();
$('scene').onchange = () => reset(Number($('scene').value));
$('resetScene').onclick = () => reset(state.scene);
$('quality').onchange = () => send('quality', { width: Number($('quality').value) });
$('fill').onclick = () => {
  $('text').value = state.task;
  $('text').focus();
};
for (const b of document.querySelectorAll('.commands button'))
  b.onclick = () => {
    $('text').value = b.dataset.text;
    $('text').focus();
  };
$('submit').onclick = () => submit($('text').value);
$('text').onkeydown = (e) => {
  if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) {
    e.preventDefault();
    $('submit').click();
  }
};
$('pause').onclick = () => send(state.phase === 'paused' ? 'resume' : 'pause');
$('end').onclick = () => send('stop');
$('swap').onclick = () => {
  swapped = !swapped;
  showImages();
};
$('swap').onkeydown = (e) => {
  if (['Enter', ' '].includes(e.key)) {
    e.preventDefault();
    $('swap').click();
  }
};
$('full').onclick = async () => {
  try {
    if (document.fullscreenElement) await document.exitFullscreen();
    else await $('screen').requestFullscreen();
  } catch {
    flash('当前浏览器暂不支持全屏');
  }
};
$('chatJump').onclick = () => $('conversation').scrollIntoView({ behavior: 'smooth' });
$('chatLatest').onclick = () => {
  $('chatRows').scrollTop = $('chatRows').scrollHeight;
};
function paint(s) {
  const changed = s.generation !== state.generation;
  const repaint = changed || s.seq !== state.seq;
  state = s;
  if (changed) {
    $('text').value = '';
    swapped = false;
    stopMic();
  }
  const ready = s.phase === 'ready',
    live = active(),
    canReset = ready || s.phase === 'error';
  if (repaint) showImages();
  $('idle').hidden = !!s.xyz;
  $('swap').style.visibility = s.xyz ? 'visible' : 'hidden';
  $('scene').value = s.scene;
  $('browse').disabled = $('scene').disabled = $('resetScene').disabled = !canReset;
  $('quality').disabled = !ready;
  if (s.width) $('quality').value = s.width;
  $('fill').disabled = !s.task;
  $('pause').disabled = $('end').disabled = !live;
  $('submit').disabled = !ready && !live;
  $('mic').disabled = !recording && !ready && !live;
  txt('phase', phases[s.phase]);
  $('phase').className = 'push state ' + (s.phase === 'error' ? 'bad' : ready ? 'ok' : '');
  txt('suite', 'LIBERO · ' + tag(catalog[s.scene]));
  txt('session', '已执行 ' + s.count + ' 条 · 累计 ' + (s.total_steps + (live ? s.step : 0)) + ' 步');
  txt('model', s.model || '正在连接');
  txt('locator', s.locator === 'depth' ? 'VLM + 深度连通' : s.locator === 'sam3' ? 'SAM 3' : '');
  txt('frame', 'LIBERO / ' + String(s.step).padStart(3, '0'));
  txt('pos', s.xyz?.map((x) => x.toFixed(3)).join(' · ') || '—');
  txt('grip', s.opening == null ? '—' : Math.round(s.opening * 100) + '%');
  txt('step', s.step + ' / ' + (s.limit || '—'));
  txt('turn', s.turn || '—');
  txt('task', s.task || '正在加载…');
  txt('action', live ? '中途改令' : s.count ? '执行下一条' : '执行任务');
  txt('pause', s.phase === 'paused' ? '▷　继续' : 'Ⅱ　暂停');
  $('continuity').hidden = !s.count && !live;
  txt('continuity', live ? '执行中 · 新指令会打断当前计划' : '现场已保留 · 直接发送下一条指令');
  txt(
    'result',
    s.phase === 'error' ? '仿真连接已断开，请重置场景。' : live ? s.tool || '' : s.chat.at(-1)?.[1] || '',
  );
  const chat = JSON.stringify(s.chat);
  if (chat !== lastChat) {
    lastChat = chat;
    const box = $('chatRows'),
      stick = box.scrollHeight - box.clientHeight - box.scrollTop < 50;
    box.replaceChildren(
      ...s.chat.map(([who, text]) => {
        const el = document.createElement('div'),
          b = document.createElement('strong');
        b.textContent = who;
        el.className = 'entry';
        el.append(b, text);
        return el;
      }),
    );
    txt('turnsInfo', s.chat.length + ' 条');
    if (stick) box.scrollTop = box.scrollHeight;
  }
  const calls = JSON.stringify(s.activity);
  if (lastTools !== calls) {
    lastTools = calls;
    $('log').replaceChildren(
      ...s.activity.map((text) => {
        const l = document.createElement('div');
        l.textContent = text;
        return l;
      }),
    );
    $('log').scrollTop = $('log').scrollHeight;
  }
  telemetry(s);
  window.traceRefresh(s);
}
async function poll() {
  try {
    paint(await (await fetch('/state', { cache: 'no-store' })).json());
  } catch (e) {
    console.error(e);
    txt('phase', '正在重连');
  }
  setTimeout(poll, active() ? 140 : 600);
}
async function init() {
  catalog = await (await fetch('/scenes.json')).json();
  catalog.forEach((c, i) => $('scene').append(new Option(c.name, i)));
  for (const key of ['全部', ...new Set(catalog.map((c) => c.category))]) {
    const el = document.createElement('button');
    el.textContent = key;
    el.dataset.key = key;
    el.onclick = () => gallery(key);
    $('filters').append(el);
  }
  poll();
}
function stopMic() {
  const r = recording;
  if (!r) return;
  recording = null;
  r.stream.getTracks().forEach((t) => t.stop());
  r.ctx.close();
  if (r.id) post('/voice/close/' + r.id, 'x').catch(() => {});
  $('mic').setAttribute('aria-pressed', 'false');
  put('micText', '开启实时语音');
  $('lang').disabled = false;
}
async function onWords(r, e) {
  const text = e.text.trim();
  put('transcript', text);
  if (!text) return;
  const live = ['running', 'paused'].includes(state.phase);
  const halt = /^(stop|pause|wait|hold on|暂停|停止|停下|等一下)/i.test(text);
  if (!e.final) {
    if (
      $('auto').checked &&
      state.phase === 'running' &&
      e.confident &&
      r.brake !== e.id &&
      (halt || /^(actually|instead|改成|不对|改为)/i.test(text))
    ) {
      r.brake = e.id;
      await send('pause');
    }
    return;
  }
  $('text').value = text;
  if (!$('auto').checked || !e.confident || e.review) return;
  if (halt) {
    if (state.phase === 'running') await send('pause');
    return;
  }
  if (/^(resume|continue|继续|恢复)[。.!！]?$/i.test(text)) {
    if (state.phase === 'paused') await send('resume');
    return;
  }
  if (live || state.phase === 'ready') await submit(text);
}
async function pump(r) {
  if (r.sending) return;
  r.sending = true;
  try {
    while (r === recording && r.queue.length) {
      const batch = r.queue.splice(0, 8),
        raw = new Int16Array(batch.length * 1024);
      batch.forEach((a, i) => raw.set(a, 1024 * i));
      const msg = await post('/voice/feed/' + r.id + '/' + r.offset, raw.buffer);
      if (r !== recording) return;
      r.offset += raw.length / 512;
      for (const e of msg.events) await onWords(r, e);
    }
  } catch (e) {
    if (r === recording) {
      stopMic();
      flash(e.message);
    }
  } finally {
    r.sending = false;
  }
}
$('mic').onclick = async () => {
  if (recording) {
    stopMic();
    return;
  }
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    const r = (recording = { stream, ctx: new AudioContext(), queue: [], offset: 0 });
    $('lang').disabled = true;
    put('micText', '关闭麦克风');
    $('mic').setAttribute('aria-pressed', 'true');
    put('error', '');
    put('transcript', '正在加载本地语音模型…');
    await r.ctx.audioWorklet.addModule('/pcm.js');
    const { session } = await post('/voice/open/' + $('lang').value, 'x');
    if (recording !== r) {
      await post('/voice/close/' + session, 'x');
      return;
    }
    r.id = session;
    put('transcript', '正在聆听…');
    r.proc = new AudioWorkletNode(r.ctx, 'mic-frames');
    r.proc.port.onmessage = ({ data }) => {
      if (r !== recording) return;
      if (r.queue.length >= 32) {
        stopMic();
        flash('识别积压，已关闭麦克风');
        return;
      }
      r.queue.push(data);
      pump(r);
    };
    r.ctx.createMediaStreamSource(stream).connect(r.proc).connect(r.ctx.destination);
    await r.ctx.resume();
    stream.getAudioTracks()[0].onended = stopMic;
  } catch (e) {
    stopMic();
    flash(e.message);
  }
};
window.addEventListener('pagehide', stopMic);
window.addEventListener('DOMContentLoaded', init);
