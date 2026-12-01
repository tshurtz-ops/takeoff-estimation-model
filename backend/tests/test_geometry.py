import math
import pytest
from pydantic import ValidationError
from app.schemas import Calibration,Point,PolygonGeometry,BoxGeometry
from app.services.measurement import calibrate,length,area
from app.services.estimating import priced,estimate

def test_aspect_correct_geometry():
    value=Calibration(start={'x':0,'y':0},end={'x':.5,'y':0},distance=10,unit='ft')
    scale=calibrate(value,1000,500)['feet_per_point']
    assert scale==.02
    assert length({'points':[{'x':0,'y':0},{'x':.5,'y':0}]},1000,500,scale)==10
    assert length({'points':[{'x':0,'y':0},{'x':0,'y':1}]},1000,500,scale)==10
    assert area({'type':'polygon','points':[{'x':0,'y':0},{'x':.5,'y':0},{'x':.5,'y':.6},{'x':0,'y':.6}]},1000,1000,scale)==pytest.approx(120)

@pytest.mark.parametrize('unit,distance',[('ft',10),('in',120),('m',3.048)])
def test_unit_conversions(unit,distance):
    c=Calibration(start={'x':0,'y':0},end={'x':1,'y':0},distance=distance,unit=unit)
    assert calibrate(c,1000,700)['feet_per_point']==pytest.approx(.01)

def test_invalid_calibration():
    with pytest.raises(ValueError):calibrate(Calibration(start={'x':.2,'y':.2},end={'x':.2,'y':.2},distance=12,unit='ft'),1000,500)
    for d in [0,-1,float('nan'),float('inf')]:
        with pytest.raises(ValidationError):Calibration(start={'x':0,'y':0},end={'x':1,'y':0},distance=d,unit='ft')
    with pytest.raises(ValidationError):Calibration(start={'x':0,'y':0},end={'x':1,'y':0},distance=1,unit='SF')

def test_invalid_geometry():
    for x in [-1,1.1,float('nan'),float('inf')]:
        with pytest.raises(ValidationError):Point(x=x,y=0)
    with pytest.raises(ValidationError):BoxGeometry(type='box',min={'x':.8,'y':0},max={'x':.2,'y':1})
    for pts in [[(0,0),(.5,.5),(1,1)],[(0,0),(1,1),(0,1),(1,0)],[(0,0),(1,0),(1,0),(0,1)]]:
        with pytest.raises(ValueError):area({'type':'polygon','points':[{'x':x,'y':y} for x,y in pts]},1000,500,.1)

def test_cost_waste_rejection():
    item={'quantity':10,'waste_percent':10,'unit_price':2.5,'category':'flooring','review_status':'Reviewed'}
    assert priced(item)['adjusted_quantity']==11
    assert priced(item)['extended_cost']==27.5
    totals=estimate({'contingency_percent':5},[item,{**item,'review_status':'Rejected'}])
    assert totals['subtotal']==27.5
    assert totals['contingency']==1.38
    assert totals['grand_total']==28.88

def test_currency_rounding():
    assert priced({'quantity':1,'unit_price':1.005})['extended_cost']==1.01
