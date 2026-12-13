"""Bounded aggregate diagnostics; not a generic tool dispatcher."""
from __future__ import annotations

import hashlib
import json
import shutil
import time

# Explicit allowlist independent of addon-supplied annotations.
OPERATIONS = {
    "bridge.status": "termux_status",
    "bridge.diagnostics": "bridge_diagnostics",
    "adapter.status": "ecosystem_adapter_status",
    "addon.status": "addon_status",
    "phone.health": "phone_health",
    "gallery.health": "gallery_health",
    "media.status": "media_catalog_status",
    "storage.volume": None,
}
TOOL_NAMES = {"toolkit_discover", "toolkit_run", "toolkit_batch"}
MAX_ITEMS = 8
MAX_RESULT_BYTES = 64000

def _object(props=None, required=None):
    return {"type":"object","properties":props or {},"required":required or [],
            "additionalProperties":False}

def tool_records():
    request = _object({"operation":{"type":"string","enum":list(OPERATIONS)}}, ["operation"])
    return [
        {"name": name, "title": title, "description": desc, "inputSchema": schema,
         "annotations":{"readOnlyHint":True,"destructiveHint":False,"openWorldHint":False}}
        for name,title,desc,schema in [
            ("toolkit_discover","Discover bounded phone operations",
             "Discover compact diagnostic catalog, registration and tool schema digest; not proof of runtime availability.",_object()),
            ("toolkit_run","Run a bounded read-only phone operation",
             "Execute one explicitly allowlisted diagnostic operation; no shell, user content or mutation.",_object({"request":request},["request"])),
            ("toolkit_batch","Batch bounded read-only phone operations",
             "Execute up to eight explicitly allowlisted diagnostic operations in request order; independent item status.",_object({"requests":{"type":"array","items":request,"minItems":1,"maxItems":MAX_ITEMS}},["requests"])),
        ]
    ]

def _canonical(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode("utf-8")

def discover(tools, version):
    names={t["name"] for t in tools}
    return {"version":version,"tool_count":len(tools),
            "catalog_sha256":hashlib.sha256(_canonical(sorted(tools,key=lambda t:t["name"]))).hexdigest(),
            "operations":[{"operation":op,"registered":target is None or target in names,
                           "availability":"NOT_PROBED"} for op,target in OPERATIONS.items()],
            "max_batch":MAX_ITEMS}

def validate_request(request):
    if not isinstance(request,dict) or set(request)!={"operation"}:
        raise ValueError("request must contain exactly operation")
    op=request["operation"]
    if not isinstance(op,str) or op not in OPERATIONS:
        raise ValueError("operation is not allowlisted")
    return op

def _one(op, *, call, names, root):
    started=time.monotonic()
    target=OPERATIONS[op]
    result={"operation":op,"status":"UNKNOWN"}
    try:
        if target is None:
            usage=shutil.disk_usage(root)
            value={"total_bytes":usage.total,"used_bytes":usage.used,"free_bytes":usage.free}
        elif target not in names:
            return {**result,"status":"UNAVAILABLE","reason":"NOT_REGISTERED"}
        else:
            value=call(target,{})
        if isinstance(value,dict) and (value.get("ok") is False or value.get("isError") is True):
            return {**result,"status":"FAILED","reason":"TARGET_REPORTED_FAILURE"}
        if len(_canonical(value))>MAX_RESULT_BYTES:
            return {**result,"status":"FAILED","reason":"RESULT_LIMIT"}
        result.update(status="OK",result=value)
    except (ValueError,TypeError,PermissionError,OSError,RuntimeError) as exc:
        result.update(status="FAILED",reason=type(exc).__name__)
    except Exception:
        result.update(status="FAILED",reason="INTERNAL_ERROR")
    result["duration_ms"]=round((time.monotonic()-started)*1000,2)
    return result

def dispatch(name, args, *, call, tools, root, version):
    if not isinstance(args,dict):
        raise ValueError("arguments must be an object")
    if name=="toolkit_discover":
        if args: raise ValueError("discover accepts no arguments")
        return discover(tools,version)
    names={t["name"] for t in tools}
    if name=="toolkit_run":
        if set(args)!={"request"}: raise ValueError("expected request")
        return _one(validate_request(args["request"]),call=call,names=names,root=root)
    if name=="toolkit_batch":
        if set(args)!={"requests"}: raise ValueError("expected requests")
        requests=args["requests"]
        if not isinstance(requests,list) or not 1<=len(requests)<=MAX_ITEMS:
            raise ValueError("expected 1..8 requests")
        operations=[validate_request(r) for r in requests]
        items=[_one(op,call=call,names=names,root=root) for op in operations]
        return {"items":items,"count":len(items),"ok_count":sum(i["status"]=="OK" for i in items)}
    raise ValueError("unknown toolkit tool")
