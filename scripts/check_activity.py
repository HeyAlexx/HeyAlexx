"""Small offline checks; synthetic data is never written to the public card."""
from datetime import date, timedelta
import xml.etree.ElementTree as ET
from update_activity import render

start = date(2026, 1, 4)
days = [{"date": (start + timedelta(days=i)).isoformat(), "contributionCount": i % 12} for i in range(7)]
calendar = {"totalContributions": sum(d["contributionCount"] for d in days), "weeks": [{"contributionDays": days}]}
svg = render(calendar, "2026-12-04")
root = ET.fromstring(svg)
cells = root.findall('.//{http://www.w3.org/2000/svg}rect')[1:]
assert len(cells) == 7
assert len({cell.attrib['y'] for cell in cells}) == 7
assert '21 contributions delivered' in svg
assert cells[0].attrib['fill'] == '#183340'
for invalid in [dict(calendar, totalContributions=-1), dict(calendar, weeks=[])]:
    try:
        render(invalid, '2026-12-04')
    except ValueError:
        pass
    else:
        raise AssertionError('Invalid data accepted')
print('OK: SVG, weekday layout, totals, colors and invalid data.')
