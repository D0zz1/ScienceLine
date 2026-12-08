"""Verify the published article through HTTP after restarting the backend on the same database."""
import html
import json
import re
import time
import urllib.request
from pathlib import Path

def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))

cfg = read_json('.local/settings.json')
marker = read_json('.local/persistence-marker.json')
pid = int(Path('.local/server.pid').read_text(encoding='utf-8-sig'))
assert pid != marker['backend_pid'], 'The recorded backend PID must change after the restart.'
url = f"http://127.0.0.1:{cfg['AppPort']}/articles/{marker['article_id']}"
for attempt in range(100):
    try:
        with urllib.request.urlopen(url,timeout=5) as response:
            assert response.status == 200 and response.url == url
            content = response.read().decode('utf-8')
        break
    except OSError:
        if attempt == 99:
            raise
        time.sleep(.2)

heading = re.search(r'<h1>(.*?)</h1>',content,re.S)
body = re.search(r'<div class="article-body">(.*?)</div>',content,re.S)
assert heading and html.unescape(heading[1]) == marker['title'], 'Changed title'
assert body, 'Article body missing'
paragraphs = [html.unescape(text) for text in re.findall(r'<p>(.*?)</p>',body[1],re.S)]
expected = [p for p in marker['body'].splitlines() if p.strip()]
assert paragraphs == expected, 'Changed article paragraphs'
result = {'result':'PASS','article_id':marker['article_id'],'run_id':marker['run_id'],
          'old_process_pid':marker['backend_pid'],'new_process_pid':pid,'http_status':200,
          'title_exact_match':True,'body_paragraphs_exact_match':len(expected),
          'verification':'Same article URL, exact title and all nonempty body paragraphs in order after restarting the backend.'}
Path('docs/evidence/persistence.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print(json.dumps(result))
