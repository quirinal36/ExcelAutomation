from test_records import Fake
import threading,unittest
from records import *
from imapclient.response_parser import parse_fetch_response
from email.header import Header

class Dual(Fake):
    def select_folder(self,name,readonly):
        assert readonly
        self.inbox=name=='INBOX'
        if not self.inbox:assert name=='Sent Folder'
    def search(self,args):
        assert args[0]==('SINCE' if self.inbox else 'SENTSINCE')
        return [1,2,3]
    def fetch(self,chunk,query):
        assert self.normalise_times==False and query[0].startswith('BODY.PEEK')
        assert ('INTERNALDATE' in query)==self.inbox
        result={}
        for n in chunk:
            src,dest=('external','me') if self.inbox else ('me','external')
            key=src+str(n)
            title=Header('월간 보고','utf8').encode()
            parent='' if self.inbox or n==3 else 'In-Reply-To: <external1@example.com>\r\n'
            raw=(f'Date: Sun, 1 Mar 2026 00:{n+20}:00 +0900\r\nFrom: {src}@example.com\r\nTo: {dest}@example.com\r\nSubject: {title}\r\nMessage-ID: <{key}@example.com>\r\n{parent}\r\n').encode()
            stamp=[None,'28-Feb-2026 15:01:00 +0000','28-Feb-2026 14:59:00 +0000','01-Mar-2026 00:02:00 +0900'][n]
            tail=f' INTERNALDATE "{stamp}")'.encode() if self.inbox else b')'
            result.update(parse_fetch_response([(f'{n} (UID {n} BODY[HEADER.FIELDS (DATE SUBJECT FROM TO CC MESSAGE-ID IN-REPLY-TO REFERENCES)] {{{len(raw)}}}'.encode(),raw),tail],False,True))
        return result

class DualTest(unittest.TestCase):
    def test_modes(self):
        def read(mode):
            return collect((CUSTOM,'local',993,'','','',*period('2026-03-01','2026-03-01'),True,False,mode),lambda _:None,threading.Event(),Dual)
        d=read(BOTH)
        self.assertEqual(len(d),5)
        self.assertEqual(len(read(INBOX)),2)
        self.assertEqual(len(read(SENT)),3)
        self.assertEqual(d[0][12],d[2][3])
        self.assertEqual(d[0][17],20)
        self.assertEqual(d[0][16],d[2][10])
        self.assertEqual(d[0][14],d[3][14])
        self.assertEqual(d[2][15],d[0][10])
        self.assertIsNone(d[1][17])
        self.assertEqual(d[1][5],'월간 보고')
        self.assertNotIn('example.com',repr(d))
        self.assertNotEqual(d[1][14],d[4][14])
    def test_demo(self):
        for mode,n in [(SENT,192),(INBOX,145),(BOTH,337)]:
            d=collect((SAMPLE,'',993,'','','',*period('2026-03-01','2026-03-31'),True,True,mode),None,None)
            self.assertEqual(len(d),n)
            self.assertEqual(len({r[10] for r in d}),n)
            self.assertNotIn('example.com',repr(d))
            self.assertTrue(all(r[5]=='[비공개]' for r in d))
            if mode==BOTH:self.assertEqual(sum(r[17]!=None for r in d),92)
if __name__=='__main__':unittest.main()
