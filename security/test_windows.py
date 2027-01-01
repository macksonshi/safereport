"""Synthetic tokenizer tests, including long-text coverage. No model weights."""
import pathlib, sys, unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"advanced"))
from local_ner import token_windows, merge_window_findings, InputLimit
class CharTokenizer:
    def encode(self,t,truncation=False):return [0]+list(t)+[1]
    def num_special_tokens_to_add(self,pair=False):return 2
    def __call__(self,t,**kwargs):return {"offset_mapping":[(i,i+1) for i in range(len(t))]}
class WindowsTest(unittest.TestCase):
    def test_short(self):
        self.assertEqual(token_windows("hello",CharTokenizer(),10),[(0,5)])
    def test_long_overlap_full_coverage(self):
        text="a"*900+"é😀"+"b"*450
        windows=token_windows(text,CharTokenizer(),100,16)
        self.assertEqual(windows[0][0],0)
        self.assertEqual(windows[-1][1],len(text))
        for a,b in windows:self.assertLessEqual(len(CharTokenizer().encode(text[a:b])),100)
        for a,b in zip(windows,windows[1:]):self.assertGreater(a[1],b[0])
    def test_limits(self):
        with self.assertRaises(InputLimit):token_windows("x"*8001,CharTokenizer(),512)
        with self.assertRaises(InputLimit):token_windows("x"*8000,CharTokenizer(),3)
    def test_merge(self):
        f=lambda a,b,l:dict(start=a,end=b,label=l,score=.9)
        self.assertEqual(merge_window_findings([f(0,5,"PER"),f(3,10,"PER"),f(3,10,"PER"),f(4,8,"ORG")]),[f(0,10,"PER"),f(4,8,"ORG")])
if __name__=="__main__":unittest.main()
