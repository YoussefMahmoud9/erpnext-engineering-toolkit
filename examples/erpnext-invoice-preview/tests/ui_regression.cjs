// Focused logic tests with a minimal DOM; these do not claim browser coverage.
const {readFileSync} = require('node:fs');
const {join} = require('node:path');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const {test} = require('node:test');
const html = readFileSync(join(__dirname, '../app/engineering_team_demo/engineering_team_demo/www/team-invoice-preview.html'), 'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];

function setup() {
  const ids = ['invoice-form', 'invoice-name', 'local-customer', 'preview-status', 'preview-result', 'preview-customer', 'preview-company', 'preview-currency', 'preview-total', 'preview-docstatus'];
  const elements = Object.fromEntries(ids.map(id => [id, {value: '', textContent: '', hidden: true, events: {}, attrs: {},
    addEventListener(name, callback) { this.events[name] = callback; },
    setAttribute(name, value) { this.attrs[name] = value; },
    removeAttribute(name) { delete this.attrs[name]; },
    querySelectorAll() { return ids.slice(5).map(id => elements[id]); },
  }]));
  const calls = [];
  const timers = [];
  vm.runInNewContext(script, {
    document: {getElementById: id => elements[id]}, AbortController, URLSearchParams,
    setTimeout(callback) { timers.push(callback); return timers.length; }, clearTimeout() {},
    fetch(url, options) { return new Promise((resolve, reject) => calls.push({url, options, resolve, reject})); },
  });
  return {elements, calls, timers, input(id, value) { elements[id].value = value; elements[id].events.input(); },
    submit(name) { elements['invoice-name'].value = name; return elements['invoice-form'].events.submit({preventDefault() {}}); }};
}
const response = (customer = 'Synthetic Customer') => ({ok: true, json: async () => ({message: {customer_name: customer, company: 'Synthetic Company', currency: 'USD', grand_total: 42, docstatus: 1}})});

test('unsaved input is local, clearly labelled and treats markup as text', () => {
  const ui = setup();
  ui.input('local-customer', '<img src=x onerror=alert(1)>');
  assert.equal(ui.calls.length, 0);
  assert.equal(ui.elements['preview-customer'].textContent, '<img src=x onerror=alert(1)>');
  assert.match(ui.elements['preview-status'].textContent, /Unsaved local preview/);
  assert.equal(ui.elements['preview-company'].textContent, '—');
});
test('empty saved input sends no request', async () => {
  const ui = setup(); await ui.submit('  ');
  assert.equal(ui.calls.length, 0);
  assert.match(ui.elements['preview-status'].textContent, /Enter a saved invoice/);
});
test('saved read shows loading, exact GET URL and server values', async () => {
  const ui = setup(); const pending = ui.submit('SINV / test');
  assert.match(ui.elements['preview-status'].textContent, /Loading/);
  assert.equal(ui.elements['preview-result'].attrs['aria-busy'], 'true');
  assert.equal(ui.calls[0].options.method, 'GET');
  assert.match(ui.calls[0].url, /name=SINV\+%2F\+test/);
  ui.calls[0].resolve(response()); await pending;
  assert.equal(ui.elements['preview-total'].textContent, 42);
  assert.equal(ui.elements['preview-docstatus'].textContent, 'Submitted');
  assert.equal(ui.elements['preview-result'].attrs['aria-busy'], undefined);
});
test('permission and network errors clear the prior result', async () => {
  const ui = setup(); const first = ui.submit('first'); ui.calls[0].resolve(response()); await first;
  const denied = ui.submit('denied'); ui.calls[1].resolve({ok: false, status: 403}); await denied;
  assert.equal(ui.elements['preview-result'].hidden, true);
  assert.equal(ui.elements['preview-customer'].textContent, '');
  assert.match(ui.elements['preview-status'].textContent, /allowed to read/);
  const failed = ui.submit('failed'); ui.calls[2].reject(new Error('network')); await failed;
  assert.match(ui.elements['preview-status'].textContent, /retry/);
});
test('out-of-order response cannot overwrite newer saved preview', async () => {
  const ui = setup(); const old = ui.submit('old'); const current = ui.submit('current');
  ui.calls[1].resolve(response('New')); await current;
  ui.calls[0].resolve(response('Old')); await old;
  assert.equal(ui.elements['preview-customer'].textContent, 'New');
  assert.equal(ui.calls[0].options.signal.aborted, true);
});
test('editing saved input invalidates pending response before new submit', async () => {
  const ui = setup(); const old = ui.submit('old'); ui.input('invoice-name', 'changed');
  ui.calls[0].resolve(response()); await old;
  assert.equal(ui.elements['preview-result'].hidden, true);
  assert.match(ui.elements['preview-status'].textContent, /Select Preview/);
});
test('local edit wins over an in-flight saved request', async () => {
  const ui = setup(); const old = ui.submit('old'); ui.input('local-customer', 'Local customer');
  ui.calls[0].resolve(response()); await old;
  assert.equal(ui.elements['preview-customer'].textContent, 'Local customer');
  assert.equal(ui.calls.length, 1);
});
test('malformed JSON payload shows an empty state', async () => {
  const ui = setup(); const pending = ui.submit('saved');
  ui.calls[0].resolve({ok: true, json: async () => ({})}); await pending;
  assert.equal(ui.elements['preview-result'].hidden, true);
  assert.match(ui.elements['preview-status'].textContent, /No invoice preview/);
});
test('old timeout cannot abort a newer request', async () => {
  const ui = setup(); const old = ui.submit('old'); const current = ui.submit('current');
  ui.timers[0]();
  assert.equal(ui.calls[1].options.signal.aborted, false);
  ui.calls[1].resolve(response('New')); await current;
  ui.calls[0].resolve(response('Old')); await old;
  assert.equal(ui.elements['preview-customer'].textContent, 'New');
});
