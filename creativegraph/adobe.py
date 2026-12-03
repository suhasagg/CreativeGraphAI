"""Explicit opt-in Firefly Services adapter. Not invoked automatically by graph or approval."""
import os,httpx

class Firefly:
    TOKEN='https://ims-na1.adobelogin.com/ims/token/v3'
    GENERATE='https://firefly-api.adobe.io/v3/images/generate'
    def __init__(self,client_id,client_secret,transport=None):
        if not client_id or not client_secret:raise ValueError('Adobe credentials required')
        self.client_id=client_id;self.secret=client_secret;self.transport=transport
    def generate(self,prompt):
        if not isinstance(prompt,str) or not 1<=len(prompt.strip())<=1000:raise ValueError('prompt length out of range')
        with httpx.Client(timeout=httpx.Timeout(90,connect=10),transport=self.transport,follow_redirects=False) as client:
            auth=client.post(self.TOKEN,data={'grant_type':'client_credentials','client_id':self.client_id,'client_secret':self.secret,'scope':'openid,AdobeID,session,additional_info,read_organizations,firefly_api,ff_apis'});auth.raise_for_status()
            token=auth.json()['access_token']
            res=client.post(self.GENERATE,headers={'Authorization':'Bearer '+token,'x-api-key':self.client_id},json={'prompt':prompt});res.raise_for_status();return res.json()
    @classmethod
    def from_env(cls):return cls(os.environ['ADOBE_CLIENT_ID'],os.environ['ADOBE_CLIENT_SECRET'])
