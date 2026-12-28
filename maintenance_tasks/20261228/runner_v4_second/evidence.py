"""Bounded discovery and evidence tools, without shell access or regex execution."""
from common import legacy,canonical
from context import clipped,encoded_size

MAX_RESULT_BYTES=2800


def safe_path(workspace,name,write=False):
    if not isinstance(name,str) or encoded_size(name)>512:raise ValueError('PATH_TOO_LONG')
    return legacy.file_path(workspace,name,write=write)


def inventory(workspace):
    files=['TASK.md','ACCEPTANCE_CONTRACT.md','pyproject.toml']
    for folder in ('collective_lab','evolutionary_lab','tests'):
        for p in (workspace/folder).rglob('*.py'):
            name=str(p.relative_to(workspace));safe_path(workspace,name)
            if p.is_file():files.append(name)
    return sorted(files)


def listing(workspace,action):
    prefix=action.get('prefix','')
    if not isinstance(prefix,str) or prefix.startswith('/') or '..' in prefix.split('/'):
        raise ValueError('INVALID_PREFIX')
    files=[p for p in inventory(workspace) if p.startswith(prefix)]
    offset=legacy.integer(action.get('offset',0));selected=[]
    for name in files[offset:offset+40]:
        trial={'paths':selected+[name],'next_offset':offset+len(selected)+1,'total':len(files)}
        if encoded_size(trial)>MAX_RESULT_BYTES:break
        selected.append(name)
    end=offset+len(selected)
    return {'paths':selected,'next_offset':end if end<len(files) else None,'total':len(files)}


def read(workspace,action):
    path=safe_path(workspace,action['path'])
    start=legacy.integer(action.get('offset',0))
    length=action.get('length',1600)
    if type(length) is not int or not 1<=length<=1800:raise ValueError('READ_LENGTH')
    with path.open('rb') as f:f.seek(start);raw=f.read(length)
    # Decode only complete UTF-8 characters and advance by exact consumed bytes.
    try:text=raw.decode('utf-8')
    except UnicodeDecodeError as exc:
        if exc.reason!='unexpected end of data':raise ValueError('READ_OFFSET_NOT_UTF8_BOUNDARY') from None
        text=raw[:exc.start].decode('utf-8')
    if raw and not text:raise ValueError('READ_OFFSET_NOT_UTF8_BOUNDARY')
    text=clipped(text,2000)
    consumed=len(text.encode())
    if raw and consumed==0:raise ValueError('READ_CHUNK_TOO_SMALL')
    end=start+consumed
    return {'path':action['path'],'offset':start,'text':text,'next_offset':end if end<path.stat().st_size else None}


def search(workspace,action):
    needle=action['text'];prefix=action.get('prefix','')
    if not isinstance(needle,str) or not 1<=len(needle)<=120:raise ValueError('SEARCH_TEXT')
    if not isinstance(prefix,str) or prefix.startswith('/') or '..' in prefix.split('/'):raise ValueError('INVALID_PREFIX')
    offset=legacy.integer(action.get('offset',0));matches=[];seen=0;skipped=0
    for name in inventory(workspace):
        if not name.startswith(prefix):continue
        path=safe_path(workspace,name)
        if path.stat().st_size>200000:skipped+=1;continue
        data=path.read_bytes();position=0
        for number,line in enumerate(data.splitlines(keepends=True),1):
            text=line.decode('utf-8',errors='replace')
            if needle in text:
                if seen>=offset:
                    item={'path':name,'line':number,'byte_offset':position,'excerpt':clipped(text.rstrip(),240)}
                    trial={'matches':matches+[item],'next_offset':seen+1,'skipped_large_files':skipped}
                    if len(matches)>=8 or encoded_size(trial)>MAX_RESULT_BYTES:
                        return {'matches':matches,'next_offset':seen,'skipped_large_files':skipped}
                    matches.append(item)
                seen+=1
            position+=len(line)
    return {'matches':matches,'next_offset':None,'skipped_large_files':skipped}


def bounded_test_result(result):
    return {'exit_code':result['exit_code'],'timeout':result['timeout'],
            'output_tail':clipped(result['output'][-4000:],2000),
            'full_output_sha256':__import__('hashlib').sha256(result['output'].encode()).hexdigest()}
