import threading,unittest, tempfile, zipfile
from pathlib import Path
from imapclient.response_parser import parse_fetch_response
from records import *

class Fake:
    def __init__(self,host,port,ssl,ssl_context,timeout):
        assert ssl and ssl_context.check_hostname
    def login(self,*args):pass
    def list_folders(self):return [((b'\\Sent',),b'/', 'Sent Folder')]
    def select_folder(self,name,readonly):assert readonly and name=='Sent Folder'
    def search(self,args):
        assert args[0]=='SENTSINCE' and args[2]=='SENTBEFORE'
        return [1,2,3,4]
    def fetch(self,chunk,query):
        assert query==[HEADERS,'BODYSTRUCTURE'] and 'PEEK' in query[0]
        result={}
        for n,t in enumerate(['14:59','15:00','15:15','23:45'],1):
            header=(f'Date: Sat, 28 Feb 2026 {t}:00 +0000\r\nSubject: =1+2\r\nTo: Private <who@example.org>\r\nCc: Other <b@example.org>\r\n\r\n').encode()
            data=[(b'1 (UID '+str(n).encode()+b' BODY[HEADER.FIELDS (DATE SUBJECT TO CC IN-REPLY-TO)] {'+str(len(header)).encode()+b'}',header),
                  b' BODYSTRUCTURE (("TEXT" "PLAIN" NIL NIL NIL "7BIT" 9 1 NIL NIL NIL NIL)("APPLICATION" "PDF" NIL NIL NIL "BASE64" 100 NIL ("ATTACHMENT" ("FILENAME" "test.pdf")) NIL NIL) "MIXED" NIL NIL NIL NIL))']
            result.update(parse_fetch_response(data))
        return result
    def logout(self):pass

class Test(unittest.TestCase):
    def test_server(self):
        arg=(CUSTOM,'local',993,'','','',*period('2026-03-01','2026-03-01'))
        def run(mask):return collect(arg+(mask,mask),lambda t:None,threading.Event(),Fake)
        data=run(True)
        self.assertEqual(len(data),3)
        self.assertEqual(data[0][0],dt.datetime(2026,3,1))
        self.assertEqual(data[0][3],data[1][3])
        self.assertEqual(data[0][6],'있음')
        for secret in ['Private','example.org','1+2','test.pdf','Other']:self.assertNotIn(secret,str(data))
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'test.xlsx';export(path,run(False))
            with zipfile.ZipFile(path) as z:
                self.assertNotIn(b'<f>',z.read('xl/worksheets/sheet1.xml'))
                self.assertIn(b'=1+2',z.read('xl/sharedStrings.xml'))
    def test_sample(self):
        data=collect((SAMPLE,'',993,'','','',*period('2026-03-01','2026-03-31'),False,False),None,None)
        self.assertEqual(len(data),192)
        self.assertEqual(sum(r[6]=='있음' for r in data),109)
        self.assertEqual(len({r[-1] for r in data}),192)
        self.assertRaises(Notice,period,'2026-03-30','2026-03-01')
        self.assertRaises(Notice,period,'2026-02-29','2026-03-01')

if __name__=='__main__':unittest.main()
