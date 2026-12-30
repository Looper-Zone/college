"""Runs the real app on an emulator: language, a class link, notification with its buttons, widget, backup and restore, sharing, restart."""
import subprocess as sp, json, time, urllib.request, base64, io, re, sys
import websocket
from PIL import Image
P = 'com.looperzone.college'; bad = []
def adb(*a, raw=False):
    r = sp.run(['adb', *a], capture_output=True, timeout=120); return r.stdout if raw else (r.stdout + r.stderr).decode(errors='replace').strip()
sh = lambda c, **k: adb('shell', c, **k)
def ok(n, c, x=''):
    print(('ok   ' if c else 'FAIL ') + n, '' if c else x, flush=True)
    if not c: bad.append(n)
def shot(n):
    im = Image.open(io.BytesIO(adb('exec-out', 'screencap', '-p', raw=True))).convert('RGB'); im.thumbnail((300, 660)); b = io.BytesIO(); im.save(b, 'JPEG', quality=45); print(f'SHOT {n} ' + base64.b64encode(b.getvalue()).decode(), flush=True)
top = lambda: (re.findall(r'topResumedActivity=.*? (\S+/\S+)', sh('dumpsys activity activities')) or ['?'])[0]
def wait(f, t=20):
    e = time.time() + t
    while time.time() < e:
        try:
            v = f()
            if v: return v
        except Exception as x: v = x
        time.sleep(.5)
    return None
ws = None; N = 0
def crash(t, v, tb):
    import traceback; traceback.print_exception(t, v, tb)
    l = adb('logcat', '-d').splitlines(); k = [x for x in l if re.search(r'FATAL|AndroidRuntime: |chromium|cr_|F DEBUG|libc  |RenderProcess|has died|Killing|ActivityTaskManager: START|looperzone|lowmemorykiller', x) and not re.search('ziparchive|AppsFilter|ImeTracker|WindowManager', x)]
    print('top', top(), 'lines', len(l)); print('\n'.join(x[:260] for x in k[-90:]), flush=True); shot('crash')
sys.excepthook = crash
def attach():
    global ws
    pid = wait(lambda: sh(f'pidof {P}').strip()); adb('forward', 'tcp:9222', f'localabstract:webview_devtools_remote_{pid}')
    l = wait(lambda: [x for x in json.load(urllib.request.urlopen('http://127.0.0.1:9222/json')) if x['type'] == 'page'], 40)
    ws = websocket.create_connection(l[0]['webSocketDebuggerUrl'], suppress_origin=True, timeout=90)
def js(code):
    global N; N += 1
    ws.send(json.dumps({'id': N, 'method': 'Runtime.evaluate', 'params': {'expression': code, 'awaitPromise': True, 'returnByValue': True, 'userGesture': True}}))
    while True:
        m = json.loads(ws.recv())
        if m.get('id') == N:
            r = m['result']
            if 'exceptionDetails' in r: raise Exception(json.dumps(r['exceptionDetails'])[:400])
            return r['result'].get('value')
def has(sel): return wait(lambda: js(f'!!document.querySelector({json.dumps(sel)})'), 30)
click = lambda sel: js(f'document.querySelector({json.dumps(sel)}).click()')

# what is on the glass, also in the notification shade and in other apps
def glass():
    for _ in range(4):
        sh('uiautomator dump /sdcard/u.xml'); t = sh('cat /sdcard/u.xml')
        if '<node' in t: return [(re.sub('&amp;', '&', m[1] or m[2]), (int(m[3]) + int(m[5])) // 2, (int(m[4]) + int(m[6])) // 2) for m in re.finditer(r'<node[^>]*? text="([^"]*)"[^>]*?content-desc="([^"]*)"[^>]*?bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', t)]
        time.sleep(1)
    return []
texts = lambda: [t for t, *_ in glass() if t]
def tap(what, t=15):
    r = wait(lambda: next((n for n in glass() if re.fullmatch(what, n[0], re.I)), None), t)
    if r: sh(f'input tap {r[1]} {r[2]}'); time.sleep(1.2)
    return bool(r)
alarms = lambda: len(re.findall(r'^\s+(?:RTC_WAKEUP|RTC) #\d+: Alarm\{[^}]*' + re.escape(P), sh('dumpsys alarm'), re.M))
notes = lambda: sh('dumpsys notification --noredact')
start = lambda: (sh(f'am start -W -n {P}/.MainActivity'), attach())

APK = 'android/app/build/outputs/apk/debug/app-debug.apk'
LINK = 'https://looper-zone.github.io/college/app/#' + sp.run(['node', '-e', """
const C=require('./src/college.js'),S=C.fresh();Object.assign(S,{on:true,cid:'cse4a',cn:'CSE A',cur:4,cfgT:5,mkOn:true,subs:[['db','Database Systems'],['os','Operating Systems'],['ma','Discrete Maths'],['lb','Database Lab',1]].map(([id,n,l])=>({id,n,c:4,lab:!!l}))});
S.at.wd=[1,2,3,4,5,6,7];for(let d=1;d<8;d++)'db os ma lb lb'.split(' ').forEach((x,i)=>S.at.tt[d][i]=x);S.mk=C.FILL.a5();const k=new Date(),z=n=>{const d=new Date(k);d.setDate(d.getDate()+n);return d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0')};
C.setSer(S,'i1','Internal exam 1',{db:{d:z(6),u:['Unit 1','Unit 2']},os:{d:z(7),u:[]}});process.stdout.write(C.pack(S,'e'))"""], capture_output=True, text=True, check=True).stdout
sh('pm disable-user --user 0 com.google.android.gms; pm disable-user --user 0 com.android.vending'); time.sleep(5)
print(adb('install', '-r', APK)); adb('logcat', '-c')
perms = re.findall(r'^\s+(android\.permission\.\w+)', sh(f'dumpsys package {P}').split('requested permissions:')[1].split('install permissions:')[0], re.M); ok('no internet permission', perms and 'android.permission.INTERNET' not in perms, perms); print('asks for', perms)

# first opening, from a class link
print(sh(f"am start -W -a android.intent.action.VIEW -d '{LINK}' {P}/.MainActivity")); attach(); print('WebView', js('navigator.userAgent'))
# drawn on the glass, not only in the page: the dark pixels of its letters
def seen():
    im = Image.open(io.BytesIO(adb('exec-out', 'screencap', '-p', raw=True))).convert('L'); w, h = im.size; return sum(im.crop((0, h // 3, w, h)).histogram()[:60]) > 300
def painted(n): t = time.time(); ok(n + ' is on the screen', wait(seen, 20)); print('  after', round(time.time() - t, 1), 's')
ok('the language is asked first', has('[data-lang=ta]') and not js('dlg.open')); painted('it'); shot('language')
sh('cmd uimode night yes'); time.sleep(3); ok('it survives a change to dark mode', has('[data-lang=ta]')); sh('cmd uimode night no'); time.sleep(2)
click('[data-lang=ta]'); ok('then the class link opens', wait(lambda: 'CSE A' in js('dlg.textContent')), js('dlg.textContent')); time.sleep(1); shot('link'); click('[data-use]')
ok('asks only my attendance', wait(lambda: 'Nethu varaikum' in js("view.textContent")), js("view.textContent")[:200])
js("C.setNow(X,'db',25,29);C.setNow(X,'os',22,29);C.setNow(X,'ma',26,27);C.setNow(X,'lb',20,22)")
for _ in range(3): click('#wn'); time.sleep(.4)
ok('in the app', js('tab') == 'today' and js('S.on') is True, [js('tab'), js('W&&W.at')]); ok('the phone asks to allow notifications', wait(lambda: 'permission' in top().lower(), 10), top()); time.sleep(1); shot('allow'); ok('Allow', tap('Allow')); ok('back in the app', wait(lambda: P in top()), top()); ok('colours are there', js("getComputedStyle(document.querySelector('.chip')).backgroundColor") != 'rgba(0, 0, 0, 0)'); time.sleep(1); shot('today')
ok('allowed', 'POST_NOTIFICATIONS: granted=true' in sh(f'dumpsys package {P}'))

# the evening notification, with the app closed
n = js('JSON.stringify(alarms().length)'); wait(lambda: alarms() == int(n), 8); ok(f'{n} reminders are set in the phone', alarms() == int(n) and int(n) > 25, alarms())
eve = js("(()=>{const d=new Date(Date.now()+110000),t=String(d.getHours()).padStart(2,'0')+':'+String(d.getMinutes()).padStart(2,'0');S.set.eve=t;save();return t})()"); print('reminder at', eve, 'now', sh('date')); day = js('today()')
sh('input keyevent HOME'); time.sleep(2); sh(f'am kill {P}'); time.sleep(1); print('process', sh(f'pidof {P}') or 'closed')
ok('it rings while the app is closed', wait(lambda: 'Innaiku college poneengala?' in notes(), 170), re.findall(r'android.title=.*', notes())[:5]); print('rang', sh('date'))
sh('cmd statusbar expand-notifications'); time.sleep(3); t = texts(); shot('notification'); ok('with two buttons', 'Aama, full day' in t and 'Illa, leave' in t, t[:30])
ok('tap: yes, all day', tap('Aama, full day')); ok('the notification goes away', wait(lambda: 'Innaiku college poneengala?' not in notes().split('Notification List:')[-1].split('mNotificationDelegate')[0].split('Archive')[0], 8)); sh('cmd statusbar collapse'); time.sleep(1)
start(); ok('the day is marked in the app', wait(lambda: js(f"(S.log['{day}']||[]).length===4&&S.log['{day}'].every(x=>x[2]==='p')"), 10), js('JSON.stringify(S.log)')); ok('classes are counted', js("C.sums(S,'db').join()") == '26,30', js("C.sums(S,'db').join()")); painted('Today'); shot('marked')

# the widget, on a screen of the test build
js(f"delete S.log['{day}'];S.set.eve='23:55';save()"); time.sleep(1); print(sh(f'appwidget grantbind --package {P} --user 0')); print(sh(f'am start -W -n {P}/.WidgetTest')); time.sleep(4); t = texts(); shot('widget'); ok('the widget shows the numbers', 'Next miss venaam: Operating Systems' in t and '86.9%' in t and 'Naan irundhen' in t, t)
ok('tap: I was there', tap('Naan irundhen')); time.sleep(2); t = texts(); shot('widget2'); ok('the widget says so', 'Innaiku mark aachu' in t and 'Naan irundhen' not in t, t)
sh('cmd uimode night yes'); time.sleep(3); shot('widget3'); sh('cmd uimode night no'); time.sleep(2); sh('input keyevent 4'); time.sleep(1); start(); ok('and the app knows it', wait(lambda: js(f"(S.log['{day}']||[]).every(x=>x[2]==='p')&&!!S.log['{day}']"), 10), js('JSON.stringify(S.log)'))

# backup to a file, erase, restore from that file
js("S.sc.db={t0:'48'};S.sem={1:[8.1,22]};save();go('settings')"); was = js("JSON.stringify(S)"); click('#bs'); ok('the phone asks where to save', wait(lambda: 'documentsui' in top().lower(), 15), top()); time.sleep(2); shot('save'); ok('Save', tap('Save')); ok('back', wait(lambda: P in top(), 15), top()); f = wait(lambda: [x for x in sh('ls /sdcard/Download /sdcard/Documents').split() if x.startswith('college-backup')], 10); ok('the file is there', bool(f), f)
sh(f'pm clear {P}'); time.sleep(2); start(); ok('after erasing, everything is empty', has('[data-lang=en]') and js('S.on') is False); click('[data-lang=en]'); has('[data-rest]'); click('[data-rest]'); ok('the phone shows its files', wait(lambda: 'documentsui' in top().lower(), 15), top()); time.sleep(3); shot('files'); r = tap('college-backup.*', 12)
if not r: print(texts()); tap('Show roots'); shot('roots'); tap('Downloads'); r = tap('college-backup.*', 12)
ok('choose the backup', r); ok('restored', wait(lambda: js('S.on') is True, 15), js('$("#toast").textContent')); now = js("JSON.stringify(S)"); ok('all of it is the same', json.loads(now) == json.loads(was), [k for k in json.loads(was) if json.loads(was)[k] != json.loads(now).get(k)]); ok('in Tanglish again', js("document.querySelector('[data-tab=today]').textContent") == 'Innaiku')
ok('and a new phone asks to allow notifications', wait(lambda: 'permission' in top().lower(), 10), top()); tap('Allow'); wait(lambda: P in top()); ok('reminders are back', wait(lambda: alarms() > 25, 10), alarms())

# after the phone restarts
adb('root'); time.sleep(4); adb('wait-for-device'); sh(f'am force-stop {P}'); time.sleep(1); ok('nothing is set after a stop', alarms() == 0, alarms()); print(sh(f'am broadcast --include-stopped-packages -a android.intent.action.BOOT_COMPLETED -n {P}/.Reminder')); ok('set again when the phone has started', wait(lambda: alarms() > 25, 15), alarms()); start()

# sharing
def chooser(n):
    ok(n, wait(lambda: re.search('Chooser|Resolver|intentresolver', top())), top()); time.sleep(2); shot(n.split()[0]); t = texts(); sh('input keyevent 4'); time.sleep(1); wait(lambda: P in top()); return t
js("shareSheet('a')"); click('[data-ls]'); t = chooser('text share screen'); ok('it offers the message', any('Indha link' in x for x in t), t[:20])
js("card()"); time.sleep(2); shot('card'); click('[data-pic]'); t = chooser('picture share screen'); ok('the app does not offer itself', 'College' not in t, t); js('closeD()')
js("copy('hello','ok')"); time.sleep(1); ok('back in the app', P in top(), top())

# a link while the app is open, and the back button
sh(f"am start -W -a android.intent.action.VIEW -d '{LINK}' {P}/.MainActivity"); ok('a link that brings nothing new says so', wait(lambda: 'already irukku' in (js("$('#toast').textContent") or '')), [js("$('#toast').textContent"), js('dlg.textContent')[:200]])
js("go('today');wopen('at')"); time.sleep(1); sh('input keyevent 4'); time.sleep(1); ok('back leaves the setup', js('tab') == 'today', js('tab')); js("go('cgpa')"); sh('input keyevent 4'); time.sleep(1); ok('back goes to Today', js('tab') == 'today', js('tab')); sh('input keyevent 4'); time.sleep(1); ok('back leaves the app', P not in top(), top())
print('LOG', [x[:200] for x in adb('logcat', '-d').splitlines() if 'FATAL' in x or ('AndroidRuntime' in x and 'looperzone' in x)][:5])
print('FAILED', bad) if bad else print('all fine'); sys.exit(1 if bad else 0)
