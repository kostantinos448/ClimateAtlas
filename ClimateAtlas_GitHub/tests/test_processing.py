import unittest
from server.processing import process_data
from server.errors import ServiceError

class TestProcessing(unittest.TestCase):
    def setUp(self):
        self.data = [dict(date=d,tavg=a,tmin=b,tmax=c) for d,a,b,c in [
            ('2023-01-01',10,0,20), ('2023-01-02',20,10,30),
            ('2023-07-01',30,20,40), ('2023-12-01',0,-5,5)]]

    def test_statistics(self):
        stats = process_data(2023,self.data)['stats']
        for key, value in dict(mean=15,median=15,std=12.91,min=0,max=30,count=4,expected_days=365,missing=361,hot_days=1,frost_days=1).items():
            with self.subTest(key=key):
                self.assertEqual(stats[key],value)
        self.assertEqual(stats['monthly_mean'],[15,None,None,None,None,None,30,None,None,None,None,0])

    def test_extremes_and_tie(self):
        result = process_data(2023,list(reversed(self.data)))
        self.assertEqual(result['hottest_day']['date'],'2023-07-01')
        self.assertEqual(result['coldest_day']['date'],'2023-12-01')
        self.assertEqual(result['max_range_day'],dict(date='2023-01-01',tmin=0,tmax=20,range=20))

    def test_leap_year(self):
        data = [dict(d,date=d['date'].replace('2023','2024')) for d in self.data]
        stats = process_data(2024,data)['stats']
        self.assertEqual((stats['expected_days'],stats['missing']),(366,362))

    def test_minmax(self):
        data = [dict(d,tavg=None) for d in self.data]
        result = process_data(2023,data,'minmax')
        self.assertEqual(result['tavg_method'],'minmax')
        self.assertEqual(result['stats']['mean'],15)

    def test_no_data(self):
        with self.assertRaises(ServiceError) as error:
            process_data(2023,[])
        self.assertEqual(error.exception.code,'NO_DATA')

    def test_single_day(self):
        self.assertIsNone(process_data(2023,self.data[:1])['stats']['std'])

    def test_missing_temperature(self):
        self.data[0]['tavg'] = None
        stats = process_data(2023,self.data)['stats']
        self.assertEqual((stats['count'],stats['missing']),(3,362))

if __name__ == '__main__':
    unittest.main()
