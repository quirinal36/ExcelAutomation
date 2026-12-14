"""Read-only sent and incoming mail export. No SMTP or local account store."""
import datetime as dt
import json, re, ssl, os, tempfile
from contextlib import suppress
from email import policy
from email.parser import BytesHeaderParser
from email.utils import parsedate_to_datetime
from pathlib import Path
from imapclient import IMAPClient
import xlsxwriter

KST = dt.timezone(dt.timedelta(hours=9))
FIELDS = ['보낸때','요일','종류','받는 사람','참조','제목','첨부','첨부파일명','받는 주소','주문번호','메일ID']
SERVERS = {'가상 메일  ·  오프라인 실습':'','네이버 메일':'imap.naver.com',
           '카카오메일':'imap.kakao.com','다음 / 한메일':'imap.daum.net','회사 메일  ·  직접 입력':''}
SAMPLE = next(iter(SERVERS))
CUSTOM = list(SERVERS)[-1]
HEADERS='BODY.PEEK[HEADER.FIELDS (DATE SUBJECT FROM TO CC MESSAGE-ID IN-REPLY-TO REFERENCES)]'
class Notice(Exception): pass
SENT, INBOX, BOTH = '보낸 메일','받은 메일','송수신 전체'
EXTRA=['송수신 구분','보낸 사람','보낸 주소','대화ID','원문 메일ID','첫 회신ID','첫 회신 소요(분)','회신 확인']


def period(a,b):
    try: start,end=map(dt.date.fromisoformat,[a.strip(),b.strip()])
    except ValueError: raise Notice('날짜는 2026-03-01처럼 입력하세요.')
    if start>end or start.year<1900 or end.year>9998:
        raise Notice('시작일과 종료일을 확인하세요. 시작일은 종료일보다 늦을 수 없습니다.')
    return start,end

def sent_folder(folders):
    for flags,_,name in folders:
        if any(flag.lower()==b'\\sent' for flag in flags):return name
    for _,_,name in folders:
        if re.split(r'[/\.]',name)[-1].lower().replace(' ','') in (
            'sent','sentitems','sentmail','sentmessages','보낸편지함','보낸메일함','보낸메일','보낸항목','발신함'):
            return name
    raise Notice('보낸편지함을 찾지 못했습니다. 메일 서비스의 IMAP 폴더 이름을 직접 입력하세요.')

def attachment(body):
    if not body:return '미확인'
    if isinstance(body[0],list):
        parts=[attachment(part) for part in body[0]]
        return next((k for k in ('있음','미확인') if k in parts),'없음')
    mime=body[0].upper()
    idx={b'TEXT':9,b'MESSAGE':11}.get(mime,8)
    disp=body[idx] if len(body)>idx else None
    if isinstance(disp,tuple) and disp:
        if disp[0].upper()==b'ATTACHMENT':return '있음'
        if disp[0].upper()==b'INLINE':return '없음'
    if any(isinstance(v,bytes) and v.upper().startswith(b'NAME') for v in (body[2] or ())[::2]):return '있음'
    return '없음'

def parse_mail(data,start,end,options,aliases,direction):
    raw=next((v for k,v in data.items() if k.startswith(b'BODY[HEADER.FIELDS')),None)
    if not raw: raise Notice('메일 서버에서 날짜를 포함한 머리글을 받지 못했습니다. 기간을 줄여 다시 시도하세요.')
    msg=BytesHeaderParser(policy=policy.default).parsebytes(raw)
    try:
        stamp=data.get(b'INTERNALDATE') if direction==INBOX else parsedate_to_datetime(str(msg['Date']))
        if not stamp or stamp.tzinfo is None:raise ValueError
        stamp=stamp.astimezone(KST).replace(tzinfo=None)
    except (ValueError,TypeError,OverflowError):
        raise Notice('시간대를 확인할 수 없는 메일이 있습니다. 다른 기간을 선택하세요.')
    if not start<=stamp.date()<=end:return
    mask,hide=options
    def address(header):
        people,emails=[],[]
        for field in msg.get_all(header,[]):
            for addr in field.addresses:
                email=addr.addr_spec
                if mask:
                    people.append(aliases.setdefault(email.casefold(),f'연락처{len(aliases)+1:03}'))
                else:
                    people.append(addr.display_name or email)
                    emails.append(email)
        return ', '.join(people),', '.join(emails)
    to,mail=address('To')
    cc,_=address('Cc')
    sender,source=address('From')
    title=str(msg.get('Subject',''))
    kind=('전달' if re.match(r'^\s*(fw|fwd|전달)\s*:',title,re.I) else
          '답장' if msg.get('In-Reply-To') or re.match(r'^\s*(re|답장|회신)\s*:',title,re.I) else '새로 씀')
    try: attach=attachment(data.get(b'BODYSTRUCTURE'))
    except (TypeError,IndexError,AttributeError):attach='미확인'

    def keys(field):
        return re.findall(r'<([^<>\s]+)>',str(msg.get(field,'')))
    ids,reply,refs=keys('Message-ID'),keys('In-Reply-To'),keys('References')
    parent=reply if reply else refs[-1:]
    row=[stamp,'월화수목금토일'[stamp.weekday()],kind,to,cc,'[비공개]' if hide else title,
         attach,'',mail,'','',direction,sender,source]
    return row, ids[0] if len(ids)==1 else '', parent[0] if len(parent)==1 else '', refs

def sample_items(start,end,mask,hide,mode):
    items=[]
    rows=json.loads(Path(__file__).with_name('sample.json').read_text(encoding='utf8'))
    me,own='김하늘','haneul@office.example.com'
    def incoming(stamp,name,address,subject,parent='',attached=False):
        ref=f'R{len(inbox)+1:03}'
        row=[stamp,'월화수목금토일'[stamp.weekday()],'답장' if parent else '새로 씀',
             me,'',subject,'있음' if attached else '없음','',own,'',ref,INBOX,name,address]
        inbox.append((row,ref,parent,[parent] if parent else []))
        return ref
    inbox=[]
    for i,r in enumerate(rows):
        r[0]=dt.datetime.fromisoformat(r[0])
        key=r[10];parent=''
        if r[2]=='답장':
            parent=incoming(r[0]-dt.timedelta(minutes=12+7*(i%10)),r[3],r[8],
                            re.sub(r'^RE:\s*','',r[5],flags=re.I),attached=i%3==0)
        elif i%4==1:
            incoming(r[0]+dt.timedelta(minutes=25+i%45),r[3],r[8],'RE: '+r[5],key)
        if i%5==2:
            incoming(r[0]-dt.timedelta(minutes=8),'업무 알림','notice@office.example.com',
                     ['주문 상태 변경 안내','재고 현황 자동 알림','정산 자료 등록 알림'][i%3])
        if i%13==3:
            incoming(r[0]+dt.timedelta(minutes=6),r[3],r[8],'다음 주 납품 일정 확인 요청')
        items.append((r+[SENT,me,own],key,parent,[parent] if parent else []))
    aliases={}
    for item in items+inbox:
        r=item[0]
        if not start<=r[0].date()<=end or mode not in (BOTH,r[11]):continue
        if mask:
            for col,addr in [(3,8),(12,13)]:
                r[col]=aliases.setdefault(r[addr],f'연락처{len(aliases)+1:03}')
                r[addr]=''
            r[4]='[비공개]' if r[4] else ''
        if hide:r[5]='[비공개]'
        if mask or hide:r[7]=r[9]=''
        yield item

def link(items,mode):
    from collections import Counter
    items.sort(key=lambda item:item[0][0])
    freq=Counter(k for _,k,_,_ in items if k)
    index={k:r for r,k,_,_ in items if k and freq[k]==1}
    seq=Counter()
    groups={}
    for r,k,parent,refs in items:
        seq[r[11]]+=1
        if not r[10]:r[10]=('M' if r[11]==SENT else 'R')+f'{seq[r[11]]:03}'
        r.extend(['','','',None,'연결 미확인' if mode==BOTH else '전체 조회 필요'])
    # Group by reference headers only. A direct parent is required for response times.
    def root(k):
        while k!=groups.setdefault(k,k):
            groups[k]=groups[groups[k]]
            k=groups[k]
        return k
    for r,k,parent,refs in items:
        node='local:'+r[10]
        for key in [k,parent,*refs]:
            if key and freq[key]<=1:
                groups[root(node)]=root('msg:'+key)
        orig=index.get(parent)
        if orig is None or orig is r:continue
        r[15]=orig[10]
        if orig[11]!=r[11] and not orig[16] and r[0]>=orig[0]:
            orig[16]=r[10]
            orig[17]=round((r[0]-orig[0]).total_seconds()/60,2)
            orig[18]='회신 연결'
    threads={}
    for r,_,_,_ in items:
        r[14]=threads.setdefault(root('local:'+r[10]),f'T{len(threads)+1:03}')
    return [it[0] for it in items]

def collect(config,progress,stop,client=IMAPClient):
    service,host,port,username,password,folder,start,end,mask,hide,*choice=config
    mode=choice[0] if choice else SENT
    if mode not in (SENT,INBOX,BOTH):raise Notice('조회 대상을 선택하세요.')
    def finish(items):
        rows=link(items,mode)
        return rows if choice else [r[:11] for r in rows]
    if service==SAMPLE:return finish(list(sample_items(start,end,mask,hide,mode)))
    def check():
        if stop.is_set():raise Notice('조회를 취소했습니다.')
    progress('보안 연결 중…')
    conn=client(host,port=port,ssl=True,ssl_context=ssl.create_default_context(),timeout=25)
    try:
        check()
        conn.normalise_times=False
        conn.login(username,password)
        items=[];aliases={}
        for direction in (INBOX,SENT):
            if mode not in (BOTH,direction):continue
            check()
            incoming=direction==INBOX
            name='INBOX' if incoming else (folder or sent_folder(conn.list_folders()))
            if not incoming and name.upper()=='INBOX':raise Notice('보낸편지함 이름에 INBOX를 사용할 수 없습니다.')
            progress(direction+' 검색 중…')
            conn.select_folder(name,readonly=True)
            prefix='' if incoming else 'SENT'
            ids=conn.search([prefix+'SINCE',start-dt.timedelta(days=1),prefix+'BEFORE',end+dt.timedelta(days=2)])
            for i in range(0,len(ids),50):
                check()
                chunk=ids[i:i+50]
                result=conn.fetch(chunk,[HEADERS,'BODYSTRUCTURE']+(['INTERNALDATE'] if incoming else []))
                for uid in chunk:
                    if uid not in result:raise Notice('조회 중 메일함이 변경되었습니다. 다시 조회해 주세요.')
                    item=parse_mail(result[uid],start,end,(mask,hide),aliases,direction)
                    if item:items.append(item)
                progress(f'{direction}  ·  시간대 보정 전 후보 {i+len(chunk):,} / {len(ids):,}통 확인 중…')
        check()
        return finish(items)
    finally:
        with suppress(Exception):conn.logout()
        with suppress(Exception):conn.shutdown()

def export(path,rows,mode=SENT):
    if not rows or len(rows)>1048575:raise Notice('엑셀 행 수를 확인하세요. 조회 기간을 조정해 주세요.')
    fd,tmp=tempfile.mkstemp(dir=Path(path).parent,suffix='.xlsx')
    os.close(fd)
    try:
        with xlsxwriter.Workbook(tmp,{'strings_to_formulas':False,'strings_to_urls':False,'in_memory':True}) as book:
            extended=len(rows[0])>11
            fields=FIELDS.copy()
            widths=[23,9,13,27,20,56,12,36,32,16,13]
            if extended:
                fields+=EXTRA
                widths+=[16,27,32,13,16,15,21,18]
                if mode!=SENT:
                    fields[0]='받은때' if mode==INBOX else '송수신 일시'
                    order=[0,11,1,12,3,5,6,2,10,14,15,16,17,18,4,13,8,7,9]
                    fields=[fields[i] for i in order]
                    widths=[widths[i] for i in order]
                    rows=([r[i] for i in order] for r in rows)
            sheet=book.add_worksheet(mode)
            sheet.hide_gridlines(2);sheet.freeze_panes(1,1)
            header=book.add_format(dict(bg_color='#134156',font_color='white',bold=True,valign='vcenter',font_name='맑은 고딕'))
            formats={}
            for j,width in enumerate(widths):
                sheet.set_column(j,j,width)
            sheet.set_row(0,28);sheet.write_row(0,0,fields,header)
            for i,row in enumerate(rows,1):
                sheet.set_row(i,21)
                for j,x in enumerate(row):
                    key=i%2,j==0
                    if key not in formats:
                        formats[key]=book.add_format(dict(font_name='맑은 고딕',font_size=10,valign='vcenter',
                            font_color='#16374A',bg_color='#EFF7F6' if i%2 else '#FFFFFF',
                            num_format='yyyy-mm-dd hh:mm:ss' if not j else 'General'))
                    if sheet.write(i,j,x,formats[key])!=0:raise Notice('셀에 저장할 수 없는 긴 값이 있습니다.')
            sheet.autofilter(0,0,i,len(fields)-1)
        os.replace(tmp,path)
    finally:
        Path(tmp).unlink(missing_ok=True)
