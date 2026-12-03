/* 有数 — 页面与 Service Worker 共用的数据层与计算逻辑 */
(function (g) {
  'use strict';

  const DB_NAME = 'nuanliu';
  const STORE = 'kv';

  function openDb() {
    return new Promise((resolve, reject) => {
      const req = indexedDB.open(DB_NAME, 1);
      req.onupgradeneeded = () => req.result.createObjectStore(STORE);
      req.onsuccess = () => resolve(req.result);
      req.onerror = () => reject(req.error);
    });
  }
  async function idbGet(key) {
    const db = await openDb();
    return new Promise((resolve, reject) => {
      const r = db.transaction(STORE).objectStore(STORE).get(key);
      r.onsuccess = () => resolve(r.result);
      r.onerror = () => reject(r.error);
    });
  }
  async function idbSet(key, value) {
    const db = await openDb();
    return new Promise((resolve, reject) => {
      const tx = db.transaction(STORE, 'readwrite');
      tx.objectStore(STORE).put(value, key);
      tx.oncomplete = () => resolve();
      tx.onerror = () => reject(tx.error);
    });
  }

  /* ---------- 外币（订阅常用） ---------- */
  const FX = {
    USD: { key: 'usdRate', dflt: 4.2, label: 'USD 美元', sym: 'USD' },
    CNY: { key: 'cnyRate', dflt: 0.63, label: 'CNY 人民币', sym: '¥' },
  };
  const fxRate = (state, c) => Number(state.settings[FX[c].key]) || FX[c].dflt;

  /* ---------- 日期 ---------- */
  const pad = (n) => String(n).padStart(2, '0');
  const ymd = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
  const ymOf = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}`;
  const parseYmd = (s) => {
    const [y, m, d] = s.split('-').map(Number);
    return new Date(y, m - 1, d || 1);
  };
  const addDays = (s, n) => {
    const d = parseYmd(s);
    d.setDate(d.getDate() + n);
    return ymd(d);
  };
  const addMonths = (ym, n) => {
    const [y, m] = ym.split('-').map(Number);
    return ymOf(new Date(y, m - 1 + n, 1));
  };
  const diffDays = (a, b) => Math.round((parseYmd(b) - parseYmd(a)) / 86400000);
  const daysInMonth = (ym) => {
    const [y, m] = ym.split('-').map(Number);
    return new Date(y, m, 0).getDate();
  };
  /** 某月的第 day 天（超过月底时取月底） */
  const dateInMonth = (ym, day) => `${ym}-${pad(Math.min(Math.max(1, day || 1), daysInMonth(ym)))}`;

  /* ---------- 类型 ---------- */
  const TYPES = [
    { id: 'personal', label: '个人可用现金', short: '个人现金', color: '#EC6A45' },
    { id: 'business', label: '公司现金', short: '公司现金', color: '#2E9C86' },
    { id: 'fd', label: '定存', short: '定存', color: '#DB9A12' },
    { id: 'stock', label: '股票 / 投资', short: '股票', color: '#8572DB' },
    { id: 'epf', label: '公积金 / 退休金', short: '公积金', color: '#4E9A2E' },
    // 负债：填“还欠多少”，不计入总资产，只用来算净资产
    { id: 'debt', label: '负债（贷款）', short: '负债', color: '#8E8E93', liability: true },
  ];
  const ASSET_TYPES = TYPES.filter((t) => !t.liability);

  /* ---------- 默认数据 ---------- */
  let seq = 0;
  const uid = () => Date.now().toString(36) + (seq++).toString(36) + Math.random().toString(36).slice(2, 6);

  function defaultState() {
    const acc = (name, type, domain) => ({ id: uid(), name, type, domain: domain || '' });
    const bill = (name, category, domain) => ({ id: uid(), name, amount: 0, day: 1, category, domain: domain || '' });
    return {
      version: 1,
      settings: { dailyBudget: 100, reminderEnabled: false, reminderTime: '21:00', billRemindDays: 3, hideAmounts: true, showTips: true, usdRate: 4.2, cnyRate: 0.63, appliedSeeds: [] },
      accounts: [
        acc('Maybank 个人', 'personal', 'maybank2u.com.my'),
        acc('Maybank 公司', 'business', 'maybank2u.com.my'),
        acc('Hong Leong 个人', 'personal', 'hlb.com.my'),
        acc('Hong Leong 公司', 'business', 'hlb.com.my'),
        acc('Hong Leong 定存 (FD)', 'fd', 'hlb.com.my'),
        acc('Public Bank', 'personal', 'pbebank.com'),
        acc("Touch 'n Go 电子钱包", 'personal', 'touchngo.com.my'),
        acc('Moomoo 股票市值', 'stock', 'moomoo.com'),
        acc('Moomoo 未投资现金', 'stock', 'moomoo.com'),
        acc('钱包现金', 'personal', ''),
      ],
      snapshots: {},
      bills: [
        bill('租金', '住房'),
        bill('车贷', '贷款'),
        bill('学贷', '贷款'),
        bill('网络费', '网络通讯'),
        bill('电话费', '网络通讯'),
        bill('Google', '订阅服务', 'google.com'),
        bill('ChatGPT', '订阅服务', 'chatgpt.com'),
        bill('Claude', '订阅服务', 'claude.ai'),
        bill('Spotify', '订阅服务', 'spotify.com'),
        bill('iCloud', '订阅服务', 'icloud.com'),
      ],
      billMonths: {},
      clients: [],
      incomeMonths: {},
      receivables: [],
      debtPayments: [],
    };
  }

  /** 补齐缺失字段，保证旧数据 / 导入数据可用 */
  function normalize(s) {
    const d = defaultState();
    if (!s || typeof s !== 'object') return d;
    s.version = 1;
    s.settings = Object.assign({}, d.settings, s.settings || {});
    for (const k of ['accounts', 'bills', 'clients']) if (!Array.isArray(s[k])) s[k] = k === 'clients' ? [] : d[k];
    for (const k of ['snapshots', 'billMonths', 'incomeMonths']) if (!s[k] || typeof s[k] !== 'object' || Array.isArray(s[k])) s[k] = {};
    if (!Array.isArray(s.receivables)) s.receivables = [];
    if (!Array.isArray(s.debtPayments)) s.debtPayments = [];

    // 导入的文件可能被手动改过或损坏：只保留形状正确的数据
    const str = (v, max = 80) => String(v == null ? '' : v).slice(0, max);
    const num = (v) => (Number.isFinite(Number(v)) ? Number(v) : 0);
    const day = (v, dflt) => Math.min(31, Math.max(1, parseInt(v, 10) || dflt));
    const domain = (v) => (/^[a-z0-9.-]{1,80}$/i.test(String(v || '')) ? String(v).toLowerCase() : '');
    const typeIds = TYPES.map((t) => t.id);
    const okId = (o) => o && typeof o === 'object' && typeof o.id === 'string' && /^[\w-]{1,40}$/.test(o.id);

    s.accounts = s.accounts.filter(okId).map((a) => ({
      id: a.id, name: str(a.name), type: typeIds.includes(a.type) ? a.type : 'personal', domain: domain(a.domain),
      ...(a.deleted ? { deleted: true } : {}),
      ...(a.type === 'debt' && a.excludeSpend ? { excludeSpend: true } : {}),
    }));
    const ymOk = (v) => typeof v === 'string' && /^\d{4}-\d{2}$/.test(v);
    s.bills = s.bills.filter(okId).map((b) => ({
      id: b.id, name: str(b.name), amount: num(b.amount), day: day(b.day, 1), category: str(b.category, 20) || '其他', domain: domain(b.domain),
      ...(ymOk(b.from) ? { from: b.from } : {}), ...(ymOk(b.until) ? { until: b.until } : {}),
      ...(FX[b.currency] ? { currency: b.currency, fx: num(b.fx != null ? b.fx : b.usd) } : {}),
      ...(typeof b.viaCard === 'string' && /^[\w-]{1,40}$/.test(b.viaCard) ? { viaCard: b.viaCard } : {}),
      ...(typeof b.debtId === 'string' && /^[\w-]{1,40}$/.test(b.debtId) ? { debtId: b.debtId } : {}),
    }));
    s.clients = s.clients.filter(okId).map((c) => ({
      id: c.id, name: str(c.name), amount: num(c.amount), dueDay: day(c.dueDay, 28), domain: domain(c.domain),
      ...(/^\d{4}-\d{2}$/.test(c.since) ? { since: c.since } : {}),
    }));
    // 没有开始月份的开销：从开始用 App 的那个月算起，免得之前的月份被当成“过期没付”
    const firstDate = Object.keys(s.snapshots).filter((d) => /^\d{4}-\d{2}-\d{2}$/.test(d)).sort()[0];
    const startYm = (firstDate || ymd(new Date())).slice(0, 7);
    for (const b of s.bills) if (!b.from) b.from = startYm;
    const dOk = (v) => typeof v === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(v);
    s.debtPayments = s.debtPayments.filter(okId).filter((p) => typeof p.acct === 'string' && dOk(p.date)).map((p) => ({
      id: p.id, acct: p.acct, amount: num(p.amount), date: p.date, ...(typeof p.billId === 'string' ? { billId: p.billId } : {}),
    }));
    s.receivables = s.receivables.filter(okId).map((r) => ({
      id: r.id, name: str(r.name), amount: num(r.amount), kind: r.kind === 'loan' ? 'loan' : 'job',
      ...(dOk(r.due) ? { due: r.due } : {}), ...(dOk(r.paidOn) ? { paidOn: r.paidOn } : {}), ...(dOk(r.added) ? { added: r.added } : {}),
    }));
    for (const [date, snap] of Object.entries(s.snapshots)) {
      if (!/^\d{4}-\d{2}-\d{2}$/.test(date) || !snap || typeof snap.balances !== 'object' || !snap.balances) { delete s.snapshots[date]; continue; }
      const balances = {};
      for (const [id, v] of Object.entries(snap.balances)) balances[id] = num(v);
      s.snapshots[date] = { balances, spendOverride: typeof snap.spendOverride === 'number' && Number.isFinite(snap.spendOverride) ? snap.spendOverride : null };
    }
    for (const k of ['billMonths', 'incomeMonths']) {
      for (const [ym, recs] of Object.entries(s[k])) {
        if (!/^\d{4}-\d{2}$/.test(ym) || !recs || typeof recs !== 'object') { delete s[k][ym]; continue; }
        for (const [id, r] of Object.entries(recs)) {
          if (!r || typeof r !== 'object') { delete recs[id]; continue; }
          recs[id] = { paid: !!r.paid, ...(typeof r.amount === 'number' && Number.isFinite(r.amount) ? { amount: r.amount } : {}),
            ...(r.applied && typeof r.applied === 'object' && typeof r.applied.acct === 'string' ? { applied: { acct: r.applied.acct, amount: num(r.applied.amount), date: String(r.applied.date || ''), ...(typeof r.applied.log === 'string' ? { log: r.applied.log } : {}) } } : {}) };
        }
      }
    }
    const st = s.settings;
    st.dailyBudget = Math.max(0, num(st.dailyBudget));
    st.reminderTime = /^\d{2}:\d{2}$/.test(st.reminderTime) ? st.reminderTime : '21:00';
    st.billRemindDays = Math.min(15, Math.max(0, parseInt(st.billRemindDays, 10) || 0));
    st.reminderEnabled = !!st.reminderEnabled;
    st.hideAmounts = !!st.hideAmounts;
    if (!/^\d{4}-\d{2}-\d{2}$/.test(st.debtsCheckedOn || '')) delete st.debtsCheckedOn;
    st.showTips = st.showTips !== false;
    for (const [c, f] of Object.entries(FX)) st[f.key] = num(st[f.key]) > 0 ? num(st[f.key]) : f.dflt;
    st.debtPresetsApplied = !!st.debtPresetsApplied;
    st.appliedSeeds = Array.isArray(st.appliedSeeds) ? st.appliedSeeds.filter((x) => typeof x === 'string') : [];
    if (s.seedBalances && typeof s.seedBalances === 'object') {
      const sb = {};
      for (const [id, v] of Object.entries(s.seedBalances)) sb[id] = num(v);
      s.seedBalances = sb;
    } else delete s.seedBalances;
    return s;
  }

  /* ---------- 余额计算 ---------- */
  const snapshotDates = (state) => Object.keys(state.snapshots).sort();

  /**
   * 某天的余额。如果是最近一次记录，再扣掉之后在「开销」打勾付掉的还款，
   * 这样负债不用每天自己填，也会跟着往下走。
   */
  function balancesOf(state, date) {
    const snap = state.snapshots[date];
    if (!snap) return {};
    const dates = snapshotDates(state);
    if (date !== dates[dates.length - 1] || !(state.debtPayments || []).length) return snap.balances;
    const out = Object.assign({}, snap.balances);
    for (const p of state.debtPayments) {
      if (p.date > date && p.acct in out) out[p.acct] = Math.max(0, Math.round(((Number(out[p.acct]) || 0) - p.amount) * 100) / 100);
    }
    return out;
  }

  /** 在「开销」里打勾 / 取消打勾一笔还款：自动从对应的负债里扣掉 / 加回去 */
  function setBillPaid(state, bill, ym, paid, amount, today) {
    const m = state.billMonths[ym] || (state.billMonths[ym] = {});
    const rec = m[bill.id] || (m[bill.id] = {});
    if (!!rec.paid === !!paid) return null;
    rec.paid = !!paid;
    const acc = bill.debtId && state.accounts.find((a) => a.id === bill.debtId && !a.deleted);
    if (paid && acc && amount > 0) {
      const dates = snapshotDates(state);
      const latest = dates[dates.length - 1];
      if (latest && latest >= today) {
        // 今天已经记录过：直接改今天的数字
        const bal = state.snapshots[latest].balances;
        bal[acc.id] = Math.max(0, Math.round(((Number(bal[acc.id]) || 0) - amount) * 100) / 100);
        rec.applied = { acct: acc.id, amount, date: latest };
      } else {
        const p = { id: uid(), acct: acc.id, amount, date: today, billId: bill.id };
        state.debtPayments.push(p);
        rec.applied = { acct: acc.id, amount, date: today, log: p.id };
      }
      return { acct: acc, amount };
    }
    if (!paid && rec.applied) {
      const ap = rec.applied;
      delete rec.applied;
      const i = ap.log ? state.debtPayments.findIndex((p) => p.id === ap.log) : -1;
      if (i >= 0) state.debtPayments.splice(i, 1);
      else {
        // 已经并进某天的记录里了：在最近一次记录里加回去
        const dates = snapshotDates(state);
        const latest = dates[dates.length - 1];
        if (latest && latest >= ap.date) {
          const bal = state.snapshots[latest].balances;
          if (ap.acct in bal) bal[ap.acct] = Math.round(((Number(bal[ap.acct]) || 0) + ap.amount) * 100) / 100;
        }
      }
      return { undone: true };
    }
    return null;
  }

  /** 保存了新的一天之后，之前打勾的还款已经算进那天的数字里了 */
  function absorbDebtPayments(state) {
    const dates = snapshotDates(state);
    const latest = dates[dates.length - 1];
    if (!latest) return;
    const absorbed = new Set(state.debtPayments.filter((p) => p.date <= latest).map((p) => p.id));
    state.debtPayments = state.debtPayments.filter((p) => !absorbed.has(p.id));
    for (const recs of Object.values(state.billMonths)) {
      for (const r of Object.values(recs)) if (r.applied && r.applied.log && absorbed.has(r.applied.log)) delete r.applied.log;
    }
  }

  function totalsOf(state, date) {
    const snap = state.snapshots[date];
    const t = { personal: 0, business: 0, fd: 0, stock: 0, epf: 0, debt: 0, total: 0, net: 0 };
    if (!snap) return t;
    const balances = balancesOf(state, date);
    for (const a of state.accounts) {
      const v = Number(balances[a.id]) || 0;
      if (t[a.type] === undefined || a.type === 'total' || a.type === 'net') continue;
      t[a.type] += v;
      if (a.type !== 'debt') t.total += v;
    }
    t.net = t.total - t.debt;
    return t;
  }

  function prevSnapshotDate(state, date) {
    const ds = snapshotDates(state);
    let prev = null;
    for (const d of ds) {
      if (d < date) prev = d;
      else break;
    }
    return prev;
  }

  /** 这笔负债的增减是否算进每日花费（默认算；例如不想算的可以在账户里关掉） */
  const spendsViaDebt = (acc) => acc.type === 'debt' && !acc.excludeSpend;

  /** 常见负债，可以在设置里一键添加 */
  const DEBT_PRESETS = [
    { name: 'Maybank 信用卡 1', domain: 'maybank2u.com.my', kind: '信用卡' },
    { name: 'Maybank 信用卡 2', domain: 'maybank2u.com.my', kind: '信用卡' },
    { name: 'Hong Leong 信用卡 1', domain: 'hlb.com.my', kind: '信用卡' },
    { name: 'Hong Leong 信用卡 2', domain: 'hlb.com.my', kind: '信用卡' },
    { name: 'SPayLater', domain: 'shopee.com.my', kind: '分期' },
    { name: 'Atome', domain: 'atome.my', kind: '分期', match: ['Atome', 'Atomy'] },
    { name: '车贷', domain: '', kind: '贷款', match: ['车贷'] },
    { name: 'PTPTN 学贷', domain: 'ptptn.gov.my', kind: '贷款', match: ['PTPTN', '学贷'] },
  ];
  /** 还没建的常见负债（按名称判断，避免重复） */
  function missingDebtPresets(state) {
    const names = state.accounts.filter((a) => !a.deleted).map((a) => a.name.toLowerCase());
    return DEBT_PRESETS.filter((p) => !(p.match || [p.name]).some((m) => names.some((n) => n.includes(m.toLowerCase()))));
  }

  /** 把还没建的常见负债加进账户列表，返回加了几个 */
  function addDebtPresets(state) {
    const items = missingDebtPresets(state).map((p) => ({ id: uid(), name: p.name, type: 'debt', domain: p.domain }));
    const firstDeleted = state.accounts.findIndex((x) => x.deleted);
    if (firstDeleted < 0) state.accounts.push(...items); else state.accounts.splice(firstDeleted, 0, ...items);
    return items.length;
  }

  /**
   * 一次性导入的资料（例如帮你填好的负债和还款计划）。
   * 同一份只会导入一次；已有的账户按名称找到后更新，不会重复建；不会覆盖你自己填过的数字。
   */
  function applySeed(state, seed, today) {
    if (Array.isArray(seed)) {
      // 多份资料依次导入，合计结果
      const res = seed.map((x) => applySeed(state, x, today)).filter(Boolean);
      return res.length ? res.reduce((a, r) => ({ accounts: a.accounts + r.accounts, bills: a.bills + r.bills, clients: a.clients + r.clients, links: a.links + (r.links || 0), note: r.note || a.note }), { accounts: 0, bills: 0, clients: 0, links: 0, note: '' }) : null;
    }
    if (!seed || !seed.id || state.settings.appliedSeeds.includes(seed.id)) return null;
    const live = () => state.accounts.filter((a) => !a.deleted);
    const lc = (x) => String(x).trim().toLowerCase();
    const findBy = (list, names) => list.find((x) => names.some((n) => lc(x.name) === lc(n)));
    const dates = snapshotDates(state);
    // 负债的数字放进最近一次记录（今天记过就是今天），这样下次输入会自动预填
    const target = dates.length ? state.snapshots[dates[dates.length - 1]].balances : (state.seedBalances = state.seedBalances || {});
    let accounts = 0, bills = 0, clients = 0, links = 0;
    for (const s of seed.accounts || []) {
      let acc = findBy(live(), [s.name, ...(s.match || [])]);
      if (!acc) {
        acc = { id: uid(), name: s.name, type: s.type || 'debt', domain: s.domain || '' };
        const firstDeleted = state.accounts.findIndex((x) => x.deleted);
        if (firstDeleted < 0) state.accounts.push(acc); else state.accounts.splice(firstDeleted, 0, acc);
      }
      Object.assign(acc, { name: s.name, type: s.type || acc.type, domain: s.domain || acc.domain });
      if (typeof s.balance === 'number' && (s.force || !(Number(target[acc.id]) > 0))) {
        target[acc.id] = s.balance;
        // 用银行的最新数字盖过去时，之前自动扣的还款已经包含在里面了
        if (s.force) state.debtPayments = (state.debtPayments || []).filter((p) => p.acct !== acc.id);
      }
      accounts++;
    }
    for (const s of seed.bills || []) {
      let bill = findBy(state.bills, [s.name, ...(s.match || [])]);
      if (!bill) { bill = { id: uid(), from: today.slice(0, 7) }; state.bills.push(bill); }
      Object.assign(bill, { name: s.name, category: s.category || '其他', amount: s.amount || 0, day: s.day || bill.day || 1, domain: s.domain || bill.domain || '' });
      if (s.from) bill.from = s.from; else if (!bill.from) bill.from = today.slice(0, 7);
      if (s.until) bill.until = s.until; else delete bill.until;
      delete bill.usd;
      if (s.currency && FX[s.currency]) Object.assign(bill, { currency: s.currency, fx: s.fx, amount: 0 }); else { delete bill.currency; delete bill.fx; }
      const card = s.viaCardName && findBy(live(), [s.viaCardName]);
      if (card) bill.viaCard = card.id; else delete bill.viaCard;
      for (const [ym, amount] of Object.entries(s.months || {})) {
        const m = state.billMonths[ym] || (state.billMonths[ym] = {});
        m[bill.id] = Object.assign(m[bill.id] || {}, { amount });
      }
      for (const ym of s.paidMonths || []) {
        const m = state.billMonths[ym] || (state.billMonths[ym] = {});
        m[bill.id] = Object.assign(m[bill.id] || {}, { paid: true });
      }
      bills++;
    }
    // 只把某些开销的某几个月标成已付，不改其他任何东西
    for (const s of seed.markPaid || []) {
      const bill = findBy(state.bills, s.names);
      if (!bill) continue;
      for (const ym of s.months || []) {
        const m = state.billMonths[ym] || (state.billMonths[ym] = {});
        m[bill.id] = Object.assign(m[bill.id] || {}, { paid: true }, typeof s.amount === 'number' ? { amount: s.amount } : {});
      }
    }
    if (seed.checkedOn) state.settings.debtsCheckedOn = seed.checkedOn;
    // 把还款项目连到对应的负债：打勾付掉时自动扣
    for (const s of seed.linkDebts || []) {
      const bill = findBy(state.bills, [s.bill]);
      const acc = findBy(live(), [s.debt]);
      if (bill && acc) { bill.debtId = acc.id; links++; }
    }
    for (const s of seed.clients || []) {
      let c = findBy(state.clients, [s.name, ...(s.match || [])]);
      if (!c) { c = { id: uid(), since: s.since || today.slice(0, 7) }; state.clients.push(c); }
      if (!c.since) c.since = s.since || today.slice(0, 7);
      Object.assign(c, { name: s.name, amount: s.amount || 0, dueDay: s.dueDay || c.dueDay || 28, domain: s.domain || c.domain || '' });
      clients++;
    }
    state.settings.appliedSeeds.push(seed.id);
    return { accounts, bills, clients, links, note: seed.note || '' };
  }

  /** 某天的花费：个人可用现金比上一次记录少了多少（可被手动修正覆盖） */
  function spendOf(state, date) {
    const snap = state.snapshots[date];
    if (!snap) return null;
    const prev = prevSnapshotDate(state, date);
    if (!prev) return null;
    // 只比较两天都有记录的账户：新增或删除账户不会被当成花费或进账
    const a = state.snapshots[prev].balances, b = snap.balances;
    let auto = 0;
    for (const acc of state.accounts) {
      if (!(acc.id in a) || !(acc.id in b)) continue;
      const diff = (Number(a[acc.id]) || 0) - (Number(b[acc.id]) || 0);
      if (acc.type === 'personal') auto += diff; // 个人现金少了 = 花了
      // 负债多了 = 花了（刷卡、分期）；负债少了 = 用现金还款，抵消掉现金的减少，不算花费
      else if (spendsViaDebt(acc)) auto -= diff;
    }
    auto = Math.round(auto * 100) / 100;
    const days = Math.max(1, diffDays(prev, date));
    const overridden = typeof snap.spendOverride === 'number';
    const spend = overridden ? snap.spendOverride : auto;
    const budget = (Number(state.settings.dailyBudget) || 0) * days;
    return { date, prev, days, auto, spend, overridden, budget, over: spend > budget + 0.004 };
  }

  /* ---------- 固定开销 ---------- */
  /** 分期类开销只在 from ~ until 这几个月出现 */
  const billActive = (bill, ym) => (!bill.from || ym >= bill.from) && (!bill.until || ym <= bill.until);
  /** 包括 ym 这个月在内，还剩几期（没有设最后一期就是 null） */
  const billLeft = (bill, ym) => {
    if (!bill.until) return null;
    const [y1, m1] = ym.split('-').map(Number), [y2, m2] = bill.until.split('-').map(Number);
    return (y2 - y1) * 12 + (m2 - m1) + 1;
  };
  /** 还款类（信用卡、分期、贷款），总览的负债卡片会单独统计 */
  const REPAY_CATS = ['贷款', '信用卡 / 分期'];

  function billsForMonth(state, ym) {
    const m = state.billMonths[ym] || {};
    return state.bills.filter((bill) => billActive(bill, ym)).map((bill) => {
      const rec = m[bill.id] || {};
      // 美元订阅按设置里的汇率换算成 RM；某个月填了实际金额就用那个
      const base = FX[bill.currency] ? Math.round((Number(bill.fx) || 0) * fxRate(state, bill.currency) * 100) / 100 : Number(bill.amount) || 0;
      const amount = typeof rec.amount === 'number' ? rec.amount : base;
      return { bill, amount, customAmount: typeof rec.amount === 'number', paid: !!rec.paid, due: dateInMonth(ym, bill.day) };
    }).sort((a, b) => a.due.localeCompare(b.due));
  }
  function billSummary(state, ym) {
    const rows = billsForMonth(state, ym);
    const sum = { total: 0, paid: 0, unpaid: 0, cashUnpaid: 0, rows };
    for (const r of rows) {
      sum.total += r.amount;
      if (r.paid) sum.paid += r.amount;
      else {
        sum.unpaid += r.amount;
        // 刷信用卡的不会马上用到现金（之后会出现在信用卡账单里）
        if (!r.bill.viaCard) sum.cashUnpaid += r.amount;
      }
    }
    return sum;
  }
  function remindDays(state) {
    const n = Number(state.settings.billRemindDays);
    return Number.isFinite(n) && n >= 0 ? n : 3;
  }
  /** 快到期或已过期但未付的开销：看上个月（逾期）、本月和下个月初（跨月） */
  function dueBills(state, today) {
    const n = remindDays(state);
    const ym = today.slice(0, 7);
    return [addMonths(ym, -1), ym, addMonths(ym, 1)]
      .flatMap((m) => billsForMonth(state, m))
      .filter((r) => !r.paid && r.amount > 0)
      .map((r) => Object.assign(r, { daysLeft: diffDays(today, r.due) }))
      .filter((r) => r.daysLeft <= n && r.daysLeft >= -31);
  }

  /* ---------- 一次性收入 / 别人欠你的钱 ---------- */
  /** 还没收到的，按到期日排；没有到期日的放最后 */
  function openReceivables(state, today) {
    return state.receivables.filter((r) => !r.paidOn && r.amount > 0)
      .map((r) => Object.assign({}, r, { late: r.due && r.due < today ? diffDays(r.due, today) : 0 }))
      .sort((a, b) => (a.due || '9999').localeCompare(b.due || '9999'));
  }

  /* ---------- 收入（仅参照） ---------- */
  function incomeForMonth(state, ym) {
    const m = state.incomeMonths[ym] || {};
    return state.clients
      .filter((c) => !c.since || c.since <= ym)
      .map((client) => {
        const rec = m[client.id] || {};
        const amount = typeof rec.amount === 'number' ? rec.amount : Number(client.amount) || 0;
        return { client, ym, amount, customAmount: typeof rec.amount === 'number', paid: !!rec.paid, due: dateInMonth(ym, client.dueDay || daysInMonth(ym)) };
      });
  }
  /** 逾期未收：检查本月及之前最多 6 个月 */
  function overdueIncome(state, today) {
    const out = [];
    let ym = today.slice(0, 7);
    for (let i = 0; i < 7; i++, ym = addMonths(ym, -1)) {
      for (const r of incomeForMonth(state, ym)) {
        if (!r.paid && r.amount > 0 && r.due < today) out.push(Object.assign(r, { daysLate: diffDays(r.due, today) }));
      }
    }
    return out;
  }

  const fmt = (n, digits = 2) =>
    (Number(n) || 0).toLocaleString('en-MY', { minimumFractionDigits: digits, maximumFractionDigits: digits });

  g.CF = {
    idbGet, idbSet, uid, ymd, ymOf, parseYmd, addDays, addMonths, diffDays, daysInMonth, dateInMonth,
    FX, fxRate, balancesOf, setBillPaid, absorbDebtPayments, TYPES, ASSET_TYPES, DEBT_PRESETS, missingDebtPresets, addDebtPresets, applySeed, spendsViaDebt, billLeft, REPAY_CATS, defaultState, normalize, snapshotDates, totalsOf, prevSnapshotDate, spendOf,
    billsForMonth, billSummary, dueBills, remindDays, incomeForMonth, overdueIncome, openReceivables, fmt,
  };
})(self);
