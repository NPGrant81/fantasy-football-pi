import { spawn } from 'node:child_process';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { setTimeout as delay } from 'node:timers/promises';
import { createServer } from 'vite';

const frontendRoot = fileURLToPath(new URL('../', import.meta.url));
const cypressCli = fileURLToPath(new URL('../node_modules/cypress/bin/cypress', import.meta.url));

function positiveInteger(value, name, maximum = Number.MAX_SAFE_INTEGER) {
  if (!/^\d+$/.test(String(value))) throw new Error(`${name} must be a positive integer`);
  const number = Number(value);
  if (!Number.isSafeInteger(number) || number < 1 || number > maximum) {
    throw new Error(`${name} must be between 1 and ${maximum}`);
  }
  return number;
}

export async function waitForServer(url, timeoutMs) {
  const deadline = Date.now() + timeoutMs;
  let lastError;
  while (Date.now() < deadline) {
    try {
      const response = await fetch(url, {
        signal: AbortSignal.timeout(Math.max(1, Math.min(2000, deadline - Date.now()))),
      });
      await response.body?.cancel();
      if (response.ok) return;
      lastError = new Error(`HTTP ${response.status}`);
    } catch (error) {
      lastError = error;
    }
    await delay(Math.max(0, Math.min(500, deadline - Date.now())));
  }
  throw new Error(`E2E server ${url} was not ready after ${timeoutMs}ms`, { cause: lastError });
}

async function runCypress(baseUrl, args, spawnTests) {
  const child = spawnTests(process.execPath, [cypressCli, 'run', ...args], {
    cwd: frontendRoot,
    stdio: 'inherit',
    shell: false,
    env: { ...process.env, CYPRESS_BASE_URL: baseUrl },
  });
  const result = await new Promise((resolve) => {
    let error;
    child.once('error', (failure) => { error = failure; });
    child.once('close', (code, signal) => resolve({ code, signal, error }));
  });
  if (result.error) throw new Error('Could not start Cypress', { cause: result.error });
  if (result.signal) throw new Error(`Cypress terminated by ${result.signal}`);
  if (result.code === null) throw new Error('Cypress exited without a test result');
  return result.code;
}

export async function runE2E({
  env = process.env,
  args = [],
  createDevServer = createServer,
  spawnTests = spawn,
} = {}) {
  const host = env.E2E_HOST || '127.0.0.1';
  if (!['127.0.0.1', 'localhost', '::1'].includes(host)) {
    throw new Error('E2E_HOST must be a loopback host');
  }
  const ports = env.E2E_PORT ? [env.E2E_PORT] : ['5173', '5174', '4173'];
  const waitMs = positiveInteger(env.E2E_WAIT_MS ?? 60000, 'E2E_WAIT_MS');
  for (const value of ports) {
    const port = positiveInteger(value, 'E2E_PORT', 65535);
    const server = await createDevServer({
      root: frontendRoot,
      clearScreen: false,
      server: { host, port, strictPort: true },
    });
    try {
      try {
        await server.listen();
      } catch (error) {
        if (error.code === 'EADDRINUSE' || error.message === `Port ${port} is already in use`) {
          console.warn(`E2E port ${port} is occupied; not using the existing service.`);
          continue;
        }
        throw error;
      }
      const baseUrl = `http://${host === '::1' ? '[::1]' : host}:${port}`;
      await waitForServer(baseUrl, waitMs);
      const code = await runCypress(baseUrl, args, spawnTests);
      if (code !== 0) console.error(`Cypress tests failed with exit code ${code} (${baseUrl}).`);
      return code;
    } finally {
      await server.close();
    }
  }
  throw new Error('E2E could not bind an owned server on any configured port');
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  try {
    process.exitCode = await runE2E({ args: process.argv.slice(2) });
  } catch (error) {
    console.error(`E2E failed: ${error.message}`);
    if (error.cause) console.error(error.cause.message);
    process.exitCode = 1;
  }
}
