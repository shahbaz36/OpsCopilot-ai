import logging
from fastapi import APIRouter, status, HTTPException

from app.schemas.triage import TriageRequest, TriageResponse
from app.services.triage_services import initiate_triage

router = APIRouter(prefix="/triage")

logger = logging.getLogger("opscopilot.ai.api.triage")


@router.post("", status_code=status.HTTP_200_OK, response_model=TriageResponse)
@router.post("/", status_code=status.HTTP_200_OK, response_model=TriageResponse)
async def process_triage(payload: TriageRequest):
    """Executes the triage graph up to the human_review_interrupt."""
    try:
        return await initiate_triage(payload)
    except Exception as e:
        logger.error(f"Triage execution failed: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Triage execution failed: {str(e)}",
        )
