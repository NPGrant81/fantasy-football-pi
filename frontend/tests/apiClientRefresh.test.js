import { beforeEach, describe, expect, it, vi } from 'vitest';

vi.unmock('../src/api/client');

describe('api client refresh interceptor', () => {
  let requestInterceptor;
  let responseErrorInterceptor;
  let mockClient;

  beforeEach(async () => {
    requestInterceptor = undefined;
    responseErrorInterceptor = undefined;

    mockClient = {
      interceptors: {
        request: {
          use: vi.fn((onFulfilled) => {
            requestInterceptor = onFulfilled;
          }),
        },
        response: {
          use: vi.fn((_onFulfilled, onRejected) => {
            responseErrorInterceptor = onRejected;
          }),
        },
      },
      post: vi.fn(),
      request: vi.fn(),
    };

    vi.resetModules();
    vi.doMock('axios', () => ({
      default: {
        create: vi.fn(() => mockClient),
      },
    }));

    await import('../src/api/client');
  });

  it('refreshes once on 401 and retries the original request', async () => {
    mockClient.post.mockResolvedValue({ data: { access_token: 'new-token' } });
    mockClient.request.mockResolvedValue({ data: { ok: true } });

    const result = await responseErrorInterceptor({
      response: { status: 401 },
      config: { method: 'get', url: '/players' },
    });

    expect(result).toEqual({ data: { ok: true } });
    expect(mockClient.post).toHaveBeenCalledWith(
      '/auth/refresh',
      {},
      expect.objectContaining({ _skipAuthRefresh: true })
    );
    expect(mockClient.request).toHaveBeenCalledWith(
      expect.objectContaining({
        method: 'get',
        url: '/players',
        _authRetryAttempted: true,
      })
    );
  });

  it('does not try to refresh when /auth/refresh itself returns 401', async () => {
    await expect(
      responseErrorInterceptor({
        response: { status: 401 },
        config: { method: 'post', url: '/auth/refresh' },
      })
    ).rejects.toMatchObject({ response: { status: 401 } });

    expect(mockClient.post).not.toHaveBeenCalled();
    expect(mockClient.request).not.toHaveBeenCalled();
  });

  it('preserves a 401 without retryable request configuration', async () => {
    const error = { response: { status: 401 } };
    await expect(responseErrorInterceptor(error)).rejects.toBe(error);
    expect(mockClient.post).not.toHaveBeenCalled();
    expect(mockClient.request).not.toHaveBeenCalled();
  });

  it('coalesces concurrent 401s into one refresh before retrying each request', async () => {
    let resolveRefresh;
    mockClient.post.mockReturnValue(new Promise((resolve) => { resolveRefresh = resolve; }));
    mockClient.request.mockImplementation(async (config) => ({ data: config.url }));
    const first = responseErrorInterceptor({ response: { status: 401 }, config: { url: '/players' } });
    const second = responseErrorInterceptor({ response: { status: 401 }, config: { url: '/team' } });
    expect(mockClient.post).toHaveBeenCalledTimes(1);
    expect(mockClient.request).not.toHaveBeenCalled();
    resolveRefresh({});
    await expect(Promise.all([first, second])).resolves.toEqual([{ data: '/players' }, { data: '/team' }]);
    expect(mockClient.request).toHaveBeenCalledTimes(2);
  });

  it('clears a failed shared refresh while preserving each original error', async () => {
    let rejectRefresh;
    mockClient.post.mockReturnValueOnce(new Promise((_resolve, reject) => { rejectRefresh = reject; }));
    const errors = ['/players', '/team'].map((url) => ({ response: { status: 401 }, config: { url } }));
    const outcomes = Promise.allSettled(errors.map((error) => responseErrorInterceptor(error)));
    rejectRefresh(new Error('refresh unavailable'));
    expect(await outcomes).toEqual(errors.map((reason) => ({ status: 'rejected', reason })));
    expect(mockClient.post).toHaveBeenCalledTimes(1);
    expect(mockClient.request).not.toHaveBeenCalled();
    mockClient.post.mockResolvedValueOnce({});
    mockClient.request.mockResolvedValueOnce({ data: 'recovered' });
    await expect(responseErrorInterceptor({
      response: { status: 401 }, config: { url: '/players' },
    })).resolves.toEqual({ data: 'recovered' });
    expect(mockClient.post).toHaveBeenCalledTimes(2);
  });

  it('does not loop when a retried request is still unauthorized', async () => {
    mockClient.post.mockResolvedValue({});
    const originalConfig = { url: '/players' };
    const retryError = { response: { status: 401 }, config: originalConfig };
    mockClient.request.mockImplementation(() => responseErrorInterceptor(retryError));
    await expect(responseErrorInterceptor({
      response: { status: 401 }, config: originalConfig,
    })).rejects.toBe(retryError);
    expect(mockClient.post).toHaveBeenCalledTimes(1);
    expect(mockClient.request).toHaveBeenCalledTimes(1);
  });

  it('attaches csrf token header for state-changing requests', async () => {
    Object.defineProperty(document, 'cookie', {
      configurable: true,
      value: 'ffpi_csrf_token=test-csrf-token',
    });

    const config = await requestInterceptor({ method: 'post', headers: {} });
    expect(config.headers['X-CSRF-Token']).toBe('test-csrf-token');
  });
});
