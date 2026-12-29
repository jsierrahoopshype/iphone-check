"""Every section's front page and one page of each other kind inside it, on the
iPhone simulator: the faults of probes.js, and a picture of each page that has any."""
import json, os, subprocess, sys, time
import check

MORE = 4  # other kinds of page per section


def main():
    part, parts = int(os.environ.get('PART', 0)), int(os.environ.get('PARTS', 1))
    urls = json.load(open('sections.json', encoding='utf-8'))[part::parts]
    for i in range(0, len(urls), 5):
        check.pages(' '.join(urls[i:i + 5]))
    device, version = check.pick(json.loads(check.simctl('list', 'devices', 'available', '--json')))
    udid = device['udid']
    os.makedirs('out', exist_ok=True)
    if device['state'] != 'Booted':
        check.simctl('boot', udid)
    check.simctl('bootstatus', udid, '-b', timeout=600)
    probes = open('probes.js', encoding='utf-8').read()
    report = {'device': device['name'], 'ios': version, 'pages': []}
    driver = subprocess.Popen(['safaridriver', '-p', '4445'])
    try:
        check.ready(driver)
        s = '/session/' + check.connect(udid)
        todo, done, stop = [(u, True) for u in urls], set(), time.time() + 45 * 60
        while todo and time.time() < stop:
            url, front = todo.pop(0)
            if url in done:
                continue
            done.add(url)
            page = {'url': url}
            report['pages'].append(page)
            try:
                check.call('POST', s + '/url', {'url': url}, 90)
                time.sleep(3)
                page.update(check.call('POST', s + '/execute/sync', {'script': probes, 'args': []}))
                links = page.pop('links', [])
                if front:
                    todo += [(u, False) for u in links[:MORE]]
                if page['faults']:
                    page['picture'] = 'out/%03d.png' % len(done)
                    check.simctl('io', udid, 'screenshot', page['picture'])
            except Exception as e:
                page['error'] = str(e)[:300]
            print(len(done), url, [f['kind'][:30] for f in page.get('faults', [])], page.get('error', ''), flush=True)
        report['notReached'] = [u for u, _ in todo if u not in done]
        check.call('DELETE', s)
    finally:
        driver.terminate()
        json.dump(report, open('out/report.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)


if __name__ == '__main__':
    main()
