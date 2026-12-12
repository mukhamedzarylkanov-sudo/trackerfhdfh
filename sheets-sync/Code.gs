/**
 * Daily tasks → Google Sheets sync.
 *
 * Copies the team's task numbers from the Daily tasks app (Firebase project
 * task-tracker-66ef0) into this spreadsheet, every hour, by itself.
 * Personal tasks are never copied: they stay private to each person.
 *
 * Setup: see README in the same folder, or the "How to set up" tab.
 */

var PROJECT = 'task-tracker-66ef0';
var BASE = 'https://firestore.googleapis.com/v1/projects/' + PROJECT + '/databases/(default)/documents';
var LOOKBACK_MS = 36 * 3600 * 1000;   // re-read the last 36 h of each person's days on every sync
var TZ_FALLBACK = 'Europe/Skopje';

var COLORS = { ind: '#4f46e5', green: '#d1fae5', greenText: '#065f46', gold: '#fef3c7', goldText: '#92400e', grey: '#9ca3af', head: '#eef2ff' };

/* ---------------- menu & triggers ---------------- */

function onOpen() {
  SpreadsheetApp.getUi().createMenu('Daily tasks')
    .addItem('Sync now', 'syncNow')
    .addItem('Rebuild everything', 'rebuild')
    .addSeparator()
    .addItem('Set up automatic sync', 'setup')
    .addToUi();
}

/** Run once. Makes the tabs, copies everything, and turns on hourly + weekly syncs. */
function setup() {
  ScriptApp.getProjectTriggers().forEach(function (t) {
    if (['sync', 'rebuild'].indexOf(t.getHandlerFunction()) >= 0) ScriptApp.deleteTrigger(t);
  });
  ScriptApp.newTrigger('sync').timeBased().everyHours(1).create();
  ScriptApp.newTrigger('rebuild').timeBased().onWeekDay(ScriptApp.WeekDay.SUNDAY).atHour(3).create();
  rebuild();
  toast_('Set up. The sheet now updates every hour by itself.');
}

function syncNow() { sync(); toast_('Synced.'); }

/** Full re-read of every day (used at setup and weekly, as a safety net). */
function rebuild() { run_(true); }

/** Hourly: reads only recently changed days. */
function sync() { run_(false); }

function toast_(m) { try { SpreadsheetApp.getActive().toast(m, 'Daily tasks', 5); } catch (e) {} }

/* ---------------- Firestore REST ---------------- */

function req_(url, payload) {
  var opt = {
    method: payload ? 'post' : 'get',
    contentType: 'application/json',
    muteHttpExceptions: true,
    headers: { Authorization: 'Bearer ' + ScriptApp.getOAuthToken(), 'x-goog-user-project': PROJECT }
  };
  if (payload) opt.payload = JSON.stringify(payload);
  for (var attempt = 0; attempt < 3; attempt++) {
    var r = UrlFetchApp.fetch(url, opt), code = r.getResponseCode();
    if (code === 200) return JSON.parse(r.getContentText());
    if (code === 404) return null;
    if (code < 500 && code !== 429) throw new Error('Firestore ' + code + ': ' + r.getContentText().slice(0, 300));
    Utilities.sleep(1000 * (attempt + 1));
  }
  throw new Error('Firestore did not answer: ' + url);
}

function val_(v) {
  if (!v) return null;
  if ('integerValue' in v) return Number(v.integerValue);
  if ('doubleValue' in v) return Number(v.doubleValue);
  if ('booleanValue' in v) return v.booleanValue;
  if ('stringValue' in v) return v.stringValue;
  if ('timestampValue' in v) return v.timestampValue;
  if ('mapValue' in v) return fields_(v.mapValue.fields || {});
  if ('arrayValue' in v) return (v.arrayValue.values || []).map(val_);
  return null;
}
function fields_(f) { var o = {}; for (var k in f) o[k] = val_(f[k]); return o; }
function docId_(name) { return decodeURIComponent(name.split('/').pop()); }

function list_(path) {
  var out = [], token = '';
  do {
    var j = req_(BASE + '/' + path + '?pageSize=300' + (token ? '&pageToken=' + encodeURIComponent(token) : ''));
    if (!j) break;
    (j.documents || []).forEach(function (d) { out.push({ id: docId_(d.name), data: fields_(d.fields || {}) }); });
    token = j.nextPageToken || '';
  } while (token);
  return out;
}

function changedDays_(email, since) {
  var rows = req_(BASE + '/users/' + encodeURIComponent(email) + ':runQuery', {
    structuredQuery: {
      from: [{ collectionId: 'days' }],
      where: { fieldFilter: { field: { fieldPath: 'updated' }, op: 'GREATER_THAN_OR_EQUAL', value: { integerValue: String(Math.floor(since)) } } }
    }
  }) || [];
  return rows.filter(function (r) { return r.document; })
    .map(function (r) { return { id: docId_(r.document.name), data: fields_(r.document.fields || {}) }; });
}

/* ---------------- main ---------------- */

function run_(full) {
  var lock = LockService.getScriptLock();
  if (!lock.tryLock(30000)) return;
  try {
    var ss = SpreadsheetApp.getActive(), props = PropertiesService.getScriptProperties();
    var tz = ss.getSpreadsheetTimeZone() || TZ_FALLBACK;

    // 1. who, and which tasks
    var cfgDoc = req_(BASE + '/config/tasks');
    var cfg = cfgDoc ? fields_(cfgDoc.fields || {}) : {};
    var tasks = (cfg.list || DEF_TASKS).filter(function (t) { return t && t.k && String(t.k).indexOf('p_') !== 0; })
      .map(function (t) { return { k: t.k, n: t.n || t.k, b: !!t.b, min: t.b ? 1 : Math.max(1, Number(t.min) || 1), lv: t.lv === 'suggested' ? 'suggested' : 'fixed', del: !!t.del }; });
    var allowed = {}; list_('allowed').forEach(function (d) { allowed[d.id] = d.data; });
    var users = {}; list_('users').forEach(function (d) { users[d.id] = d.data; });
    var me = Session.getEffectiveUser().getEmail();
    var people = Object.keys(users).concat(Object.keys(allowed)).filter(function (e, i, a) { return a.indexOf(e) === i; });

    // 2. days: current table from the sheet (unless full), then merge changes
    var table = full ? {} : readData_(ss);
    var seen = full ? {} : JSON.parse(props.getProperty('seen') || '{}');
    people.forEach(function (e) {
      if (!users[e]) return;   // never signed in, no days
      var docs = full ? list_('users/' + encodeURIComponent(e) + '/days') : changedDays_(e, (seen[e] || 0) - LOOKBACK_MS);
      docs.forEach(function (d) {
        var v = {}; Object.keys(d.data).forEach(function (k) {
          if (['email', 'date', 'updated'].indexOf(k) < 0 && typeof d.data[k] === 'number') v[k] = d.data[k];
        });
        table[e + '|' + d.id] = { email: e, date: d.id, v: v };
        seen[e] = Math.max(seen[e] || 0, Number(d.data.updated) || 0);
      });
    });
    props.setProperty('seen', JSON.stringify(seen));

    // 3. columns: every task in the app's list (deleted ones too) + any key found in the data
    var known = {}; tasks.forEach(function (t) { known[t.k] = t; });
    Object.keys(table).forEach(function (id) {
      Object.keys(table[id].v).forEach(function (k) {
        if (known[k] || k.indexOf('p_') === 0 || /__pg$/.test(k)) return;
        known[k] = { k: k, n: k.toUpperCase(), b: false, min: 1, lv: 'fixed', del: true, unknown: true }; tasks.push(known[k]);
      });
    });
    // "Started at page" numbers (<key>__pg) get their own column right after their task
    var pgSeen = {}; Object.keys(table).forEach(function (id) { Object.keys(table[id].v).forEach(function (k) { if (/__pg$/.test(k)) pgSeen[k] = 1; }); });
    var cols = [];
    tasks.filter(function (t) { return !t.del; }).concat(tasks.filter(function (t) { return t.del; })).forEach(function (t) {
      cols.push(t);
      if (pgSeen[t.k + '__pg']) cols.push({ k: t.k + '__pg', n: t.n + ' started at page', b: false, min: 1, lv: t.lv, del: t.del, page: true });
    });
    var fixed = tasks.filter(function (t) { return !t.del && t.lv === 'fixed'; });

    var person = function (e) {
      var a = allowed[e] || {}, u = users[e] || {};
      return {
        name: u.name || e.split('@')[0],
        group: a.group || '',
        level: e === me && !allowed[e] ? 'Head' : a.role === 'admin' || a.admin === true ? 'Admin' : a.role === 'leader' ? 'Group leader' : allowed[e] ? 'Member' : 'Not on list'
      };
    };
    var score = function (v) {
      if (!fixed.length) return 0;
      var n = 0; fixed.forEach(function (t) { if ((v[t.k] || 0) >= t.min) n++; });
      return n / fixed.length;
    };

    writeTasks_(ss, tasks);
    writeData_(ss, table, cols, fixed, person, score, tz);
    writePeople_(ss, table, people, users, person, score, tz);
    writeDaily_(ss, table, score, tz);
    props.setProperty('last', new Date().toISOString());
    var tsh = ss.getSheetByName('Tasks');
    tsh.getRange(tsh.getLastRow() + 2, 1).setValue('Last sync: ' + Utilities.formatDate(new Date(), tz, 'd MMM yyyy, HH:mm')).setFontColor('#6b7280');
  } finally { lock.releaseLock(); }
}

var DEF_TASKS = [
  { k: 'fth', n: 'FTH', b: 1, min: 1 }, { k: 'vaka', n: "VAK'A", b: 1, min: 1 }, { k: 'kk', n: 'KK', min: 3 }, { k: 'cv', n: 'CV', min: 10 },
  { k: 'rnk', n: 'RNK', min: 10 }, { k: 'prl', n: 'PRL', min: 15 }, { k: 'tvhd', n: 'TVHD', min: 10 }, { k: 'zkr', n: 'ZKR', min: 10 }
];

/* ---------------- sheets ---------------- */

function sheet_(ss, name, index) {
  var sh = ss.getSheetByName(name);
  if (!sh) { sh = ss.insertSheet(name, index); }
  return sh;
}

/** Reads the Data tab back into {email|date: {email,date,v}} so hourly syncs only add changes. */
function readData_(ss) {
  var sh = ss.getSheetByName('Data'), out = {};
  if (!sh || sh.getLastRow() < 2) return out;
  var keys = sh.getRange(1, 1, 1, sh.getLastColumn()).getNotes()[0];   // each header cell's note holds its key
  var vals = sh.getRange(2, 1, sh.getLastRow() - 1, sh.getLastColumn()).getValues();
  var ei = keys.indexOf('#email'), di = keys.indexOf('#date');
  if (ei < 0 || di < 0) return out;
  vals.forEach(function (r) {
    if (!r[ei]) return;
    if (r[di] instanceof Date) r[di] = Utilities.formatDate(r[di], ss.getSpreadsheetTimeZone() || TZ_FALLBACK, 'yyyy-MM-dd');
    var v = {};
    keys.forEach(function (k, i) { if (k && k.charAt(0) !== '#' && typeof r[i] === 'number') v[k] = r[i]; });
    out[r[ei] + '|' + r[di]] = { email: r[ei], date: r[di], v: v };
  });
  return out;
}

function writeData_(ss, table, cols, fixed, person, score, tz) {
  var sh = sheet_(ss, 'Data', 0);
  var head = ['Date', 'Name', 'Group'].concat(cols.map(function (t) { return t.n + (t.del ? ' (deleted)' : t.lv === 'suggested' ? ' (suggested)' : ''); }))
    .concat(['Fixed done', 'Score', 'Email', 'Day']);
  var keys = ['#d', '#name', '#group'].concat(cols.map(function (t) { return t.k; })).concat(['#done', '#score', '#email', '#date']);
  var rows = Object.keys(table).map(function (id) { return table[id]; })
    .sort(function (a, b) { return a.date < b.date ? 1 : a.date > b.date ? -1 : person(a.email).name.localeCompare(person(b.email).name); })
    .map(function (r) {
      var p = person(r.email), s = score(r.v);
      var done = fixed.filter(function (t) { return (r.v[t.k] || 0) >= t.min; }).length;
      return [Utilities.parseDate(r.date, tz, 'yyyy-MM-dd'), p.name, p.group]
        .concat(cols.map(function (t) { return r.v[t.k] === undefined ? '' : r.v[t.k]; }))
        .concat([done + ' of ' + fixed.length, s, r.email, r.date]);
    });

  // keep the person's own filter choices across syncs
  var old = sh.getFilter(), crit = {};
  if (old) {
    var oldHead = sh.getRange(1, 1, 1, sh.getLastColumn()).getValues()[0];
    oldHead.forEach(function (h, i) { var c = old.getColumnFilterCriteria(i + 1); if (c) crit[h] = c; });
    old.remove();
  }
  sh.clear(); sh.clearConditionalFormatRules();
  var W = head.length, H = rows.length;
  if (sh.getMaxColumns() < W) sh.insertColumnsAfter(sh.getMaxColumns(), W - sh.getMaxColumns());
  if (sh.getMaxRows() < H + 2) sh.insertRowsAfter(sh.getMaxRows(), H + 2 - sh.getMaxRows());
  sh.getRange(1, 1, 1, W).setValues([head]).setNotes([keys]).setFontWeight('bold').setBackground(COLORS.ind).setFontColor('#ffffff').setVerticalAlignment('middle');
  var R = Math.max(H, 1);
  sh.getRange(2, W, R, 1).setNumberFormat('@');   // keep the day key as plain text
  if (H) sh.getRange(2, 1, H, W).setValues(rows);
  sh.setFrozenRows(1); sh.setFrozenColumns(2); sh.setRowHeight(1, 34);
  sh.getRange(2, 1, R, 1).setNumberFormat('ddd d mmm yyyy');
  sh.getRange(2, 4 + cols.length + 1, R, 1).setNumberFormat('0%');
  sh.getRange(1, 4, R + 1, cols.length + 2).setHorizontalAlignment('center');
  sh.hideColumns(W - 1, 2);
  cols.forEach(function (t, i) { if (t.del) sh.getRange(1, 4 + i).setBackground(COLORS.grey); });

  // colours: green = minimum reached, gold = started but under the minimum
  var rules = [];
  cols.forEach(function (t, i) {
    if (t.page) return;   // a page number is not a count
    var col = 4 + i, rng = sh.getRange(2, col, R, 1), a = rng.getA1Notation().split(':')[0];
    rules.push(SpreadsheetApp.newConditionalFormatRule().whenFormulaSatisfied('=AND(ISNUMBER(' + a + '),' + a + '>=' + t.min + ')')
      .setBackground(COLORS.green).setFontColor(COLORS.greenText).setRanges([rng]).build());
    rules.push(SpreadsheetApp.newConditionalFormatRule().whenFormulaSatisfied('=AND(ISNUMBER(' + a + '),' + a + '>0,' + a + '<' + t.min + ')')
      .setBackground(COLORS.gold).setFontColor(COLORS.goldText).setRanges([rng]).build());
  });
  rules.push(SpreadsheetApp.newConditionalFormatRule().setGradientMinpointWithValue('#fee2e2', SpreadsheetApp.InterpolationType.NUMBER, '0')
    .setGradientMidpointWithValue('#fef3c7', SpreadsheetApp.InterpolationType.NUMBER, '0.5')
    .setGradientMaxpointWithValue('#bbf7d0', SpreadsheetApp.InterpolationType.NUMBER, '1')
    .setRanges([sh.getRange(2, 4 + cols.length + 1, R, 1)]).build());
  sh.setConditionalFormatRules(rules);

  var f = sh.getRange(1, 1, H + 1, W - 2).createFilter();
  head.forEach(function (h, i) { if (crit[h] && i < W - 2) try { f.setColumnFilterCriteria(i + 1, crit[h]); } catch (e) {} });
  sh.autoResizeColumns(1, 3);
}

function writeTasks_(ss, tasks) {
  var sh = sheet_(ss, 'Tasks');
  sh.clear();
  var rows = [['Task', 'Kind', 'Minimum', 'Level', 'Status']].concat(tasks.map(function (t) {
    return [t.n, t.b ? 'Tick' : 'Counter', t.b ? 1 : t.min, t.lv === 'suggested' ? 'Suggested' : 'Fixed', t.del ? 'Deleted (numbers kept)' : 'Active'];
  }));
  sh.getRange(1, 1, rows.length, 5).setValues(rows);
  sh.getRange(1, 1, 1, 5).setFontWeight('bold').setBackground(COLORS.ind).setFontColor('#ffffff');
  sh.setFrozenRows(1); sh.autoResizeColumns(1, 5);
}

function writePeople_(ss, table, people, users, person, score, tz) {
  var sh = sheet_(ss, 'People');
  var today = Utilities.formatDate(new Date(), tz, 'yyyy-MM-dd');
  var weekAgo = Utilities.formatDate(new Date(Date.now() - 6 * 864e5), tz, 'yyyy-MM-dd');
  var by = {};
  Object.keys(table).forEach(function (id) { var r = table[id]; (by[r.email] = by[r.email] || []).push(r); });
  var rows = people.map(function (e) {
    var p = person(e), ds = (by[e] || []).sort(function (a, b) { return a.date < b.date ? -1 : 1; });
    var sc = ds.map(function (r) { return score(r.v); }), wk = ds.filter(function (r) { return r.date >= weekAgo; }).map(function (r) { return score(r.v); });
    var full = {}; ds.forEach(function (r, i) { if (sc[i] >= 1) full[r.date] = 1; });
    var streak = 0, d = new Date();
    if (!full[today]) d = new Date(d.getTime() - 864e5);
    while (full[Utilities.formatDate(d, tz, 'yyyy-MM-dd')]) { streak++; d = new Date(d.getTime() - 864e5); }
    var avg = function (a) { return a.length ? a.reduce(function (x, y) { return x + y; }, 0) / a.length : ''; };
    return [p.name, p.group, p.level, ds.length, Object.keys(full).length, avg(sc), wk.length ? wk.reduce(function (x, y) { return x + y; }, 0) / 7 : 0, streak,
      ds.length ? Utilities.parseDate(ds[ds.length - 1].date, tz, 'yyyy-MM-dd') : '', e];
  }).sort(function (a, b) { return String(a[1]).localeCompare(String(b[1])) || String(a[0]).localeCompare(String(b[0])); });
  var head = ['Name', 'Group', 'Level', 'Days logged', 'Full days', 'Average score', 'Last 7 days', 'Streak', 'Last active', 'Email'];
  if (sh.getFilter()) sh.getFilter().remove();
  sh.clear(); sh.clearConditionalFormatRules();
  sh.getRange(1, 1, 1, head.length).setValues([head]).setFontWeight('bold').setBackground(COLORS.ind).setFontColor('#ffffff');
  if (rows.length) sh.getRange(2, 1, rows.length, head.length).setValues(rows);
  var R = Math.max(rows.length, 1);
  sh.getRange(2, 6, R, 2).setNumberFormat('0%');
  sh.getRange(2, 9, R, 1).setNumberFormat('d mmm yyyy');
  sh.setConditionalFormatRules([SpreadsheetApp.newConditionalFormatRule()
    .setGradientMinpointWithValue('#fee2e2', SpreadsheetApp.InterpolationType.NUMBER, '0')
    .setGradientMidpointWithValue('#fef3c7', SpreadsheetApp.InterpolationType.NUMBER, '0.5')
    .setGradientMaxpointWithValue('#bbf7d0', SpreadsheetApp.InterpolationType.NUMBER, '1')
    .setRanges([sh.getRange(2, 6, R, 2)]).build()]);
  sh.setFrozenRows(1);
  sh.getRange(1, 1, rows.length + 1, head.length).createFilter();
  sh.autoResizeColumns(1, head.length);
}

function writeDaily_(ss, table, score, tz) {
  var sh = sheet_(ss, 'Daily');
  var by = {};
  Object.keys(table).forEach(function (id) { var r = table[id]; (by[r.date] = by[r.date] || []).push(score(r.v)); });
  var dates = Object.keys(by).sort();
  var rows = dates.map(function (d) {
    var a = by[d];
    return [Utilities.parseDate(d, tz, 'yyyy-MM-dd'), a.length, a.filter(function (x) { return x >= 1; }).length, a.reduce(function (x, y) { return x + y; }, 0) / a.length];
  });
  sh.clear();
  var head = ['Date', 'People who logged', 'Full days', 'Team average score'];
  sh.getRange(1, 1, 1, 4).setValues([head]).setFontWeight('bold').setBackground(COLORS.ind).setFontColor('#ffffff');
  if (rows.length) sh.getRange(2, 1, rows.length, 4).setValues(rows);
  sh.getRange(2, 1, Math.max(rows.length, 1), 1).setNumberFormat('d mmm yyyy');
  sh.getRange(2, 4, Math.max(rows.length, 1), 1).setNumberFormat('0%');
  sh.setFrozenRows(1); sh.autoResizeColumns(1, 4);

  // chart of the last 60 days
  sh.getCharts().forEach(function (c) { sh.removeChart(c); });
  if (rows.length) {
    var first = Math.max(2, rows.length + 2 - 60), n = rows.length + 2 - first;
    sh.insertChart(sh.newChart().asLineChart()
      .addRange(sh.getRange(first, 1, n, 1)).addRange(sh.getRange(first, 4, n, 1))
      .setPosition(2, 6, 0, 0)
      .setOption('title', 'Team average score, last 60 days')
      .setOption('legend', { position: 'none' })
      .setOption('colors', [COLORS.ind])
      .setOption('vAxis', { format: 'percent', viewWindow: { min: 0, max: 1 } })
      .setOption('width', 640).setOption('height', 320)
      .build());
  }
}
