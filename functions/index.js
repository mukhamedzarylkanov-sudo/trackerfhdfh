// Daily tasks – notifications sent from the server (Firebase Cloud Functions, region europe-west1, next to the eur3 database).
// Phones register in tokens/{token} (email, created, ua). Messages are data-only; public/sw.js shows them.
const { onDocumentCreated } = require('firebase-functions/v2/firestore');
const { onSchedule } = require('firebase-functions/v2/scheduler');
const { setGlobalOptions, logger } = require('firebase-functions/v2');
const { initializeApp } = require('firebase-admin/app');
const { getFirestore } = require('firebase-admin/firestore');
const { getMessaging } = require('firebase-admin/messaging');

initializeApp();
setGlobalOptions({ region: 'europe-west1', maxInstances: 2, memory: '256MiB' });
const db = getFirestore();
const messaging = () => (process.env.DT_FAKE_SEND && global.__fakeMessaging) || getMessaging();   // tests swap in a fake sender

const HEAD = ['mukhamed.zarylkanov@ykc.edu.mk'];   // same as owner() in firestore.rules
const DEFAULT_TASKS = [['fth', 1, 1], ['vaka', 1, 1], ['kk', 3], ['cv', 10], ['rnk', 10], ['prl', 15], ['tvhd', 10], ['zkr', 10]]
  .map(([k, min, b]) => ({ k, min, b: b ? 1 : 0, lv: 'fixed' }));
const isAdminEntry = d => d.role === 'admin' || d.admin === true;
const uniq = a => [...new Set(a.filter(Boolean).map(e => String(e).toLowerCase()))];

async function tokensFor(emails) {
  const out = [];
  for (let i = 0; i < emails.length; i += 30) {
    const s = await db.collection('tokens').where('email', 'in', emails.slice(i, i + 30)).get();
    s.forEach(d => out.push(d));
  }
  return out;
}

async function send(emails, { title, body, url = './', tag = '' }) {
  const toks = await tokensFor(uniq(emails));
  if (!toks.length) return 0;
  const res = await messaging().sendEachForMulticast({
    tokens: toks.map(t => t.id),
    webpush: { headers: { Urgency: 'high', TTL: '86400' }, data: { title, body: String(body).slice(0, 240), url, tag } },
  });
  // forget phones that are gone (app removed, notifications turned off, …)
  await Promise.all(res.responses.map((r, i) => !r.success && /registration-token-not-registered|invalid-registration-token|invalid-argument/
    .test(r.error && r.error.code || '') ? toks[i].ref.delete() : null));
  return res.successCount;
}

const nameOf = async e => {
  const s = await db.collection('users').doc(e).get();
  return (s.exists && s.data().name) || String(e).split('@')[0];
};

// Someone not on the list asked for access → the head and every admin.
exports.notifyAccessRequest = onDocumentCreated('requests/{email}', async ev => {
  const r = ev.data && ev.data.data(); if (!r) return;
  const admins = (await db.collection('allowed').get()).docs.filter(d => isAdminEntry(d.data())).map(d => d.id);
  const n = await send(HEAD.concat(admins), {
    title: 'Access request', body: `${r.name || r.email} asked to join Daily tasks.`, url: './?open=people', tag: 'req-' + ev.params.email });
  logger.info('access request', r.email, 'sent to', n);
});

// A message or extra task → the people it was sent to (not the sender).
exports.notifyMessage = onDocumentCreated('messages/{id}', async ev => {
  const m = ev.data && ev.data.data(); if (!m || !m.to) return;
  let to;
  if (m.to === 'all') to = (await db.collection('allowed').get()).docs.map(d => d.id).concat(HEAD);
  else if (m.to.startsWith('group:')) to = (await db.collection('allowed').where('group', '==', m.to.slice(6)).get()).docs.map(d => d.id);
  else to = [m.to];
  to = uniq(to).filter(e => e !== String(m.from || '').toLowerCase());
  const from = m.from ? await nameOf(m.from) : 'Your team';
  const n = await send(to, { title: (m.type === 'task' ? 'Extra task from ' : 'Message from ') + from, body: m.text || '', url: './', tag: 'msg-' + ev.params.id });
  logger.info('message', ev.params.id, 'sent to', n);
});

// Every hour: people whose reminder hour it is (in their own time zone) and whose fixed tasks aren't all done today.
function localNow(tz) {
  try {
    const p = Object.fromEntries(new Intl.DateTimeFormat('en-CA', { timeZone: tz, year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', hourCycle: 'h23' })
      .formatToParts(new Date()).map(x => [x.type, x.value]));
    return { day: `${p.year}-${p.month}-${p.day}`, hour: Number(p.hour) };
  } catch (e) { return null; }
}
exports.dailyReminder = onSchedule({ schedule: '0 * * * *', timeZone: 'UTC' }, async () => {
  const cfg = (await db.doc('config/tasks').get()).data();
  const fixed = (cfg && Array.isArray(cfg.list) ? cfg.list : DEFAULT_TASKS).filter(t => t.lv !== 'suggested' && !t.del);
  if (!fixed.length) return;
  const allowed = new Set((await db.collection('allowed').get()).docs.map(d => d.id).concat(HEAD));
  const users = await db.collection('users').where('notify.remind', '==', true).get();
  let sent = 0;
  for (const u of users.docs) {
    if (!allowed.has(u.id)) continue;
    const n = u.data().notify || {}, now = localNow(n.tz || 'Europe/Skopje');
    if (!now || now.hour !== Number(n.hour ?? 20)) continue;
    const day = (await u.ref.collection('days').doc(now.day).get()).data() || {};
    const done = fixed.filter(t => (Number(day[t.k]) || 0) >= (t.b ? 1 : Number(t.min) || 1)).length;
    if (done >= fixed.length) continue;
    sent += await send([u.id], {
      title: 'Daily tasks',
      body: done ? `${done} of ${fixed.length} done today. A few more to go.` : "You haven't started today's tasks yet.",
      url: './', tag: 'daily' });
  }
  logger.info('daily reminders sent', sent);
});
