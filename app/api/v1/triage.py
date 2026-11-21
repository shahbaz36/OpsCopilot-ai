import logging
from fastapi import APIRouter, status, HTTPException

router = APIRouter(prefix="/triage")

logger = logging.getLogger("opscopilot.ai.api.triage")

@router.post("/", status_code=status.HTTP_200_OK)
async def createTicket():
    try:
        logger.info("Triage graph initiated")

    except Exception as e:
        logger.error(f"Triage execution failed: {str(e)}", exc_info=True)
        raise HTTPException(
            detail=f"Triage execution failed: {str(e)}",
            status_code=staus.HTTP_500_INTERNAL_SERVER_ERROR,
        )
