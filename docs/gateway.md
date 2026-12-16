# Inference-only gateway

`omlx.gateway` is a loopback process that sits between worker clients and an oMLX server. It holds the only oMLX API key. Each worker holds its own gateway token, which reaches only inference, status and health. Start it for the length of a job and stop it afterwards.

```bash
python -m omlx.gateway \
  --upstream-key-file ~/.config/omlx-gateway/key \
  --tokens-file ~/.config/omlx-gateway/tokens.json
```

- The key file holds the oMLX API key. The tokens file is a JSON object of worker name to token, each token at least 32 characters and unique. Both files must be mode 600.
- The gateway binds `127.0.0.1` only, on `--port` (default 18080). `--upstream-url` (default `http://127.0.0.1:8080`) must be a loopback address.
- Workers send `Authorization: Bearer <token>` or `x-api-key: <token>`. The gateway replaces it with the oMLX key.

## What it forwards

| Route | Rules |
|-------|-------|
| `POST /v1/chat/completions` | `tools` may hold only `function` tools |
| `POST /v1/messages` | `tools` may hold only client tools (no `type`, or `custom`); `mcp_servers` is refused |
| `GET /api/status`, `GET /health` | forwarded as is |

Every other route, method or encoded path answers 404, including `/admin/*` and `/v1/mcp/*`. A call with no valid token answers 401.

## Limits

| Limit | Default | Flag |
|-------|---------|------|
| Request body | 262144 bytes (413 above) | `--max-body-bytes` |
| Reply tokens | 2048; a missing `max_tokens` is set to it, a larger one is refused (400) | `--max-reply-tokens` |
| Calls in flight | 2 in total; a third answers 429 with `Retry-After` | `--max-in-flight` |

Before each inference call the gateway reads `/health` and `/api/status` afresh. It answers 503 if oMLX is not healthy, its status is not `ok`, or no model is loaded, so a worker never triggers a model load.

## Limit of the boundary

The gateway cannot stop a process that can read the oMLX settings file, which holds the main key. Run workers that have shell tools under a filesystem sandbox that denies the oMLX base path and the gateway's key file.
