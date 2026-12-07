import unittest
from pipeline.model import derive_features, score_all
from pipeline.evaluate import evaluate

class ModelTests(unittest.TestCase):
    def test_zero_permits_are_observed_supply(self):
        self.assertEqual(derive_features({'pop': 10000, 'permits_unit1': 0})['supply_sfr'], 0)
        self.assertNotIn('supply_duplex', derive_features({'pop': 10000, 'permits_unit2': 5}))

    def test_no_supply_is_not_imputed_as_median(self):
        metros = [dict(id=str(i), pop=10000, popGrowth=i*.01, sectors={'total': {'g1': .02}}) for i in range(3)]
        metros[0]['permits_unit1'] = 0
        score_all(metros)
        self.assertEqual(metros[1]['assetDetail']['sfr']['supply'], None)
        self.assertLess(metros[1]['assetDetail']['sfr']['demandCoverage'], 1)

    def test_evaluation_and_future_isolation(self):
        metros = [{'series': [[f'{2000+t//12}-{t%12+1:02d}', 100*1.03**(t/12)] for t in range(0,144,3)]} for _ in range(50)]
        result = evaluate(metros)
        self.assertTrue(result['folds'])
        self.assertLess(next(m for m in result['metrics'] if m['name']=='Prior-year momentum')['maePp'], .001)
        first = result['folds'][0]
        for m in metros:
            m['series'][-1][1] *= 3
        self.assertEqual(evaluate(metros)['folds'][0], first)
        self.assertFalse(result['productionModelValidated'])

    def test_short_history(self):
        self.assertEqual(evaluate([{'series': [['2020-01', 100]]}])['status'], 'insufficient history')

if __name__ == '__main__':
    unittest.main()
