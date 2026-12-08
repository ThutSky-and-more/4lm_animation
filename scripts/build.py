#!/usr/bin/env python3
"""Static original-layout site with content managed through /admin.
Only the Python standard library is required on Netlify.
"""
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
from urllib.parse import urlsplit,quote
import html,json,re,shutil
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'dist';T=ROOT/'templates';CONTENT=ROOT/'content'
OUT.mkdir(exist_ok=True)
PAGES={'home':'index.html','mission':'mission.html','about':'ueber-uns.html','jobs':'jobs.html','contact':'kontakt.html'}
def read_json(path):return json.loads(path.read_text(encoding='utf8'))
DEFAULTS=read_json(T/'editable-defaults.json');IMAGE_DATA=read_json(CONTENT/'images.json')['images'];IMAGES={i['id']:i for i in IMAGE_DATA}
PAGE_DATA={key:read_json(CONTENT/'pages'/(key+'.json')) for key in PAGES}
TEXTS={b['id']:b.get('text','') for p in PAGE_DATA.values() for b in p['blocks']}
TODAY=datetime.now(ZoneInfo('Europe/Zurich')).date().isoformat()

def safe_url(value,fallback='#'):
 value=str(value or '').strip()
 if not value or any(c in value for c in ['\n','\r','\x00']):return fallback
 if value.startswith('//'):return fallback
 scheme=urlsplit(value).scheme.lower()
 return value if scheme in ('','https','http','mailto','tel') else fallback

def esc(value):return html.escape(str(value),quote=True)
def media(value):
 value=safe_url(value,'')
 # Relative asset references respect the base URL of nested article pages.
 return value[1:] if value.startswith('/assets/') else value

def inline(text):
 result=esc(text)
 result=re.sub(r'!\[([^\]]*)\]\(([^)\s]+)\)',lambda m:'<img alt="'+m[1]+'" src="'+esc(media(html.unescape(m[2])))+'" loading="lazy">',result)
 result=re.sub(r'\[([^\]]+)\]\(([^)\s]+)\)',lambda m:'<a href="'+esc(safe_url(html.unescape(m[2])))+'">'+m[1]+'</a>',result)
 result=re.sub(r'\*\*(.+?)\*\*',r'<strong>\1</strong>',result)
 result=re.sub(r'(?<!\*)\*([^*]+)\*(?!\*)',r'<em>\1</em>',result)
 return result

def markdown(text):
 paragraphs=[];ul=[]
 def flush():
  if ul:paragraphs.append('<ul>'+''.join('<li>'+x+'</li>' for x in ul)+'</ul>');ul.clear()
 for block in re.split(r'\n\s*\n',str(text or '').strip()):
  lines=block.splitlines()
  if not lines:continue
  if all(re.match(r'^[-*] ',line) for line in lines):
   ul.extend(inline(line[2:]) for line in lines);flush();continue
  flush()
  if re.match(r'^#{1,3} ',block):
   n=min(4,len(block)-len(block.lstrip('#'))+1);paragraphs.append(f'<h{n}>'+inline(block.lstrip('# '))+f'</h{n}>')
  else:paragraphs.append('<p>'+inline(block).replace('\n','<br>')+'</p>')
 flush();return '\n'.join(paragraphs)

def apply_content(template):
 def text_replace(match):
  key=match[1];default=DEFAULTS['blocks'][key];value=str(TEXTS.get(key,default['text']))
  if value==default['text']:return default['html']
  text=esc(value).replace('\n','<br>')
  if 'mailto:' in default['html']:
   email=re.sub(r'\s','',value);return '<a href="mailto:'+esc(email)+'">'+text+'</a>'
  if 'tel:' in default['html']:return '<a href="tel:'+esc(re.sub(r'[^+0-9]','',value))+'">'+text+'</a>'
  return text
 template=re.sub(r'__4LM_TEXT_([a-z]+_[0-9]+)__',text_replace,template)
 template=re.sub(r'__4LM_IMAGE_([a-f0-9]+)__',lambda m:esc(media(safe_url(IMAGES[m[1]]['image'],DEFAULTS['images'][m[1]]['source']))),template)
 template=re.sub(r'__4LM_ALT_([a-f0-9]+)__',lambda m:esc(IMAGES[m[1]].get('alt','')),template)
 return template

def load_entries(folder):
 entries=[]
 for path in (CONTENT/folder).glob('*.json'):
  data=read_json(path);data['slug']=path.stem
  if data.get('published',True) and str(data.get('date',''))[:10]<=TODAY:entries.append(data)
 return sorted(entries,key=lambda e:(e.get('date',''),e['slug']),reverse=True)
NEWS=load_entries('news');JOBS=load_entries('jobs');LEGACY=read_json(T/'legacy-feature.json')

def news_link(post):return safe_url(post.get('external_url')) if post.get('external_url') else 'news/'+post['slug']+'/'

def feature_markup(original):
 featured=next((n for n in NEWS if n.get('featured')),None)
 if not featured:return ''
 if featured['slug']==LEGACY['slug'] and featured['title']==LEGACY['title'] and featured.get('image')==LEGACY['image']:return original
 image=media(featured.get('image',''));old_artwork=image==media(LEGACY['image'])
 photo='<div class="cms-feature-photo'+(' is-artwork' if old_artwork else '')+'"><img src="'+esc(image)+'" alt="'+esc(featured['title'])+'"></div>'
 return '<figure class="wp-block-image size-full has-custom-border cms-feature-figure"><a href="'+esc(news_link(featured))+'" class="cms-feature-card">'+photo+'<span class="cms-feature-caption"><span class="cms-feature-trophy" aria-hidden="true">🏆</span><strong>'+esc(featured['title'])+'</strong><em>mehr…</em></span></a></figure>'

def render_native(key):
 source=apply_content((T/(key+'.html')).read_text(encoding='utf8'))
 if key=='home':source=re.sub(r'<!--4LM_FEATURE_START-->(.*?)<!--4LM_FEATURE_END-->',lambda m:feature_markup(m[1]),source,flags=re.S)
 if key=='jobs' and JOBS:
  cards=[]
  for job in JOBS:
   meta=' · '.join(str(job.get(f,'')) for f in ['pensum','location','start'] if job.get(f))
   cards.append('<article class="cms-job-card"><h2><a href="jobs/'+job['slug']+'/">'+esc(job['title'])+'</a></h2><p>'+esc(meta)+'</p><a class="wp-block-button__link wp-element-button" href="jobs/'+job['slug']+'/">Stelle ansehen</a></article>')
  source=source.replace('</main>','<section class="cms-jobs-list">'+''.join(cards)+'</section></main>',1)
 return source

def with_main(base,content,title,page_class=''):
 source=re.sub(r'<main\b[^>]*>.*?</main>',lambda _:'<main id="inhalt">'+content+'</main>',base,count=1,flags=re.S)
 source=re.sub(r'<title>.*?</title>',lambda _:'<title>'+esc(title)+' | 4 Länder Mobil</title>',source,count=1,flags=re.S)
 source=re.sub(r'(<body\b[^>]*class=")',lambda m:m[1]+page_class+' ',source,count=1)
 source=source.replace('#wp--skip-link--target','#inhalt')
 return source

for key,name in PAGES.items():(OUT/name).write_text(render_native(key),encoding='utf8')
base=render_native('home')
for name,title in [('animation','Die Vierländerregion in Bewegung'),('quellen','Daten und Bildnachweise'),('404','Seite nicht gefunden')]:
 body=(T/(name+'-body.html')).read_text(encoding='utf8');page=with_main(base,body,title,'animation-page')
 head='<link rel="stylesheet" href="assets/animation.css">'
 if name=='animation':head+='<script type="module" src="assets/map.js"></script>';page=page.replace('href="animation.html"','aria-current="page" href="animation.html"')
 page=page.replace('</head>',head+'</head>');(OUT/(name+'.html')).write_text(page,encoding='utf8')

news_cards=''.join('<article class="cms-news-card"><a href="'+esc(news_link(n))+'"><img src="'+esc(media(n.get('image','')))+'" alt="'+esc(n['title'])+'" loading="lazy"><p class="cms-date">'+esc(n.get('date',''))+'</p><h2>'+esc(n['title'])+'</h2><p>'+esc(n.get('excerpt',''))+'</p></a></article>' for n in NEWS)
news_index=with_main(base,'<section class="cms-editorial"><h1>Aktuelles</h1><div class="cms-news-grid">'+news_cards+'</div></section>','Aktuelles')
(OUT/'news.html').write_text(news_index,encoding='utf8')
# These directories contain generated article pages only, never uploaded media.
for name in ['news','jobs']:
 folder=OUT/name
 if folder.exists():shutil.rmtree(folder)
 folder.mkdir()

def with_base(markup,prefix,self_path):
    markup=markup.replace('<head>','<head><base href="'+prefix+'">',1)
    return re.sub(r'href="#[^\"]*"',lambda m:'href="'+self_path+m[0][6:],markup)

def nested_page(markup,self_path):
    return with_base(markup,'../../',self_path)
# Directory indexes support both Netlify pretty URLs and static file serving.
(OUT/'news/index.html').write_text(with_base(news_index,'../','news/'),encoding='utf8')
(OUT/'jobs/index.html').write_text(with_base(render_native('jobs'),'../','jobs/'),encoding='utf8')

for entry in NEWS:
 inner='<article class="cms-editorial"><p><a href="news.html">Alle News</a></p><p class="cms-date">'+esc(entry.get('date',''))+'</p><h1>'+esc(entry['title'])+'</h1>'
 if entry.get('image'):inner+='<img class="cms-article-image" src="'+esc(media(entry['image']))+'" alt="'+esc(entry['title'])+'">'
 inner+='<p class="cms-lead">'+esc(entry.get('excerpt',''))+'</p>'+markdown(entry.get('body',''))
 if entry.get('external_url'):inner+='<p><a href="'+esc(safe_url(entry['external_url']))+'" target="_blank" rel="noopener">Weitere Informationen</a></p>'
 inner+='</article>';folder=OUT/'news'/entry['slug'];folder.mkdir();(folder/'index.html').write_text(nested_page(with_main(base,inner,entry['title']),'news/'+entry['slug']+'/'),encoding='utf8')
for job in JOBS:
 meta=' · '.join(str(job.get(f,'')) for f in ['pensum','location','start'] if job.get(f));inner='<article class="cms-editorial"><p><a href="jobs.html">Alle Stellen</a></p><h1>'+esc(job['title'])+'</h1><p class="cms-lead">'+esc(meta)+'</p>'+markdown(job.get('description',''))
 if job.get('application_url'):inner+='<p><a class="wp-block-button__link wp-element-button" href="'+esc(safe_url(job['application_url']))+'">Jetzt bewerben</a></p>'
 elif job.get('email'):inner+='<p><a class="wp-block-button__link wp-element-button" href="mailto:'+esc(job['email'])+'?subject='+quote(job['title'])+'">Per E-Mail bewerben</a></p>'
 inner+='</article>';folder=OUT/'jobs'/job['slug'];folder.mkdir();(folder/'index.html').write_text(nested_page(with_main(base,inner,job['title']),'jobs/'+job['slug']+'/'),encoding='utf8')
print(f'Built original-layout website, {len(NEWS)} published news, {len(JOBS)} open jobs, and /admin')
