from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse

from app.core.config import get_settings, load_env
from app.core.response import install_exception_handlers
from app.core.security import enforce_api_key, rate_limit_ip
from app.routers import router

load_env()
settings = get_settings()

app = FastAPI(title="Social Multi-DB API", version="0.1.0")
install_exception_handlers(app)


@app.middleware("http")
async def security_and_rate_limit(request: Request, call_next):
    
    if request.url.path != "/health":
        rate_limit_ip(request)
        enforce_api_key(request, settings)
    return await call_next(request)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


app.include_router(router)

UI_HTML = r"""
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <title>Multi-DB Console</title>

  <script src="https://cdn.tailwindcss.com"></script>
  <script defer src="https://unpkg.com/alpinejs@3.x.x/dist/cdn.min.js"></script>

  <style>
    .grid-bg {
      background-image:
        linear-gradient(to right, rgba(16,185,129,0.05) 1px, transparent 1px),
        linear-gradient(to bottom, rgba(16,185,129,0.05) 1px, transparent 1px);
      background-size: 24px 24px;
    }
    .mono {
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    }
  </style>
</head>

<body class="bg-green-50 text-slate-900">
<div class="min-h-screen flex" x-data="dbms()">

<!-- ================= SIDEBAR ================= -->
<aside class="w-72 bg-white border-r border-green-200 flex flex-col">

  <div class="px-4 py-4 border-b border-green-200">
    <div class="text-lg font-bold text-green-700">Multi-DB Console</div>
    <div class="text-xs text-slate-500">Social Media Backend</div>
  </div>

  <div class="p-4 space-y-3">
    <div class="text-xs font-semibold text-slate-500">DATABASES</div>

    <template x-for="c in connections" :key="c.id">
      <button
        class="w-full text-left px-3 py-3 rounded border transition flex items-center gap-3"
        :class="activeConn===c.id ? 
          'bg-green-600 text-white border-green-600' :
          'bg-white border-green-200 hover:bg-green-50'"
        @click="selectConn(c.id)"
      >
        <img :src="c.icon"
             class="w-6 h-6"
             style="filter: brightness(0) invert(1);"
             x-show="activeConn===c.id">

        <img :src="c.icon"
             class="w-6 h-6"
             x-show="activeConn!==c.id">

        <div>
          <div class="font-semibold" x-text="c.label"></div>
          <div class="text-xs opacity-80" x-text="c.note"></div>
        </div>
      </button>
    </template>
  </div>

  <div class="mt-auto border-t border-green-200 p-4">
    <button class="w-full text-sm px-3 py-2 rounded border border-green-200 hover:bg-green-50"
            @click="checkHealth()">
      Check /health
    </button>
  </div>

</aside>

<!-- ================= MAIN ================= -->
<main class="flex-1 grid-bg">

<header class="bg-white border-b border-green-200 px-6 py-4 flex justify-between items-center">
  <div>
    <div class="text-sm text-slate-500">Active Database</div>
    <div class="font-semibold text-lg" x-text="activeConnLabel()"></div>
  </div>

  <div class="flex items-center gap-2">
    <input class="border border-green-200 rounded px-3 py-2 text-sm"
           placeholder="X-API-Key"
           x-model="apiKey">
    <button class="bg-green-600 text-white px-3 py-2 rounded text-sm"
            @click="saveKey()">Save</button>
  </div>
</header>

<div class="max-w-6xl mx-auto p-6 space-y-6">

  <!-- QUERY RUNNER -->
  <section class="bg-white border border-green-200 rounded-lg p-6 space-y-4">
    <div class="flex justify-between items-center">
      <div>
        <div class="font-semibold text-slate-800">Query Runner</div>
        <div class="text-xs text-slate-500">REST-based console</div>
      </div>
      <button class="bg-green-600 text-white px-4 py-2 rounded text-sm"
              @click="run()">Run</button>
    </div>

    <div class="grid md:grid-cols-3 gap-4">
      <select class="border border-green-200 rounded px-3 py-2"
              x-model="method">
        <option>GET</option>
        <option>POST</option>
        <option>DELETE</option>
      </select>

      <input class="border border-green-200 rounded px-3 py-2 mono"
             x-model="endpoint">

      <button class="border border-green-200 rounded px-3 py-2"
              @click="loadPreset()">Load Preset</button>
    </div>

    <textarea class="w-full h-40 border border-green-200 rounded px-3 py-2 mono"
              x-model="body"
              placeholder='{"key":"value"}'></textarea>

    <template x-if="message">
      <div class="bg-green-100 border border-green-200 p-3 text-green-800 text-sm"
           x-text="message"></div>
    </template>

    <template x-if="error">
      <div class="bg-red-100 border border-red-200 p-3 text-red-800 text-sm"
           x-text="error"></div>
    </template>
  </section>

  <!-- RESULTS -->
  <section class="bg-white border border-green-200 rounded-lg p-6">
    <div class="flex justify-between mb-3">
      <div class="font-semibold">Results</div>
      <button class="text-sm border border-green-200 px-3 py-1 rounded"
              @click="copyResult()">Copy</button>
    </div>

    <pre class="mono text-xs bg-green-50 border border-green-200 rounded p-4 overflow-auto"
         style="max-height:400px;"
         x-text="resultText"></pre>
  </section>

</div>
</main>
</div>

<script>
function dbms() {
  return {

    apiKey: localStorage.getItem('x_api_key') || '',
    activeConn: 'pg',
    method: 'GET',
    endpoint: '/users',
    body: '',
    resultText: '',
    message: '',
    error: '',

    connections: [
      { id:'pg', label:'Supabase Postgres', note:'Users',
        icon:'https://cdn.jsdelivr.net/npm/simple-icons@v11/icons/supabase.svg' },
      { id:'mongo', label:'MongoDB Atlas', note:'Posts',
        icon:'https://cdn.jsdelivr.net/npm/simple-icons@v11/icons/mongodb.svg' },
      { id:'neo4j', label:'Neo4j AuraDB', note:'Follows',
        icon:'https://cdn.jsdelivr.net/npm/simple-icons@v11/icons/neo4j.svg' },
      { id:'redis', label:'Upstash Redis', note:'Likes',
        icon:'https://cdn.jsdelivr.net/npm/simple-icons@v11/icons/redis.svg' },
      { id:'tidb', label:'TiDB Cloud', note:'Notifications',
        icon:'data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMjAwIiBoZWlnaHQ9IjUwIiB2aWV3Qm94PSIwIDAgMjAwIDUwIiB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciPjx0ZXh0IHg9IjAiIHk9IjM1IiBmb250LXNpemU9IjM1IiBmb250LWZhbWlseT0iQXJpYWwiIGZpbGw9IiNFNjAwMDAiPlRpREI8L3RleHQ+PC9zdmc+' },
    ],

    saveKey() {
      localStorage.setItem('x_api_key', this.apiKey);
      this.message = 'API key saved.';
      this.error = '';
    },

    headers() {
      const h = {'Content-Type':'application/json'};
      if (this.apiKey) h['X-API-Key'] = this.apiKey;
      return h;
    },

    activeConnLabel() {
      const c = this.connections.find(x=>x.id===this.activeConn);
      return c ? c.label : '';
    },

    selectConn(id) {
      this.activeConn = id;
      if(id==='pg') this.endpoint='/users';
      if(id==='mongo') this.endpoint='/posts';
      if(id==='neo4j') this.endpoint='/follows';
      if(id==='redis') this.endpoint='/posts/{id}/like';
      if(id==='tidb') this.endpoint='/notifications';
    },

    loadPreset() {
      if(this.endpoint==='/users')
        this.body = JSON.stringify({name:'Alice', email:'alice@example.com'}, null, 2);
      else if(this.endpoint==='/posts')
        this.body = JSON.stringify({user_id:'u1', content:'Hello Mongo!'}, null, 2);
      else if(this.endpoint==='/follows')
        this.body = JSON.stringify({follower_id:'u1', following_id:'u2'}, null, 2);
      else if(this.endpoint==='/notifications')
        this.body = JSON.stringify({user_id:'u1', message:'Hello TiDB!'}, null, 2);
      else
        this.body = '';
    },

    async run() {
      this.message='';
      this.error='';
      try {
        let url = this.endpoint;
        if(url.includes('{id}')) {
          const id = prompt('Enter ID:');
          if(!id) return;
          url = url.replaceAll('{id}', id);
        }

        const opts = {method:this.method, headers:this.headers()};
        if(this.method==='POST' && this.body)
          opts.body=this.body;

        const res = await fetch(url, opts);
        const json = await res.json();
        this.resultText = JSON.stringify(json, null, 2);

        if(!json.ok) throw new Error(json.error?.message);
        this.message='Success';
      }
      catch(e){ this.error=String(e); }
    },

    async checkHealth() {
      const r = await fetch('/health');
      const j = await r.json();
      this.resultText = JSON.stringify(j,null,2);
      this.message='Health OK';
    },

    async copyResult() {
      await navigator.clipboard.writeText(this.resultText||'');
      this.message='Copied';
    }
  }
}
</script>

</body>
</html>
""".strip()


@app.get("/ui", response_class=HTMLResponse)
def ui():
    return HTMLResponse(UI_HTML)