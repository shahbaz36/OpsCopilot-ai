import logging
from fastapi import APIRouter, status, HTTPException

from app.schemas.triage import (
    TriageRequest,
    TriageResponse,
    TriageResumeRequest,
    TriageResumeResponse,
)
from app.services.triage_services import (
    WorkflowNotPausedError,
    WorkflowThreadNotFoundError,
    WorkspaceMismatchError,
    initiate_triage,
    resume_triage,
)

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


@router.post(
    "/resume", status_code=status.HTTP_200_OK, response_model=TriageResumeResponse
)
async def resume_triage_route(payload: TriageResumeRequest):
    """Resumes the paused triage graph with the human decision."""
    try:
        return await resume_triage(payload)
    except WorkflowThreadNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except WorkspaceMismatchError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
    except WorkflowNotPausedError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))
    except Exception as e:
        logger.error(f"Triage resume failed: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Triage resume failed: {str(e)}",
        )
