import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import re, ssl, threading, queue, datetime as dt, logging
from imapclient.exceptions import LoginError
from records import SAMPLE,CUSTOM,SERVERS,Notice,period,collect,export,KST,SENT,INBOX,BOTH
logging.disable(logging.CRITICAL)
NAVY='#12374B';TEAL='#006F64';INK='#19394B';MUTED='#4D6878';BG='#EFF4F6';WHITE='white'
FONT='맑은 고딕'
def label(parent,text,x,y,size=14,color=INK,bold=False,**kwargs):
    w=tk.Label(parent,text=text,bg=parent['bg'],fg=color,font=(FONT,-size,'bold' if bold else 'normal'),anchor='w',**kwargs)
    w.place(x=x,y=y);return w
def previous():
    last=dt.datetime.now(KST).date().replace(day=1)-dt.timedelta(days=1)
    return last.replace(day=1),last
def button(root,text,x,y,width,command,bg=TEAL,color=WHITE):
    b=tk.Button(root,text=text,command=command,bg=bg,fg=color,activebackground='#285366',activeforeground=WHITE,
                relief='flat',font=(FONT,-14,'bold'),cursor='hand2',bd=0)
    b.place(x=x,y=y,width=width,height=39);return b

class App:
    def __init__(self,root):
        self.root=root;root.title('메일 송수신 기록 추출 도구 2.0')
        root.geometry('806x650');root.resizable(False,False);root.config(bg=BG)
        root.option_add('*TCombobox*Listbox.font',(FONT,-15))
        style=ttk.Style()
        style.configure('TEntry',padding=5);style.configure('TCombobox',padding=5)
        top=tk.Frame(root,bg=NAVY);top.place(x=0,y=0,width=806,height=87)
        label(top,'메일 송수신 기록 추출 도구',24,10,24,WHITE,True)
        label(top,'보낸편지함과 받은편지함을 읽기 전용으로 조회합니다. 본문과 첨부파일은 내려받지 않습니다.',25,51,14,'#D3E5E8')
        label(top,'AI 엑셀     /     v2.0',615,30,15,'#A2DECE',True)
        def box(y,h):
            f=tk.Frame(root,bg=WHITE);f.place(x=22,y=y,width=762,height=h);return f
        a=box(98,199);b=box(308,223)
        self.fields={}
        def field(area,key,title,x,y,w,secret=False):
            label(area,title,x,y,13,MUTED,True)
            var=tk.StringVar()
            entry=ttk.Entry(area,textvariable=var,font=(FONT,-15),show='●' if secret else '')
            entry.place(x=x,y=y+26,width=w,height=34)
            self.fields[key]=(var,entry)
        self.service=tk.StringVar(value=SAMPLE)
        label(a,'01    메일 서비스',20,14,14,TEAL,True)
        self.combo=ttk.Combobox(a,textvariable=self.service,values=list(SERVERS),state='readonly',font=(FONT,-15))
        self.combo.place(x=20,y=40,width=245,height=34)
        self.combo.bind('<<ComboboxSelected>>',self.switch)
        field(a,'host','IMAP 서버',282,14,357)
        field(a,'port','SSL 포트',655,14,85)
        field(a,'user','메일 로그인 ID',20,87,245)
        field(a,'password','앱 비밀번호',282,87,220,True)
        field(a,'folder','보낸편지함 이름  ·  비우면 자동',518,87,222)
        self.tip=label(a,'',20,160,14,INK,True)
        self.mode=tk.StringVar(value=BOTH)
        label(b,'02    조회 대상',20,12,14,TEAL,True)
        for x,v in [(151,BOTH),(328,SENT),(494,INBOX)]:
            tk.Radiobutton(b,text=v,variable=self.mode,value=v,bg=WHITE,activebackground=WHITE,
                fg=INK,selectcolor='#C7E9E5',font=(FONT,-15,'bold'),command=self.change_mode).place(x=x,y=10)
        button(b,'도움말',641,6,99,self.help,BG,INK)
        field(b,'start','시작일',20,54,164)
        field(b,'end','종료일 포함  ·  한국 시간',201,54,174)
        button(b,'지난달',392,77,130,self.last,BG,INK)
        button(b,'가상 자료 기간',535,77,205,self.march,BG,INK)
        self.mask=tk.BooleanVar();self.include_title=tk.BooleanVar()
        for x,var,t in [(18,self.mask,'발신자·수신자 가명 처리 및 주소 숨김'),(338,self.include_title,'메일 제목 포함  (업무 분석용)')]:
            tk.Checkbutton(b,variable=var,text=t,font=(FONT,-15,'bold'),bg=WHITE,fg=INK,activebackground=WHITE).place(x=x,y=134)
        self.warning=label(b,'',20,178,13,MUTED)
        self.mask.trace_add('write',self.warn);self.include_title.trace_add('write',self.warn)
        self.status=label(root,'',22,537,15,INK,True)
        self.status.place_configure(width=760)
        self.main=button(root,'',22,584,591,self.run)
        self.quit=button(root,'닫기',627,584,157,self.close,NAVY)
        self.busy=False;self.q=queue.Queue();self.stop=threading.Event()
        self.switch();root.protocol('WM_DELETE_WINDOW',self.close)
        root.after(120,self.poll)
    def get(self,key):return self.fields[key][0].get()
    def set(self,key,val):self.fields[key][0].set(str(val))
    def last(self):
        a,b=previous();self.set('start',a);self.set('end',b)
    def march(self):self.set('start','2026-03-01');self.set('end','2026-03-31')
    def warn(self,*_):
        if self.service.get()==SAMPLE:t='가상 자료는 2026년 3월에만 있습니다. 원본의 메일ID로 PC 사용 기록과 대조할 수 있습니다.'
        elif self.include_title.get():t='제목에 이름, 연락처, 거래처명이 포함될 수 있습니다. 공유 전에 직접 검토하세요.'
        elif not self.mask.get():t='이름과 주소가 그대로 저장됩니다. 공유 전에 직접 검토하세요.'
        else:t='제목이 모두 [비공개]로 저장됩니다. 업무 유형을 분석하려면 메일 제목 포함을 선택하세요.'
        self.warning.config(text=t)
    def switch(self,event=None):
        s=self.service.get();sample=s==SAMPLE
        self.set('host',SERVERS[s]);self.set('port','' if sample else 993)
        for key in ('user','password','folder'):self.set(key,'')
        for key in ('host','port','user','password','folder'):
            self.fields[key][1].config(state='disabled' if sample else ('readonly' if key in ('host','port') and s!=CUSTOM else 'normal'))
        if sample:self.march()
        else:self.last()
        self.mask.set(not sample);self.include_title.set(True)
        self.tip.config(text=('가상 메일 337통  ·  보낸 메일 192통과 받은 메일 145통을 로그인 없이 실습할 수 있습니다.' if sample else
             '관리자가 허용한 IMAP over TLS와 비밀번호 인증이 필요합니다. OAuth 전용 서버는 지원하지 않습니다.' if s==CUSTOM else
             '메일 환경설정에서 IMAP을 켜고 앱 비밀번호를 발급받으세요. 로그인 ID는 메일 서비스의 안내를 따르세요.'))
        self.change_mode()
    def change_mode(self):
        enabled=self.mode.get()!=INBOX and self.service.get()!=SAMPLE
        self.fields['folder'][1].config(state='normal' if enabled else 'disabled')
        self.reset()
    def reset(self):
        self.busy=False;self.quit.config(text='닫기')
        self.main.config(text=self.mode.get()+' 조회 후 엑셀 저장',state='normal')
        self.status.config(text='송수신 전체를 선택하면 기간 안에서 확인된 첫 회신 시간도 계산합니다.',fg=INK)
    def help(self):
        messagebox.showinfo('사용 방법',
          '1. 가상 메일에서 송수신 전체를 선택하면 3월 자료 337통을 확인할 수 있습니다. 받은 메일은 INBOX 기준입니다.\n\n'
          '2. 실제 메일은 제공사의 PC 웹메일에서 IMAP 사용을 켜고 2단계 인증과 앱 비밀번호를 설정하세요. 설정 화면의 IMAP 로그인 ID를 사용하세요.\n\n'
          '3. 회사 메일은 승인된 IMAP 서버와 SSL 포트만 입력하세요. Google 또는 Microsoft 로그인 창이 필요한 계정은 공식 플러그인을 권장합니다.\n\n'
          '4. 보낸편지함 자동 탐색이 실패하면 서버에 표시되는 전체 폴더 이름을 입력하세요. 날짜는 YYYY-MM-DD입니다.\n\n'
          '5. 회신 시간은 기간 내 연결된 원문에서 첫 반대 방향 답장까지의 경과 분입니다. 연결 미확인은 미처리를 뜻하지 않습니다. 로그인 정보를 저장하지 않습니다.')
    def close(self):
        if self.busy:
            self.stop.set();self.status.config(text='현재 서버 응답이 끝나는 대로 취소합니다…')
        else:self.root.destroy()
    def run(self):
        if self.busy:return
        s=self.service.get();host=self.get('host').strip();user=self.get('user').strip();pw=self.get('password')
        folder=self.get('folder').strip();mask=self.mask.get();hide=not self.include_title.get()
        try:
            a,b=period(self.get('start'),self.get('end'))
            port=993
            if s!=SAMPLE:
                if not re.fullmatch(r'[a-zA-Z0-9.-]+',host) or not self.get('port').isdecimal() or not 1<=int(self.get('port'))<=65535:
                    raise Notice('IMAP 서버 도메인과 SSL 포트 번호를 확인하세요.')
                port=int(self.get('port'))
                if not user or not pw:raise Notice('메일 로그인 ID와 앱 비밀번호를 입력하세요.')
                if s==CUSTOM and not messagebox.askokcancel('회사 서버 확인',f'{host}  (SSL {port})\n\n관리자가 안내한 서버가 맞는지 확인하세요. 이 서버로 로그인 정보를 전송합니다.'):return
                summary=('제목은 [비공개]로 저장되어 제목 분석이 불가능합니다.' if hide else '메일 제목 원문을 저장합니다. 공유 전 개인정보를 검토하세요.')
                summary+='\n'+('발신자와 수신자는 가명으로 바꾸고 주소 열은 비웁니다.' if mask else '이름과 주소를 원문으로 저장합니다.')
                if not messagebox.askokcancel('저장할 항목 확인',summary+'\n\n이 설정으로 조회할까요?'):return
        except Notice as e:messagebox.showwarning('입력 확인',str(e));return
        self.selected=self.mode.get()
        self.set('password','');self.stop.clear();self.busy=True
        self.main.config(state='disabled',text='조회 중…');self.quit.config(text='조회 취소')
        self.status.config(text='조회 준비 중…')
        self.locked={}
        for frame in self.root.winfo_children():
            for w in frame.winfo_children():
                if isinstance(w,(tk.Checkbutton,tk.Radiobutton,tk.Button,ttk.Entry,ttk.Combobox)):
                    self.locked[w]=str(w['state'])
                    w.config(state='disabled')
        self.with_title=not hide
        prefix={SENT:'발송기록',INBOX:'수신기록',BOTH:'송수신기록'}[self.selected]
        self.name=('가상_' if s==SAMPLE else '')+f'{prefix}_{a:%Y%m%d}_{b:%Y%m%d}'+('' if s==SAMPLE else ('_제목제외' if hide else '_제목포함'))+'.xlsx'
        threading.Thread(target=self.worker,args=((s,host,port,user,pw,folder,a,b,mask,hide,self.selected),),daemon=True).start()
    def worker(self,config):
        try:
            result=collect(config,lambda t:self.q.put(('progress',t)),self.stop)
            self.q.put(('done',result));return
        except Notice as e:err=str(e)
        except LoginError:err='로그인 실패. IMAP 사용 설정, 로그인 ID와 앱 비밀번호를 확인하세요.'
        except ssl.SSLError:err='서버의 보안 연결을 확인할 수 없습니다. 서버 주소와 인증서를 확인하세요.'
        except (OSError,TimeoutError):err='서버에 연결할 수 없습니다. 네트워크와 서버 주소, 포트를 확인하세요.'
        except Exception:err='메일을 읽지 못했습니다. 보낸편지함 이름과 IMAP 지원 여부를 확인하세요.'
        self.q.put(('error',err))
    def poll(self):
        try:
            while True:
                kind,data=self.q.get_nowait()
                if kind=='progress':
                    if not self.stop.is_set():self.status.config(text=data)
                    continue
                for w,state in self.locked.items():w.config(state=state)
                self.reset()
                if self.stop.is_set():self.status.config(text='조회를 취소했습니다.');continue
                if kind=='error':
                    self.status.config(text=data,fg='#A73C29');messagebox.showwarning('조회 안내',data);continue
                if not data:self.status.config(text='해당 기간에 메일이 없습니다. 기간과 폴더를 확인하세요.');continue
                sent=sum(r[11]==SENT for r in data)
                stats=f'총 {len(data):,}통  ·  보낸 메일 {sent:,}통  ·  받은 메일 {len(data)-sent:,}통  ·  첨부 {sum(r[6]=="있음" for r in data):,}통'
                detail=''
                if self.selected==BOTH:
                    times=[r[17] for r in data if r[11]==INBOX and r[17] is not None]
                    detail=f'\n\n내 답장이 연결된 수신 메일 {len(times):,}통'
                    if times:detail+=f'  ·  평균 첫 회신 {sum(times)/len(times):,.1f}분'
                    detail+='\n연결되지 않은 메일은 평균에서 제외합니다.'
                count=sum(bool(str(r[5] or '').strip()) and r[5]!='[비공개]' for r in data)
                stats+=f'   ·   제목 있음 {count:,}통' if self.with_title else '   ·   제목 비공개'
                if not count:stats+='   (제목 분석 불가)'
                self.status.config(text=stats)
                if not messagebox.askokcancel('조회 결과',stats+detail+'\n\n엑셀 파일을 저장할 위치를 선택할까요?'):continue
                while True:
                    dest=filedialog.asksaveasfilename(title='메일 기록 저장',initialfile=self.name,defaultextension='.xlsx',filetypes=[('Excel 통합 문서','*.xlsx')])
                    if not dest:break
                    if not dest.lower().endswith('.xlsx'):messagebox.showwarning('저장 형식','xlsx 확장자를 사용하세요.');continue
                    try:export(dest,data,self.selected)
                    except Exception:
                        if messagebox.askretrycancel('저장 실패','파일이 열려 있거나 저장할 수 없습니다. 다른 이름이나 위치로 다시 시도할까요?'):continue
                        break
                    self.status.config(text='저장 완료    |    '+stats,fg=TEAL);break
        except queue.Empty:pass
        self.root.after(120,self.poll)

if __name__=='__main__':
    from pathlib import Path
    root=tk.Tk()
    root.iconbitmap(str(Path(__file__).with_name('mail.ico')))
    App(root)
    root.mainloop()
