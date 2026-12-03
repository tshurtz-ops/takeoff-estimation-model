from typing import Annotated, Literal, Union
from pydantic import BaseModel, ConfigDict, Field, model_validator

class Strict(BaseModel):
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)

class Point(Strict):
    x: float = Field(ge=0, le=1)
    y: float = Field(ge=0, le=1)

class PointGeometry(Strict):
    type: Literal['point']
    point: Point

class LineGeometry(Strict):
    type: Literal['line']
    points: list[Point] = Field(min_length=2, max_length=100)

class PolygonGeometry(Strict):
    type: Literal['polygon']
    points: list[Point] = Field(min_length=3, max_length=100)

class BoxGeometry(Strict):
    type: Literal['box']
    min: Point
    max: Point

    @model_validator(mode='after')
    def ordered(self):
        if self.min.x >= self.max.x or self.min.y >= self.max.y:
            raise ValueError('Bounding box must have positive width and height.')
        return self

Geometry = Annotated[Union[PointGeometry, LineGeometry, PolygonGeometry, BoxGeometry], Field(discriminator='type')]
Unit = Literal['EA', 'LF', 'SF', 'CY', 'LB']
Category = Literal['door', 'window', 'wall', 'flooring', 'drywall', 'framing', 'room', 'annotation', 'other']
Review = Literal['Needs Review', 'Reviewed', 'Approved', 'Rejected']

class ProjectCreate(Strict):
    name: str = Field(min_length=1, max_length=120)
    description: str = Field(default='', max_length=2000)

class ProjectPatch(Strict):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=2000)
    contingency_percent: float | None = Field(default=None, ge=0, le=100)

class ItemCreate(Strict):
    sheet_id: str
    material_name: str = Field(min_length=1, max_length=160)
    category: Category = 'other'
    quantity: float = Field(default=1, ge=0, le=1e9)
    unit: Unit = 'EA'
    unit_price: float = Field(default=0, ge=0, le=1e8)
    waste_percent: float = Field(default=0, ge=0, le=100)
    geometry: Geometry | None = None
    notes: str = Field(default='', max_length=4000)
    measurement: Literal['length', 'area'] | None = None

class ItemPatch(Strict):
    calculation_method: Literal['area','surface','trim','linear','volume','studs','paint','sheets','count','unknown'] | None = None
    calculation_inputs: dict[str,str] | None = None
    material_name: str | None = Field(default=None, min_length=1, max_length=160)
    quantity: float | None = Field(default=None, ge=0, le=1e9)
    unit_price: float | None = Field(default=None, ge=0, le=1e8)
    waste_percent: float | None = Field(default=None, ge=0, le=100)
    review_status: Review | None = None
    notes: str | None = Field(default=None, max_length=4000)
    geometry: Geometry | None = None
    wall_height: float | None = Field(default=None, gt=0, le=100)
    finished_sides: int | None = Field(default=None, ge=1, le=2)
    opening_deduction: float | None = Field(default=None, ge=0, le=1e6)
    stud_spacing: float | None = Field(default=None, gt=0, le=100)

class Calibration(Strict):
    start: Point
    end: Point
    distance: float = Field(gt=0, le=1e6)
    unit: Literal['ft', 'in', 'm']

# No discriminator metadata in the API schema: ordinary anyOf is supported by Structured Outputs.
class Finding(Strict):
    category: Category
    label: str = Field(min_length=1, max_length=160)
    geometry: Union[PointGeometry, LineGeometry, PolygonGeometry, BoxGeometry]
    quantity: float = Field(ge=0, le=1e6)
    unit: Unit
    confidence: float = Field(ge=0, le=1)
    reasoning_summary: str = Field(max_length=2000)
    evidence_type: Literal['detected_object', 'extracted_annotation', 'inferred_relationship']

class QuantityFinding(Finding):
    location: str
    component_id: str
    method: Literal["area","surface","trim","linear","volume","studs","paint","sheets","count","unknown"]
    inputs: str

class AnalysisResult(Strict):
    drawing_type: str
    page_summary: str
    scale_candidates: list[str]
    detected_items: list[Finding] = Field(max_length=200)
    warnings: list[str]

class QuantityAnalysis(AnalysisResult):
    detected_items: list[QuantityFinding] = Field(max_length=200)
