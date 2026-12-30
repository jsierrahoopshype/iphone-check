"""Does Safari on the iPhone zoom the page when a small text box or dropdown is
tapped, and does zoom-fix.js stop it? Uses a practice page on this machine only."""
import http.server, json, os, subprocess, sys, threading, time
import check

PAGE = '''<!doctype html><meta name="viewport" content="width=device-width,initial-scale=1"><title>zoom</title>
<style>body{margin:16px;font:16px system-ui}select,input{font-size:13px;height:40px;margin:30px 0;display:block}</style>
<select id="s"><option>Points per game<option>Rebounds</select><input id="i" placeholder="Search a player"><input id="big" style="font-size:16px" placeholder="16px">
<p style="height:300px">x</p>%s'''


class Site(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        body = (PAGE % ('<script>' + open('zoom-fix.js').read() + '</script>' if 'fix' in self.path else '')).encode()
        self.send_response(200); self.send_header('Content-Type', 'text/html'); self.end_headers(); self.wfile.write(body)

    def log_message(self, *a):
        pass


def main():
    threading.Thread(target=http.server.ThreadingHTTPServer(('127.0.0.1', 8123), Site).serve_forever, daemon=True).start()
    device, version = check.pick(json.loads(check.simctl('list', 'devices', 'available', '--json')))
    udid = device['udid']; os.makedirs('out', exist_ok=True)
    if device['state'] != 'Booted':
        check.simctl('boot', udid)
    check.simctl('bootstatus', udid, '-b', timeout=600)
    driver = subprocess.Popen(['safaridriver', '-p', '4445'])
    rows = []
    try:
        check.ready(driver)
        s = '/session/' + check.connect(udid)
        js = lambda c: check.call('POST', s + '/execute/sync', {'script': c, 'args': []})
        for page in ('plain', 'fix'):
            for el in ('s', 'i', 'big'):
                check.call('POST', s + '/url', {'url': 'http://127.0.0.1:8123/' + page})
                time.sleep(1.5)
                e = list(check.call('POST', s + '/element', {'using': 'css selector', 'value': '#' + el}).values())[0]
                r = js('const r=document.getElementById("%s").getBoundingClientRect();window.ts=0;addEventListener("touchstart",()=>ts++,true);return [r.x+20,r.y+20]' % el)
                try:
                    check.call('POST', s + '/actions', {'actions': [{'type': 'pointer', 'id': 'f', 'parameters': {'pointerType': 'touch'}, 'actions': [
                        {'type': 'pointerMove', 'duration': 0, 'x': int(r[0]), 'y': int(r[1])}, {'type': 'pointerDown', 'button': 0}, {'type': 'pause', 'duration': 80}, {'type': 'pointerUp', 'button': 0}]}]})
                    how = 'touch'
                except RuntimeError as err:
                    print('touch action:', err); how = 'click'
                    check.call('POST', s + '/element/' + e + '/click', {})
                time.sleep(2)
                shot = 'out/%s-%s.png' % (page, el); check.simctl('io', udid, 'screenshot', shot)
                st = js('return [visualViewport.scale, ts, document.activeElement.id, getComputedStyle(document.getElementById("%s")).fontSize]' % el)
                js('document.activeElement.blur()'); time.sleep(.8)
                rows.append([page, el, how] + st + [js('return getComputedStyle(document.getElementById("%s")).fontSize' % el)])
                print(rows[-1], flush=True)
        check.call('DELETE', s)
    finally:
        driver.terminate(); json.dump(rows, open('out/report.json', 'w'), indent=1)


if __name__ == '__main__':
    main()
