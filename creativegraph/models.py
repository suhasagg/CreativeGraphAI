"""Strict API contracts. Graph edges are directed from dependent to dependency."""
from datetime import date
from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

ID = Annotated[str, StringConstraints(pattern=r'^[A-Za-z0-9][A-Za-z0-9_.:-]{0,79}$')]
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
Tag = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
Channel = Literal['web','email','social','print','video','display']
class Model(BaseModel):
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)

class Rights(Model):
    status: Literal['verified','unknown','revoked'] = 'unknown'
    expires: date | None = None
    territories: list[Tag] = Field(default_factory=list,max_length=100)
    channels: list[Channel] = Field(default_factory=list,max_length=6)
    derivatives_allowed: bool = False
    reference: str = Field(default='',max_length=300)

class Asset(Model):
    id: ID
    name: Text
    description: str = Field(default='',max_length=4000)
    media_type: Literal['image','video','document','design','text'] = 'image'
    tags: list[Tag] = Field(default_factory=list,max_length=40)
    rights: Rights = Field(default_factory=Rights)
    logo_version: str = Field(default='',max_length=100)
    colors: list[Annotated[str,StringConstraints(pattern=r'^#[0-9A-Fa-f]{6}$')]] = Field(default_factory=list,max_length=20)
    media_digest: Annotated[str,StringConstraints(pattern=r'^[a-f0-9]{64}$')] | None = None
    review_notes: str = Field(default='',max_length=2000)

class Brand(Model):
    id: ID
    name: Text
    logo_version: Tag
    required_tags: list[Tag] = Field(default_factory=list,max_length=20)
    forbidden_tags: list[Tag] = Field(default_factory=list,max_length=20)
    allowed_colors: list[Annotated[str,StringConstraints(pattern=r'^#[0-9A-Fa-f]{6}$')]] = Field(default_factory=list,max_length=20)

class Audience(Model):
    id: ID
    name: Text
    description: str = Field(default='',max_length=2000)

class Campaign(Model):
    id: ID
    name: Text
    channel: Channel
    territory: Tag
    impressions: int = Field(ge=0,le=10**10)
    ctr: float = Field(ge=0,le=1)
    conversion_rate: float = Field(ge=0,le=1,description='Conversion probability conditional on click')
    order_value: float = Field(ge=0,le=10**7,description='USD per conversion')
    spend: float = Field(ge=0,le=10**12)

class Edge(Model):
    source: ID
    target: ID
    kind: Literal['DERIVED_FROM','USES','GOVERNED_BY','TARGETS']

class Graph(Model):
    assets: list[Asset] = Field(default_factory=list,max_length=2000)
    brands: list[Brand] = Field(default_factory=list,max_length=200)
    campaigns: list[Campaign] = Field(default_factory=list,max_length=1000)
    audiences: list[Audience] = Field(default_factory=list,max_length=1000)
    edges: list[Edge] = Field(default_factory=list,max_length=10000)
    @model_validator(mode='after')
    def check_graph(self):
        groups={'asset':self.assets,'brand':self.brands,'campaign':self.campaigns,'audience':self.audiences}
        nodes={}
        for kind,items in groups.items():
            for item in items:
                if item.id in nodes: raise ValueError('duplicate node ID')
                nodes[item.id]=kind
        types={'DERIVED_FROM':('asset','asset'),'USES':('campaign','asset'),'GOVERNED_BY':('asset','brand'),'TARGETS':('campaign','audience')}
        seen=set(); adj={a.id:[] for a in self.assets}; indeg={a.id:0 for a in self.assets}
        for e in self.edges:
            key=(e.source,e.kind,e.target)
            if key in seen or (nodes.get(e.source),nodes.get(e.target))!=types[e.kind]: raise ValueError('duplicate or invalid edge')
            seen.add(key)
            if e.kind=='DERIVED_FROM': adj[e.source].append(e.target); indeg[e.target]+=1
        todo=[a for a,v in indeg.items() if v==0]; visited=0
        while todo:
            n=todo.pop(); visited+=1
            for dest in adj[n]:
                indeg[dest]-=1
                if indeg[dest]==0: todo.append(dest)
        if visited!=len(adj): raise ValueError('asset lineage must be acyclic')
        return self

class Snapshot(Model):
    version: int = Field(ge=1)
    created_at: str
    digest: str
    graph: Graph

class Scenario(Model):
    question: Text
    target_id: ID
    mode: Literal['rights_review','brand_change','creative_replacement','campaign_forecast']
    as_of: date = Field(default_factory=date.today)
    replacement_id: ID | None = None
    new_logo_version: Tag | None = None
    ctr_lift: float = Field(default=0,ge=-1,le=3,description='Relative change, 0.1 = +10%')
    conversion_lift: float = Field(default=0,ge=-1,le=3)
    uncertainty: float = Field(default=.10,ge=0,le=1,description='Sensitivity range around relative lift, not confidence interval')
    @model_validator(mode='after')
    def check_mode(self):
        if self.mode=='creative_replacement' and (not self.replacement_id or self.replacement_id==self.target_id): raise ValueError('distinct replacement required')
        if self.mode!='creative_replacement' and self.replacement_id: raise ValueError('replacement only valid for creative_replacement')
        if self.mode=='brand_change' and not self.new_logo_version: raise ValueError('new logo required')
        if self.mode!='brand_change' and self.new_logo_version: raise ValueError('logo only valid for brand_change')
        if self.mode not in ('creative_replacement','campaign_forecast') and (self.ctr_lift or self.conversion_lift): raise ValueError('lift not valid for this mode')
        return self

class GraphUpdate(Model):
    expected_version: int = Field(ge=0)
    graph: Graph

class RunRequest(Model):
    scenario: Scenario
    graph_version: int | None = Field(default=None,ge=1)
    idempotency_key: ID

class Approval(Model):
    expected_digest: str = Field(pattern=r'^[a-f0-9]{64}$')
    decision: Literal['approve','reject']
    reason: Text
