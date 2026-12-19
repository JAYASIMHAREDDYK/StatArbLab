from pathlib import Path
import matplotlib
import pandas as pd

Path('data').mkdir(exist_ok=True)
source = Path(matplotlib.get_data_path())/'sample_data/Stocks.csv'
raw = pd.read_csv(source, comment='#', index_col='Date', parse_dates=True)
raw = raw.loc[:'2022-05', ['IBM','MSFT','AAPL','ADBE','XRX','^GSPC']].dropna()
assert raw.index.to_period('M').equals(pd.period_range('1990-01', '2022-05', freq='M'))
raw.index = raw.index + pd.offsets.MonthEnd()
raw.reset_index(names='date').melt('date', var_name='symbol', value_name='adj_close').to_csv(
    'data/monthly.csv', index=False)
