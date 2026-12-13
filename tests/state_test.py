import unittest,sys,tempfile
from pathlib import Path
sys.path.insert(0,'tools')
from state_disk import blank,attach,SIZE
from persistence import slots
class State(unittest.TestCase):
    def test_digest(self):
        data=blank()
        self.assertEqual(len(data),SIZE)
        self.assertEqual([x[0] for x in slots(data)],[1,2])
        data[4096+30]^=1
        with self.assertRaises(ValueError):slots(data)
    def test_arbitrary_paths(self):
        for p in ['test.raw','../persistent/mana-1.raw','persistent/not-a-lab-file.raw','persistent/foo/bar.raw']:
            with self.assertRaises(ValueError):attach(Path(p))
if __name__=='__main__':unittest.main()
