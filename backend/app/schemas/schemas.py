from pydantic import BaseModel, Field
from typing import Any, Optional, Literal
from datetime import datetime


class ColumnMeta(BaseModel):
    name: str
    dtype: str
    kind: Literal["numeric", "date", "text", "boolean", "unknown"]
    non_null: int
    nulls: int
    sample: list[Any] = []


class UploadSessionOut(BaseModel):
    id: str
    session_token: str
    original_filename: str
    file_type: str
    file_size: int
    sheet_names: list[str] = []
    selected_sheet: Optional[str] = None
    column_metadata: list[ColumnMeta] = []
    row_count: Optional[int] = None
    status: str
    created_at: datetime
    expires_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class SelectSheetRequest(BaseModel):
    sheet_name: str
    header_row: Optional[int] = Field(default=None, ge=0, description="0-based header row index; auto-detect when null")


class PreviewResponse(BaseModel):
    columns: list[ColumnMeta]
    rows: list[dict[str, Any]]
    total_rows: int
    page: int
    page_size: int
    sheet_name: str


class PivotValue(BaseModel):
    field: str
    agg: Literal["sum", "mean", "count", "nunique", "min", "max"] = "sum"
    label: Optional[str] = None


class PivotFilter(BaseModel):
    field: str
    op: Literal["eq", "neq", "contains", "gt", "gte", "lt", "lte", "in", "not_in"] = "eq"
    value: Any = None


class PivotConfig(BaseModel):
    rows: list[str] = []
    columns: list[str] = []
    values: list[PivotValue] = []
    filters: list[PivotFilter] = []


class PivotOptions(BaseModel):
    show_subtotals: bool = False
    show_grand_total: bool = True
    sort_by: Optional[str] = None
    sort_dir: Literal["asc", "desc"] = "asc"
    limit: Optional[int] = Field(default=500, ge=1, le=5000)


class PivotComputeRequest(BaseModel):
    sheet_name: Optional[str] = None
    config: PivotConfig
    options: PivotOptions = PivotOptions()


class PivotComputeResponse(BaseModel):
    columns: list[str]
    rows: list[dict[str, Any]]
    total_rows: int
    grand_total: Optional[dict[str, Any]] = None
    meta: dict[str, Any] = {}


class PivotReportCreate(BaseModel):
    upload_session_id: str
    name: str = "Untitled Report"
    description: Optional[str] = None
    pivot_config: PivotConfig
    options: PivotOptions = PivotOptions()


class PivotReportUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    pivot_config: Optional[PivotConfig] = None
    options: Optional[PivotOptions] = None


class PivotReportOut(BaseModel):
    id: str
    upload_session_id: str
    name: str
    description: Optional[str]
    pivot_config: dict
    options: Optional[dict]
    last_result_meta: Optional[dict]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class PivotReportHistoryOut(BaseModel):
    id: str
    report_id: str
    pivot_config: dict
    options: Optional[dict]
    note: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True
