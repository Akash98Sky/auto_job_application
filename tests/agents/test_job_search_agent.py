from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from auto_job_application.agents.job_search.agent import JobSearchAgent
from auto_job_application.models.llm_responses import JobFitAnalysis
from auto_job_application.models.workflow import JobFitResult, JobPosting


class TestJobSearchAgent:
    """Test cases for JobSearchAgent class."""

    @pytest.fixture
    def mock_browser_session(self):
        """Create a mock browser session."""
        return MagicMock()

    @pytest.fixture
    def mock_llm(self):
        """Create a mock LLM."""
        return MagicMock()

    @pytest.fixture
    def job_search_agent(self, mock_browser_session, mock_llm):
        """Create a decoupled JobSearchAgent instance with mocked dependencies."""
        return JobSearchAgent(browser=mock_browser_session, llm=mock_llm)

    def test_job_search_agent_initialization(self, mock_browser_session, mock_llm):
        """Test that JobSearchAgent initializes without KnowledgeBaseAgent."""
        agent = JobSearchAgent(browser=mock_browser_session, llm=mock_llm)
        assert agent is not None
        assert agent.browser == mock_browser_session
        assert agent.llm == mock_llm

    @pytest.mark.asyncio
    async def test_analyze_job_fit_good_fit(self, job_search_agent):
        """Test job fit analysis when the job is a good fit."""
        mock_response = MagicMock()
        mock_response.output = JobFitAnalysis(is_fit=True, reasoning="Skills match well.")
        mock_fit_agent = MagicMock()
        mock_fit_agent.run = AsyncMock(return_value=mock_response)

        with patch(
            "auto_job_application.agents.job_search.agent.PydanticAgent",
            return_value=mock_fit_agent,
        ):
            result = await job_search_agent.analyze_job_fit(
                "Looking for Python developer with Django experience.",
                profile_summary="5 years Python and Django.",
            )

        assert result.is_fit is True
        assert "Skills match" in result.reasoning

    @pytest.mark.asyncio
    async def test_analyze_job_fit_bad_fit(self, job_search_agent):
        """Test job fit analysis when the job is not a good fit."""
        mock_response = MagicMock()
        mock_response.output = JobFitAnalysis(is_fit=False, reasoning="Required skills do not match.")
        mock_fit_agent = MagicMock()
        mock_fit_agent.run = AsyncMock(return_value=mock_response)

        with patch(
            "auto_job_application.agents.job_search.agent.PydanticAgent",
            return_value=mock_fit_agent,
        ):
            result = await job_search_agent.analyze_job_fit(
                "Looking for senior Java architect with 10 years experience.",
                profile_summary="Python developer.",
            )

        assert result.is_fit is False
        assert "do not match" in result.reasoning

    @pytest.mark.asyncio
    async def test_analyze_job_fit_error_handling(self, job_search_agent):
        """Test that job fit analysis handles errors gracefully."""
        mock_fit_agent = MagicMock()
        mock_fit_agent.run = AsyncMock(side_effect=Exception("LLM error"))

        with patch(
            "auto_job_application.agents.job_search.agent.PydanticAgent",
            return_value=mock_fit_agent,
        ):
            result = await job_search_agent.analyze_job_fit("Some job description.")

        assert result.is_fit is True
        assert "analysis error" in result.reasoning

    @pytest.mark.asyncio
    async def test_run_job_search_success(self, job_search_agent):
        """Test job search returns URLs successfully."""
        mock_history = MagicMock()
        mock_history.is_successful.return_value = True
        mock_history.final_result.return_value = "https://linkedin.com/jobs/1, https://indeed.com/jobs/2"

        with patch("auto_job_application.agents.job_search.agent.Agent") as mock_agent_class:
            mock_agent = MagicMock()
            mock_agent.run = AsyncMock(return_value=mock_history)
            mock_agent_class.return_value = mock_agent

            urls = await job_search_agent.run_job_search("Python developer", limit=5)

        assert urls == ["https://linkedin.com/jobs/1", "https://indeed.com/jobs/2"]

    @pytest.mark.asyncio
    async def test_search_jobs_returns_postings(self, job_search_agent):
        """Test search_jobs returns typed JobPosting models."""
        with patch.object(
            job_search_agent,
            "run_job_search",
            AsyncMock(return_value=["https://linkedin.com/jobs/1"]),
        ):
            postings = await job_search_agent.search_jobs("Python developer", limit=5)

        assert len(postings) == 1
        assert isinstance(postings[0], JobPosting)
        assert postings[0].url == "https://linkedin.com/jobs/1"

    @pytest.mark.asyncio
    async def test_run_job_search_no_results(self, job_search_agent):
        """Test job search when no results are found."""
        mock_history = MagicMock()
        mock_history.is_successful.return_value = True
        mock_history.final_result.return_value = ""

        with patch("auto_job_application.agents.job_search.agent.Agent") as mock_agent_class:
            mock_agent = MagicMock()
            mock_agent.run = AsyncMock(return_value=mock_history)
            mock_agent_class.return_value = mock_agent

            urls = await job_search_agent.run_job_search("Nonexistent job title", limit=5)

        assert urls == []

    @pytest.mark.asyncio
    async def test_run_job_search_failed_search(self, job_search_agent):
        """Test job search when the search fails."""
        mock_history = MagicMock()
        mock_history.is_successful.return_value = False

        with patch("auto_job_application.agents.job_search.agent.Agent") as mock_agent_class:
            mock_agent = MagicMock()
            mock_agent.run = AsyncMock(return_value=mock_history)
            mock_agent_class.return_value = mock_agent

            urls = await job_search_agent.run_job_search("Python developer", limit=5)

        assert urls == []

    @pytest.mark.asyncio
    async def test_search_and_filter_jobs(self, job_search_agent):
        """Test combined search and filter functionality returns JobFitResult models."""
        mock_history = MagicMock()
        mock_history.is_successful.return_value = True
        mock_history.final_result.return_value = "https://linkedin.com/jobs/1, https://indeed.com/jobs/2"

        async def mock_analyze_fit(job_desc: str, profile_summary: str = "") -> JobFitAnalysis:
            if "indeed" in job_desc:
                return JobFitAnalysis(is_fit=False, reasoning="Not a match")
            return JobFitAnalysis(is_fit=True, reasoning="Good match")

        with patch("auto_job_application.agents.job_search.agent.Agent") as mock_agent_class:
            mock_agent = MagicMock()
            mock_agent.run = AsyncMock(return_value=mock_history)
            mock_agent_class.return_value = mock_agent

            with patch.object(job_search_agent, "analyze_job_fit", side_effect=mock_analyze_fit):
                results = await job_search_agent.search_and_filter_jobs(
                    "Python developer", profile_summary="Python dev", limit=5
                )

        assert len(results) == 1
        assert isinstance(results[0], JobFitResult)
        assert results[0].job.url == "https://linkedin.com/jobs/1"
        assert results[0].is_fit is True
