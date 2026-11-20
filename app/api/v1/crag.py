import logging
from fastapi import APIRouter, status, HTTPException
from app.services.crag_services import run_crag_pipeline
from app.schemas.readPolicy import ReadRequest, ReadResponse

router = APIRouter(prefix="/chat/crag")

logger = logging.getLogger("opscopilot.ai.api.crag")

@router.post(
    "/query",
    response_model=ReadResponse,
    status_code=status.HTTP_200_OK,
    summary="Reads organization policy and generate answer along with citations",
)

async def read_policy(payload: ReadRequest):
    try:
        return await run_crag_pipeline(payload)
    except Exception as e:
        logger.error(f"CRAG execution failed: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"CRAG pipeline failed: {str(e)}",
        )
