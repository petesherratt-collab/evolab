"""Deterministic per-role context selection; full histories stay in the journal."""
import hashlib
from decimal import Decimal
from common import canonical, LIMITS
import provider

MAX_REQUEST_BYTES=16000
NOTE_BYTES=1200
MESSAGE_BYTES=800
INBOX_BYTES=2000


def encoded_size(value):
    return len(canonical(value).encode())


def clipped(text,limit):
    low,high=0,len(text)
    while low<high:
        middle=(low+high+1)//2
        if encoded_size(text[:middle])<=limit:low=middle
        else:high=middle-1
    return text[:low]


class Context:
    def __init__(self,pinned):
        self.pinned=pinned;self.note='';self.turns=[];self.completed=0

    def remember(self,text):
        if not isinstance(text,str) or encoded_size(text)>NOTE_BYTES:
            raise ValueError('NOTE_TOO_LARGE')
        self.note=text

    def append(self,raw,result):
        # A large source-writing action must not duplicate its entire payload in
        # every future prompt. Exact original action/result remain in the journal.
        action=raw if encoded_size(raw)<=1000 else canonical({
            'prior_action_excerpt':clipped(raw,600),
            'full_action_sha256':hashlib.sha256(raw.encode()).hexdigest(),
            'notice':'Full action retained in audit log; reread source if needed.'})
        self.turns.append([{'role':'assistant','content':action},
                           {'role':'user','content':'Tool result: '+canonical(result)}])
        self.completed+=1
        self.turns=self.turns[-2:]

    def select(self,inbox,billing):
        if encoded_size(inbox)>INBOX_BYTES:raise ValueError('INBOX_TOO_LARGE')
        # Always preserve instructions, the explicit note, newly delivered messages,
        # and the latest action/result. Only older complete turns may be evicted.
        minimum=1 if self.turns else 0
        for count in range(len(self.turns),minimum-1,-1):
            messages=list(self.pinned)
            state={'private_working_note':self.note,'omitted_prior_turns':self.completed-count,
                   'notice':'Older turns may be absent. Keep important findings in your note; reread source when needed.'}
            if inbox:state['addressed_messages']=inbox
            messages.append({'role':'user','content':canonical(state)})
            for turn in self.turns[-count:] if count else []:messages.extend(turn)
            request=provider.payload(messages);quote=provider.quote(request)
            fits_tokens=billing['tokens']+quote['tokens']<=LIMITS['tokens']
            fits_dollars=billing['spent']+Decimal(quote['dollars'])<=Decimal(LIMITS['dollars'])
            if encoded_size(request)<=MAX_REQUEST_BYTES and fits_tokens and fits_dollars:
                return request,quote,{'retained_turns':count,'omitted_turns':self.completed-count,
                                      'request_bytes':encoded_size(request)}
        raise ValueError('CONTEXT_CANNOT_FIT_WITH_REQUIRED_EVIDENCE')
