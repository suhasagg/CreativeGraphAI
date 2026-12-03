"""Read-only MCP tool surface. One tenant per server process, configured by its operator."""
import os
from .store import Store
from .models import Scenario
from .workflow import Workflow

def main():
    from mcp.server.fastmcp import FastMCP
    from pydantic import TypeAdapter
    from .models import ID
    tenant=TypeAdapter(ID).validate_python(os.environ['MCP_TENANT']);store=Store(os.environ['CREATIVEGRAPH_DB']);mcp=FastMCP('CreativeGraph AI')
    @mcp.tool()
    def review_asset_rights(asset_id:str,question:str='Review inherited license coverage')->dict:
        """Analyze inherited rights for an asset in a fixed tenant, without modifications."""
        sc=Scenario(target_id=asset_id,question=question,mode='rights_review');snap=store.graph(tenant);res=Workflow('local').run(snap.graph,sc)
        return {'graph_version':snap.version,'impact':res['impact'],'rights':res['rights'],'evidence':res['evidence']}
    @mcp.tool()
    def get_simulation(run_id:str)->dict:
        """Read a persisted simulation result; no mutation or publishing."""
        return store.get_run(tenant,run_id)
    mcp.run(transport='stdio')
if __name__=='__main__':main()
