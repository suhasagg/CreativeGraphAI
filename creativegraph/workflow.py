"""Specialist subgraphs, parallel reviews, deterministic replay, bounded repair."""
from typing import TypedDict
from concurrent.futures import ThreadPoolExecutor
from .models import Graph, Scenario
from .engine import affected,retrieve,rights_review,brand_review,forecast,digest

class State(TypedDict,total=False):
    graph:dict; scenario:dict; attempt:int; impact:dict; evidence:dict; rights:dict; brand:dict; forecast:dict; evaluation:dict; policy:dict; summary:dict

def parse(s): return Graph.model_validate(s['graph']),Scenario.model_validate(s['scenario'])
def supervisor(s): return {'attempt':s.get('attempt',0)+1}
def impact_agent(s): return {'impact':affected(*parse(s))}
def retrieval_agent(s): return {'evidence':retrieve(*parse(s),s['impact'])}
def rights_agent(s): return {'rights':rights_review(*parse(s),s['impact'])}
def brand_agent(s): return {'brand':brand_review(*parse(s),s['impact'])}
def forecast_agent(s): return {'forecast':forecast(*parse(s),s['impact'])}
def evaluator(s):
    g,sc=parse(s); i=affected(g,sc)
    expected={'impact':i,'evidence':retrieve(g,sc,i),'rights':rights_review(g,sc,i),'brand':brand_review(g,sc,i),'forecast':forecast(g,sc,i)}
    errors=[k for k,v in expected.items() if digest(v)!=digest(s[k])]
    return {'evaluation':{'passed':not errors,'mismatched_fields':errors,'method':'deterministic replay against pinned graph; not independent empirical validation'}}
def route(s): return 'retry' if not s['evaluation']['passed'] and s['attempt']<2 else 'finish'
def policy_agent(s):
    _,sc=parse(s); reasons=[]
    if not s['evaluation']['passed']: reasons.append('evidence replay failed')
    if not s['rights']['clear']: reasons.append('license coverage missing or invalid')
    if not s['brand']['clear']: reasons.append('brand compliance incomplete')
    if not s['impact']['campaigns']: reasons.append('no affected campaign')
    if sc.mode!='creative_replacement': reasons.append('analysis only; no executable replacement requested')
    if set(s['impact']['assets'])-{sc.target_id}: reasons.append('derivative assets require separate redesign and review')
    if sc.as_of!=__import__('datetime').date.today(): reasons.append('only current-date proposals can be approved')
    return {'policy':{'eligible_for_review':not reasons,'reasons':reasons,'execution':'manual change request only; never auto-publish'}}
def synthesis(s):
    f=s['forecast']; sc=Scenario.model_validate(s['scenario'])
    return {'summary':{'headline':f"{len(s['impact']['assets'])} assets and {len(s['impact']['campaigns'])} campaigns affected",'mode':sc.mode,'revenue_delta_usd':f['delta_usd'],'rights_issues':len(s['rights']['findings']),'brand_issues':len(s['brand']['findings']),'recommendation':'Request independent approval for manual replacement.' if s['policy']['eligible_for_review'] else 'Review findings; no change may be queued.','evidence_ids':[e['id'] for e in s['evidence']['evidence']]}}

def build_graph():
    from langgraph.graph import StateGraph,START,END
    graph=StateGraph(State)
    graph.add_node('supervisor',supervisor)
    for key,fn in [('impact',impact_agent),('evidence',retrieval_agent),('rights',rights_agent),('brand',brand_agent),('forecast',forecast_agent),('evaluation',evaluator),('policy',policy_agent),('summary',synthesis)]:
        output=TypedDict(key.title()+'Output',{key:dict})
        sub=StateGraph(State,output_schema=output); sub.add_node('work',fn); sub.add_edge(START,'work'); sub.add_edge('work',END)
        graph.add_node(key+"_agent",sub.compile())
    graph.add_edge(START,'supervisor'); graph.add_edge('supervisor','impact_agent'); graph.add_edge('impact_agent','evidence_agent')
    for n in ('rights','brand','forecast'): graph.add_edge('evidence_agent',n+'_agent')
    graph.add_edge(['rights_agent','brand_agent','forecast_agent'],'evaluation_agent')
    graph.add_conditional_edges('evaluation_agent',route,{'retry':'supervisor','finish':'policy_agent'})
    graph.add_edge('policy_agent','summary_agent'); graph.add_edge('summary_agent',END)
    return graph.compile()

class Workflow:
    def __init__(self,mode='local',advisor=None):
        if mode not in ('local','langgraph'): raise ValueError('unsupported engine')
        self.mode=mode; self.graph=build_graph() if mode=='langgraph' else None
        from .advisory import Advisor
        self.advisor=advisor or Advisor.from_env()
    def run(self,g,sc):
        s={'graph':g.model_dump(mode='json'),'scenario':sc.model_dump(mode='json')}
        if self.graph: s=self.graph.invoke(s,config={'recursion_limit':30})
        else:
            while True:
                for fn in (supervisor,impact_agent,retrieval_agent): s.update(fn(s))
                with ThreadPoolExecutor(max_workers=3) as pool:
                    for result in pool.map(lambda fn:fn(s.copy()),(rights_agent,brand_agent,forecast_agent)): s.update(result)
                s.update(evaluator(s))
                if route(s)=='finish': break
            for fn in (policy_agent,synthesis): s.update(fn(s))
        s.pop('graph'); s['engine']=self.mode; s['advisory']=self.advisor.generate(s)
        return s
