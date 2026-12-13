import unittest
import tempfile
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use('Agg')
from main import DataSession
from visualizations import histogram_figure

class TestLab9(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name)
        self.data = pd.DataFrame({'x':[1,1,2,3,4,100,None], 'category':['a','a','b','b','a','a',None]})
        self.session = DataSession(self.data.copy(), self.path / 'input.csv')

    def test_separators(self):
        for sep in [',',';']:
            path = self.path / 'input.csv'
            self.data.to_csv(path, sep=sep, index=False)
            self.assertEqual(DataSession.from_csv(path).current.shape, self.data.shape)

    def test_missing(self):
        self.session.handle_missing('impute')
        self.assertEqual(self.session.current.isna().sum().sum(), 0)
        self.session.reset()
        self.session.handle_missing('remove')
        self.assertEqual(len(self.session.current), 6)

    def test_duplicates(self):
        self.assertEqual(self.session.drop_duplicates(), 1)
        self.assertEqual(len(self.session.raw), 7)

    def test_range(self):
        self.assertEqual(self.session.check_range('x', 0, 10).sum(), 1)
        self.assertEqual(len(self.session.current), 7)

    def test_invalid_chart(self):
        for values in [[1,1], ['a','b']]:
            with self.assertRaises(ValueError):
                histogram_figure(pd.DataFrame({'x':values}), 'x', 'test')

    def test_export(self):
        self.session.drop_duplicates()
        self.session.save_results(self.path)
        self.assertEqual(len(pd.read_csv(self.path / 'cleaned.csv')), 6)
        fig = histogram_figure(self.session.current, 'x', 'test')
        for ext in ['png','pdf','svg']:
            path = self.path / f'chart.{ext}'
            fig.savefig(path)
            self.assertGreater(path.stat().st_size, 0)

if __name__ == '__main__':
    unittest.main()
