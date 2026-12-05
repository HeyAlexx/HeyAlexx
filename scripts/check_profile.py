"""Check the compact dashboard without publishing synthetic data."""
from datetime import date, timedelta
import xml.etree.ElementTree as ET
from build_profile import render

days = [{'date': (date(2026, 11, 29)+timedelta(days=i)).isoformat(),
         'contributionCount': i} for i in range(7)]
data = {'followers': 3, 'repos': [
    {'name':'Aplication', 'isFork':False, 'stargazerCount':2, 'forkCount':1,
     'languages': {'edges':[{'size':50,'node':{'name':'Python'}},
                             {'size':50,'node':{'name':'CSS'}}]}},
    {'name':'Fork', 'isFork':True, 'stargazerCount':0, 'forkCount':0,
     'languages': {'edges':[{'size':1000,'node':{'name':'Java'}}]}}
], 'calendar': {'totalContributions':21, 'weeks':[{'contributionDays':days}]}}
svg = render(data, '2026-12-05')
ET.fromstring(svg)
assert '>21</text>' in svg and '>6 days</text>' in svg
assert svg.count('>50%</text>') == 2 and '>Java</text>' not in svg
assert 'x="450" y="808" width="435"' in svg
assert 'data:image/gif;base64,' in svg and 'data:image/png;base64,' in svg
data['calendar']['totalContributions'] = -1
try:
    render(data, '2026-12-05')
except ValueError:
    pass
else:
    raise AssertionError('Invalid data accepted')
print('OK: SVG, two project columns, embedded images, language bytes, fork exclusion and streaks.')
