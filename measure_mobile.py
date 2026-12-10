"""用 CDP 把视口真正设为手机尺寸，测量是否横向溢出，并截图。"""
import json, subprocess, time, urllib.request, urllib.parse, base64, sys, os
import websocket

CHROME = r"C:/Program Files/Google/Chrome/Application/chrome.exe"
PORT = 9333
URL = sys.argv[1]
OUT = sys.argv[2] if len(sys.argv) > 2 else "C:/Users/Administrator/AppData/Local/Temp/m390.png"
W, H = 390, 844

proc = subprocess.Popen([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                         f"--remote-debugging-port={PORT}", "--user-data-dir=C:/Users/Administrator/AppData/Local/Temp/cdpprof",
                         "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def wait_port():
    for _ in range(60):
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version", timeout=1)
            return True
        except Exception:
            time.sleep(0.5)
    return False

assert wait_port(), "调试端口没起来"

req = urllib.request.Request(f"http://127.0.0.1:{PORT}/json/new", method="PUT")
tab = json.loads(urllib.request.urlopen(req, timeout=10).read())
ws = websocket.create_connection(tab["webSocketDebuggerUrl"], timeout=30)
mid = 0

def send(method, params=None):
    global mid
    mid += 1
    ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
    while True:
        m = json.loads(ws.recv())
        if m.get("id") == mid:
            return m

send("Emulation.setDeviceMetricsOverride",
     {"width": W, "height": H, "deviceScaleFactor": 2, "mobile": True})
send("Emulation.setUserAgentOverride",
     {"userAgent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"})
send("Page.enable")
send("Page.navigate", {"url": URL})
time.sleep(4)

JS = """
(function(){
  var de=document.documentElement, cw=de.clientWidth, out=[];
  out.push("视口="+cw+" 页面宽="+de.scrollWidth+" 溢出="+(de.scrollWidth>cw+1?"是":"否"));
  var all=document.querySelectorAll('body *');
  for(var i=0;i<all.length;i++){
    var r=all[i].getBoundingClientRect();
    if(r.width>0 && r.right>cw+1){
      out.push(all[i].tagName+"."+(all[i].className||"").toString().slice(0,28)+" 右边界="+Math.round(r.right)+" 宽="+Math.round(r.width));
      if(out.length>12) break;
    }
  }
  return out.join("\\n");
})()
"""
r = send("Runtime.evaluate", {"expression": JS, "returnByValue": True})
print(r["result"]["result"].get("value", r))

shot = send("Page.captureScreenshot", {"format": "png", "captureBeyondViewport": False})
data = shot["result"]["data"]
open(OUT, "wb").write(base64.b64decode(data))
print("截图:", OUT, os.path.getsize(OUT), "字节")
ws.close()
proc.terminate()
