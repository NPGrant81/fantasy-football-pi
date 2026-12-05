import assert from 'node:assert/strict';
import { EventEmitter } from 'node:events';
import { createServer } from 'node:http';
import test from 'node:test';
import { runE2E, waitForServer } from './run-e2e.mjs';

async function fixture(t) {
  const http = createServer((_request, response) => response.end('ready'));
  await new Promise((resolve) => http.listen(0, '127.0.0.1', resolve));
  t.after(() => new Promise((resolve) => http.close(resolve)));
  const env = { E2E_PORT: String(http.address().port), E2E_WAIT_MS: '1000' };
  const servers = [];
  const createDevServer = async () => {
    const server = {
      closed: false,
      listen: async () => {},
      close: async () => { server.closed = true; },
    };
    servers.push(server);
    return server;
  };
  return { env, servers, createDevServer };
}

test('test failures preserve Cypress exit code, close Vite and are not retried', async (t) => {
  const context = await fixture(t);
  let launches = 0;
  const code = await runE2E({
    ...context,
    args: ['--browser', 'chrome'],
    spawnTests(command, args, options) {
      launches += 1;
      assert.equal(command, process.execPath);
      assert.equal(options.shell, false);
      assert.deepEqual(args.slice(-2), ['--browser', 'chrome']);
      assert.equal(options.env.CYPRESS_BASE_URL, `http://127.0.0.1:${context.env.E2E_PORT}`);
      const child = new EventEmitter();
      queueMicrotask(() => child.emit('close', 7, null));
      return child;
    },
  });
  assert.equal(code, 7);
  assert.equal(launches, 1);
  assert.equal(context.servers[0].closed, true);
});

test('Cypress startup errors fail explicitly and close Vite', async (t) => {
  const context = await fixture(t);
  await assert.rejects(runE2E({
    ...context,
    spawnTests() {
      const child = new EventEmitter();
      queueMicrotask(() => {
        child.emit('error', new Error('spawn failed'));
        child.emit('close', -2, null);
      });
      return child;
    },
  }), /Could not start Cypress/);
  assert.equal(context.servers[0].closed, true);
});

test('occupied ports are never treated as an owned ready server', async () => {
  let closed = false;
  await assert.rejects(runE2E({
    env: { E2E_PORT: '5173' },
    createDevServer: async () => ({
      listen: async () => { throw Object.assign(new Error('busy'), { code: 'EADDRINUSE' }); },
      close: async () => { closed = true; },
    }),
    spawnTests: () => assert.fail('must not run tests against another service'),
  }), /could not bind an owned server/);
  assert.equal(closed, true);
});

test('unresponsive readiness is bounded and closes Vite', async (t) => {
  const context = await fixture(t);
  // The socket accepts requests but deliberately never sends an HTTP response.
  const http = createServer(() => {});
  await new Promise((resolve) => http.listen(0, '127.0.0.1', resolve));
  t.after(() => { http.closeAllConnections(); http.close(); });
  await assert.rejects(runE2E({
    ...context,
    env: { E2E_PORT: String(http.address().port), E2E_WAIT_MS: '50' },
    spawnTests: () => assert.fail('must not start Cypress before readiness'),
  }), /not ready after 50ms/);
  assert.equal(context.servers[0].closed, true);
  await assert.rejects(waitForServer(`http://127.0.0.1:${http.address().port}`, 20));
});

test('invalid port and non-loopback host fail before starting services', async () => {
  for (const env of [{ E2E_PORT: '0' }, { E2E_PORT: '5173;exit' }, { E2E_HOST: '0.0.0.0' }]) {
    await assert.rejects(runE2E({
      env,
      createDevServer: () => assert.fail('must validate before starting services'),
    }), /E2E_PORT|E2E_HOST/);
  }
});
