"""Coding and verification use only executor stages."""

class DockerCodex:
    """Factory coding/testing uses only the executor artifact protocol."""
    def __init__(self,stages):self.stages=stages
    def run_agent(self,*args,**kwargs):return self.stages.run_agent(*args,**kwargs)
    def execute_verification(self,*args,**kwargs):return self.stages.execute_verification(*args,**kwargs)
    def stopped_for(self,*args,**kwargs):return self.stages.stopped_for(*args,**kwargs)
