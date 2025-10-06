# trunk-ignore-all(ruff/N812)
import chalk.functions as F
import chalk.prompts as P
from chalk.features import (
    DataFrame,
    Primary,
    Vector,
    _,
    embed,
    features,
    has_one,
)
from pydantic import BaseModel, Field

from src.models_core_github import (
    GithubArchive,
    GithubRepo,
    GithubUser,
)
from src.prompts import SYSTEM_PROMPT, USER_PROMPT

CEREBRAS_MODEL: str = "llama3.1-8b"
CEREBRAS_BASE_URL: str = "https://api.cerebras.ai/v1"
GROQ_MODEL: str = "llama3-8b-8192"
GROQ_BASE_URL: str = "https://api.groq.com/openai/v1"


@features
class GithubRepoDocVDB:
    # from vector database
    path: Primary[str]
    query: "GithubSearch.query" = ""
    url: str
    distance: float | None
    ai_summary: str
    query_type: str = "VECTOR"


@features
class GithubProject:
    # on demand class that can pull data from linked feature classes
    path: Primary[str]
    project_is_valid_repo_path: bool = F.regexp_like(
        expr=_.path,
        pattern=r"^[a-zA-Z0-9_-]+\/[a-zA-Z0-9._-]+$",
    )
    project_url: str | None = F.if_then_else(
        condition=_.project_is_valid_repo_path,
        if_true="https://github.com/" + _.path,
        if_false=None,
    )

    username: GithubUser.name = F.split_part(
        expr=_.path,
        delimiter="/",
        index=0,
    )

    user: GithubUser | None = has_one(
        lambda: GithubProject.username == GithubUser.name,
    )

    repo: GithubRepo = has_one(
        lambda: GithubProject.path == GithubRepo.path,
    )
    repo_language: str | None = F.coalesce(
        _.repo.language,
        "MISSING",
    )

    archive: GithubArchive | None = has_one(
        lambda: GithubProject.path == GithubArchive.path,
    )
    vdb: GithubRepoDocVDB | None = has_one(
        lambda: GithubProject.path == GithubRepoDocVDB.path,
    )


class StructuredOutput(BaseModel):
    repo_url: str = Field(
        description="The URL of the best matching GitHub repository",
    )
    confidence: float = Field(
        description="The confidence threshold for the generated summary, between 0 and 1",
    )
    summary: str = Field(
        description="What this repo does and why it was selected",
    )


@features
class GithubSearch:
    query: Primary[str]
    limit: int = 10
    vector: Vector[768] = embed(
        input=lambda: GithubSearch.query,
        provider="vertexai",  # openai
        model="text-embedding-005",  # text-embedding-3-small
    )

    results: DataFrame[GithubRepoDocVDB]
    urls_in_list: list[str] = F.array_agg(
        expr=_.results[_.url],
    )
    urls_in: str = F.array_join(
        arr=_.urls_in_list,
        delimiter="\n\n====\n\n",
    )

    individual_descriptions: list[str] = F.array_agg(
        expr=_.results[_.ai_summary],
    )
    descriptions: str = F.array_join(
        arr=_.individual_descriptions,
        delimiter="\n\n====\n\n",
    )

    distances_in_list: list[float] = F.array_agg(
        expr=_.results[_.distance,],
    )

    # https://chalk.ai/projects/dmo5dhaj3yqu/environments/dvxenv/prompts
    # Can also edit prompts from the dashboard
    # completion_gui: P.PromptResponse = P.run_prompt("repo_summary")
    completion: P.PromptResponse = P.completion(
        api_key="",  # TODO - insert own API key
        model_provider="openai",
        model=CEREBRAS_MODEL,
        base_url=CEREBRAS_BASE_URL,
        max_tokens=8192,
        temperature=0.1,
        top_p=0.1,
        messages=[
            P.message(
                role="system",
                content=SYSTEM_PROMPT,
            ),
            P.message(
                role="user",
                content=F.jinja(USER_PROMPT),
            ),
        ],
        output_structure=StructuredOutput,
    )

    c_url: str = F.json_value(
        _.completion.response,
        "$.repo_url",
    )
    c_confidence: float = F.json_value(
        _.completion.response,
        "$.confidence",
    )
    c_summary: str = F.json_value(
        _.completion.response,
        "$.summary",
    )
