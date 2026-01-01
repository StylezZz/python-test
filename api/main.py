"""
Financial Risk Entities API
REST API for searching entities in high-risk lists including:
- OFAC Sanctions
- ICIJ Offshore Leaks
- World Bank Debarred Firms
"""
from fastapi import FastAPI, Depends, HTTPException, status, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime
import asyncio
from typing import Dict, List
import logging

# Import models
from api.models import (
    EntitySearchRequest,
    SearchResponse,
    MultiSourceSearchResponse,
    ErrorResponse,
    HealthCheckResponse
)

# Import authentication and rate limiting
from api.auth import get_api_key, print_demo_credentials
from api.rate_limiter import check_rate_limit, rate_limiter

# Import scrapers
from scrapers.scrapper_ofac import search_ofac
from scrapers.scrapper_offshore import ICIJOffshoreLeaksScraper
from scrapers.scrapper_world_bank import WorldBankScraper

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Financial Risk Entities API",
    description="""
    REST API for searching entities in high-risk financial lists.

    ## Features
    - 🔍 Search across multiple data sources
    - 🔐 API Key authentication
    - ⏱️ Rate limiting (20 requests/minute)
    - 📊 Comprehensive entity information

    ## Data Sources
    1. **OFAC** - US Treasury Sanctions Search
    2. **ICIJ Offshore Leaks** - Offshore entities database
    3. **World Bank** - Debarred firms

    ## Authentication
    Include your API key in the `X-API-Key` header with each request.

    Demo API Keys (for testing):
    - `demo-api-key-12345`
    - `test-api-key-67890`
    - `prod-api-key-abcdef`
    """,
    version="1.0.0",
    contact={
        "name": "API Support",
        "email": "support@example.com"
    },
    license_info={
        "name": "MIT"
    }
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Middleware to add rate limit headers to all responses
@app.middleware("http")
async def add_rate_limit_headers(request: Request, call_next):
    """Add rate limit information to response headers"""
    response = await call_next(request)

    # Add rate limit headers if available
    if hasattr(request.state, 'rate_limit'):
        rate_info = request.state.rate_limit
        response.headers["X-RateLimit-Limit"] = str(rate_info['limit'])
        response.headers["X-RateLimit-Remaining"] = str(rate_info['remaining'])
        response.headers["X-RateLimit-Reset"] = str(rate_info['reset'])

    return response


# Exception handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Custom HTTP exception handler"""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.detail if isinstance(exc.detail, str) else exc.detail.get("error", "Error"),
            "detail": exc.detail if isinstance(exc.detail, str) else exc.detail.get("message", ""),
            "timestamp": datetime.now().isoformat()
        },
        headers=getattr(exc, 'headers', None)
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle unexpected exceptions"""
    logger.error(f"Unexpected error: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "Internal server error",
            "detail": str(exc),
            "timestamp": datetime.now().isoformat()
        }
    )


# Helper function to run sync scrapers in async context
async def run_in_executor(func, *args):
    """Run synchronous function in executor"""
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, func, *args)


# Root endpoint
@app.get("/", tags=["General"])
async def root():
    """API root endpoint with information"""
    return {
        "message": "Financial Risk Entities API",
        "version": "1.0.0",
        "documentation": "/docs",
        "health": "/health",
        "endpoints": {
            "ofac": "/api/v1/search/ofac",
            "offshore_leaks": "/api/v1/search/offshore-leaks",
            "world_bank": "/api/v1/search/world-bank",
            "all_sources": "/api/v1/search/all"
        }
    }


# Health check endpoint (no auth required)
@app.get("/health", response_model=HealthCheckResponse, tags=["General"])
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0"
    }


# OFAC Search endpoint
@app.post(
    "/api/v1/search/ofac",
    response_model=SearchResponse,
    tags=["Search"],
    summary="Search OFAC Sanctions List",
    description="Search for entities in the US Treasury OFAC Sanctions list"
)
async def search_ofac_endpoint(
    request: Request,
    search_request: EntitySearchRequest,
    api_key: str = Depends(get_api_key)
):
    """
    Search OFAC sanctions list for an entity.

    Returns:
    - source: Data source name
    - query: Search query used
    - hits: Number of results found
    - results: Array of entities with attributes:
        - name: Entity name
        - address: Entity address
        - type: Entity type
        - programs: Sanction programs
        - list: List name
        - score: Match score
    """
    try:
        # Check rate limit
        await check_rate_limit(request, api_key)

        logger.info(f"OFAC search request for: {search_request.entity_name}")

        # Run scraper in executor (it's synchronous)
        result = await run_in_executor(search_ofac, search_request.entity_name)

        return SearchResponse(
            source=result["source"],
            query=result["query"],
            hits=result["hits"],
            results=result["results"],
            timestamp=datetime.now().isoformat()
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in OFAC search: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error searching OFAC: {str(e)}"
        )


# Offshore Leaks Search endpoint
@app.post(
    "/api/v1/search/offshore-leaks",
    response_model=SearchResponse,
    tags=["Search"],
    summary="Search ICIJ Offshore Leaks Database",
    description="Search for entities in the ICIJ Offshore Leaks database"
)
async def search_offshore_leaks_endpoint(
    request: Request,
    search_request: EntitySearchRequest,
    api_key: str = Depends(get_api_key)
):
    """
    Search ICIJ Offshore Leaks database for an entity.

    Returns:
    - source: Data source name
    - query: Search query used
    - hits: Number of results found
    - results: Array of entities with attributes:
        - entity_name: Entity name
        - jurisdiction: Jurisdiction
        - linked_to: Linked entities
        - data_from: Data source (e.g., Panama Papers)
    """
    try:
        # Check rate limit
        await check_rate_limit(request, api_key)

        logger.info(f"Offshore Leaks search request for: {search_request.entity_name}")

        # Create scraper instance
        scraper = ICIJOffshoreLeaksScraper(headless=True)

        # Run scraper in executor (limited to 2 pages for API performance)
        entities, challenge = await run_in_executor(
            scraper.scrape_search_results,
            search_request.entity_name,
            2  # Limit to 2 pages for API performance
        )

        # Prepare results
        results = []
        for entity in entities:
            results.append({
                "entity_name": entity.get("entity_name"),
                "entity_url": entity.get("entity_url"),
                "jurisdiction": entity.get("jurisdiction"),
                "linked_to": entity.get("linked_to"),
                "data_from": entity.get("data_from")
            })

        return SearchResponse(
            source="ICIJ Offshore Leaks",
            query=search_request.entity_name,
            hits=len(results),
            results=results,
            timestamp=datetime.now().isoformat(),
            error="Human verification challenge detected" if challenge else None
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in Offshore Leaks search: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error searching Offshore Leaks: {str(e)}"
        )


# World Bank Search endpoint
@app.post(
    "/api/v1/search/world-bank",
    response_model=SearchResponse,
    tags=["Search"],
    summary="Search World Bank Debarred Firms",
    description="Search for firms in the World Bank debarred firms list"
)
async def search_world_bank_endpoint(
    request: Request,
    search_request: EntitySearchRequest,
    api_key: str = Depends(get_api_key)
):
    """
    Search World Bank debarred firms list for a firm.

    Returns:
    - source: Data source name
    - query: Search query used
    - hits: Number of results found
    - results: Array of firms with attributes:
        - firm_name: Firm name
        - address: Firm address
        - country: Country
        - from_date: Ineligibility start date
        - to_date: Ineligibility end date
        - grounds: Grounds for debarment
    """
    try:
        # Check rate limit
        await check_rate_limit(request, api_key)

        logger.info(f"World Bank search request for: {search_request.entity_name}")

        # Create scraper instance
        scraper = WorldBankScraper()

        # Run scraper in executor
        all_firms = await run_in_executor(scraper.scrape)

        # Filter by name
        if all_firms:
            filtered_firms = scraper.filter_by_name(search_request.entity_name, all_firms)
        else:
            filtered_firms = []

        # Prepare results
        results = []
        for firm in filtered_firms:
            results.append({
                "firm_name": firm.get("SUPP_NAME"),
                "address": firm.get("SUPP_ADDR"),
                "country": firm.get("COUNTRY_NAME"),
                "from_date": firm.get("DEBAR_FROM_DATE"),
                "to_date": firm.get("DEBAR_TO_DATE"),
                "grounds": firm.get("DEBAR_REASON")
            })

        return SearchResponse(
            source="World Bank Debarred Firms",
            query=search_request.entity_name,
            hits=len(results),
            results=results,
            timestamp=datetime.now().isoformat()
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in World Bank search: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error searching World Bank: {str(e)}"
        )


# Multi-source search endpoint
@app.post(
    "/api/v1/search/all",
    response_model=MultiSourceSearchResponse,
    tags=["Search"],
    summary="Search All Sources",
    description="Search for an entity across all available data sources simultaneously"
)
async def search_all_sources_endpoint(
    request: Request,
    search_request: EntitySearchRequest,
    api_key: str = Depends(get_api_key)
):
    """
    Search all data sources simultaneously for an entity.

    This endpoint searches:
    - OFAC Sanctions
    - ICIJ Offshore Leaks
    - World Bank Debarred Firms

    Returns aggregated results from all sources.
    This counts as only 1 request for rate limiting purposes.
    """
    try:
        # Check rate limit (counts as 1 request, not 3)
        await check_rate_limit(request, api_key)

        logger.info(f"Multi-source search request for: {search_request.entity_name}")

        # Define async search functions for each source
        async def search_ofac_internal():
            try:
                result = await run_in_executor(search_ofac, search_request.entity_name)
                return SearchResponse(
                    source=result["source"],
                    query=result["query"],
                    hits=result["hits"],
                    results=result["results"],
                    timestamp=datetime.now().isoformat()
                )
            except Exception as e:
                logger.error(f"Error in OFAC search: {str(e)}")
                return SearchResponse(
                    source="OFAC",
                    query=search_request.entity_name,
                    hits=0,
                    results=[],
                    timestamp=datetime.now().isoformat(),
                    error=str(e)
                )

        async def search_offshore_internal():
            try:
                scraper = ICIJOffshoreLeaksScraper(headless=True)
                entities, challenge = await run_in_executor(
                    scraper.scrape_search_results,
                    search_request.entity_name,
                    2  # Limit to 2 pages
                )

                results = []
                for entity in entities:
                    results.append({
                        "entity_name": entity.get("entity_name"),
                        "entity_url": entity.get("entity_url"),
                        "jurisdiction": entity.get("jurisdiction"),
                        "linked_to": entity.get("linked_to"),
                        "data_from": entity.get("data_from")
                    })

                return SearchResponse(
                    source="ICIJ Offshore Leaks",
                    query=search_request.entity_name,
                    hits=len(results),
                    results=results,
                    timestamp=datetime.now().isoformat(),
                    error="Human verification challenge detected" if challenge else None
                )
            except Exception as e:
                logger.error(f"Error in Offshore Leaks search: {str(e)}")
                return SearchResponse(
                    source="ICIJ Offshore Leaks",
                    query=search_request.entity_name,
                    hits=0,
                    results=[],
                    timestamp=datetime.now().isoformat(),
                    error=str(e)
                )

        async def search_worldbank_internal():
            try:
                scraper = WorldBankScraper()
                all_firms = await run_in_executor(scraper.scrape)

                if all_firms:
                    filtered_firms = scraper.filter_by_name(search_request.entity_name, all_firms)
                else:
                    filtered_firms = []

                results = []
                for firm in filtered_firms:
                    results.append({
                        "firm_name": firm.get("SUPP_NAME"),
                        "address": firm.get("SUPP_ADDR"),
                        "country": firm.get("COUNTRY_NAME"),
                        "from_date": firm.get("DEBAR_FROM_DATE"),
                        "to_date": firm.get("DEBAR_TO_DATE"),
                        "grounds": firm.get("DEBAR_REASON")
                    })

                return SearchResponse(
                    source="World Bank Debarred Firms",
                    query=search_request.entity_name,
                    hits=len(results),
                    results=results,
                    timestamp=datetime.now().isoformat()
                )
            except Exception as e:
                logger.error(f"Error in World Bank search: {str(e)}")
                return SearchResponse(
                    source="World Bank Debarred Firms",
                    query=search_request.entity_name,
                    hits=0,
                    results=[],
                    timestamp=datetime.now().isoformat(),
                    error=str(e)
                )

        # Run all searches in parallel
        sources = await asyncio.gather(
            search_ofac_internal(),
            search_offshore_internal(),
            search_worldbank_internal()
        )

        # Calculate total hits
        total_hits = sum(source.hits for source in sources)

        return MultiSourceSearchResponse(
            query=search_request.entity_name,
            total_hits=total_hits,
            sources=sources,
            timestamp=datetime.now().isoformat()
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in multi-source search: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error in multi-source search: {str(e)}"
        )


# Rate limit status endpoint
@app.get(
    "/api/v1/rate-limit",
    tags=["General"],
    summary="Check Rate Limit Status",
    description="Get current rate limit status for your API key"
)
async def get_rate_limit_status(api_key: str = Depends(get_api_key)):
    """Get rate limit information for the current API key"""
    rate_info = rate_limiter.get_rate_limit_info(api_key)

    return {
        "api_key": f"{api_key[:8]}...{api_key[-4:]}",
        "rate_limit": rate_info,
        "timestamp": datetime.now().isoformat()
    }


# Startup event
@app.on_event("startup")
async def startup_event():
    """Run on application startup"""
    logger.info("Starting Financial Risk Entities API")
    print_demo_credentials()
    logger.info("API is ready to accept requests")


# Shutdown event
@app.on_event("shutdown")
async def shutdown_event():
    """Run on application shutdown"""
    logger.info("Shutting down Financial Risk Entities API")


if __name__ == "__main__":
    import uvicorn

    # Run the server
    uvicorn.run(
        "api.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
