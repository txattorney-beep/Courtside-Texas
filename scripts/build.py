import pathlib,json,html,shutil,gzip,hashlib,datetime,re,xml.etree.ElementTree as ET
ROOT=pathlib.Path(__file__).resolve().parents[1];DIST=ROOT/'dist';ORIGIN='https://courtsidetexas.com';e=html.escape

def build():
 if DIST.exists():shutil.rmtree(DIST)
 shutil.copytree(ROOT/'public',DIST)
 biography=(ROOT/'public'/'biography.html').read_text()
 (DIST/'bio.js').write_text('window.COURTSIDE_BIO='+json.dumps(biography)+';')
 (DIST/'eric-hudson.jpg').unlink(missing_ok=True)
 cat=json.loads(gzip.decompress((DIST/'data'/'catalog.json.gz').read_bytes()))
 from business_catalog import add_business_courts
 cat=add_business_courts(ROOT,DIST,cat)
 from records_catalog import add_records_links,quick_links,court_links
 cat=add_records_links(DIST,cat)
 search_page=DIST/"search/index.html"
 search_page.write_text(search_page.read_text().replace("<!--RECORDS_PORTALS-->",quick_links()))
 urls=['/'];stamp=cat['status']['checkedAt'][:10]
 def link(url,label):return f'<a href="{e(url,quote=True)}" target="_blank" rel="noopener">{e(label)} ↗</a>' if url.startswith(('https://','http://')) else ''
 def page(path,title,desc,content,entity=None,show_search=True,seo_title=None):
  context='courts' if path.startswith('/courts') else {'rules':'local','practice':'practice','administrative-rules':'admin','about':'about'}.get(path.strip('/'),'courts')
  search=f'<form action="/search/" role="search" class="site-search-form"><label class="visually-hidden" for="reference-search">Search all Courtside Texas</label><input type="search" id="reference-search" name="q" placeholder="Search courts, rules, news, and agencies…" maxlength="240"><input type="hidden" name="context" value="{context}"><button type="submit">Search</button></form><p class="site-search-hint">Searches all of Courtside, with this section first.</p>'
  if not show_search:search=''
  target=DIST/path.strip('/')/'index.html';target.parent.mkdir(parents=True,exist_ok=True);urls.append(path)
  structured={'@context':'https://schema.org','@type':'WebPage','name':title,'description':desc,'url':ORIGIN+path,'publisher':{'@type':'Person','name':'Eric A. Hudson','url':ORIGIN+'/about/'}}
  if entity:structured['mainEntity']=entity
  target.write_text(f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(seo_title or title)} | Courtside Texas</title><meta name="description" content="{e(desc,quote=True)}"><link rel="canonical" href="{ORIGIN+path}"><meta name="theme-color" content="#222820"><link rel="icon" href="/favicon.svg"><link rel="stylesheet" href="/styles.css"><link rel="stylesheet" href="/search.css"><script type="application/ld+json">{json.dumps(structured).replace('<',chr(92)+'u003c')}</script></head><body><main class="main details"><nav class="reference-nav"><a class="back-link" href="/">← Courtside Texas</a><a class="back-link" href="/news/">Legal news ↗</a><a class="back-link" href="/sponsor/">Sponsor</a></nav><h1 style="font-size:48px">{e(title)}</h1>{search}{content}<footer class="footer"><p>A resource by <a href="/about/">Eric A. Hudson</a>.  Verify current rules at their official source.  Directory checked {stamp}.</p><a href="/">Search the directory →</a><p><a href="/sponsor/">Sponsorship inquiries</a></p></footer></main></body></html>''')
 for c in cat['courts']:
  ids={str(x) if str(x).startswith('oca-') else 'oca-'+str(x) for x in c.get('ruleDocumentIds',[])}
  for r in c.get('regionalRules',[]):ids.update('oca-'+str(x) for x in r['documentIds'])
  docs=[d for d in cat['documents'] if d['id'] in ids or c['id'] in d.get('courtIds',[])]
  jurisdiction=', '.join(c['counties']) or ', '.join(c['cities'])
  content=f'<p>{e(c["level"])} · {e(jurisdiction)}</p>'+(f'<p>Judge: {e(c["judge"])}</p>' if c.get('judge') else '')+f'<div class="toolbar">{link(c["url"],"Official court website")}{link(c["records"][0]["url"],"Records search")}</div><p>{e(c["records"][0]["note"])}</p><p><a class="primary" href="/?court={e(c["id"],quote=True)}">Open in searchable directory</a></p><h2>Local rules and regional rules</h2><p>Documents associated with this court or its administrative judicial region. Verify applicability to the relevant county and proceeding.</p><ul>'+''.join(f'<li>{link(d["sourceUrl"],d["title"])}</li>' for d in docs)+'</ul>'
  if not docs:content+='<p>No court-specific documents are linked in the current repository. Check the court website for local rules and standing orders.</p>'
  content+=court_links(c)
  content+='<h2>Court locations</h2>'+''.join(f'<p><strong>{e(l.get("county") or l.get("city") or "Location")}</strong><br>{e(l.get("address", ""))}<br>{e(l.get("city", ""))}, TX {e(l.get("zip", ""))}<br>{link(l["url"],"Location website") if l.get("url") else ""}</p>' for l in c.get('locations',[]))
  content+='<p>'+link(c['sourceUrl'],'Official directory source')+'</p>'
  page('/courts/'+c['id']+'/',c['name'],f'{c["name"]}: official website, docket portal, local rules, locations and court information. {jurisdiction}.',content,{'@type':'GovernmentOrganization','name':c['name'],'url':c['url']})
 groups=[('appellate','Appellate courts',['State appellate','Federal appellate']),('district','District courts',['Federal district','State district']),('business','Business Court',['Business Court'])]
 courtlist=quick_links()+'<p><a href="/texas-court-dockets-local-rules/">Guide to finding Texas court dockets and local rules</a></p><p>Browse by court category. State and federal courts are grouped together by function.</p><nav class="reference-category-tabs" aria-label="Court categories">'+''.join(f'<a href="#{key}">{label}</a>' for key,label,levels in groups)+'</nav>'
 for key,label,levels in groups:
  courtlist+=f'<section id="{key}" style="scroll-margin-top:20px"><h2>{label}</h2>'
  for level in levels:
   members=sorted([c for c in cat['courts'] if c['level']==level],key=lambda c:c['name'])
   if not members: continue
   courtlist+=f'<h3>{"Fifth Circuit" if level=="Federal appellate" else level+" courts"}</h3><ul>'+''.join(f'<li><a href="/courts/{e(c["id"])}/">{e(c["name"])}</a> · {e(", ".join(c["counties"]) or c["level"])}</li>' for c in members)+'</ul>'
  courtlist+='</section>'
 page('/courts/','Texas court directory','Browse Texas Business Court divisions, state district courts, state appellate courts, federal district courts, and the Fifth Circuit.',courtlist)
 # Complete, shareable lists for each homepage court set, from the same catalog.
 for level in ['State appellate','Federal appellate','Federal district','State district','Business Court']:
  members=sorted([c for c in cat['courts'] if c['level']==level],key=lambda c:[int(part) if part.isdigit() else part.casefold() for part in re.split(r'(\d+)',c['name'])])
  label='Business Court divisions' if level=='Business Court' else 'Fifth Circuit' if level=='Federal appellate' else level+' courts'
  body=f'<p>All {len(members)} {e(label.lower())} in the current directory.</p><ol class="complete-court-list">'+''.join(f'<li><a href="/courts/{e(c["id"],quote=True)}/">{e(c["name"])}</a>'+(' · '+e(', '.join(c['counties']) or ', '.join(c['cities'])) if c['counties'] or c['cities'] else '')+'</li>' for c in members)+'</ol>'
  page('/court-lists/'+level.lower().replace(' ','-')+'/',label,'Complete list of '+label.lower()+', with links to each court’s details and official resources.',body)
 for catname,path,title,description in [('local','rules','Texas local court rules','Browse local rules and standing orders for Texas courts, with official source links and searchable rule text.'),('practice','practice','Federal and Texas civil practice rules','Find the Texas Rules of Civil Procedure and federal civil practice rules, with official links and searchable rule text.')]:
  ds=[d for d in cat['documents'] if d['category']==catname];body='<p><a class="primary" href="/#'+('local' if catname=='local' else 'practice')+'">Search indexed rule text</a></p><ul>'+''.join(f'<li>{link(d["sourceUrl"],d["title"])} · {e(d.get("county") or d.get("jurisdiction") or "")}</li>' for d in ds)+'</ul>'
  if catname=='local':body='<p><a href="/texas-court-dockets-local-rules/">Guide to finding Texas court dockets and local rules</a></p>'+body
  page('/'+path+'/',title,description,body)
 admin=cat['admin'];body='<p>'+link(admin['search_url'],'Search all Texas Administrative Code text')+'</p><ul>'+''.join(f'<li>{link(a["url"],a["name"])} · Title {a["title"]}, Part {a["part"]}</li>' for a in admin['agencies'])+'</ul>';page('/administrative-rules/','Texas administrative agency rules','All Texas Administrative Code titles and agency parts, with official links and statewide rule search.',body)
 page('/about/','Eric A. Hudson','Eric A. Hudson is an Austin litigation partner handling business disputes, emergency injunctions, construction arbitration, and appeals in Texas.', '<p class="lead">Commercial litigation.  Trials. Arbitration. Appeals.</p>'+biography+'<p><a href="mailto:ehudson@atlawpllc.com">ehudson@atlawpllc.com</a> · <a href="/#about">About Courtside and contact information</a></p><p>Also by Eric A. Hudson: <a href="https://texasreligiouslibertywatch.org/">Texas Religious Liberty Watch</a>.</p>', seo_title='Eric A. Hudson, Austin Business Litigation Attorney')
 page(
  '/sponsor/',
  'Sponsor Courtside Texas',
  'Inquire about sponsorship opportunities on Courtside Texas and The Legal Wire.',
  '<p class="lead">Reach readers who follow Texas courts and Fifth Circuit legal news.</p>'
  '<p>Contact Eric Hudson for sponsorship details, available placements, and rates.</p>'
  '<p><a class="primary" href="mailto:txattorney@gmail.com?subject=Courtside%20Texas%20sponsorship%20inquiry">Email Eric about sponsorship</a></p>',
  show_search=False,
 )
 page('/texas-court-dockets-local-rules/', 'Where to find Texas court dockets and local rules', 'Find official Texas court docket searches, local rules, and standing orders for state trial courts, the Business Court, federal districts, and the Fifth Circuit.', '''<p class="lead">Find the official docket, local rules, and standing orders for the Texas state or federal court handling your case.</p>
<p>By <a href="/about/">Eric A. Hudson</a> · Sources checked November 29, 2026</p>
<nav class="reference-category-tabs" aria-label="Jump to court type"><a href="#state-trial">Texas trial courts</a><a href="#business">Texas Business Court</a><a href="#state-appeals">Texas appeals</a><a href="#federal-district">Federal district courts</a><a href="#fifth-circuit">Fifth Circuit</a></nav>
<section id="state-trial"><h2>Texas district, county, probate, justice, and municipal courts</h2>
<p><strong>Dockets:</strong> Use the exact court, county, and cause number. Start with the district or county clerk for a district or county court case. For a justice or municipal court case, start with that court. The clerk can tell you which portal to use and how to request records not available online.</p>
<ul><li><a href="https://card.txcourts.gov/directorysearch.aspx">Texas Office of Court Administration judicial directory</a></li><li><a href="https://www.txcourts.gov/about-texas-courts/frequently-asked-questions/">Texas Judicial Branch guidance on trial court records</a></li></ul>
<p><strong>Local rules:</strong> Filter the state repository by court name, county, or court type, then check for applicable standing orders and forms. A rule for one court or county may not apply to another.</p><p><a href="https://topics.txcourts.gov/LocalRulesPublic/">Search the official Texas local rules, forms, and standing orders repository</a></p></section>
<section id="business"><h2>Texas Business Court</h2>
<p><strong>Dockets:</strong> The court’s records page directs readers to re:SearchTX and lists options for checking hearings. Start with the Business Court cause number if you have it.</p>
<p><strong>Rules:</strong> The court’s practice page provides local rules, administrative rules, and forms. Check for the materials applicable to the division and for case-specific orders.</p>
<ul><li><a href="https://www.txcourts.gov/businesscourt/records-hearings-search/">Business Court records and hearings</a></li><li><a href="https://www.txcourts.gov/businesscourt/practice-before-the-court/">Business Court rules and practice materials</a></li></ul></section>
<section id="state-appeals"><h2>Texas appellate courts</h2>
<p><strong>Dockets:</strong> Use the appellate cause number and choose the court. The Texas appellate case-search system is separate from trial court records. The judicial directory links to the Supreme Court of Texas, the Court of Criminal Appeals, and the courts of appeals.</p>
<p><strong>Rules:</strong> Start with the Texas Rules of Appellate Procedure and check the particular court’s page and the official repository for local rules and orders.</p>
<ul><li><a href="https://dev-search.txcourts.gov/CaseSearch.aspx?coa=cossup">Texas appellate case search (TAMES)</a></li><li><a href="https://www.txcourts.gov/judicial-directory.aspx">Texas Judicial Branch directory</a></li><li><a href="https://www.txcourts.gov/rules-forms/rules-standards/">Texas statewide rules and standards</a></li><li><a href="https://topics.txcourts.gov/LocalRulesPublic/">Official local rules and standing orders</a></li></ul></section>
<section id="federal-district"><h2>Federal district courts in Texas</h2>
<p><strong>Dockets:</strong> If you know the district, go directly to its CM/ECF portal through PACER. If you do not, start with the national PACER Case Locator. PACER requires an account and fees may apply. For a recent filing, use the issuing court’s docket rather than relying only on the national index.</p>
<ul><li><a href="https://pcl.uscourts.gov/pcl/index.jsf">PACER Case Locator</a></li><li><a href="https://pacer.uscourts.gov/file-case/court-cmecf-lookup">Official court-by-court CM/ECF lookup</a></li></ul>
<p><strong>Local rules:</strong> Use the district’s own rules page. Also look for general orders, the assigned judge’s procedures, and orders in the case.</p>
<ul><li><a href="https://www.txnd.uscourts.gov/rules-and-orders">Northern District of Texas rules and orders</a></li><li><a href="https://www.txs.uscourts.gov/page/local-federal-rules">Southern District of Texas local rules</a></li><li><a href="https://txed.uscourts.gov/rules-and-orders">Eastern District of Texas rules and orders</a></li><li><a href="https://www.txwd.uscourts.gov/court-information/appellate-federal-and-local-court-rules/">Western District of Texas rules</a></li></ul></section>
<section id="fifth-circuit"><h2>U.S. Court of Appeals for the Fifth Circuit</h2>
<p><strong>Dockets:</strong> Use the Fifth Circuit case-information page to find the appellate docket in CM/ECF. Search the appeal separately from the district court case.</p>
<p><strong>Rules:</strong> The court’s rules page includes the Federal Rules of Appellate Procedure, Fifth Circuit rules, and internal operating procedures.</p>
<ul><li><a href="https://www.ca5.uscourts.gov/electronic-case-filing/case-information">Fifth Circuit case information</a></li><li><a href="https://www.ca5.uscourts.gov/rules-procedures">Fifth Circuit rules and procedures</a></li></ul></section>
<p><strong>Before relying on a search:</strong> A missing result does not establish that a case or filing does not exist. Some records may be restricted, delayed, or unavailable online. Confirm important entries with the court or clerk. For deadlines, check the controlling rule, applicable orders, and notices in the case.</p>
<p><a href="/courts/">Browse the Courtside Texas court directory</a> · <a href="/rules/">Search local court rules on Courtside Texas</a></p>''', show_search=False, seo_title='Texas Court Dockets and Local Rules: Where to Search')
 from news_page import build_news_page
 build_news_page(ROOT,DIST)
 from search_index import build_search_index
 build_search_index(ROOT,DIST,cat)
 urls.append('/news/')
 dates=sitemap_dates(urls,DIST,ROOT/'site')
 xml='<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join(f'<url><loc>{ORIGIN+u}</loc><lastmod>{dates[u]}</lastmod></url>' for u in urls)+'</urlset>'
 # Catalog data and scripts must remain crawlable so engines can render the app.
 # Internal search results carry noindex,follow in their HTML, not a crawl block.
 (DIST/'sitemap.xml').write_text(xml);(DIST/'robots.txt').write_text('User-agent: *\nAllow: /\nSitemap: '+ORIGIN+'/sitemap.xml\n');(DIST/'CNAME').write_text('courtsidetexas.com\n');(DIST/'.nojekyll').touch()
 (DIST/'404.html').write_text('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Page not found | Courtside Texas</title><link rel="stylesheet" href="/styles.css"><main class="main"><h1>Let’s get you to the right court.</h1><p>This page could not be found.</p><a class="primary" href="/">Search Courtside Texas</a><footer class="footer"><p><a href="/sponsor/">Sponsorship inquiries</a></p></footer></main></html>')
 version_assets(DIST)
 print(json.dumps({'pages':len(urls),'courts':len(cat['courts']),'sitemap':'dist/sitemap.xml'}))
def sitemap_dates(urls,dist,previous):
 """Keep lastmod stable until a page's content changes, not every build."""
 old={}
 if (previous/'sitemap.xml').exists():
  ns={'s':'http://www.sitemaps.org/schemas/sitemap/0.9'}
  for entry in ET.parse(previous/'sitemap.xml').findall('s:url',ns):
   old[entry.findtext('s:loc',namespaces=ns)]=entry.findtext('s:lastmod',namespaces=ns)
 today=datetime.datetime.now(datetime.timezone.utc).date().isoformat()
 def normalized(path):
  return re.sub(r'/assets/([a-z-]+)\.[a-f0-9]{12}\.(js|css)',r'/\1.\2',path.read_text())
 result={}
 for url in urls:
  relative=url.strip('/')+'/index.html' if url!='/' else 'index.html'
  prior=previous/relative;last=old.get(ORIGIN+url)
  unchanged=prior.exists() and normalized(dist/relative)==normalized(prior)
  result[url]=last if unchanged and last else today
 return result

def version_assets(dist):
 built_at=datetime.datetime.now(datetime.timezone.utc).isoformat()
 files=['share.js','share.css','search-engine.js','search.js','search.css','app.js','bio.js','styles.css','news.js','news.css']
 version=hashlib.sha256(b''.join((dist/name).read_bytes() for name in files)+(ROOT/'public/sw.js').read_bytes()).hexdigest()[:16]
 mapping={}
 assets=dist/'assets';assets.mkdir(exist_ok=True)
 # Cached HTML and open tabs may still reference earlier immutable asset hashes.
 previous_assets=ROOT/'site'/'assets'
 if previous_assets.exists():shutil.copytree(previous_assets,assets,dirs_exist_ok=True)
 for name in files:
  source=(dist/name).read_text().replace('__COURTSIDE_RELEASE__',version).replace('__COURTSIDE_BUILT_AT__',built_at)
  for old,new in mapping.items():source=source.replace("'"+old+"'","'"+new+"'")
  (dist/name).write_text(source)
  digest=hashlib.sha256(source.encode()).hexdigest()[:12]
  stem,extension=name.rsplit('.',1);target=f'/assets/{stem}.{digest}.{extension}'
  (dist/target.lstrip('/')).write_text(source);mapping['/'+name]=target
 for page in dist.rglob('*.html'):
  content=page.read_text()
  notice='<div class="rights-notice" style="font-size:12px;line-height:1.6;margin-top:16px"><p>© 2026 Eric A. Hudson. All rights reserved in original copyrightable materials and protectable selection and arrangement.</p><p>Courtside Texas™ is used as a trademark by Eric A. Hudson. Third-party materials and marks belong to their respective owners. No copyright is claimed in public-domain material.</p></div>'
  content=re.sub(r'<p class="copyright">.*?</p>', '', content)
  if '</footer>' in content:
   content=content.replace('</footer>',notice+'</footer>',1)
  else:
   content=content.replace('</body>','<footer class="footer" style="padding:20px 32px">'+notice+'</footer></body>')
  content=content.replace('</head>','<link rel="stylesheet" href="/share.css"><script src="/share.js" defer></script></head>')
  for old,new in mapping.items():content=content.replace('"'+old+'"','"'+new+'"')
  page.write_text(content)
 worker=(dist/'sw.js').read_text().replace('__COURTSIDE_RELEASE__',version)
 for old,new in mapping.items():worker=worker.replace("'"+old+"'","'"+new+"'")
 (dist/'sw.js').write_text(worker)
 (dist/'release.json').write_text(json.dumps({'version':version,'builtAt':built_at}))

if __name__=='__main__':build()
