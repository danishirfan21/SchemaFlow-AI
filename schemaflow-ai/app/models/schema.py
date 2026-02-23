from typing import Literal
from pydantic import BaseModel, Field, field_validator


class Metadata(BaseModel):
    client_name: str = Field(min_length=1, max_length=200)
    industry: str = Field(min_length=1, max_length=200)


class ProcessInput(BaseModel):
    source_type: Literal["transcript", "document", "form"]
    raw_text: str = Field(min_length=20)
    metadata: Metadata


class ICPModel(BaseModel):
    industry: str
    target_roles: list[str]
    pain_points: list[str]
    budget_range: str


class MessagingModel(BaseModel):
    primary_hook: str
    value_proposition: str
    objections: list[str]


class CampaignPlanModel(BaseModel):
    channels: list[str]
    funnel_strategy: str
    content_angles: list[str]


class ExecutionTask(BaseModel):
    task: str
    priority: Literal["high", "medium", "low"]


class StrategyOutput(BaseModel):
    ICP: ICPModel
    Messaging: MessagingModel
    Campaign_Plan: CampaignPlanModel
    Execution_Tasks: list[ExecutionTask]

    @field_validator("Execution_Tasks")
    @classmethod
    def validate_execution_tasks(cls, value: list[ExecutionTask]) -> list[ExecutionTask]:
        if not value:
            raise ValueError("Execution_Tasks cannot be empty")
        return value


class ProcessResponse(BaseModel):
    request_id: str
    source_type: str
    metadata: Metadata
    strategy: StrategyOutput


class ErrorResponse(BaseModel):
    request_id: str
    error_code: str
    message: str
    details: dict | None = None