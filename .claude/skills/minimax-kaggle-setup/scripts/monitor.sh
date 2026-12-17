#!/bin/bash
# ntfy-only monitor (no Kaggle API calls => no 429). usage: monitor.sh [since=15m] [topic]
T=${2:-$(cat .minimax_topic)}
curl -sS -m 20 "https://ntfy.sh/$T/json?poll=1&since=${1:-15m}" | python3 -c "
import sys,json,time
rows=[json.loads(l) for l in sys.stdin if l.strip()]
rows=[r for r in rows if r.get('event')=='message']
ev=[r for r in rows if '\"event\"' in r['message']]
print('messages:',len(rows))
for r in ev[-8:]: print('EVENT', time.strftime('%H:%M:%S', time.gmtime(r['time'])), r['message'][:400])
if rows: print('LAST ', time.strftime('%H:%M:%S', time.gmtime(rows[-1]['time'])), rows[-1]['message'][:500])
"
