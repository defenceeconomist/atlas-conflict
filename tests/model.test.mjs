import { readFileSync } from 'node:fs';
import assert from 'node:assert/strict';
import test from 'node:test';
import { bandFor, changeBandFor, comparablePrior, previousYearRows, worldwide, yearRows } from '../site/model.mjs';

const snapshot = JSON.parse(readFileSync(new URL('../site/data/fatalities.json', import.meta.url)));

test('latest year reproduces the UCDP annual total and count', () => {
  assert.deepEqual(snapshot.years, Array.from({ length: 37 }, (_, offset) => 1989 + offset));
  const rows = yearRows(snapshot, 2025);
  const totals = worldwide(rows);
  assert.equal(rows.length, 196);
  assert.equal(totals.best, 245464);
  assert.equal(totals.affected, 58);
  assert.equal(rows[0].name, 'Ukraine');
  assert.equal(rows[0].best, 90345);
  assert.ok(totals.inconsistent);
});

test('historical observations stay in the totals without a present-day map assignment', () => {
  const soviet = yearRows(snapshot, 1991).find(row => row.id === '365');
  const russia = yearRows(snapshot, 1992).find(row => row.id === '365');
  assert.equal(soviet.mapId, null);
  assert.equal(russia.mapId, 'RUS');
  assert.equal(yearRows(snapshot, 1988).length, 0);
});

test('colors distinguish missing observations, reported zeros and each band boundary', () => {
  assert.equal(bandFor(undefined).label, 'No data');
  assert.equal(bandFor(0).label, '0 recorded');
  for (const [value, threshold] of [[1, 1], [99, 1], [100, 100], [1000, 1000], [9999, 1000], [10000, 10000]]) {
    assert.equal(bandFor(value).minimum, threshold);
  }
});

test('year-over-year comparisons handle increases, decreases and unavailable baselines', () => {
  const current = yearRows(snapshot, 2025);
  const previous = previousYearRows(snapshot, 2025);
  assert.equal(worldwide(current).best - worldwide(previous).best, 57255);
  assert.equal(current[0].best - comparablePrior(current[0], previous[0]).best, -1434);
  assert.equal(previousYearRows(snapshot, 1989), null);

  const namibia = yearRows(snapshot, 1990).find(row => row.id === '565');
  assert.equal(comparablePrior(namibia, previousYearRows(snapshot, 1990).find(row => row.id === namibia.id)), null);
  const russia = yearRows(snapshot, 1992).find(row => row.id === '365');
  const soviet = previousYearRows(snapshot, 1992).find(row => row.id === russia.id);
  assert.equal(comparablePrior(russia, soviet), null);
  assert.deepEqual(
    [null, -1000, -999, 0, 999, 1000].map(change => changeBandFor(change).label),
    ['No comparison', '1,000+ fewer', '1–999 fewer', 'Unchanged', '1–999 more', '1,000+ more'],
  );
});
