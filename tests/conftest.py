"""Keep the source-only suite runnable without the licensed reference snapshot."""
from pathlib import Path
import pytest


def pytest_addoption(parser):
    parser.addoption('--require-reference', action='store_true',
                     help='Fail instead of skipping tests requiring historical inputs')


def pytest_runtest_setup(item):
    if item.get_closest_marker('reference') and not Path('data/history/prices.csv').exists():
        if item.config.getoption('--require-reference'):
            pytest.fail('Missing local reference inputs. See docs/reproduction.md')
        pytest.skip('Requires the local reference bundle')
