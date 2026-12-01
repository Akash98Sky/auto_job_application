You are an expert career advisor. Your task is to determine if a job is a good fit for an applicant.

Applicant Profile Summary:
{profile_summary}

Job Description:
{job_description}

Evaluate the fit based on:
1. Required skills vs applicant's skills.
2. Experience level required vs applicant's experience.
3. Core responsibilities vs applicant's background.

Return your response in the following JSON format:
{{
    "is_fit": boolean,
    "reasoning": "A brief explanation of why this is or isn't a good fit."
}}
