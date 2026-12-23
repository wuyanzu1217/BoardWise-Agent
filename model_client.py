"""Model providers: offline, local, DeepSeek (cloud/local) and generic cloud.

All providers speak the OpenAI-compatible ``/v1/chat/completions`` and
``/v1/embeddings`` shapes.  Configuration is environment-only; API keys are
never written to disk, logs or the journal by this module.

Providers (``BOARD_PROVIDER``):
  offline        No model requests at all (default when nothing is set).
  local          Any loopback OpenAI-compatible service (Ollama, LM Studio,
                 llama.cpp server, vLLM ...).  Legacy BOARD_PORT behaviour.
  deepseek-local DeepSeek served locally, e.g. ``ollama run deepseek-r1:7b``.
                 Tool calling is off by default because local DeepSeek
                 reasoning models do not reliably emit structured tool
                 calls; rules pick the tool and the model only drafts.
  deepseek       DeepSeek cloud API (https://api.deepseek.com/v1).
                 Needs BOARD_API_KEY or DEEPSEEK_API_KEY.  DeepSeek has no
                 embeddings API, so retrieval stays on local LSA unless a
                 separate BOARD_EMBED provider is configured elsewhere.
  cloud          Any other OpenAI-compatible cloud endpoint.  Needs
                 BOARD_BASE_URL (https), BOARD_API_KEY and BOARD_CHAT.

Cloud modes send the user question and the retrieved facts to the provider.
That is a deliberate, opt-in trade-off; the default remains fully offline.
"""
import json, math, os, urllib.request
from functools import lru_cache
from urllib.parse import urlparse

PROVIDERS = ('offline', 'local', 'deepseek-local', 'deepseek', 'cloud')
LOOPBACK = {'127.0.0.1', 'localhost', '::1'}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def _env(name, default=''):
    return os.getenv(name, default).strip()


class ModelClient:
    """One chat/embedding client with provider presets and safe defaults."""

    def __init__(self, enabled=True):
        self.provider = 'offline'
        self.chat = ''
        self.embed = ''
        self.url = ''
        self.api_key = ''
        self.tool_mode = 'auto'          # auto | off
        self.timeout = float(_env('BOARD_TIMEOUT', '60') or 60)
        if not enabled:
            return
        provider = _env('BOARD_PROVIDER').lower()
        chat = _env('BOARD_CHAT')
        embed = _env('BOARD_EMBED')
        if not provider:
            # Backwards compatibility: BOARD_CHAT alone meant a local model.
            provider = 'local' if (chat or embed) else 'offline'
        if provider not in PROVIDERS:
            raise ValueError(
                'BOARD_PROVIDER 必须是 ' + '/'.join(PROVIDERS) + ' 之一')
        self.provider = provider
        if provider == 'offline':
            return
        port = _env('BOARD_PORT', '11434')
        if provider == 'local':
            base = _env('BOARD_BASE_URL', f'http://127.0.0.1:{port}/v1')
            self.chat, self.embed = chat, embed
        elif provider == 'deepseek-local':
            base = _env('BOARD_BASE_URL', f'http://127.0.0.1:{port}/v1')
            self.chat = chat or 'deepseek-r1:7b'
            self.embed = embed
            self.tool_mode = 'off'
        elif provider == 'deepseek':
            base = _env('BOARD_BASE_URL', 'https://api.deepseek.com/v1')
            self.chat = chat or 'deepseek-chat'
            self.embed = embed
            self.api_key = _env('BOARD_API_KEY') or _env('DEEPSEEK_API_KEY')
            if not self.api_key:
                raise ValueError(
                    'DeepSeek 云端需要 BOARD_API_KEY 或 DEEPSEEK_API_KEY')
        else:  # cloud
            base = _env('BOARD_BASE_URL')
            if not base:
                raise ValueError('cloud 模式需要 BOARD_BASE_URL')
            if not chat:
                raise ValueError('cloud 模式需要 BOARD_CHAT 模型名')
            self.chat, self.embed = chat, embed
            self.api_key = _env('BOARD_API_KEY') or _env('OPENAI_API_KEY')
            if not self.api_key:
                raise ValueError('cloud 模式需要 BOARD_API_KEY')
        tool_mode = _env('BOARD_TOOL_MODE').lower()
        if tool_mode:
            if tool_mode not in ('auto', 'off'):
                raise ValueError('BOARD_TOOL_MODE 必须是 auto 或 off')
            self.tool_mode = tool_mode
        self.url = self._validate_base(base)

    @staticmethod
    def _validate_base(base):
        parsed = urlparse(base)
        if parsed.scheme not in ('http', 'https') or not parsed.hostname:
            raise ValueError('BOARD_BASE_URL 不是合法的 http(s) 地址')
        if parsed.scheme == 'http' and parsed.hostname not in LOOPBACK:
            raise ValueError(
                '非本机模型地址必须使用 https，避免问题和密钥明文传输')
        if parsed.username or parsed.password:
            raise ValueError('不要把账号密码写进 BOARD_BASE_URL')
        return base.rstrip('/') + '/'

    @property
    def is_cloud(self):
        return bool(self.url) and urlparse(self.url).hostname not in LOOPBACK

    @property
    def embed_label(self):
        return '云端 Embedding' if self.is_cloud else '本机 Embedding'

    def describe(self):
        """Public status: provider and model names, never the API key."""
        return dict(provider=self.provider, chat_model=self.chat or None,
                    embedding_model=self.embed or None,
                    cloud=self.is_cloud, tool_mode=self.tool_mode)

    def post(self, path, payload):
        headers = {'Content-Type': 'application/json'}
        if self.api_key:
            headers['Authorization'] = 'Bearer ' + self.api_key
        req = urllib.request.Request(
            self.url + path, data=json.dumps(payload).encode(),
            headers=headers)
        # Loopback calls must ignore proxy env vars; cloud calls may use
        # the system proxy.  Redirects are always rejected so a provider
        # cannot bounce the request (and key) to another host.
        handlers = [NoRedirect()]
        if not self.is_cloud:
            handlers.insert(0, urllib.request.ProxyHandler({}))
        opener = urllib.request.build_opener(*handlers)
        with opener.open(req, timeout=self.timeout) as res:
            return json.loads(res.read(4000000))

    @lru_cache(maxsize=4)
    def vectors(self, items):
        data = self.post('embeddings',
                         {'model': self.embed, 'input': list(items)})['data']
        if len(data) != len(items):
            raise ValueError('vector count')
        out = []
        for index, x in enumerate(sorted(data, key=lambda x: x['index'])):
            a = x['embedding']
            n = math.sqrt(sum(f * f for f in a))
            if not n or not math.isfinite(n) or index != x['index']:
                raise ValueError('invalid vector')
            out.append([k / n for k in a])
        return out
