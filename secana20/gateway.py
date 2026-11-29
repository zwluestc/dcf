"""Gateway clients used by the SECANA pilot, adapted from the DCF v1 runners."""
import gzip
import hashlib
import json
import os
import subprocess
import time

GLM = "dashscope.glm-5.3"
MODEL = "openai/gpt-6.2-sol"
LIMIT = 16000
ENDPOINT = "https://api.commonstack.ai/v1/responses"

def read(path):
    return json.loads(path.read_text())


def save(path, value):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")
    tmp.replace(path)


def unpack(body, model):
    if body.lstrip().startswith(b"{"):
        obj = json.loads(body)
        choice = obj["choices"][0]
        content = choice["message"].get("content") or ""
        thought = bool(choice["message"].get("reasoning_content"))
        finish, usage, returned = choice.get("finish_reason"), obj.get("usage"), obj.get("model")
        response_id = obj.get("id")
    else:
        chunks, thought, finish, usage, returned, response_id = [], False, None, None, None, None
        for line in body.splitlines():
            if not line.startswith(b"data:"):
                continue
            chunk = line[5:].strip()
            if not chunk or chunk == b"[DONE]":
                continue
            obj = json.loads(chunk)
            if obj.get("error"):
                raise ValueError(str(obj["error"])[:300])
            returned = obj.get("model") or returned
            response_id = obj.get("id") or response_id
            usage = obj.get("usage") or usage
            for choice in obj.get("choices") or []:
                if choice.get("index",0) == 0:
                    delta = choice.get("delta") or {}
                    chunks.append(delta.get("content") or "")
                    thought |= bool(delta.get("reasoning_content"))
                    finish = choice.get("finish_reason") or finish
        content = "".join(chunks)
    if not finish or returned not in (model, model.removeprefix("dashscope.")):
        raise ValueError(f"Incomplete response or unexpected model: {returned!r}, {finish!r}")
    return dict(content=content, reasoning_content_present=thought, model=returned,
                response_id=response_id, usage=usage or {}, finish_reason=finish)


def complete_domestic(key, model, messages, dest):
    dest.mkdir(exist_ok=True)
    settings = {"thinking":{"type":"enabled"}} if model == GLM else {"enable_thinking":True}
    limit = 200000
    request = dict(model=model, messages=messages, stream=True, stream_options={"include_usage":True}, **settings)
    cache = dest/"reply.json"
    message_hash = hashlib.sha256(json.dumps(request).encode()).hexdigest()
    if cache.exists():
        reply = read(cache)
        if reply["message_hash"] != message_hash:
            raise ValueError("Cannot replay a different prompt")
        return reply
    prior = sorted(dest.glob("http-*.json"))
    if model == GLM and any(read(p).get("cap_rejected") for p in prior):
        limit = 131072
    failures = 0
    while failures < 3:
        idx = 1 + max((int(p.stem.split("-")[-1]) for p in dest.glob("request-*.json")),default=0)
        payload = dest/f"request-{idx}.json"
        save(payload, dict(request,max_tokens=limit))
        start = time.time()
        # Never put a credential in argv, the container, or the trajectory.
        cmd = ["/usr/bin/curl","-q","-sS","--proto","=https","--max-time","2400","--connect-timeout","15",
               "--config","-","-H","Content-Type: application/json","--data-binary","@"+str(payload),
               "-w","\n%{http_code}",os.environ["ENVMUX_BASE_URL"].rstrip("/")+"/chat/completions"]
        resp = subprocess.run(cmd,input=f'header = "Authorization: Bearer {key}"\n'.encode(),capture_output=True)
        body, _, status = resp.stdout.rpartition(b"\n")
        body = body.replace(key.encode(), b"[redacted]")
        (dest/f"response-{idx}.gz").write_bytes(gzip.compress(body,compresslevel=5,mtime=0))
        desc = (body[:900] or resp.stderr[:350]).decode(errors="replace")
        rejected = (model == GLM and limit == 200000 and status == b"400" and
                    "max_tokens" in desc and "131072" in desc)
        record = dict(status=status.decode(),curl_exit=resp.returncode,started_at=start,
                      elapsed_s=round(time.time()-start,3),max_tokens=limit,cap_rejected=rejected)
        save(dest/f"http-{idx}.json", record)
        if rejected:
            limit = 131072
            continue
        if not resp.returncode and status == b"200":
            try:
                reply = unpack(body,model)
                reply.update(message_hash=message_hash,max_tokens=limit)
                save(cache,reply)
                return reply
            except (ValueError, KeyError, IndexError) as exc:
                desc = str(exc)
        elif not resp.returncode and status not in (b"408",b"429",b"500",b"502",b"503",b"504"):
            raise RuntimeError(f"HTTP {status.decode()}: {desc[:350]}")
        failures += 1
        if failures < 3:
            time.sleep((20 if status == b"429" else 4)*failures)
    raise RuntimeError(f"Gateway attempts exhausted: HTTP {status.decode()}, curl {resp.returncode}, {desc[:350]}")


def parse(body, model=MODEL):
    parts, response = [], None
    if body.lstrip().startswith(b"{"):
        response = json.loads(body)
    else:
        for line in body.splitlines():
            if not line.startswith(b"data:"):
                continue
            data = line[5:].strip()
            if not data or data == b"[DONE]":
                continue
            obj = json.loads(data)
            typ = obj.get("type")
            if typ == "response.output_text.delta":
                parts.append(obj["delta"])
            if typ in ("response.failed","error"):
                raise ValueError("upstream failure: " + str(obj.get("code") or (obj.get("response") or {}).get("error"))[:200])
            if typ in ("response.completed","response.incomplete"):
                response = obj["response"]
    if not response or response.get("status") not in ("completed","incomplete"):
        raise ValueError("No terminal model response")
    if response.get("model") not in (model, model.split("/")[-1]):
        raise ValueError("Unexpected response model: " + str(response.get("model")))
    effort = (response.get("reasoning") or {}).get("effort")
    if effort not in (None,"max"):
        raise ValueError("Unexpected reasoning effort: " + str(effort))
    content = "\n".join(item["text"] for block in response.get("output",[]) if block.get("type")=="message"
                        for item in block.get("content",[]) if item.get("type")=="output_text")
    why = (response.get("incomplete_details") or {}).get("reason")
    finish = "length" if why=="max_output_tokens" else response["status"]
    return dict(content=content or "".join(parts),model=response["model"],response_id=response.get("id"),
                response_effort=effort,usage=response.get("usage") or {},finish_reason=finish,
                incomplete_reason=why,max_tokens=LIMIT)


def complete_sol(key, model, messages, dest):
    assert model == MODEL
    dest.mkdir(exist_ok=True)
    request = dict(model=model,instructions=messages[0]["content"],input=messages[1:],
                   reasoning={"effort":"max"},max_output_tokens=LIMIT,stream=True,store=False)
    fingerprint = hashlib.sha256(json.dumps(request).encode()).hexdigest()
    cache = dest/"reply.json"
    if cache.exists():
        saved = read(cache)
        if saved["request_hash"] != fingerprint:
            raise ValueError("Cached request mismatch")
        return saved
    for attempt in range(3):
        idx = 1+max((int(p.stem.split("-")[-1]) for p in dest.glob("request-*.json")),default=0)
        req = dest/f"request-{idx}.json"
        save(req,request)
        start = time.time()
        cmd = ["/usr/bin/curl","-q","-sS","--proto","=https","--max-time","1200","--connect-timeout","20",
               "--config","-","-H","Content-Type: application/json","-H","Accept: text/event-stream",
               "-H","Accept-Encoding: identity","--data-binary","@"+str(req),"-w","\n%{http_code}",ENDPOINT]
        resp = subprocess.run(cmd,input=f'header = "Authorization: Bearer {key}"\n'.encode(),capture_output=True)
        body,_,status = resp.stdout.rpartition(b"\n")
        body = body.replace(key.encode(),b"[redacted]")
        (dest/f"response-{idx}.gz").write_bytes(gzip.compress(body,mtime=0))
        save(dest/f"http-{idx}.json",dict(started_at=start,elapsed_s=round(time.time()-start,3),
            status=status.decode(),curl_exit=resp.returncode,cap_rejected=False,max_tokens=LIMIT))
        desc = f"HTTP {status.decode()}, curl {resp.returncode}"
        if status == b"200" and resp.returncode == 0:
            try:
                reply = parse(body, model)
                reply["request_hash"] = fingerprint
                save(cache,reply)
                return reply
            except (ValueError,KeyError) as exc:
                desc += ": "+str(exc)[:250]
        elif resp.returncode == 0 and status not in (b"408",b"429",b"500",b"502",b"503",b"504"):
            raise RuntimeError(desc+": "+body.decode(errors="replace")[:220])
        if attempt < 2:
            time.sleep(5*(attempt+1))
    raise RuntimeError(desc)
