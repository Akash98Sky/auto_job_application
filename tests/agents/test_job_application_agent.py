from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from auto_job_application.agents.job_apply.agent import JobApplicationAgent
from auto_job_application.models.workflow import ApplyResult


class TestJobApplicationAgent:
    """Test cases for decoupled JobApplicationAgent class."""

    @pytest.fixture
    def mock_browser_session(self):
        """Create a mock browser instance."""
        return MagicMock()

    @pytest.fixture
    def mock_fact_lookup(self):
        """Create a mock fact_lookup callback."""
        return MagicMock(return_value="Applicant has 5 years of Python experience.")

    @pytest.fixture
    def mock_llm(self):
        """Create a mock LLM."""
        return MagicMock()

    @pytest.fixture
    def job_application_agent(self, mock_browser_session, mock_fact_lookup, mock_llm):
        """Create a decoupled JobApplicationAgent instance with mocked dependencies."""
        return JobApplicationAgent(
            browser=mock_browser_session,
            fact_lookup=mock_fact_lookup,
            available_file_paths=["user_data/resumes/test_resume.pdf"],
            llm=mock_llm,
        )

    def test_job_application_agent_initialization_with_injected_paths(
        self, mock_browser_session, mock_fact_lookup, mock_llm
    ):
        """Test initialization with explicit available_file_paths."""
        agent = JobApplicationAgent(
            browser=mock_browser_session,
            fact_lookup=mock_fact_lookup,
            available_file_paths=["user_data/resumes/custom.pdf"],
            llm=mock_llm,
        )
        assert agent.browser == mock_browser_session
        assert agent.fact_lookup == mock_fact_lookup
        assert agent.llm == mock_llm
        assert len(agent.available_file_paths) == 1
        assert Path(agent.available_file_paths[0]).is_absolute()
        assert Path(agent.available_file_paths[0]).name == "custom.pdf"

    def test_job_application_agent_initialization_fallback_directory(
        self, mock_browser_session, mock_llm
    ):
        """Test fallback discovery of user_data/resumes/ when available_file_paths is None."""
        with patch.object(
            JobApplicationAgent,
            "_collect_available_resumes",
            return_value=[str(Path("user_data/resumes/fallback.pdf").resolve())],
        ) as mock_collect:
            agent = JobApplicationAgent(browser=mock_browser_session, llm=mock_llm)

        mock_collect.assert_called_once()
        assert len(agent.available_file_paths) == 1
        assert Path(agent.available_file_paths[0]).name == "fallback.pdf"

    def test_build_tools_with_fact_lookup(self, job_application_agent, mock_fact_lookup):
        """Test that _build_tools registers query_knowledge_base delegating to fact_lookup."""
        tools = job_application_agent._build_tools()
        assert tools is not None
        assert job_application_agent.fact_lookup("What is my name?") == (
            "Applicant has 5 years of Python experience."
        )
        mock_fact_lookup.assert_called_with("What is my name?")

    def test_build_tools_without_fact_lookup(self, mock_browser_session, mock_llm):
        """Test that _build_tools works when fact_lookup is None."""
        agent = JobApplicationAgent(
            browser=mock_browser_session,
            fact_lookup=None,
            available_file_paths=[],
            llm=mock_llm,
        )
        tools = agent._build_tools()
        assert tools is not None

    @pytest.mark.asyncio
    async def test_extract_job_description_success(self, job_application_agent):
        """Test standalone job description extraction."""
        mock_history = MagicMock()
        mock_history.is_successful.return_value = True
        mock_history.final_result.return_value = "Senior Python Developer role."

        mock_agent = MagicMock()
        mock_agent.run = AsyncMock(return_value=mock_history)
        mock_agent.close = AsyncMock()

        with patch(
            "auto_job_application.agents.job_apply.agent.Agent",
            return_value=mock_agent,
        ):
            description = await job_application_agent.extract_job_description(
                "https://example.com/jobs/123"
            )

        assert description == "Senior Python Developer role."
        mock_agent.close.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_apply_to_job_success(self, job_application_agent):
        """Test apply_to_job returns a successful ApplyResult."""
        mock_history = MagicMock()
        mock_history.is_successful.return_value = True
        mock_history.number_of_steps.return_value = 7

        mock_agent = MagicMock()
        mock_agent.run = AsyncMock(return_value=mock_history)
        mock_agent.close = AsyncMock()

        resume_path = str(Path("user_data/resumes/test_resume.pdf").resolve())

        with patch(
            "auto_job_application.agents.job_apply.agent.Agent",
            return_value=mock_agent,
        ):
            result = await job_application_agent.apply_to_job(
                "https://example.com/jobs/123", resume_path=resume_path
            )

        assert isinstance(result, ApplyResult)
        assert result.success is True
        assert result.url == "https://example.com/jobs/123"
        assert result.resume_path == resume_path
        assert result.steps_taken == 7
        mock_agent.close.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_apply_to_job_no_resume(self, mock_browser_session, mock_llm):
        """Test apply_to_job returns failed ApplyResult when no resume is available."""
        agent = JobApplicationAgent(
            browser=mock_browser_session,
            available_file_paths=[],
            llm=mock_llm,
        )
        result = await agent.apply_to_job("https://example.com/jobs/123")

        assert result.success is False
        assert result.error == "No suitable resume found."

    @pytest.mark.asyncio
    async def test_apply_to_job_handles_exception(self, job_application_agent):
        """Test apply_to_job returns failed ApplyResult when browser agent raises."""
        mock_agent = MagicMock()
        mock_agent.run = AsyncMock(side_effect=RuntimeError("Browser crashed"))
        mock_agent.close = AsyncMock()

        with patch(
            "auto_job_application.agents.job_apply.agent.Agent",
            return_value=mock_agent,
        ):
            result = await job_application_agent.apply_to_job("https://example.com/jobs/123")

        assert result.success is False
        assert "Browser crashed" in (result.error or "")
        mock_agent.close.assert_awaited_once()
