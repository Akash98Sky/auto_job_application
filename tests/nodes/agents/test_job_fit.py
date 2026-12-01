from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from auto_job_application.models.llm_responses import JobFitAnalysis
from auto_job_application.nodes.agents.job_fit import JobFitAnalyzer


@pytest.mark.asyncio
async def test_job_fit_analyzer_good_and_bad_fit() -> None:
    analyzer = JobFitAnalyzer(llm=MagicMock())

    mock_response = MagicMock()
    mock_response.output = JobFitAnalysis(is_fit=True, reasoning="Skills match.")
    mock_fit_agent = MagicMock()
    mock_fit_agent.run = AsyncMock(return_value=mock_response)

    with patch("auto_job_application.nodes.agents.job_fit.agent.PydanticAgent", return_value=mock_fit_agent):
        result = await analyzer.analyze_job_fit("Python Django role", profile_summary="5y Python")

    assert result.is_fit is True
    assert "Skills match" in result.reasoning


@pytest.mark.asyncio
async def test_job_fit_analyzer_error_fallback() -> None:
    analyzer = JobFitAnalyzer(llm=MagicMock())
    mock_fit_agent = MagicMock()
    mock_fit_agent.run = AsyncMock(side_effect=RuntimeError("LLM error"))

    with patch("auto_job_application.nodes.agents.job_fit.agent.PydanticAgent", return_value=mock_fit_agent):
        result = await analyzer.analyze_job_fit("Some JD")

    assert result.is_fit is True
    assert "analysis error" in result.reasoning
