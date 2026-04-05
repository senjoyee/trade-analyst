"""
Analysis router — handles portfolio upload and triggers the multi-agent analysis pipeline.
"""

import asyncio
import json
import logging
import tempfile
import shutil
from pathlib import Path
from datetime import datetime

from fastapi import APIRouter, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse

from backend.tools.portfolio_parser import parse_excel
from backend.agents.orchestrator import PortfolioOrchestrator
from backend.models.agent_outputs import FullAnalysisResult
from backend.routers.ws import manager as ws_manager

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["analysis"])

# In-memory store for analysis results (for demo; use DB in production)
_analysis_store: dict[str, dict] = {}


async def _progress_callback(progress: dict):
    """Forward progress updates to all connected WebSocket clients."""
    await ws_manager.broadcast(json.dumps({"type": "progress", "data": progress}))


async def _run_analysis_task(task_id: str, file_path: str):
    """Background task that runs the full analysis pipeline."""
    try:
        # Update status
        _analysis_store[task_id]["status"] = "parsing"
        await ws_manager.broadcast(json.dumps({
            "type": "status",
            "data": {"task_id": task_id, "status": "parsing", "message": "Parsing portfolio..."}
        }))

        # Parse portfolio
        portfolio = parse_excel(file_path)
        _analysis_store[task_id]["portfolio"] = portfolio.model_dump()

        await ws_manager.broadcast(json.dumps({
            "type": "status",
            "data": {
                "task_id": task_id,
                "status": "analysing",
                "message": f"Analysing {len(portfolio.holdings)} holdings via Agent-as-Tool pipeline...",
                "portfolio_summary": portfolio.summary(),
            }
        }))

        # Run orchestrator (Agent-as-Tool pattern)
        _analysis_store[task_id]["status"] = "analysing"
        orchestrator = PortfolioOrchestrator(progress_callback=_progress_callback)
        result = await orchestrator.run_full_analysis(portfolio)

        # Store result
        _analysis_store[task_id]["status"] = "complete"
        _analysis_store[task_id]["result"] = result.model_dump()
        _analysis_store[task_id]["completed_at"] = datetime.now().isoformat()

        await ws_manager.broadcast(json.dumps({
            "type": "complete",
            "data": {
                "task_id": task_id,
                "status": "complete",
                "result": result.model_dump(),
            }
        }))

    except Exception as e:
        logger.error(f"Analysis task {task_id} failed: {e}", exc_info=True)
        _analysis_store[task_id]["status"] = "error"
        _analysis_store[task_id]["error"] = str(e)
        await ws_manager.broadcast(json.dumps({
            "type": "error",
            "data": {"task_id": task_id, "error": str(e)}
        }))
    finally:
        # Cleanup temp file
        try:
            Path(file_path).unlink(missing_ok=True)
        except Exception:
            pass


@router.post("/analyse")
async def analyse_portfolio(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
):
    """
    Upload a portfolio Excel/CSV file and start the multi-agent analysis.
    Returns a task_id for tracking progress via WebSocket.
    """
    # Validate file type
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")

    ext = Path(file.filename).suffix.lower()
    if ext not in (".xlsx", ".xls", ".csv"):
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file format: {ext}. Please upload .xlsx, .xls, or .csv"
        )

    # Save to temp file
    try:
        suffix = ext
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            content = await file.read()
            tmp.write(content)
            tmp_path = tmp.name
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save uploaded file: {e}")

    # Create task
    task_id = f"analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{id(file) % 10000}"
    _analysis_store[task_id] = {
        "task_id": task_id,
        "status": "queued",
        "filename": file.filename,
        "created_at": datetime.now().isoformat(),
    }

    # Start analysis in background
    background_tasks.add_task(_run_analysis_task, task_id, tmp_path)

    return JSONResponse({
        "task_id": task_id,
        "status": "queued",
        "message": f"Analysis started for {file.filename}. Connect to WebSocket for live progress.",
    })


@router.get("/analysis/{task_id}")
async def get_analysis_result(task_id: str):
    """Get the result of a completed analysis."""
    if task_id not in _analysis_store:
        raise HTTPException(status_code=404, detail=f"Analysis task {task_id} not found")

    task = _analysis_store[task_id]
    return JSONResponse(task)


@router.get("/analyses")
async def list_analyses():
    """List all analysis tasks."""
    return JSONResponse({
        "analyses": [
            {
                "task_id": t["task_id"],
                "status": t["status"],
                "filename": t.get("filename"),
                "created_at": t.get("created_at"),
                "completed_at": t.get("completed_at"),
            }
            for t in _analysis_store.values()
        ]
    })
