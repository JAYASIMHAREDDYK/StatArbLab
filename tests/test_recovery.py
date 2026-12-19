import numpy as np
import pandas as pd
import pytest
from statarblab.universe import terminal_marks


@pytest.mark.reference
def test_market_data_identity():
    old = pd.read_csv('data/pit/prices.csv',index_col=0)
    new = pd.read_csv('data/recovery/prices.csv',index_col=0)
    pd.testing.assert_frame_equal(old,new[old.columns])
    maps = pd.read_csv('data/recovery/mapping.csv',index_col='symbol')
    records = pd.read_csv('data/recovery/archive.csv').pivot(index='date',columns='ticker',values='adj_close')
    assert set(new)-set(old)==set(maps.index) and len(maps)==30
    assert maps.sampled.equals(maps.confirmed)
    assert maps.loc['NFX','archive']=='NFX-201902'
    assert maps.loc['DISCA','archive']!=maps.loc['DISCK','archive']
    for symbol,code in maps.archive.items():
        np.testing.assert_allclose(new[symbol],records[code].reindex(new.index),equal_nan=True)


def test_terminal_mark_validation():
    dates = pd.date_range('2020-01-01',periods=4)
    panel = pd.DataFrame({'X':[100.,90.,np.nan,np.nan]},index=dates)
    assert terminal_marks(panel,{'X':dates[1]}).X.tolist()==[100,90,90,90]
    with pytest.raises(ValueError):
        terminal_marks(panel,{})
    panel.iloc[-1] = 85
    with pytest.raises(ValueError):
        terminal_marks(panel,{'X':dates[-1]})
