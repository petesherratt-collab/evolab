"""Single serial campaign wallet: fsynced reservations, global receipt identity."""
from decimal import Decimal
import time
from common import LIMITS, CAMPAIGN_USD, Stop, legacy


class Wallet:
    def __init__(self,journal):
        self.journal=journal;self.spent=Decimal(0);self.pending=None
        self.ids=set();self.attempts={};self.start=time.monotonic();self.reported_unsettled=None

    def begin(self,name):
        if name in self.attempts:raise ValueError('ATTEMPT_ALREADY_USED')
        if self.pending is not None:raise ValueError('CAMPAIGN_UNRESOLVED')
        self.attempts[name]={'spent':Decimal(0),'tokens':0,'calls':0,'tools':0,'start':time.monotonic()}

    def remaining_time(self,name):
        return LIMITS['seconds']-(time.monotonic()-self.attempts[name]['start'])

    def reserve(self,name,quote):
        a=self.attempts[name]
        cost=legacy.money(quote['dollars']);tokens=legacy.integer(quote['tokens'])
        if self.pending is not None:raise ValueError('CAMPAIGN_UNRESOLVED')
        if self.remaining_time(name)<=0:raise Stop('STOP_TIME')
        if a['calls']>=LIMITS['calls']:raise Stop('STOP_CALLS')
        if a['tools']>=LIMITS['tools']:raise Stop('STOP_ACTIONS')
        if a['tokens']+tokens>LIMITS['tokens']:raise Stop('STOP_TOKENS')
        if a['spent']+cost>Decimal(LIMITS['dollars']) or self.spent+cost>Decimal(CAMPAIGN_USD):
            raise Stop('STOP_DOLLARS')
        self.journal.append({'kind':'reserved','attempt':name,**quote})
        self.pending=(name,quote)
        self.reported_unsettled=None
        a['calls']+=1

    def observe_cost(self,body):
        # A reported amount remains visible even when usage/identity is invalid.
        try:self.reported_unsettled=str(legacy.money(body['usage']['cost']))
        except (KeyError,TypeError,ValueError,ArithmeticError):self.reported_unsettled=None

    def settle(self,name,receipt):
        if self.pending is None or self.pending[0]!=name:raise ValueError('NO_RESERVATION')
        identity=receipt['id'];q=self.pending[1]
        if not isinstance(identity,str) or not identity.strip() or identity in self.ids:
            raise ValueError('RECEIPT_IDENTITY')
        cost=legacy.money(receipt['cost'])
        if cost>legacy.money(q['dollars']) or receipt['prompt']>q['prompt'] or receipt['output']>q['output']:
            raise ValueError('RESERVATION_EXCEEDED')
        self.journal.append({'kind':'settled','attempt':name,**receipt})
        a=self.attempts[name];a['spent']+=cost;a['tokens']+=receipt['tokens']
        self.spent+=cost;self.ids.add(identity);self.pending=None;self.reported_unsettled=None

    def tool(self,name):
        a=self.attempts[name]
        # Reservations use an estimate, so an overshoot is settled first, then stops.
        if a['tokens']>LIMITS['tokens']:raise Stop('STOP_TOKENS')
        if self.remaining_time(name)<=0:raise Stop('STOP_TIME')
        if a['tools']>=LIMITS['tools']:raise Stop('STOP_ACTIONS')
        a['tools']+=1

    def end(self,name):
        self.attempts[name]['elapsed_seconds']=time.monotonic()-self.attempts[name]['start']

    def summary(self):
        return {'known_settled_usd':str(self.spent),
                'unresolved':None if self.pending is None else {'attempt':self.pending[0],**self.pending[1],'reported_charge_usd':self.reported_unsettled},
                'attempts':{k:{**{n:str(v) if isinstance(v,Decimal) else v for n,v in a.items() if n!='start'},'elapsed_seconds':a.get('elapsed_seconds',time.monotonic()-a['start'])} for k,a in self.attempts.items()}}
