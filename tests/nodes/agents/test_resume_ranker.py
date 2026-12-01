from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from auto_job_application.nodes.agents.resume_ranker import ResumeRanker


@pytest.mark.asyncio
async def test_resume_ranker_no_resumes() -> None:
    storage = MagicMock()
    storage.resumes = {}
    storage.load_resumes.return_value = {}

    ranker = ResumeRanker(storage=storage, llm=MagicMock())
    with pytest.raises(ValueError, match="No resumes loaded"):
        await ranker.get_best_resume("Python developer")


@pytest.mark.asyncio
async def test_resume_ranker_single_resume() -> None:
    storage = MagicMock()
    storage.resumes = {"user_data/resumes/resume1.pdf": "Python dev"}

    ranker = ResumeRanker(storage=storage, llm=MagicMock())
    best = await ranker.get_best_resume("Python developer")
    assert Path(best).name == "resume1.pdf"


@pytest.mark.asyncio
async def test_resume_ranker_multiple_resumes() -> None:
    storage = MagicMock()
    storage.resumes = {
        "user_data/resumes/resume1.pdf": "Java dev",
        "user_data/resumes/resume2.pdf": "Python Django AWS",
    }

    mock_response = MagicMock()
    mock_response.output = "1"
    mock_agent = MagicMock()
    mock_agent.run = AsyncMock(return_value=mock_response)

    ranker = ResumeRanker(storage=storage, llm=MagicMock())
    with patch("auto_job_application.nodes.agents.resume_ranker.agent.PydanticAgent", return_value=mock_agent):
        best = await ranker.get_best_resume("Python Django developer")

    assert Path(best).name == "resume2.pdf"


@pytest.mark.asyncio
async def test_resume_ranker_llm_error_fallback() -> None:
    storage = MagicMock()
    storage.resumes = {
        "user_data/resumes/resume1.pdf": "Resume 1",
        "user_data/resumes/resume2.pdf": "Resume 2",
    }

    mock_agent = MagicMock()
    mock_agent.run = AsyncMock(side_effect=RuntimeError("LLM failure"))

    ranker = ResumeRanker(storage=storage, llm=MagicMock())
    with patch("auto_job_application.nodes.agents.resume_ranker.agent.PydanticAgent", return_value=mock_agent):
        best = await ranker.get_best_resume("Python developer")

    assert Path(best).name == "resume1.pdf"
