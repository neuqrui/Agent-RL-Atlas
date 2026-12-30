(() => {
  const panel = $('trace'),
    list = $('trList'),
    intro = $('trIntro'),
    nav = $('trNav'),
    body = $('trBody'),
    select = $('trRun'),
    follow = $('trFollow');
  const entry = new URLSearchParams(location.search);
  let firstLink = entry.has('run');
  if (firstLink) follow.checked = false;
  let selected = '',
    lastList = '',
    lastRev = '',
    activeRun = '',
    loading = false,
    pending = null,
    viewRun = '',
    tab = false,
    oldY = 0;
  const json = (x) => JSON.stringify(x, null, 2);
  function node(tag, cls = '', text = '') {
    const n = document.createElement(tag);
    n.className = cls;
    n.textContent = text;
    return n;
  }
  function button(label, fn, cls = '') {
    const b = node('button', cls, label);
    b.onclick = fn;
    return b;
  }
  function details(label, make) {
    const d = node('details');
    d.append(node('summary', '', label));
    d.ontoggle = () => {
      if (d.open && d.childElementCount === 1) make(d);
    };
    return d;
  }
  function code(label, value, python = false) {
    const box = node('div', 'trCode'),
      bar = node('div', 'trLine', label),
      pre = node('pre');
    const copy = button('复制', async () => {
      try {
        await navigator.clipboard.writeText(value);
        copy.textContent = '已复制';
      } catch {
        flash('请选中文字复制');
      }
      setTimeout(() => (copy.textContent = '复制'), 1500);
    });
    bar.append(copy);
    box.append(bar, pre);
    if (!python) pre.textContent = value;
    else
      for (const piece of value.split(/(#[^\n]*|'(?:[^'\\]|\\.)*'|"(?:[^"\\]|\\.)*"|\brobo\.\w+)/g)) {
        const cls = piece.startsWith('#')
          ? 'trComment'
          : /^['"]/.test(piece)
            ? 'trString'
            : piece.startsWith('robo.')
              ? 'trFn'
              : '';
        pre.append(cls ? node('span', cls, piece) : document.createTextNode(piece));
      }
    return box;
  }
  function parts(items) {
    return (items || []).flatMap((x) =>
      Array.isArray(x.content) ? x.content : [{ text: x.content || '' }],
    );
  }
  function photos(items) {
    return parts(items).filter((p) => p.image_ref);
  }
  function words(items) {
    return parts(items)
      .map((p) => p.text)
      .filter(Boolean)
      .join('\n');
  }
  function pictures(items, run) {
    const box = node('div', 'trImages');
    for (const [i, item] of photos(items).entries()) {
      const name = item.image_ref,
        src = '/trace/' + run + '/' + encodeURIComponent(name);
      const btn = button(
        '',
        () => {
          if (img.naturalWidth) {
            $('trPhoto').querySelector('img').src = src;
            $('trPhoto').showModal();
          } else img.src = src;
        },
        'trImg',
      );
      const img = node('img'),
        label = node(
          'span',
          '',
          name.includes('wrist') ? '腕部视角' : name.includes('head') ? '主视角' : '图像 ' + (i + 1),
        );
      img.alt = label.textContent;
      img.loading = 'lazy';
      img.onerror = () => (label.textContent = '点击重试');
      img.onload = () => (label.textContent = img.alt + ' ↗');
      img.src = src;
      btn.append(img, label);
      box.append(btn);
    }
    return box;
  }
  function renderOutput(parent, out) {
    if (out.reasoning_content || out.reasoning)
      parent.append(code('reasoning_content', out.reasoning_content || out.reasoning));
    if (out.content)
      parent.append(node('p', '', typeof out.content === 'string' ? out.content : json(out.content)));
    for (const call of out.tool_calls || []) {
      const f = call.function || call;
      let args = f.arguments ?? f.args ?? {};
      if (typeof args === 'string')
        try {
          args = JSON.parse(args);
        } catch {
          // While tokens arrive, decode complete JSON escapes without executing the partial program.
          const prefix = /^\s*\{\s*"code"\s*:\s*"((?:[^"\\]|\\(?:["\\/bfnrt]|u[\da-fA-F]{4}))*)/.exec(args);
          if (prefix)
            try {
              args = { code: JSON.parse('"' + prefix[1] + '"') };
            } catch {}
        }
      const py = typeof args?.code === 'string';
      parent.append(
        code(
          py ? 'Python' : f.name || 'tool_call',
          py ? args.code : typeof args === 'string' ? args : json(args),
          py,
        ),
      );
    }
    if (!out.content && !out.tool_calls?.length && !out.reasoning && !out.reasoning_content)
      parent.append(
        node('p', 'trNote', out.stream_aborted ? '流被打断，未记录完整输出。' : '尚无可显示的响应内容。'),
      );
  }
  function renderResult(parent, results, run) {
    for (const msg of results) {
      const text = words([msg]);
      let value;
      try {
        value = JSON.parse(text);
      } catch {}
      if (value?.stdout) parent.append(code('stdout', value.stdout));
      if (value?.stderr) parent.append(code('stderr', value.stderr));
      if (value?.preempted || value?.steering_update)
        parent.append(node('p', 'trWarnBox', value.preempted?.message || value.steering_update.join('\n')));
      if (text && !value?.stdout && !value?.stderr && !value?.preempted)
        parent.append(code(msg.role || 'result', value ? json(value) : text));
    }
  }
  function showTab(prompt) {
    if (tab !== prompt) {
      const y = body.scrollTop;
      tab = prompt;
      intro.hidden = !tab;
      list.hidden = nav.hidden = tab;
      body.scrollTop = oldY;
      oldY = y;
    }
    $('trRoll').setAttribute('aria-pressed', !tab);
    $('trPrompt').setAttribute('aria-pressed', tab);
  }
  function jump(n, manual = true) {
    if (manual) follow.checked = false;
    showTab(false);
    const card = list.children[n];
    if (!card) return;
    body.scrollTop += card.getBoundingClientRect().top - body.getBoundingClientRect().top - 10;
    mark(n);
  }
  function mark(i) {
    for (const el of nav.children) el.classList.toggle('current', el === nav.children[i]);
    for (const el of list.children) el.classList.toggle('current', el === list.children[i]);
    const b = nav.children[i];
    if (b) nav.scrollLeft = Math.max(0, b.offsetLeft - nav.offsetLeft - nav.clientWidth / 2);
  }
  function split(data) {
    const rows = [],
      initial = [];
    for (const msg of data.messages) {
      if (msg.role === 'assistant') rows.push({ committed: msg, results: [] });
      else (rows.length ? rows.at(-1).results : initial).push(msg);
    }
    for (const rec of data.records) {
      const i = rec.turn - 1;
      rows[i] ??= { results: [] };
      rows[i].wire = rec;
      if (i > 0 && rows[i - 1] && !rows[i - 1].results.length) {
        const j = rec.messages.map((m) => m.role).lastIndexOf('assistant');
        rows[i - 1].results = rec.messages.slice(j + 1);
        if (j >= 0) rows[i - 1].committed = rec.messages[j];
      }
    }
    const start = rows[0]?.wire?.messages || initial;
    const history = [...initial];
    rows.forEach((row, i) => {
      row.input = row.wire?.messages || history.slice();
      row.metric = data.metrics.find((m) => m.turn === i + 1) || {};
      row.steps = (data.steps || []).filter((t) => t.index === i);
      if (row.committed) history.push(row.committed, ...row.results);
    });
    return { start, rows };
  }
  function startView(data, start) {
    const box = node('div', 'trCard');
    box.append(
      node('div', 'trTitle', '初始 Prompt　/　' + start.map((m) => 'role = ' + m.role).join(' · ')),
    );
    box.append(
      node(
        'p',
        'trNote',
        data.records.length
          ? '首轮实际请求，图片可点击放大。'
          : '来自历史 messages.json。该版本没有记录独立的请求参数和工具定义。',
      ),
    );
    if (photos(start).length) box.append(pictures(start, data.run));
    for (const m of start) box.append(code(m.role + ' · ' + words([m]).length + ' 字符', words([m])));
    if (data.tools?.length)
      box.append(
        details('工具定义 · ' + data.tools.length, (d) => d.append(code('tools', json(data.tools)))),
      );
    box.append(details('Raw · 首轮消息', (d) => d.append(code('messages', json(start)))));
    intro.replaceChildren(box);
  }
  function turnCard(row, i, data) {
    const { input, wire, metric: m, committed, results } = row,
      out = wire?.output || committed || {};
    const card = node('article', 'trCard'),
      head = node('div', 'trHead');
    const reason = m.preempted_reason || row.steps.find((x) => x.preempted)?.preempted;
    const interrupted = reason || m.stream_aborted || committed?.stream_aborted;
    const stats = [
      m.total_turn_s != null ? m.total_turn_s.toFixed(2) + ' s' : '',
      m.statements_executed != null ? m.statements_executed + ' 条语句' : '',
      m.completion_tokens ? m.completion_tokens + ' tokens' : '',
    ].filter(Boolean);
    head.append(node('b', '', 'Turn ' + (i + 1)), node('span', '', stats.join(' · ')));
    if (interrupted)
      head.append(
        node(
          'span',
          'trWarn',
          reason === 'user_steer' ? '中途改令' : reason === 'safety_stop' ? '暂停' : '流已中断',
        ),
      );
    else if (!m.turn && data.live) head.append(node('span', '', wire?.finish_reason ? '执行中' : '生成中'));
    const raw = details('Raw', (d) =>
      d.append(
        code(
          'JSON',
          json({
            received: wire?.output,
            finish_reason: wire?.finish_reason,
            usage: wire?.usage,
            committed,
            results,
            metrics: m,
            tools: row.steps,
          }),
        ),
      ),
    );
    const toggle = button(
      'Raw',
      () => {
        raw.open = !raw.open;
        follow.checked = false;
      },
      'push',
    );
    head.append(toggle);
    card.append(head, raw);
    raw.className = 'trRaw';
    const amount = photos(input).length;
    if (interrupted && !wire) card.append(node('p', 'trNote', '历史记录仅保存了中断后写入上下文的内容。'));
    const label =
      (wire?.prefix ? '增量请求' : wire ? '输入' : '历史上下文') +
      ' · ' +
      input.length +
      ' 条消息 · ' +
      amount +
      ' 张图';
    card.append(
      details(label, (d) => {
        if (!wire)
          d.append(
            node('p', 'trNote', '由历史对话顺序还原，无法确认当时的图片压缩、上下文裁剪及服务端缓存。'),
          );
        if (wire?.prefix)
          d.append(node('p', 'trNote', '此轮复用服务端上下文，此处列出本次增量发送的消息。'));
        if (i === 0) d.append(button('查看初始 Prompt', () => showTab(true)));
        else {
          const newest = input.slice(input.map((x) => x.role).lastIndexOf('assistant') + 1);
          if (newest.length) {
            d.append(node('p', 'trTitle', '本轮新增观测'));
            renderResult(d, newest, data.run);
          }
        }
        if (amount) d.append(pictures(input, data.run));
        d.append(details('完整消息 JSON', (view) => view.append(code('messages', json(input)))));
      }),
    );
    if (interrupted && wire)
      card.append(node('p', 'trWarnBox', '以下为中断前已收到的输出。未执行的部分可能已被丢弃。'));
    if (i === 0 && data.task) card.append(node('p', 'trTitle', '任务　' + data.task));
    if (i === 0 && data.partial)
      card.append(node('p', 'trWarnBox', '服务器归档未读取完成，当前仅显示本机缓存。'));
    renderOutput(card, out);
    if (interrupted && committed && wire)
      card.append(details('写入上下文的版本', (d) => renderOutput(d, committed)));
    const ev = words(results);
    const notice = ev.match(/\[LIVE TEXT SWITCH\][^"\\\n]*/)?.[0];
    if (notice) card.append(node('p', 'trWarnBox', notice));
    if (results.length) {
      const n = photos(results).length;
      const steps = row.steps.reduce((t, a) => t + (a.env_steps || 0), 0);
      card.append(
        details(
          ['工具返回', steps ? steps + ' 步' : '', n ? n + ' 张图' : ''].filter(Boolean).join(' · '),
          (d) => renderResult(d, results, data.run),
        ),
      );
      if (n) card.append(pictures(results, data.run));
    }
    return card;
  }
  function paint(data) {
    const { start, rows } = split(data),
      fresh = data.run !== viewRun;
    if (fresh) {
      list.replaceChildren();
      nav.replaceChildren();
      body.scrollTop = oldY = 0;
      viewRun = data.run;
      startView(data, start);
    }
    txt('trNum', rows.length + ' 轮');
    if (!rows.length) {
      list.replaceChildren(node('p', 'trNote', '等待首轮输出…'));
      return;
    }
    const keepY = body.scrollTop;
    rows.forEach((row, i) => {
      const prev = list.children[i];
      const sig = json([
        row.metric,
        row.wire?.output,
        row.wire?.finish_reason,
        row.committed,
        row.results,
        row.steps,
        !!data.live,
      ]);
      if (prev?.sig === sig) return;
      const card = turnCard(row, i, data);
      card.sig = sig;
      if (prev) {
        const open = [...prev.children]
          .filter((x) => x.open)
          .map((x) => x.querySelector('summary')?.textContent);
        for (const x of card.querySelectorAll('details'))
          if (open.includes(x.querySelector('summary').textContent)) x.open = true;
        prev.replaceWith(card);
      } else list.append(card);
      const b = nav.children[i] || button(String(i + 1).padStart(2, '0'), () => jump(i));
      if (!b.parentNode) nav.append(b);
      b.title = 'Turn ' + (i + 1);
      b.classList.toggle(
        'interrupted',
        !!(row.metric.preempted_reason || row.metric.stream_aborted || row.committed?.stream_aborted),
      );
    });
    if (!tab && follow.checked && (data.live || data.run === activeRun) && (!fresh || data.live)) {
      body.scrollTop = body.scrollHeight;
      mark(rows.length - 1);
    } else {
      body.scrollTop = keepY;
      if (fresh) mark(0);
    }
  }
  async function load(run) {
    if (!run) return;
    const generation = sceneGeneration;
    if (loading) {
      pending = run;
      return;
    }
    loading = true;
    if (viewRun !== run) {
      list.replaceChildren(node('p', 'trNote', '正在读取 仿真端的模型记录…'));
      nav.replaceChildren();
      intro.replaceChildren();
      viewRun = '';
      showTab(false);
    }
    try {
      const r = await fetch('/trace/' + run, { cache: 'no-store' }),
        d = await r.json();
      if (generation !== sceneGeneration || selected !== run) return;
      if (!r.ok) throw Error(d.error);
      paint(d);
      if (firstLink) {
        firstLink = false;
        if (entry.get('view') === 'prompt') showTab(true);
        else if (entry.has('turn')) jump(Math.max(0, Number(entry.get('turn')) - 1));
      }
    } catch (err) {
      if (generation === sceneGeneration && selected === run) {
        list.replaceChildren(
          node('p', 'trNote', err.message),
          button('重试', () => load(run)),
        );
        viewRun = '';
      }
    } finally {
      if (generation === sceneGeneration) {
        loading = false;
        if (pending) {
          const next = pending;
          pending = null;
          load(next);
        }
      }
    }
  }
  let listRequest = 0,
    sceneGeneration;
  function clearView() {
    viewRun = '';
    pending = null;
    showTab(false);
    nav.replaceChildren();
    intro.replaceChildren();
    list.replaceChildren(
      node('p', 'trNote', '当前场景暂无模型输出。发送指令后会在这里逐轮显示，也可从上方选择历史任务。'),
    );
    txt('trNum', '0 轮');
    body.scrollTop = oldY = 0;
    $('trPrompt').disabled = $('trLast').disabled = true;
    if ($('trPhoto').open) $('trPhoto').close();
  }
  function choose(run) {
    selected = select.value = run || '';
    if (!selected) {
      clearView();
      return;
    }
    $('trPrompt').disabled = $('trLast').disabled = false;
    load(selected);
  }
  async function update(s) {
    if (sceneGeneration !== s.generation) {
      if (sceneGeneration !== undefined) {
        firstLink = false;
        follow.checked = true;
        if (entry.has('run')) {
          const url = new URL(location.href);
          for (const k of ['run', 'turn', 'view']) url.searchParams.delete(k);
          history.replaceState(null, '', url);
        }
      }
      sceneGeneration = s.generation;
      ++listRequest;
      loading = false;
      selected = activeRun = lastList = lastRev = '';
      select.replaceChildren(new Option('当前场景', ''));
      clearView();
    }
    const key = [s.trace_count, s.trace_run, s.trace_rev > 0].join('/');
    if (s.trace_run && s.trace_run !== activeRun && !firstLink && s.phase === 'running')
      follow.checked = true;
    if (key !== lastList) {
      lastList = key;
      const id = ++listRequest;
      try {
        const runs = await (await fetch('/traces', { cache: 'no-store' })).json();
        if (id !== listRequest) return;
        const isNew = activeRun !== s.trace_run;
        activeRun = s.trace_run || '';
        const options = runs.map(
          (r) =>
            new Option(
              r.live
                ? '● 当前任务'
                : r.date.slice(5, 16) +
                  ' · ' +
                  (catalog[r.scene]?.name || '场景') +
                  ' · ' +
                  (r.planner || ''),
              r.run,
            ),
        );
        if (!activeRun) options.unshift(new Option('当前场景', ''));
        select.replaceChildren(...options);
        if (firstLink && runs.some((r) => r.run === entry.get('run'))) selected = entry.get('run');
        else {
          firstLink = false;
          if (!selected || (isNew && follow.checked)) selected = activeRun;
        }
        choose(selected);
        lastRev = s.trace_rev;
      } catch {
        if (id === listRequest) lastList = '';
      }
    }
    if (s.trace_rev !== lastRev) {
      lastRev = s.trace_rev;
      if (selected && selected === s.trace_run) load(selected);
    }
  }
  select.onchange = () => {
    follow.checked = select.value === activeRun;
    choose(select.value);
  };
  $('trPrompt').onclick = () => showTab(true);
  $('trRoll').onclick = () => showTab(false);
  $('trLast').onclick = () => jump(list.children.length - 1, false);
  follow.onchange = () => {
    if (follow.checked) {
      if (selected !== activeRun) choose(activeRun);
      else $('trLast').click();
    }
  };
  $('trClose').onclick = () => $('trPhoto').close();
  $('trExpand').onclick = () => {
    const wide = panel.classList.toggle('wide');
    $('trExpand').setAttribute('aria-pressed', wide);
    $('trExpand').title = wide ? '收起轨迹' : '展开轨迹';
    $('trExpand').setAttribute('aria-label', $('trExpand').title);
  };
  window.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && panel.classList.contains('wide') && !document.querySelector('dialog[open]'))
      $('trExpand').click();
  });
  body.addEventListener(
    'wheel',
    (e) => {
      if (e.deltaY < 0 && !tab) follow.checked = false;
    },
    { passive: true },
  );
  body.addEventListener(
    'touchstart',
    () => {
      if (!tab) follow.checked = false;
    },
    { passive: true },
  );
  body.addEventListener('click', (e) => {
    if (e.target.closest('summary') && !tab) follow.checked = false;
  });
  body.onscroll = () => {
    if (tab || !nav.children.length) return;
    const top = body.getBoundingClientRect().top + 24;
    let i = 0;
    for (const c of list.children)
      if (c.getBoundingClientRect().top <= top) i = Number([...list.children].indexOf(c));
    if (body.scrollTop > 0 && body.scrollHeight - body.clientHeight - body.scrollTop < 3)
      i = list.children.length - 1;
    mark(i);
  };
  function resize() {
    if (!panel.classList.contains('wide'))
      panel.style.setProperty('--trOffset', Math.max(0, panel.getBoundingClientRect().top - 12) + 'px');
  }
  window.addEventListener('scroll', resize, { passive: true });
  window.addEventListener('resize', resize);
  resize();
  window.traceRefresh = update;
})();
