#!/usr/bin/env python3
"""
Fintech & Tax Intelligence static site compiler (standard library only).

    python3 build.py                 # reads ./data.csv, writes ./dist
    BASE_URL=https://example.com python3 build.py

data.csv (header names are case-insensitive, aliases accepted):
    required: role (job_title, job, title), country (location)
    optional: slug, career_category (category),
              tax_rate (% effective income tax), social_rate (% social security)

Render Static Site: Build Command `python3 build.py`, Publish Directory `dist`.
"""
import csv
import datetime
import hashlib
import html
import json
import math
import os
import urllib.parse

BASE_URL = "https://global-salary-tax-hub.onrender.com"  # 1-line switch for Buyer's Custom Domain
BASE_URL = os.environ.get("BASE_URL", BASE_URL).rstrip("/")

ROOT = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(ROOT, "data.csv")
DIST = os.path.join(ROOT, "dist")
CURRENT_YEAR = datetime.date.today().year
TODAY_ISO = datetime.date.today().isoformat()
SITEMAP_MAX = 2000
DEFAULT_TAX, DEFAULT_SOCIAL = 20.0, 10.0

ALIASES = {
    "role": ("role", "job_title", "job_role", "job", "title", "profession"),
    "country": ("country", "location", "country_name"),
    "slug": ("slug", "url_slug"),
    "category": ("career_category", "category"),
    "tax": ("tax_rate", "income_tax_rate", "effective_tax_rate"),
    "social": ("social_rate", "social_security_rate", "social_security"),
}


def e(value):
    return html.escape(str(value), quote=True)


def slugify(text):
    out = []
    for ch in str(text).lower():
        if ch.isascii() and ch.isalnum():
            out.append(ch)
        elif out and out[-1] != "-":
            out.append("-")
    s = "".join(out).strip("-")[:120]
    return s or "x-" + hashlib.sha1(str(text).encode("utf-8")).hexdigest()[:12]


def parse_rate(raw, default):
    text = str(raw or "").strip().replace("%", "")
    try:
        v = float(text)
    except ValueError:
        return default, False
    if not math.isfinite(v) or v < 0 or v > 100:
        return default, False
    return round(v, 2), True


def load_rows():
    if not os.path.isfile(CSV_PATH):
        raise SystemExit("ERROR: data.csv not found next to build.py (%s)" % ROOT)
    rows, seen, skipped = [], set(), 0
    with open(CSV_PATH, newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        heads = {(h or "").strip().lower().replace(" ", "_"): h for h in (reader.fieldnames or [])}
        cols = {k: next((heads[a] for a in v if a in heads), None) for k, v in ALIASES.items()}
        if not cols["role"] or not cols["country"]:
            raise SystemExit("ERROR: data.csv needs role and country columns. Found: %s" % reader.fieldnames)

        def get(row, key):
            return (row.get(cols[key]) or "").strip() if cols[key] else ""

        for row in reader:
            role, country = get(row, "role"), get(row, "country")
            if not role or not country:
                skipped += 1
                continue
            base = slugify(get(row, "slug") or role + "-salary-tax-calculator-" + country)
            slug, n = base, 2
            while slug in seen:
                slug, n = "%s-%d" % (base, n), n + 1
            seen.add(slug)
            tax, has_tax = parse_rate(get(row, "tax"), DEFAULT_TAX)
            social, has_social = parse_rate(get(row, "social"), DEFAULT_SOCIAL)
            rows.append(dict(role=role, country=country, slug=slug,
                             category=get(row, "category") or "General",
                             tax=tax, social=social, sourced=has_tax and has_social))
    if not rows:
        raise SystemExit("ERROR: data.csv contains no usable rows.")
    if skipped:
        print("Warning: skipped %d rows with an empty role or country." % skipped)
    return rows


def clean_dist():
    if os.path.islink(DIST):
        raise SystemExit("ERROR: dist is a symlink; refusing to clean it.")
    if os.path.isdir(DIST):
        if os.listdir(DIST) and not os.path.isfile(os.path.join(DIST, ".generated-by-build-py")):
            raise SystemExit("ERROR: ./dist exists and was not created by this script. Move it first.")
        for path, dirs, files in os.walk(DIST, topdown=False):
            for f in files:
                os.remove(os.path.join(path, f))
            for d in dirs:
                full = os.path.join(path, d)
                os.remove(full) if os.path.islink(full) else os.rmdir(full)
    os.makedirs(DIST, exist_ok=True)
    write(".generated-by-build-py", TODAY_ISO)


def write(rel, content):
    path = os.path.join(DIST, *rel.split("/"))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(content)


ICONS = {
    "logo": '<path d="M12 2 3 7v10l9 5 9-5V7z"/><path d="M8 13l3 3 5-7"/>',
    "search": '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
    "moon": '<path d="M21 13A9 9 0 1 1 11 3a7 7 0 0 0 10 10z"/>',
    "bookmark": '<path d="M6 3h12v18l-6-4-6 4z"/>',
}


def icon(name):
    return ('<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
            'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">%s</svg>' % ICONS[name])


CSS = r"""
:root{--accent:#635bff;--bg:#f6f8fc;--card:#fff;--text:#0b1b32;--muted:#5b6b84;--line:#e3e8f2;--glass:rgba(255,255,255,.78)}
html[data-theme=dark]{--bg:#070b16;--card:#0f1728;--text:#edf2ff;--muted:#9aabca;--line:#223049;--glass:rgba(9,14,27,.78)}
*{box-sizing:border-box}[hidden]{display:none!important}
body{margin:0;background:var(--bg);color:var(--text);font:16px/1.6 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;transition:background .25s,color .25s}
a{color:inherit}.wrap{max-width:1160px;margin:auto;padding:0 18px}.ico{width:20px;height:20px}
.nav{position:sticky;top:0;z-index:20;background:var(--glass);backdrop-filter:blur(16px);-webkit-backdrop-filter:blur(16px);border-bottom:1px solid var(--line)}
.nav .wrap{display:flex;align-items:center;gap:10px;min-height:64px;flex-wrap:wrap;padding-block:8px}
.brand{display:flex;gap:8px;align-items:center;font-weight:750;text-decoration:none;letter-spacing:-.02em}.brand .ico{color:var(--accent);width:28px;height:28px}
.search{position:relative;flex:1;min-width:200px}.search input{padding-left:38px}.search>.ico{position:absolute;left:12px;top:12px;color:var(--muted)}
.results{position:absolute;left:0;right:0;top:50px;background:var(--card);border:1px solid var(--line);border-radius:14px;max-height:340px;overflow:auto;box-shadow:0 18px 50px #0002}
.results a,.results p{display:block;margin:0;padding:10px 14px;text-decoration:none}.results a:hover,.results a:focus{background:var(--bg)}
input,select,textarea{width:100%;background:var(--card);color:var(--text);border:1px solid var(--line);border-radius:11px;padding:10px 12px;font:inherit}
input[type=range]{padding:0;border:0;background:none;accent-color:var(--accent)}input[type=checkbox]{width:19px;height:19px;accent-color:var(--accent)}
input[type=color]{height:44px;padding:4px}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:7px;border:1px solid var(--line);background:var(--card);color:var(--text);border-radius:11px;padding:9px 14px;font:600 14px system-ui;cursor:pointer;text-decoration:none;transition:transform .15s,box-shadow .15s}
.btn:hover{transform:translateY(-1px);box-shadow:0 8px 22px #0001}.btn.primary{background:var(--accent);border-color:var(--accent);color:#fff}
.hero{padding:64px 0 28px;text-align:center;background:radial-gradient(70% 100% at 50% 0,color-mix(in srgb,var(--accent) 16%,transparent),transparent)}
.hero h1{font-size:clamp(28px,5vw,54px);line-height:1.1;letter-spacing:-.035em;margin:12px auto;max-width:900px}.hero p{color:var(--muted);max-width:680px;margin:auto}
.badge{display:inline-block;font-size:12px;font-weight:600;color:var(--muted);border:1px solid var(--line);background:var(--card);border-radius:99px;padding:6px 12px}
.card{background:var(--card);border:1px solid var(--line);border-radius:20px;padding:22px;box-shadow:0 12px 36px #16325c0a;margin:20px 0}
.card h2,.card h3{margin-top:0;letter-spacing:-.02em}
.grid{display:grid;gap:14px;grid-template-columns:repeat(auto-fit,minmax(min(245px,100%),1fr))}
.tile{display:block;background:var(--card);border:1px solid var(--line);border-radius:16px;padding:16px;text-decoration:none;transition:.18s}
.tile:hover{border-color:var(--accent);transform:translateY(-2px)}.tile small{display:block;color:var(--muted)}
.split{display:grid;gap:20px;grid-template-columns:1.08fr .92fr}
.field{display:block;margin:17px 0;font-weight:600;font-size:14px}.field output{float:right;color:var(--accent)}
.net{border-radius:18px;padding:22px;color:#fff;background:linear-gradient(135deg,var(--accent),color-mix(in srgb,var(--accent) 45%,#020617))}
.net b{display:block;font-size:clamp(28px,4vw,42px);letter-spacing:-.03em;overflow-wrap:anywhere}
.row{display:flex;justify-content:space-between;gap:12px;padding:11px 0;border-bottom:1px solid var(--line)}
.actions{display:flex;gap:9px;flex-wrap:wrap;margin-top:16px}.note{font-size:12.5px;color:var(--muted)}
.check{display:flex;gap:11px;align-items:center;padding:11px 0;border-bottom:1px solid var(--line)}
.bar{height:11px;background:var(--bg);border-radius:99px;overflow:hidden;margin:15px 0 7px}.bar i{display:block;height:100%;width:0;background:var(--accent);transition:width .4s}
.crumbs{display:flex;gap:8px;flex-wrap:wrap;font-size:13px;color:var(--muted);padding-top:20px}
details{border-bottom:1px solid var(--line);padding:13px 0}summary{cursor:pointer;font-weight:600}details p{color:var(--muted)}
.pager{display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;margin:22px 0}
.cols{columns:3 260px;column-gap:24px;padding-left:20px;font-size:14px}
.drawer{position:fixed;inset:0;z-index:50;background:var(--bg);overflow:auto;padding:20px}
.drawer .inner{max-width:760px;margin:auto}.drawer .top{display:flex;justify-content:space-between;align-items:center}
.toast{position:fixed;left:50%;bottom:24px;transform:translateX(-50%);background:#0b1b32;color:#fff;padding:10px 16px;border-radius:11px;z-index:80}
footer{border-top:1px solid var(--line);margin-top:44px;padding:28px 0;color:var(--muted);font-size:13px}
@media(max-width:820px){.split{grid-template-columns:1fr}.hero{padding-top:40px}}
@media(prefers-reduced-motion:reduce){*{transition:none!important}}
@media print{:root,html[data-theme=dark]{--bg:#fff;--card:#fff;--text:#000;--muted:#333;--line:#ccc}
.nav,footer,.no-print,.drawer,.toast,.actions,.pager,.crumbs{display:none!important}
.hero{padding:0;background:none}.split{grid-template-columns:1fr}.card{box-shadow:none;break-inside:avoid}
.net{background:#fff;color:#000;border:2px solid #000}}
"""

JS = r"""
(function(){
'use strict';
var P=window.__PAGE, $=function(s){return document.querySelector(s)}, $$=function(s){return Array.prototype.slice.call(document.querySelectorAll(s))};
function read(k,d){try{var v=JSON.parse(localStorage.getItem(k));return v===null?d:v}catch(x){return d}}
function save(k,v){try{localStorage.setItem(k,JSON.stringify(v));return true}catch(x){return false}}
function merge(a,b){var o={},k;for(k in a)o[k]=a[k];for(k in (b||{}))o[k]=b[k];return o}
var year=new Date().getFullYear();
var defaults=merge(P.defaults,window.SITE_CONFIG), C=merge(defaults,read('gsth_config',{}));
function safeUrl(u){return /^(https?:\/\/|mailto:)/i.test(u||'')?u:''}
function toast(m){var t=document.createElement('div');t.className='toast';t.setAttribute('role','status');t.textContent=m;document.body.appendChild(t);setTimeout(function(){t.remove()},2200)}
function promo(){return C.promoCode||('TAX'+year)}
function theme(t){document.documentElement.dataset.theme=t}
function apply(){
  document.documentElement.style.setProperty('--accent',C.accent);
  theme(read('gsth_theme',null)||C.defaultTheme);
  $$('[data-brand]').forEach(function(n){n.textContent=C.brandName});
  $$('[data-tagline]').forEach(function(n){n.textContent=C.tagline});
  $$('[data-promo]').forEach(function(n){n.textContent=promo()});
  $$('[data-domain]').forEach(function(n){n.textContent=String(C.domain||'').replace(/^https?:\/\//,'')});
  $$('[data-link]').forEach(function(n){var u=safeUrl(C[n.dataset.link]);n.hidden=!u;if(u)n.href=u});
  $$('.ad-slot').forEach(function(n){
    n.innerHTML='';n.hidden=!C.adHtml;if(!C.adHtml)return;
    n.appendChild(document.createRange().createContextualFragment(C.adHtml));
  });
}
apply();
$$('.live-date').forEach(function(n){
  var d=new Date().toLocaleDateString(undefined,{day:'numeric',month:'long',year:'numeric'});
  n.textContent=C.dataReviewed?('Today: '+d+' · Tax brackets & exchange rates last reviewed: '+C.dataReviewed):('Today: '+d+' · Estimates based on editable planning rates');
});
$$('.year').forEach(function(n){n.textContent=year});
$('#themeBtn').onclick=function(){var t=document.documentElement.dataset.theme==='dark'?'light':'dark';theme(t);save('gsth_theme',t)};

/* search + finder */
var indexP=null;
function index(){if(!indexP)indexP=fetch(P.root+'search-index.json').then(function(r){if(!r.ok)throw Error(r.status);return r.json()}).catch(function(x){indexP=null;throw x});return indexP}
var q=$('#q'),res=$('#results'),seq=0;
q.oninput=function(){
  var mine=++seq,terms=q.value.toLowerCase().split(/\s+/).filter(Boolean);
  if(!terms.length){res.hidden=true;return}
  index().then(function(rows){
    if(mine!==seq)return;res.innerHTML='';var n=0;
    for(var i=0;i<rows.length&&n<12;i++){
      var r=rows[i],h=' '+(r[0]+' '+r[1]).toLowerCase();
      if(terms.every(function(t){return h.indexOf(' '+t)>=0})){
        var a=document.createElement('a');a.href=P.root+'p/'+r[2]+'.html';a.textContent=r[0]+' · '+r[1];res.appendChild(a);n++}
    }
    if(!n){var p=document.createElement('p');p.textContent='No matching calculators';res.appendChild(p)}
    res.hidden=false;
  }).catch(function(){res.textContent='Search needs a web server (python3 -m http.server -d dist)';res.hidden=false});
};
document.addEventListener('click',function(x){if(!x.target.closest('.search'))res.hidden=true});
var fr=$('#findRole'),fc=$('#findCountry');
if(fr){
  index().then(function(rows){
    var roles={};rows.forEach(function(r){(roles[r[0]]=roles[r[0]]||{})[r[1]]=r[2]});
    function fill(sel,items,label){sel.innerHTML='';sel.add(new Option(label,''));items.sort().forEach(function(v){sel.add(new Option(v,v))})}
    fill(fr,Object.keys(roles),'Select Job Role');fc.disabled=true;
    fr.onchange=function(){fill(fc,Object.keys(roles[fr.value]||{}),'Select Country');fc.disabled=!fr.value};
    fc.onchange=function(){if(fc.value)location.href=P.root+'p/'+roles[fr.value][fc.value]+'.html'};
  }).catch(function(){$('#finderMsg').textContent='The finder needs a web server. Run: python3 -m http.server -d dist'});
}

/* simulator */
var FX={USD:'$',EUR:'€',GBP:'£',INR:'₹',AED:'AED '};
if($('#sim')){
  var hours=$('#hours'),rate=$('#rate'),exp=$('#expenses'),cur=$('#currency'),tax=$('#taxRate'),soc=$('#socRate'),counted=false;
  var fmt=function(usd){var c=cur.value,x=Number((C.fx||{})[c])||1;return FX[c]+Math.round(usd*x).toLocaleString()};
  var pct=function(n){return Math.min(100,Math.max(0,parseFloat(n.value)||0))/100};
  var runs=read('gsth_runs',0);
  var calc=function(){
    var gross=hours.value*rate.value*(Number(C.workWeeks)||48),ex=Number(exp.value),base=Math.max(0,gross-ex);
    var t=base*pct(tax),s=base*pct(soc),net=gross-ex-t-s;
    var out={gross:gross,tax:t,social:s,net:net,savings:Math.min(ex,gross)*Math.min(1,pct(tax)+pct(soc)),monthly:net/12};
    for(var k in out)$$('[data-out='+k+']').forEach(function(n){n.textContent=(out[k]<0?'-':'')+fmt(Math.abs(out[k]))});
    $('#hoursOut').value=hours.value+' hrs';$('#rateOut').value='$'+rate.value+' USD';$('#expOut').value='$'+Number(exp.value).toLocaleString()+' USD';
  };
  [hours,rate,exp,cur,tax,soc].forEach(function(n){
    n.addEventListener('input',function(){calc();if(!counted){counted=true;save('gsth_runs',++runs);$('#runs').textContent=runs}});
  });
  $('#runs').textContent=runs;calc();
  $('#copyPromo').onclick=function(){
    var t=promo();
    (navigator.clipboard?navigator.clipboard.writeText(t):Promise.reject()).then(function(){toast('Copied '+t)},function(){prompt('Copy your code:',t)});
  };
  $('#printBtn').onclick=function(){window.print()};
  var boxes=$$('.check input'),key='gsth_check_'+P.slug,state=read(key,[]);
  var prog=function(){
    var v=boxes.map(function(b){return b.checked}),p=Math.round(v.filter(Boolean).length/boxes.length*100);
    $('#bar').style.width=p+'%';$('#barText').textContent=p+'% '+(p===100?'Checklist complete':'Audit & Tax Ready');save(key,v);
  };
  boxes.forEach(function(b,i){b.checked=!!state[i];b.onchange=prog});prog();
}

/* bookmarks */
var bd=$('#bookmarks');
function drawMarks(){
  var list=$('#markList'),m=read('gsth_marks',[]);list.innerHTML='';
  if(!m.length){list.textContent='No saved calculators yet.';return}
  m.forEach(function(it){
    var row=document.createElement('div');row.className='row';
    var a=document.createElement('a');a.href=P.root+'p/'+it.s+'.html';a.textContent=it.t;
    var b=document.createElement('button');b.className='btn';b.textContent='Remove';
    b.onclick=function(){save('gsth_marks',read('gsth_marks',[]).filter(function(z){return z.s!==it.s}));drawMarks()};
    row.appendChild(a);row.appendChild(b);list.appendChild(row);
  });
}
$('#marksBtn').onclick=function(){drawMarks();bd.hidden=false};
if($('#saveBtn'))$('#saveBtn').onclick=function(){
  var m=read('gsth_marks',[]);
  if(m.some(function(z){return z.s===P.slug})){toast('Already saved');return}
  m.push({s:P.slug,t:P.title});toast(save('gsth_marks',m)?'Calculator saved':'Browser storage is unavailable');
};

/* owner studio */
var studio=$('#studio'),form=$('#studioForm');
var keys=['brandName','tagline','domain','primaryLink','secondaryLink','conciergeLink','adHtml','promoCode','accent','defaultTheme','dataReviewed'];
function openStudio(){keys.forEach(function(k){form.elements[k].value=C[k]||''});['EUR','GBP','INR','AED'].forEach(function(k){form.elements['fx_'+k].value=(C.fx||{})[k]});studio.hidden=false}
function collect(){var o=merge(C,{});keys.forEach(function(k){o[k]=form.elements[k].value.trim()});o.fx={USD:1};['EUR','GBP','INR','AED'].forEach(function(k){o.fx[k]=parseFloat(form.elements['fx_'+k].value)||defaults.fx[k]});return o}
$$('.studioBtn').forEach(function(b){b.onclick=openStudio});
$$('[data-close]').forEach(function(b){b.onclick=function(){b.closest('.drawer').hidden=true}});
document.addEventListener('keydown',function(x){if(x.key==='Escape')$$('.drawer').forEach(function(d){d.hidden=true})});
$('#applyBtn').onclick=function(){
  C=collect();if(!save('gsth_config',C)){toast('Browser storage is unavailable');return}
  try{localStorage.removeItem('gsth_theme')}catch(x){}
  apply();toast('Preview applied in this browser');
};
$('#resetBtn').onclick=function(){try{localStorage.removeItem('gsth_config')}catch(x){}location.reload()};
$('#downloadBtn').onclick=function(){
  var u=URL.createObjectURL(new Blob(['window.SITE_CONFIG = '+JSON.stringify(collect(),null,2)+';\n'],{type:'text/javascript'}));
  var a=document.createElement('a');a.href=u;a.download='config.js';document.body.appendChild(a);a.click();a.remove();setTimeout(function(){URL.revokeObjectURL(u)},1000);
};
if(new URLSearchParams(location.search).get('admin')==='1')openStudio();
})();
"""

DEFAULTS = {
    "brandName": "Global Salary Tax Hub",
    "tagline": "Know what you keep, wherever you work.",
    "domain": BASE_URL,
    "primaryLink": "", "secondaryLink": "", "conciergeLink": "", "adHtml": "", "promoCode": "",
    "accent": "#635bff", "defaultTheme": "light", "dataReviewed": "", "workWeeks": 48,
    "fx": {"USD": 1, "EUR": 0.86, "GBP": 0.75, "INR": 90, "AED": 3.6725},
}


def js_json(obj):
    return json.dumps(obj, ensure_ascii=False).replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


def studio_html():
    def field(name, label, kind="text"):
        return '<label class="field">%s<input name="%s" type="%s"></label>' % (label, name, kind)
    fx = "".join('<label class="field">%s per 1 USD<input name="fx_%s" type="number" step="any" min="0"></label>' % (c, c)
                 for c in ("EUR", "GBP", "INR", "AED"))
    return """<div class="drawer" id="studio" hidden><div class="inner">
<div class="top"><h2>⚙️ Owner Studio</h2><button class="btn" data-close>Close</button></div>
<p class="note">Live preview is stored in this browser only. To publish for all visitors, download config.js and replace
the deployed copy. Canonical URLs and sitemaps are set at build time with BASE_URL.</p>
<form id="studioForm" onsubmit="return false">
<div class="card"><h3>Brand</h3>%s%s%s</div>
<div class="card"><h3>Monetization</h3>%s%s%s
<label class="field">AdSense / Banner Slot HTML<textarea name="adHtml" rows="5"></textarea></label>%s</div>
<div class="card"><h3>Appearance</h3>%s
<label class="field">Default mode<select name="defaultTheme"><option value="light">Light</option><option value="dark">Dark</option></select></label></div>
<div class="card"><h3>Rates</h3>%s%s</div>
<div class="actions"><button class="btn primary" id="applyBtn" type="button">Apply Live Preview</button>
<button class="btn" id="downloadBtn" type="button">Download Ready config.js</button>
<button class="btn" id="resetBtn" type="button">Reset preview</button></div>
</form></div></div>""" % (
        field("brandName", "Brand name"), field("tagline", "Tagline"), field("domain", "Custom domain URL", "url"),
        field("primaryLink", "Primary payroll/banking affiliate link (Deel/Wise)", "url"),
        field("secondaryLink", "Secondary accounting/tax partner link", "url"),
        field("conciergeLink", "Consultation / WhatsApp concierge URL", "url"),
        field("promoCode", "Exclusive promo code (blank = TAX + current year)"),
        field("accent", "Brand accent color", "color"),
        field("dataReviewed", "Date you last verified tax data and rates (blank = no claim shown)", "date"), fx)


STUDIO = studio_html()


def layout(title, desc, path, body, root, slug="", schema=None):
    url = BASE_URL + "/" + urllib.parse.quote(path)
    if path == "index.html":
        url = BASE_URL + "/"
    page = {"root": root, "slug": slug, "title": title, "defaults": DEFAULTS}
    ld = '<script type="application/ld+json">%s</script>' % js_json(schema) if schema else ""
    return "".join([
        '<!doctype html><html lang="en" data-theme="light"><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width,initial-scale=1">',
        "<title>", e(title), '</title><meta name="description" content="', e(desc), '">',
        '<link rel="canonical" href="', e(url), '"><link rel="icon" href="data:,">',
        '<meta property="og:type" content="website"><meta property="og:title" content="', e(title),
        '"><meta property="og:description" content="', e(desc), '"><meta property="og:url" content="', e(url), '">',
        '<meta name="twitter:card" content="summary">', ld, "<style>", CSS, "</style></head><body>",
        '<header class="nav"><div class="wrap"><a class="brand" href="', root, 'index.html">', icon("logo"),
        '<span data-brand>', e(DEFAULTS["brandName"]), '</span></a>',
        '<div class="search">', icon("search"),
        '<input id="q" type="search" placeholder="Search role or country" aria-label="Search calculators" autocomplete="off">',
        '<div class="results" id="results" hidden></div></div>',
        '<a class="btn" href="', root, 'all-pages.html">All calculators</a>',
        '<button class="btn" id="marksBtn" aria-label="Saved calculators">', icon("bookmark"), "</button>",
        '<button class="btn" id="themeBtn" aria-label="Toggle dark or light mode">', icon("moon"), "</button>",
        '<button class="btn studioBtn">⚙️ Owner Studio</button></div></header>',
        "<main>", body, '<div class="wrap"><div class="ad-slot card no-print" hidden></div></div></main>',
        '<footer><div class="wrap"><strong data-brand></strong> · <span data-tagline></span><br>',
        '© <span class="year">', str(CURRENT_YEAR), '</span> <span data-domain></span>',
        "<p>Educational estimates only, not tax, legal or financial advice. Confirm figures with the relevant tax authority ",
        "or a licensed professional. Partner links may earn this site a commission.</p>",
        '<button class="btn studioBtn">⚙️ Owner Studio</button></div></footer>',
        '<div class="drawer" id="bookmarks" hidden><div class="inner"><div class="top"><h2>Saved calculators</h2>',
        '<button class="btn" data-close>Close</button></div><div id="markList"></div></div></div>',
        STUDIO, '<script src="', root, 'config.js"></script><script>window.__PAGE=', js_json(page), ";", JS,
        "</script></body></html>",
    ])


FINDER = """<section class="card"><h2>Role-to-Country Salary Finder</h2><div class="grid">
<label class="field">I am a<select id="findRole"><option>Loading roles…</option></select></label>
<label class="field">Working from / Paid in<select id="findCountry" disabled><option>Select Country</option></select></label>
</div><div class="note" id="finderMsg"></div></section>"""


def tile(r, root):
    return '<a class="tile" href="%sp/%s.html"><small>%s</small><strong>%s</strong><small>%s</small></a>' % (
        root, r["slug"], e(r["category"]), e(r["role"]), e(r["country"]))


def diverse(rows, limit):
    """Pick rows with varied roles first, so one role never fills the showcase."""
    by_role = {}
    for r in rows:
        by_role.setdefault(r["role"], []).append(r)
    out = []
    groups = list(by_role.values())
    for depth in range(limit):
        for i, g in enumerate(groups):
            if depth < len(g) and len(out) < limit:
                out.append(g[(depth + i) % len(g)])
    return out


def related(rows, i, same_role, same_country):
    r, picks, seen = rows[i], [], {rows[i]["slug"]}
    for group in (same_role[r["role"]][:], same_country[r["country"]][:]):
        start = int(hashlib.md5(r["slug"].encode()).hexdigest(), 16) % len(group)
        taken = 0
        for c in group[start:] + group[:start]:
            if taken == 3:
                break
            if c["slug"] not in seen:
                picks.append(c)
                seen.add(c["slug"])
                taken += 1
    for step in range(1, len(rows)):
        if len(picks) >= 6:
            break
        c = rows[(i + step) % len(rows)]
        if c["slug"] not in seen:
            picks.append(c)
            seen.add(c["slug"])
    return picks[:6]


def calculator_page(rows, i, cats, same_role, same_country):
    r = rows[i]
    role, country = r["role"], r["country"]
    cat_path = "category/%s.html" % cats[r["category"]]
    path = "p/%s.html" % r["slug"]
    url = BASE_URL + "/" + path
    title = "%s Salary & Tax Calculator: %s (%d)" % (role, country, CURRENT_YEAR)
    desc = "Estimate take-home pay, income tax, social contributions and write-off savings for a %s working from or paid in %s." % (role, country)
    origin = ("The starting rates (%g%% income tax, %g%% social contributions) come from this site's dataset." if r["sourced"]
              else "The starting rates (%g%% income tax, %g%% social contributions) include generic placeholders because no complete local rates were supplied.") % (r["tax"], r["social"])
    faqs = [
        ("How is take-home pay estimated for a %s in %s?" % (role, country), "Gross income is hourly rate × weekly hours × working weeks. Expenses are subtracted, then flat effective tax and social rates are applied to the remainder. " + origin),
        ("Does this calculator use progressive tax brackets?", "No. It uses editable flat effective rates for planning. Actual liability in %s can depend on brackets, residency, treaties and local taxes." % country),
        ("Which expenses might a %s be able to deduct?" % role, "Commonly reviewed items include equipment, software, a workspace, professional fees and business travel. Eligibility varies and needs documentation."),
        ("How are other currencies calculated?", "Inputs are in USD and results are converted with exchange rates set by the site owner. Your bank or payout provider may use a different rate."),
        ("Can I file my taxes with this result?", "No. It is a planning estimate. Verify with the tax authority in %s or a licensed adviser before filing." % country),
    ]
    crumbs = [("Home", "index.html"), (r["category"], cat_path), ("All calculators", "all-pages.html"), ("%s in %s" % (role, country), path)]
    schema = {"@context": "https://schema.org", "@graph": [
        {"@type": "SoftwareApplication", "name": title, "url": url, "description": desc, "applicationCategory": "FinanceApplication",
         "operatingSystem": "Web", "dateModified": TODAY_ISO, "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}},
        {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs]},
        {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": n + 1, "name": name, "item": BASE_URL + "/" + p} for n, (name, p) in enumerate(crumbs)]},
    ]}
    root = "../"
    trail = " / ".join('<a href="%s%s">%s</a>' % (root, p, e(n)) for n, p in crumbs[:-1])
    checks = ["Income records and invoices are reconciled", "Receipts for equipment and software are saved",
              "Workspace and internet business use is documented", "Professional fees and travel are logged",
              "Tax payments and residency records are organized"]
    prev_r, next_r = rows[i - 1], rows[(i + 1) % len(rows)]
    body = """<div class="wrap"><nav class="crumbs" aria-label="Breadcrumb">{trail}</nav></div>
<section class="hero"><div class="wrap"><span class="badge live-date">Estimates based on editable planning rates</span>
<h1>{h1}</h1><p>{desc}</p></div></section>
<div class="wrap"><div class="split" id="sim">
<section class="card"><h2>Freelance rate simulator</h2>
<label class="field">Billable hours/week <output id="hoursOut"></output><input id="hours" type="range" min="10" max="60" value="35"></label>
<label class="field">Hourly rate <output id="rateOut"></output><input id="rate" type="range" min="15" max="250" value="55"></label>
<label class="field">Annual deductible expenses <output id="expOut"></output><input id="expenses" type="range" min="0" max="25000" step="250" value="6000"></label>
<label class="field">Display currency<select id="currency"><option value="USD">USD $</option><option value="EUR">EUR €</option><option value="GBP">GBP £</option><option value="INR">INR ₹</option><option value="AED">AED</option></select></label>
<div class="grid"><label class="field">Effective income tax %<input id="taxRate" type="number" min="0" max="100" step="0.1" value="{tax}"></label>
<label class="field">Social security %<input id="socRate" type="number" min="0" max="100" step="0.1" value="{social}"></label></div>
<p class="note">{origin}</p></section>
<section class="card"><div class="net">Net take-home pay / year<b data-out="net"></b><span>about <span data-out="monthly"></span> per month</span></div>
<div class="row"><span>Gross annual income</span><strong data-out="gross"></strong></div>
<div class="row"><span>Estimated tax liability</span><strong data-out="tax"></strong></div>
<div class="row"><span>Social security</span><strong data-out="social"></strong></div>
<div class="row"><span>Tax write-off savings</span><strong data-out="savings"></strong></div>
<p class="note">Calculations you have run on this device: <span id="runs">0</span></p>
<div class="actions"><button class="btn primary" id="copyPromo">Copy code <span data-promo></span></button>
<a class="btn" data-link="primaryLink" target="_blank" rel="sponsored noopener" hidden>Get paid globally</a>
<a class="btn" data-link="secondaryLink" target="_blank" rel="sponsored noopener" hidden>Find tax software</a>
<a class="btn" data-link="conciergeLink" target="_blank" rel="noopener" hidden>Talk to a specialist</a></div></section></div>
<section class="card"><h2>Tax deduction readiness checklist</h2>{checks}
<div class="bar"><i id="bar"></i></div><strong id="barText"></strong>
<div class="actions"><button class="btn primary" id="printBtn">Export Tax &amp; Rate Summary (PDF)</button><button class="btn" id="saveBtn">Save calculator</button></div></section>
<section class="card"><h2>Frequently asked questions</h2>{faq}</section>
<section class="no-print"><h2>Related calculators</h2><div class="grid">{related}</div>
<nav class="pager"><a class="btn" rel="prev" href="{prev}.html">← {prev_name}</a><a class="btn" rel="next" href="{next}.html">{next_name} →</a></nav></section></div>""".format(
        trail=trail, h1=e("%s salary & tax calculator for %s" % (role, country)), desc=e(desc),
        tax="%g" % r["tax"], social="%g" % r["social"], origin=e(origin),
        checks="".join('<label class="check"><input type="checkbox"><span>%s</span></label>' % e(c) for c in checks),
        faq="".join("<details><summary>%s</summary><p>%s</p></details>" % (e(q), e(a)) for q, a in faqs),
        related="".join(tile(x, root) for x in related(rows, i, same_role, same_country)),
        prev=prev_r["slug"], next=next_r["slug"],
        prev_name=e("%s, %s" % (prev_r["role"], prev_r["country"])), next_name=e("%s, %s" % (next_r["role"], next_r["country"])))
    write(path, layout(title, desc, path, body, root, r["slug"], schema))
    return path


def build():
    rows = load_rows()
    clean_dist()
    by_cat, same_role, same_country = {}, {}, {}
    for r in rows:
        by_cat.setdefault(r["category"], []).append(r)
        same_role.setdefault(r["role"], []).append(r)
        same_country.setdefault(r["country"], []).append(r)
    cats, used = {}, set()
    for name in sorted(by_cat):
        base = slugify(name)
        s, n = base, 2
        while s in used:
            s, n = "%s-%d" % (base, n), n + 1
        used.add(s)
        cats[name] = s

    paths = ["index.html", "all-pages.html"]
    hubs = "".join('<a class="tile" href="category/%s.html"><strong>%s</strong><small>%s calculators</small></a>' % (cats[c], e(c), f"{len(by_cat[c]):,}") for c in cats)
    showcase = "".join('<h3>%s</h3><div class="grid">%s</div>' % (e(c), "".join(tile(x, "") for x in diverse(by_cat[c], 6))) for c in cats)
    body = """<section class="hero"><div class="wrap"><span class="badge live-date">Estimates based on editable planning rates</span>
<h1 data-tagline>%s</h1><p>Explore %s take-home pay and freelance rate calculators across %d roles and %d countries.</p></div></section>
<div class="wrap">%s<h2>Career hubs</h2><div class="grid">%s</div><h2>Featured calculators</h2>%s
<p><a class="btn primary" href="all-pages.html">Browse all calculators</a></p></div>""" % (
        e(DEFAULTS["tagline"]), f"{len(rows):,}", len(same_role), len(same_country), FINDER, hubs, showcase)
    write("index.html", layout("Global Salary & Tax Calculators (%d)" % CURRENT_YEAR,
          "Take-home pay, tax and freelance rate calculators by job role and country.", "index.html", body, ""))

    for c, items in by_cat.items():
        path = "category/%s.html" % cats[c]
        paths.append(path)
        body = """<div class="wrap"><nav class="crumbs"><a href="../index.html">Home</a> / <span>%s</span></nav></div>
<section class="hero"><div class="wrap"><span class="badge live-date"></span><h1>%s salary &amp; tax calculators</h1><p>%s calculators in this hub.</p></div></section>
<div class="wrap">%s<h2>Featured</h2><div class="grid">%s</div><p><a class="btn primary" href="../all-pages.html#%s">See every %s calculator</a></p></div>""" % (
            e(c), e(c), f"{len(items):,}", FINDER, "".join(tile(x, "../") for x in diverse(items, 24)), cats[c], e(c))
        write(path, layout("%s Salary & Tax Calculators (%d)" % (c, CURRENT_YEAR),
              "Salary, tax and freelance rate calculators for %s careers." % c, path, body, "../"))

    sections = "".join('<section class="card" id="%s"><h2><a href="category/%s.html">%s</a></h2><ul class="cols">%s</ul></section>' % (
        cats[c], cats[c], e(c), "".join('<li><a href="p/%s.html">%s, %s</a></li>' % (x["slug"], e(x["role"]), e(x["country"])) for x in by_cat[c])) for c in cats)
    write("all-pages.html", layout("All Salary & Tax Calculators (%d)" % CURRENT_YEAR, "Complete directory of every salary and tax calculator.",
          "all-pages.html", '<div class="wrap"><h1>All calculators</h1>%s</div>' % sections, ""))

    for i in range(len(rows)):
        paths.append(calculator_page(rows, i, cats, same_role, same_country))
        if (i + 1) % 1000 == 0:
            print("  %s / %s calculator pages" % (f"{i + 1:,}", f"{len(rows):,}"))

    write("search-index.json", json.dumps([[r["role"], r["country"], r["slug"]] for r in rows], ensure_ascii=False, separators=(",", ":")))
    write("config.js", "window.SITE_CONFIG = %s;\n" % json.dumps(DEFAULTS, ensure_ascii=False, indent=2))

    chunks = math.ceil(len(paths) / SITEMAP_MAX)
    ns = 'xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"'
    head = '<?xml version="1.0" encoding="UTF-8"?>\n'
    for n in range(chunks):
        entries = "".join("<url><loc>%s</loc><lastmod>%s</lastmod></url>\n" % (
            e(BASE_URL + "/" + ("" if p == "index.html" else urllib.parse.quote(p))), TODAY_ISO)
            for p in paths[n * SITEMAP_MAX:(n + 1) * SITEMAP_MAX])
        write("sitemap-%d.xml" % (n + 1), '%s<urlset %s>\n%s</urlset>\n' % (head, ns, entries))
    write("sitemap.xml", "%s<sitemapindex %s>\n%s</sitemapindex>\n" % (head, ns, "".join(
        "<sitemap><loc>%s/sitemap-%d.xml</loc><lastmod>%s</lastmod></sitemap>\n" % (e(BASE_URL), n + 1, TODAY_ISO) for n in range(chunks))))
    write("robots.txt", "User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\n" % BASE_URL)
    write("_redirects", "/home /index.html 301\n/calculators /all-pages.html 301\n")
    print("Done: %s calculators, %d hubs, %s URLs in %d sitemap(s) -> %s" % (f"{len(rows):,}", len(cats), f"{len(paths):,}", chunks, DIST))


if __name__ == "__main__":
    build()


# GOOGLE_SEARCH_CONSOLE_POST_BUILD_INJECTION
from pathlib import Path as _GSCPath
import re as _GSCRe

_gsc_index = _GSCPath("dist/index.html")
if _gsc_index.exists():
    _gsc_html = _gsc_index.read_text(encoding="utf-8")
    _gsc_tag = '<meta name="google-site-verification" content="bNEd929pKWnv3eiyLRpK56n4W0SSEIggL_geAzB2jk4" />'
    _gsc_html = _GSCRe.sub(
        r'<meta\s+name=["\']google-site-verification["\'][^>]*>\s*',
        '', _gsc_html, flags=_GSCRe.I
    )
    if not _GSCRe.search(r'</head>', _gsc_html, flags=_GSCRe.I):
        raise SystemExit("ERROR: Homepage closing </head> not found")
    _gsc_html = _GSCRe.sub(
        r'</head>', lambda m: _gsc_tag + '\n' + m.group(0),
        _gsc_html, count=1, flags=_GSCRe.I
    )
    _gsc_index.write_text(_gsc_html, encoding="utf-8")
    print("Google verification tag inserted.")

# LAST_UPDATED_ALL_LANDING_PAGES
from pathlib import Path as _UpdatedPath
from datetime import datetime as _UpdatedDate, timezone as _UpdatedTimezone, timedelta as _UpdatedTimedelta
import re as _UpdatedRe

_updated_today = _UpdatedDate.now(
    _UpdatedTimezone(_UpdatedTimedelta(hours=5, minutes=30))
).strftime("%B %d, %Y")

_updated_block = (
    '<!-- SITE_LAST_UPDATED_START -->\n'
    '<div id="site-last-updated" style="text-align:center;padding:14px 10px;'
    'font-size:14px;color:#64748b;border-top:1px solid #e2e8f0;'
    'margin-top:24px;">Last updated: ' + _updated_today + '</div>\n'
    '<!-- SITE_LAST_UPDATED_END -->'
)

_updated_count = 0
for _updated_page in _UpdatedPath("dist").rglob("*.html"):
    _updated_html = _updated_page.read_text(encoding="utf-8")
    _updated_html = _UpdatedRe.sub(
        r'<!-- SITE_LAST_UPDATED_START -->.*?<!-- SITE_LAST_UPDATED_END -->',
        '', _updated_html, flags=_UpdatedRe.S
    )
    if _UpdatedRe.search(r'</body\s*>', _updated_html, flags=_UpdatedRe.I):
        _updated_html = _UpdatedRe.sub(
            r'</body\s*>',
            lambda m: _updated_block + '\n' + m.group(0),
            _updated_html, count=1, flags=_UpdatedRe.I
        )
    else:
        _updated_html += '\n' + _updated_block
    _updated_page.write_text(_updated_html, encoding="utf-8")
    _updated_count += 1

print(f"Last updated date {_updated_today} added to {_updated_count} HTML pages.")
