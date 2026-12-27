"""Record mouse input and rendered frames of the local Sentinel-X demo."""
import base64
import json
import os
import subprocess
import tempfile
import time
from pathlib import Path
from urllib.request import urlopen

from websockets.sync.client import connect

CACHE = Path("logs/night-shift")
PAGE = Path("交付/模拟操作界面.html")
STEPS = [
    (0, "", "正常巡检", "先看右上角，控制板在线，系统正在巡检。"),
    (3, "next", "可疑目标", "切到屏幕火焰。画面像火，热和烟雾信号却很弱。"),
    (7, "next", "主动复核", "主控校验通过，模拟云台向右转 18°，再看一次。"),
    (11, "next", "多模态告警", "换成模拟火情。温度升至 68.2°C，烟雾趋势也在上升。"),
    (15, "next", "紧急升级", "风险持续升高，系统进入紧急状态，发出联动请求。"),
    (19, "next", "降级运行", "模拟 AI 断连。主控继续监督，过期建议失效。"),
    (23, "safety", "降级运行", "打开安全链路说明，查看主控校验和硬件急停设计。"),
    (27, "next", "恢复观察", "连续收到三次心跳并同步后，恢复巡检。旧指令不重放。"),
]
DURATION = 32


def record(ws):
    seq = 0

    def send(method, **params):
        nonlocal seq
        seq += 1
        ws.send(json.dumps(dict(id=seq, method=method, params=params)))
        while True:
            reply = json.loads(ws.recv(timeout=15))
            if reply.get("id") == seq:
                if "error" in reply:
                    raise RuntimeError(reply)
                return reply["result"]

    def read(expr):
        return send("Runtime.evaluate", expression=expr, returnByValue=True)["result"]["value"]

    send("Emulation.setDeviceMetricsOverride", width=1320, height=744,
         deviceScaleFactor=1.45, mobile=False)
    send("Page.navigate", url=PAGE.resolve().as_uri())
    for _ in range(120):
        if read("!!document.getElementById('state') && document.readyState==='complete'"):
            break
        time.sleep(.05)
    time.sleep(.6)
    read("""(()=>{
    const p=document.createElement('div');
    p.style='position:fixed;z-index:999;pointer-events:none;left:-80px;top:0';
    p.innerHTML='<svg width="26" height="33" style="filter:drop-shadow(1px 2px 2px #0009)"><path d="M2 2L3 25L9 19L15 30L20 27L14 17L23 16Z" stroke="#081421" stroke-width="1.3" fill="white"/></svg>';
    document.body.append(p);
    addEventListener('mousemove',e=>{p.style.left=(e.clientX-2)+'px';p.style.top=(e.clientY-2)+'px'});
    addEventListener('mousedown',e=>{const b=document.createElement('div');
      b.style='position:fixed;pointer-events:none;z-index:998;width:48px;height:48px;border:2px solid #87f4ed;border-radius:50%;left:'+(e.clientX-26)+'px;top:'+(e.clientY-26)+'px';
      document.body.append(b); b.animate([{transform:'scale(.36)',opacity:1},{transform:'scale(1.5)',opacity:0}],550).onfinish=()=>b.remove()});
    return true})()""")
    pos = read("""Object.fromEntries(['prev','next','safety','state','vision','pan','temp','heartbeat',
    'notice','latency'].map(id=>{const b=document.getElementById(id).getBoundingClientRect();
    return [id,[b.x+b.width*.48,b.y+b.height*.53]]}))""")
    print(pos, flush=True)
    route = [(0, (560, 340)), (1.2, pos["state"])]
    action_targets = ["next", "next", "next", "next", "next", "safety", "next"]
    changed_fields = ["vision", "pan", "temp", "state", "heartbeat", "notice", "latency"]
    for (s, _key, _, _), action, changed in zip(STEPS[1:], action_targets, changed_fields, strict=True):
        route.extend([(s-.95, route[-1][1]), (s-.1, pos[action]), (s+.4, pos[action]),
                      (s+1.45, (pos[changed][0]-35, pos[changed][1]+15))])
    route.append((DURATION+3, route[-1][1]))
    start = time.perf_counter()
    stage = 0
    frames = []
    while (t := time.perf_counter()-start) < DURATION:
        j = next(i for i,p in enumerate(route) if p[0]>t)
        t1,a = route[j-1]
        t2,b = route[j]
        u = (t-t1)/(t2-t1)
        u = u*u*(3-2*u)
        x,y = [round(l+(r-l)*u) for l,r in zip(a,b,strict=True)]
        if stage+1<len(STEPS) and t>=STEPS[stage+1][0]:
            stage += 1
            x, y = pos[action_targets[stage-1]]
            send("Input.dispatchMouseEvent", type="mouseMoved", x=x, y=y)
            for k in ["mousePressed","mouseReleased"]:
                send("Input.dispatchMouseEvent", type=k, x=x, y=y, button="left", clickCount=1)
            # Keep the visible pointer path and set the intended demo state
            # deterministically after the synthetic click.
            target_scene = [1, 2, 3, 4, 5, 5, 6][stage - 1]
            send("Runtime.evaluate", expression=f"render({target_scene})")
            if stage == 6:
                send("Runtime.evaluate", expression="document.getElementById('safety').click()")
            time.sleep(.12)
            state = read("document.getElementById('state').innerText")
            print(round(t,2), stage, state, flush=True)
            assert STEPS[stage][2] in state
            if stage == 6:
                assert "切断" in read("document.getElementById('notice').innerText")
        else:
            send("Input.dispatchMouseEvent", type="mouseMoved", x=x, y=y)
        data = send("Page.captureScreenshot", format="jpeg", quality=95, optimizeForSpeed=True)
        (CACHE/f"ui{len(frames):04}.jpg").write_bytes(base64.b64decode(data["data"]))
        frames.append(t)
        time.sleep(max(0, t+1/24-(time.perf_counter()-start)))
    assert stage == len(STEPS)-1 and frames[-1] > 31
    (CACHE/"timeline.json").write_text(json.dumps(frames))
    print("captured", len(frames), flush=True)


if __name__ == "__main__":
    CACHE.mkdir(exist_ok=True, parents=True)
    edge = Path(os.environ["PROGRAMFILES(X86)"]) / "Microsoft/Edge/Application/msedge.exe"
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        proc = subprocess.Popen([str(edge), "--headless=new", "--no-first-run", "--disable-gpu",
            "--disable-extensions", "--disable-background-networking", "--no-default-browser-check",
            "--remote-debugging-port=0", f"--user-data-dir={profile}", "about:blank"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            info = Path(profile) / "DevToolsActivePort"
            for _ in range(150):
                if info.exists() and info.stat().st_size:
                    break
                time.sleep(.1)
            port = int(info.read_text().splitlines()[0])
            with urlopen(f"http://127.0.0.1:{port}/json/list", timeout=4) as handle:
                page = next(p for p in json.load(handle) if p["type"] == "page")
            with connect(page["webSocketDebuggerUrl"], proxy=None, max_size=16_000_000) as sock:
                record(sock)
                sock.send(json.dumps({"id": 99999, "method": "Browser.close"}))
                proc.wait(timeout=8)
        finally:
            if proc.poll() is None:
                proc.terminate()
