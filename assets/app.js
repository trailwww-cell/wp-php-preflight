(() => {
  'use strict';
  const version = v => /^\d{1,3}\.\d{1,3}(?:\.\d{1,3})?$/.test(v)
    ? v.split('.').reduce((n, x, i) => n + Number(x) * 1000 ** (2 - i), 0) : null;
  function status(min, target) {
    if (version(min) === null || version(target) === null) return 1;
    return version(min) > version(target) ? 0 : 2;
  }
  function issues(log) {
    return (log.match(/\bPHP (?:Fatal error|Parse error|Warning|Deprecated|Recoverable fatal error):/gi) || []).length;
  }
  function missing(before, after) {
    const active = new Set(after.map(x => x.toLowerCase()));
    return before.filter(x => !active.has(x.toLowerCase()));
  }
  if (typeof document === 'undefined') {
    module.exports = { status, version, issues, missing };
    return;
  }
  const data = window.wppfSnapshot;
  const root = document.querySelector('#wppf');
  const el = (tag, text, parent, cls) => {
    const node = document.createElement(tag);
    node.textContent = text;
    if (cls) node.className = cls;
    parent.append(node);
    return node;
  };
  let ja = data.locale.startsWith('ja');
  const t = (en, jp) => ja ? jp : en;
  const labels = () => [t('Below minimum','要件不足'), t('Unknown','要確認'), t('Meets minimum','最低要件を満たす')];
  let before = data.before || null;
  let target = data.demo ? '8.3' : data.php.split('-')[0];
  const counts = [null, null];
  const shots = [null, null];
  function render() {
    root.replaceChildren();
    const header = el('header', '', root);
    el('strong', 'WP  /  PHP PREFLIGHT' + (data.demo ? '     ·     DEMO' : ''), header);
    el('button', ja ? 'English' : '日本語', header, 'control').onclick = () => { ja = !ja; render(); };
    el('h1', t('PHP upgrade report','PHP 更新レポート'), root);
    el('p', data.date + '   ·   ' + t('Current PHP ', '現在の PHP ') + data.php, root);
    const actions = el('section','',root,'actions');
    const label = el('label',t('Target PHP ','更新先 PHP '), actions);
    const input = el('input','',label);
    input.value = target;
    input.maxLength = 11;
    input.oninput = () => { target = input.value.trim(); update(); };
    el('button',t('Save baseline','更新前の記録を保存'),actions,'control').onclick = () => {
      const link = document.createElement('a');
      link.download = 'php-before.json';
      link.href = URL.createObjectURL(new Blob([JSON.stringify(data, ['php','date','extensions'])], {type: 'application/json'}));
      link.click();
      setTimeout(() => URL.revokeObjectURL(link.href), 1000);
    };
    const file = el('input','',actions,'control');
    file.type = 'file';
    file.hidden = true;
    file.accept = '.json';
    el('button',t('Load baseline','更新前の記録を開く'),actions,'control').onclick = () => file.click();
    file.onchange = async () => {
      const f = file.files[0];
      if (!f) return;
      try {
        if (f.size > 65536) throw Error();
        const b = JSON.parse(await f.text());
        if (typeof b.php !== 'string' || typeof b.date !== 'string' ||
            !Array.isArray(b.extensions) || !b.extensions.every(x => typeof x === 'string')) throw Error();
        before = b;
        render();
      } catch {
        alert(t('Invalid baseline. Previous selection unchanged.','記録を読み込めません。選択は変更されていません。'));
      } finally { file.value = ''; }
    };
    el('button',t('Print / PDF','印刷・PDF'),actions,'control primary').onclick = () => window.print();
    const result = el('div','',root);
    function update() {
      result.replaceChildren();
      if (version(target) === null) {
        el('p',t('Enter a version such as 8.3 or 8.3.12.','8.3 または 8.3.12 の形式で入力してください。'),result);
        return;
      }
      const rows = data.items.map(x => ({...x, rank:status(x.minimum,target)})).sort((a,b)=>a.rank-b.rank);
      const cards = el('section','',result,'cards');
      labels().forEach((s,i) => {
        const card = el('div','',cards,'s'+i);
        el('b',String(rows.filter(r=>r.rank===i).length),card);
        el('span',s,card);
      });
      el('p',t('Declared minimums only. Test on staging for removed PHP features and runtime errors.',
        '申告された最低要件の比較です。廃止機能や実行時エラーは検証環境で確認してください。'),result);
      const table = el('table','',result);
      const tr = el('tr','',el('thead','',table));
      [t('Component','対象'),t('Version','バージョン'),t('Min PHP','必要PHP'),t('Result','判定')].forEach(x=>el('th',x,tr));
      const body = el('tbody','',table);
      rows.forEach(x => {
        const row = el('tr','',body);
        const name = el('td',x.name,row);
        el('small',x.type,name);
        el('td',x.version,row);
        el('td',x.minimum || '—',row);
        el('span',labels()[x.rank],el('td','',row),'s'+x.rank);
      });
    }
    update();
    el('h2',t('Server changes','サーバーの変化'),root);
    if (before) {
      el('p',before.date+'  ·  PHP '+before.php+' → '+data.php,root);
      const diff = missing(before.extensions,data.extensions);
      el('p',t('Missing extensions — ','消えた拡張機能 — ')+(diff.join(', ') || t('None','なし')),root);
    } else {
      el('p',t('Save before switching PHP. Afterwards reload this page and load the saved file.',
        '更新前に記録を保存し、更新後にこの画面を再読み込みして記録を開いてください。'),root);
    }
    el('h2',t('Visual check','表示の確認'),root);
    el('p',t('Choose screenshots of the same page. Selected images appear in the PDF.',
      '同じページのスクリーンショットを選んでください。選択した画像はPDFに含まれます。'),root);
    const gallery = el('section','',root,'logs');
    [t('Before','更新前'),t('After','更新後')].forEach((s,i) => {
      const block = el('div','',gallery);
      const label = el('label',s,block);
      const pick = el('input','',label,'control');
      pick.type = 'file';
      pick.accept = 'image/png,image/jpeg,image/webp';
      if (shots[i]) {
        const image = el('img','',block);
        image.src = shots[i];
        image.alt = s;
        el('button',t('Remove','削除'),block,'control').onclick = () => {
          URL.revokeObjectURL(shots[i]);
          shots[i] = null;
          render();
        };
      }
      pick.onchange = () => {
        const f = pick.files[0];
        if (!f || !['image/png','image/jpeg','image/webp'].includes(f.type)) return;
        if (shots[i]) URL.revokeObjectURL(shots[i]);
        shots[i] = URL.createObjectURL(f);
        render();
      };
    });
    el('h2',t('PHP log comparison','PHP ログの比較'),root);
    el('p',t('Optional. Paste equal time windows. Only counts appear in print. Changing language, baseline or images clears pasted text but keeps counts.',
      '任意です。同じ長さの期間で比較してください。印刷には件数のみ表示されます。言語・記録・画像の変更で入力欄は空になり、件数は残ります。'),root);
    const logs = el('section','',root,'logs');
    [t('Before','更新前'),t('After','更新後')].forEach((s,i) => {
      const block = el('label',s+' ',logs);
      const n = el('b',counts[i] ?? '—',block);
      const area = el('textarea','',block,'control');
      area.spellcheck = false;
      area.placeholder = t('Paste PHP log excerpt','PHPログを貼り付け');
      area.oninput = () => {
        counts[i] = area.value.trim() ? issues(area.value) : null;
        n.textContent = counts[i] ?? '—';
      };
    });
    el('p',t('Counts PHP fatal, recoverable fatal, parse, warning and deprecated markers. Verify layout, forms and checkout manually.',
      'PHPの致命的エラー、回復可能な致命的エラー、構文エラー、警告、非推奨の出現数です。表示・フォーム・決済は別途確認してください。'),root);
  }
  render();
})();
