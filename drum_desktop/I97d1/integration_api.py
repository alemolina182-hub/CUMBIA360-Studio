"""Versioned in-process API for desktop integrations; no device writes."""
from dataclasses import asdict, replace
from copy import deepcopy
from bank_editor import Bank
import hq, sampleio
API_VERSION=1
class Session:
    def __init__(self,bank=None):
        self.bank=bank if bank is not None else Bank(); self.past=[]; self.future=[]
    def snapshot(self): return (self.bank.name,deepcopy(self.bank.zones))
    def restore(self,state): self.bank.name,self.bank.zones=deepcopy(state)
    def checkpoint(self,state):
        if state!=self.snapshot(): self.past.append(state); self.past=self.past[-100:]; self.future.clear()
    def change(self,fn):
        old=self.snapshot()
        try: result=fn()
        except Exception: self.restore(old); raise
        self.checkpoint(old); return result
    def edit(self,i,**fields):
        def apply():
            self.bank.zones[i]=replace(self.bank.zones[i],**fields); self.bank.render(i)
        self.change(apply)
    def undo(self):
        if self.past: self.future.append(self.snapshot()); self.restore(self.past.pop()); return True
        return False
    def redo(self):
        if self.future: self.past.append(self.snapshot()); self.restore(self.future.pop()); return True
        return False
    def describe(self): return dict(api_version=API_VERSION,name=self.bank.name,zones=[asdict(z) for z in self.bank.zones],budget=self.bank.budget())
    def audio(self,i,compressed=False):
        x,clipped=self.bank.render(i)
        if compressed: x=hq.decode(sampleio.ima_encode(x,0)[0],len(x))
        return x,clipped
