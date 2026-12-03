"""Deterministic evidence, complete lineage checks and scenario sensitivity analysis."""
import hashlib, json, math, re
from collections import defaultdict, deque
from .models import Graph, Scenario

def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False)

def digest(value): return hashlib.sha256(canonical(value).encode()).hexdigest()

def tokens(s): return set(re.findall(r'[\w]+',s.casefold()))

class Index:
    def __init__(self,g:Graph):
        self.g=g
        self.assets={a.id:a for a in g.assets}; self.brands={a.id:a for a in g.brands}; self.campaigns={a.id:a for a in g.campaigns}
        self.nodes={a.id:a for a in [*g.assets,*g.brands,*g.campaigns,*g.audiences]}
        self.out=defaultdict(list); self.inc=defaultdict(list)
        for e in g.edges:
            self.out[e.source].append(e); self.inc[e.target].append(e)
    def walk(self,starts,kinds,direction='out'):
        """Complete traversal over the validated bounded graph; one shortest evidence path per node."""
        adj=self.out if direction=='out' else self.inc
        seen={n:[] for n in sorted(set(starts))}; queue=deque(seen)
        while queue:
            n=queue.popleft()
            for e in sorted(adj[n],key=lambda e:(e.kind,e.source,e.target)):
                if e.kind not in kinds: continue
                nxt=e.target if direction=='out' else e.source
                if nxt not in seen:
                    seen[nxt]=seen[n]+[e.model_dump()]; queue.append(nxt)
        return seen
    def assets_for(self,campaign): return sorted(e.target for e in self.out[campaign] if e.kind=='USES')
    def upstream(self,asset): return self.walk([asset],{'DERIVED_FROM'})

def affected(g,s):
    ix=Index(g)
    if s.mode=='brand_change':
        if s.target_id not in ix.brands: raise ValueError('brand target required')
        starts=[e.source for e in ix.inc[s.target_id] if e.kind=='GOVERNED_BY']
        paths=ix.walk(starts,{'DERIVED_FROM','USES'},'in')
    elif s.mode=='campaign_forecast':
        if s.target_id not in ix.campaigns: raise ValueError('campaign target required')
        paths={s.target_id:[]}
        paths.update(ix.walk(ix.assets_for(s.target_id),{'DERIVED_FROM'}))
    else:
        if s.target_id not in ix.assets: raise ValueError('asset target required')
        if s.replacement_id and s.replacement_id not in ix.assets: raise ValueError('replacement not found')
        paths=ix.walk([s.target_id],{'DERIVED_FROM','USES'},'in')
    return {'assets':sorted(n for n in paths if n in ix.assets),'campaigns':sorted(n for n in paths if n in ix.campaigns),'paths':paths}

def retrieve(g,s,impact,limit=30):
    ix=Index(g); q=tokens(s.question); seeds={s.target_id,*impact['assets'],*impact['campaigns']}
    if s.replacement_id: seeds.add(s.replacement_id)
    # Semantic retrieval can be swapped in; default lexical cosine plus graph relevance.
    paths=ix.walk(seeds,{'DERIVED_FROM','GOVERNED_BY','USES','TARGETS'})
    candidates=[]
    for n,obj in ix.nodes.items():
        words=tokens(canonical(obj.model_dump(mode='json')))
        lexical=len(q&words)/math.sqrt(max(1,len(q))*max(1,len(words)))
        graph_bonus=1/(1+len(paths[n])) if n in paths else 0
        score=.65*graph_bonus+.35*lexical
        if score: candidates.append((score,n,obj))
    ranked=sorted(candidates,key=lambda r:(-r[0],r[1]))[:limit]
    return {'method':'lexical_cosine_plus_graph','evidence':[{'id':n,'name':obj.name,'score':round(score,6),'path':paths.get(n,[]),'node_digest':digest(obj.model_dump(mode='json'))} for score,n,obj in ranked], 'truncated':len(candidates)>limit}

def rights_review(g,s,impact):
    ix=Index(g); findings=[]; checked=0
    def check(asset,campaign,derivative,path):
        nonlocal checked
        checked+=1; r=ix.assets[asset].rights; reasons=[]
        if r.status!='verified' or not r.reference.strip(): reasons.append('unverified rights evidence')
        if r.expires is None: reasons.append('license expiry unknown')
        elif r.expires<s.as_of: reasons.append('license expired')
        if campaign.territory not in r.territories and 'GLOBAL' not in r.territories: reasons.append('territory not licensed')
        if campaign.channel not in r.channels: reasons.append('channel not licensed')
        if derivative and not r.derivatives_allowed: reasons.append('derivative use prohibited')
        if reasons: findings.append({'asset_id':asset,'campaign_id':campaign.id,'reasons':reasons,'path':path})
    for cid in impact['campaigns']:
        c=ix.campaigns[cid]
        for original in ix.assets_for(cid):
            # Only directly used assets are replaced. Derivatives require redesign and review.
            root=s.replacement_id if s.mode=='creative_replacement' and original==s.target_id else original
            for asset,path in ix.upstream(root).items(): check(asset,c,asset!=root,path)
    return {'checked':checked,'findings':findings,'clear':checked>0 and not findings,'basis':'Declared license metadata only; not legal or copyright verification.'}

def brand_review(g,s,impact):
    ix=Index(g); findings=[]; checked=0
    roots=set(impact['assets'])
    if s.replacement_id: roots.add(s.replacement_id)
    for cid in impact['campaigns']:
        roots.update(ix.assets_for(cid))
    # For replacement check intended directly used roots; ancestors still matter for rights.
    if s.mode=='creative_replacement' and s.target_id in roots:
        roots.remove(s.target_id)
    for aid in sorted(roots):
        asset=ix.assets[aid]
        # Inherit brand associations from upstream originals.
        brands={e.target for n in ix.upstream(aid) for e in ix.out[n] if e.kind=='GOVERNED_BY'}
        if not brands:
            findings.append({'asset_id':aid,'brand_id':None,'reasons':['brand association missing']}); continue
        for bid in sorted(brands):
            checked+=1; b=ix.brands[bid]; expected=s.new_logo_version if s.mode=='brand_change' and bid==s.target_id else b.logo_version
            why=[]; tags={t.casefold() for t in asset.tags}
            if asset.logo_version!=expected: why.append('logo version mismatch')
            missing=sorted({t.casefold() for t in b.required_tags}-tags)
            forbidden=sorted({t.casefold() for t in b.forbidden_tags}&tags)
            if missing: why.append('missing tags: '+', '.join(missing))
            if forbidden: why.append('forbidden tags: '+', '.join(forbidden))
            if b.allowed_colors and (not asset.colors or set(map(str.lower,asset.colors))-set(map(str.lower,b.allowed_colors))): why.append('palette metadata mismatch or missing')
            if why: findings.append({'asset_id':aid,'brand_id':bid,'reasons':why})
    if s.replacement_id:
        def associated(aid): return {e.target for n in ix.upstream(aid) for e in ix.out[n] if e.kind=='GOVERNED_BY'}
        if not associated(s.target_id) or associated(s.target_id)!=associated(s.replacement_id):
            findings.append({'asset_id':s.replacement_id,'brand_id':None,'reasons':['replacement must preserve target brand associations']})
    return {'checked':checked,'findings':findings,'clear':checked>0 and not findings,'basis':'Declared design metadata; no automated visual brand certification.'}

def forecast(g,s,impact):
    ix=Index(g); rows=[]
    for cid in impact['campaigns']:
        c=ix.campaigns[cid]
        def compute(a,b):
            ctr=max(0,min(1,c.ctr*(1+a))); cv=max(0,min(1,c.conversion_rate*(1+b)))
            clicks=c.impressions*ctr; conversions=clicks*cv; revenue=conversions*c.order_value
            return {'ctr':round(ctr,8),'conversion_rate':round(cv,8),'clicks':round(clicks,2),'conversions':round(conversions,2),'revenue_usd':round(revenue,2),'net_after_ad_spend_usd':round(revenue-c.spend,2),'roas':round(revenue/c.spend,4) if c.spend else None}
        applied=s.mode in ('creative_replacement','campaign_forecast')
        a,b,u=(s.ctr_lift,s.conversion_lift,s.uncertainty) if applied else (0,0,0)
        rows.append({'campaign_id':cid,'baseline':compute(0,0),'scenario':compute(a,b),'low':compute(a-u,b-u),'high':compute(a+u,b+u)})
    total=lambda key: round(sum(r[key]['revenue_usd'] for r in rows),2)
    return {'campaigns':rows,'baseline_usd':total('baseline'),'scenario_usd':total('scenario'),'low_usd':total('low'),'high_usd':total('high'),'delta_usd':round(total('scenario')-total('baseline'),2),'assumptions':{'ctr_lift':s.ctr_lift,'conversion_lift':s.conversion_lift,'uncertainty':s.uncertainty,'currency':'USD','method':'user-supplied sensitivity; not causal, calibrated, or a confidence interval; fixed impressions, spend and order value'}}
