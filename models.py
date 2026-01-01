"""
Data models for the Financial Risk Entities API
"""
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime


class EntitySearchRequest(BaseModel):
    """Request model for entity search"""
    entity_name: str = Field(..., min_length=1, max_length=200, description="Name of the entity to search")

    class Config:
        json_schema_extra = {
            "example": {
                "entity_name": "London Foundation"
            }
        }


class OffshoreLeaksEntity(BaseModel):
    """Offshore Leaks entity data model"""
    entity_name: str
    entity_url: Optional[str] = None
    jurisdiction: Optional[str] = None
    linked_to: Optional[str] = None
    data_from: Optional[str] = None
    search_query: str
    scraped_at: str


class WorldBankEntity(BaseModel):
    """World Bank debarred firm data model"""
    firm_name: str
    address: Optional[str] = None
    country: Optional[str] = None
    from_date: Optional[str] = None
    to_date: Optional[str] = None
    grounds: Optional[str] = None


class OFACEntity(BaseModel):
    """OFAC sanctioned entity data model"""
    name: str
    address: Optional[str] = None
    type: Optional[str] = None
    programs: Optional[str] = None
    list: Optional[str] = None
    score: Optional[str] = None


class SearchResponse(BaseModel):
    """Generic search response model"""
    source: str = Field(..., description="Data source name")
    query: str = Field(..., description="Search query used")
    hits: int = Field(..., description="Number of results found")
    results: List[Dict[str, Any]] = Field(..., description="Array of entities found")
    timestamp: str = Field(..., description="Timestamp of the search")
    error: Optional[str] = Field(None, description="Error message if any")

    class Config:
        json_schema_extra = {
            "example": {
                "source": "ICIJ Offshore Leaks",
                "query": "London Foundation",
                "hits": 10,
                "results": [
                    {
                        "entity_name": "LONDON FOUNDATION",
                        "jurisdiction": "Panama",
                        "linked_to": "Belize",
                        "data_from": "Panama Papers"
                    }
                ],
                "timestamp": "2026-01-01T12:00:00",
                "error": None
            }
        }


class MultiSourceSearchResponse(BaseModel):
    """Response model for multi-source search"""
    query: str
    total_hits: int
    sources: List[SearchResponse]
    timestamp: str


class ErrorResponse(BaseModel):
    """Error response model"""
    error: str = Field(..., description="Error message")
    detail: Optional[str] = Field(None, description="Detailed error description")
    timestamp: str = Field(..., description="Error timestamp")

    class Config:
        json_schema_extra = {
            "example": {
                "error": "Rate limit exceeded",
                "detail": "Maximum 20 requests per minute allowed",
                "timestamp": "2026-01-01T12:00:00"
            }
        }


class HealthCheckResponse(BaseModel):
    """Health check response model"""
    status: str
    timestamp: str
    version: str = "1.0.0"
