import json
from creativegraph.demo import demo_graph
from creativegraph.models import Scenario
from creativegraph.workflow import Workflow
if __name__=='__main__':
    g=demo_graph();w=Workflow('local')
    scenarios=[Scenario(question='Trace expired source rights',target_id='stock-01',mode='rights_review'),Scenario(question='Estimate revenue sensitivity for a new lifestyle hero',target_id='hero-01',replacement_id='hero-02',mode='creative_replacement',ctr_lift=.1,conversion_lift=.05),Scenario(question='Replace logo version',target_id='brand-01',mode='brand_change',new_logo_version='v3')]
    print(json.dumps([w.run(g,s) for s in scenarios],indent=2))
