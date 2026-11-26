const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const script = path.join(__dirname, '../assets/js/scholar-stats.js');
const profile = 'CDYED3wAAAAJ';
const data = () => ({schema_version: 1, scholar_id: profile, citedby: 2,
  updated: '2026-11-26T09:00:00+00:00', publications: {
    [profile + ':one']: {title: 'Same-Budget: A Paper', num_citations: 2},
    [profile + ':two']: {title: 'Another Paper', num_citations: 0}
  }});
function api() {
  assert.ok(fs.existsSync(script), 'Citation frontend is not implemented');
  return require(script);
}

test('matches exact normalized titles and preserves genuine zero', () => {
  const stats = api();
  assert.equal(stats.citationFor(data(), 'same–budget:  a paper'), 2);
  assert.equal(stats.citationFor(data(), 'Another Paper'), 0);
  assert.equal(stats.citationFor(data(), 'Missing Paper'), null);
  assert.equal(stats.citationFor(data(), 'Same-Budget'), null);
});
test('explicit publication ID wins, ambiguous titles are not guessed', () => {
  const stats = api();
  const snapshot = data();
  snapshot.publications[profile + ':duplicate'] = {title: 'Another Paper', num_citations: 5};
  assert.equal(stats.citationFor(snapshot, 'Another Paper'), null);
  assert.equal(stats.citationFor(snapshot, '', profile + ':two'), 0);
  assert.equal(stats.citationFor(snapshot, '', profile + ':missing'), null);
});
test('rejects bad identity, date, count, and incomplete snapshots', () => {
  const stats = api();
  assert.doesNotThrow(() => stats.validate(data(), profile));
  for (const override of [{scholar_id: 'OTHER'}, {updated: 'bad'}, {citedby: null},
    {citedby: '2'}, {citedby: -1}, {citedby: true}, {publications: []},
    {publications: {[profile + ':one']: {title: 'Paper', num_citations: null}}}]) {
    assert.throws(() => stats.validate({...data(), ...override}, profile));
  }
});
test('renders total, date, zero and unavailable without requiring every DOM node', () => {
  const stats = api();
  const total = {textContent: '—'}, time = {};
  const cards = [
    {dataset: {scholarTitle: 'Another Paper'}, textContent: 'Citations: —'},
    {dataset: {scholarTitle: 'Missing'}, textContent: 'Citations: —'}
  ];
  const root = {querySelector: selector => selector === '[data-scholar-total]' ? total : time,
    querySelectorAll: () => cards};
  stats.render(root, data());
  assert.equal(total.textContent, '2');
  assert.equal(cards[0].textContent, 'Citations: 0');
  assert.equal(cards[1].textContent, 'Citations: —');
  assert.equal(time.textContent, '2026-11-26');
  assert.doesNotThrow(() => stats.render({querySelector: () => null, querySelectorAll: () => []}, data()));
});

async function browserLoad(remote, delayFallback = false) {
  const total = {textContent: '—'}, time = {}, requests = [];
  const document = {
    currentScript: {dataset: {fallbackUrl: 'fallback', statsUrl: 'remote', profileId: profile}},
    querySelector: selector => selector === '[data-scholar-total]' ? total : time,
    querySelectorAll: () => []
  };
  vm.runInNewContext(fs.readFileSync(script, 'utf8'), {
    document, AbortController, setTimeout, clearTimeout,
    fetch: async (url) => {
      requests.push(url);
      if (url === 'fallback' && delayFallback) await new Promise(resolve => setTimeout(resolve, 5));
      if (url === 'remote' && remote instanceof Error) throw remote;
      return {ok: true, json: async () => url === 'fallback' ? data() : remote};
    }
  });
  await new Promise(resolve => setTimeout(resolve, 15));
  return {total: total.textContent, date: time.textContent, requests};
}

test('blocked or malformed remote keeps the real dated fallback', async () => {
  for (const remote of [new Error('network blocked'), {citedby: 0}]) {
    const result = await browserLoad(remote);
    assert.equal(result.total, '2');
    assert.equal(result.date, '2026-11-26');
    assert.deepEqual(result.requests, ['fallback', 'remote']);
  }
});

test('new remote replaces fallback and is not overwritten by a slower old response', async () => {
  const result = await browserLoad({...data(), citedby: 4, updated: '2026-11-27T09:00:00+00:00'}, true);
  assert.equal(result.total, '4');
  assert.equal(result.date, '2026-11-27');
});
