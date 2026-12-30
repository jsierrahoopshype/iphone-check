"""Safari on the iPhone simulator: pictures of each page and a list of faults."""
import json, os, re, subprocess, sys, time, urllib.error, urllib.request
from urllib.parse import urlsplit

HOSTS = {'hoopsmatic.com', 'jsierrahoopshype.github.io', 'aderoa.github.io', 'hoopshype.com', 'www.hoopshype.com'}
DRIVER = 'http://localhost:4445'
SCREENS = 5  # pictures per page, one screen further down each time


def pages(text):
    urls = text.split()
    if not 1 <= len(urls) <= 5:
        sys.exit('Give 1 to 5 addresses.')
    for u in urls:
        p = urlsplit(u)
        if p.scheme != 'https' or p.netloc not in HOSTS or not re.fullmatch(r'[!-~]+', u):
            sys.exit('Not one of our sites: ' + u)
    return urls


def pick(listing, wanted=''):
    """The newest iOS's device: the one named, else the last plain 'iPhone <number>'."""
    found = []
    for runtime, devices in listing['devices'].items():
        m = re.search(r'iOS-(\d+)-(\d+)', runtime)
        if m:
            found += [((int(m[1]), int(m[2])), d) for d in devices if d.get('isAvailable') and d['name'].startswith('iPhone')]
    if wanted:
        found = [f for f in found if f[1]['name'] == wanted]
    else:
        found = [f for f in found if re.fullmatch(r'iPhone \d+', f[1]['name'])] or found
    if not found:
        sys.exit('No such iPhone on this machine: ' + (wanted or 'any'))
    version, device = max(found, key=lambda f: (f[0], int((re.search(r'\d+', f[1]['name']) or [0])[0])))
    return device, '%d.%d' % version


def simctl(*args, **kw):
    return subprocess.run(['xcrun', 'simctl', *args], check=True, capture_output=True, text=True, timeout=kw.get('timeout', 120)).stdout


def call(method, path, body=None, timeout=120):
    req = urllib.request.Request(DRIVER + path, method=method, headers={'Content-Type': 'application/json'},
                                 data=None if body is None else json.dumps(body).encode())
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.load(r)['value']
    except urllib.error.HTTPError as e:
        raise RuntimeError(e.read().decode(errors='replace')[:400])


def ready(driver, seconds=300):
    end = time.time() + seconds
    while time.time() < end:
        if driver.poll() is not None:
            sys.exit('safaridriver stopped with code %s' % driver.returncode)
        try:
            call('GET', '/status', timeout=20)
            return
        except (OSError, RuntimeError, ValueError, KeyError):
            time.sleep(1)
    sys.exit('safaridriver never answered')


def connect(udid):
    """Safari's first start on a fresh machine is slow, so it is opened once by
    hand and the connection gets three tries."""
    simctl('spawn', udid, 'defaults', 'write', 'com.apple.mobilesafari', 'AllowRemoteAutomation', '-bool', 'true')
    for turn in range(4):  # a cold simulator can time out on this (code 60)
        try:
            simctl('openurl', udid, 'https://hoopsmatic.com/robots.txt', timeout=300)
            break
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as e:
            print('Safari did not open yet:', getattr(e, 'returncode', 'timeout'), flush=True)
            time.sleep(20)
    time.sleep(25)
    for turn in range(1, 4):
        began = time.time()
        try:
            return call('POST', '/session', {'capabilities': {'alwaysMatch': {
                'browserName': 'safari', 'platformName': 'iOS', 'safari:useSimulator': True, 'safari:deviceUDID': udid}}}, 300)['sessionId']
        except (RuntimeError, OSError) as e:
            print('Try %d failed after %ds: %s' % (turn, time.time() - began, e), flush=True)
            simctl('io', udid, 'screenshot', 'out/no-connection-%d.png' % turn)
    sys.exit('Safari could not be driven')


def main():
    urls = pages(os.environ.get('PAGES', ''))
    device, version = pick(json.loads(simctl('list', 'devices', 'available', '--json')), os.environ.get('DEVICE', '').strip())
    print('Using', device['name'], 'iOS', version, flush=True)
    os.makedirs('out', exist_ok=True)
    if device['state'] != 'Booted':
        simctl('boot', device['udid'])
    simctl('bootstatus', device['udid'], '-b', timeout=600)
    probes = open('probes.js', encoding='utf-8').read()
    report = {'device': device['name'], 'ios': version, 'pages': []}
    driver = subprocess.Popen(['safaridriver', '-p', '4445'])
    session = None
    try:
        ready(driver)
        session = connect(device['udid'])
        s = '/session/' + session
        js = lambda code: call('POST', s + '/execute/sync', {'script': code, 'args': []})
        for i, url in enumerate(urls, 1):
            page = {'url': url, 'pictures': []}
            report['pages'].append(page)
            try:
                call('POST', s + '/url', {'url': url}, 180)
                time.sleep(4)
                found = js(probes)
                if found.get('blocked'):
                    # The site takes this machine for a bot. Never worked around: stop here.
                    page['error'] = 'Cloudflare showed its human check instead of the page; nothing was checked'
                    print(url, '-', page['error'], flush=True)
                    break
                page.update(found)
                for n in range(SCREENS):
                    shot = 'out/page%d-screen%d.png' % (i, n + 1)
                    simctl('io', device['udid'], 'screenshot', shot)
                    page['pictures'].append(shot)
                    if js('const y = scrollY; scrollBy({ top: innerHeight * .85, behavior: "instant" }); return scrollY - y;') < 5:
                        break
                    time.sleep(1.2)
            except Exception as e:
                page['error'] = str(e)
                print('Problem with', url, '-', e, flush=True)
    finally:
        try:
            if session:
                call('DELETE', '/session/' + session)
        except Exception:
            pass
        driver.terminate()
        with open('out/report.json', 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        print(json.dumps(report, indent=2, ensure_ascii=False))
    if any('error' in p for p in report['pages']):
        sys.exit(1)


if __name__ == '__main__':
    main()
