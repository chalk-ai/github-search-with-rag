from datetime import datetime

import chalk.functions as F
from chalk.features import (
    DataFrame,
    Primary,
    _,
    features,
    has_many,
)


@features
class GithubUserStarredRepo:
    path: Primary[str]
    description: str | None
    homepage: str | None
    stargazers_count: int | None
    language: str | None
    license: str | None
    open_issues_count: int | None
    forks_count: int | None
    url_html: str | None
    url_api: str | None

    username: str


@features(max_staleness="infinity")
class GithubUser:
    login: str
    name: Primary[str]
    id: int
    node_id: str
    bio: str | None
    blog: str
    company: str | None
    created_at: datetime | None
    email: str | None
    events_url: str | None
    followers: int
    following: int
    full_name: str | None
    gists_url: str | None
    gravatar_id: str | None
    hireable: bool | None
    location: str | None
    public_gists: int
    public_repos: int
    received_events_url: str | None
    site_admin: bool | None
    subscriptions_url: str | None
    twitter_username: str | None
    updated_at: datetime | None
    user_view_type: str | None
    url_api: str
    url_avatar: str
    url_html: str
    url_followers: str
    url_following: str
    url_starred: str
    url_organizations: str
    url_repos: str
    type: str

    updated_at_chalk: datetime

    starred_repos: DataFrame[GithubUserStarredRepo] = has_many(
        lambda: GithubUser.name == GithubUserStarredRepo.username,
    )
    starred_most_recent_path: str = F.array_join(
        F.head(
            _.starred_repos[_.path],
            n=1,
        ),
        delimiter="",
    )
    starred_most_recent_url: str | None = (
        "https://github.com/" + _.starred_most_recent_path
    )


@features(max_staleness="28d")
class GithubRepo:
    path: Primary[str]
    full_name: str
    id: int | None
    name: str | None
    html_url: str | None
    description: str | None
    url: str | None
    created_at: datetime | None
    updated_at: datetime | None
    pushed_at: datetime | None
    homepage: str | None
    size: int | None
    stargazers_count: int | None
    watchers_count: int | None
    language: str | None
    has_issues: bool | None
    forks_count: int | None
    archived: bool | None
    open_issues_count: int | None
    license: str | None
    visibility: str | None
    forks: int | None
    open_issues: int | None
    watchers: int | None
    default_branch: str | None

    owner_id: str | None
    owner_login: GithubUser.login
    user: GithubUser

    updated_at_chalk: datetime | None


@features
class GithubEvent:
    id: int
    type: str
    created_at: datetime
    public: bool
    payload_action: str | None

    username: str
    is_chalk_repo: bool = _.username == "chalk-ai"

    repo_id: GithubRepo.id
    repo_name: str
    repo: GithubRepo

    username: GithubUser.name
    user: GithubUser

    repo_path: str


@features
class GithubArchive:
    # pulls archive data from SQL data source
    id: int
    path: Primary[str]
    api_url: str
    stars: int = -1
    is_valid_repo_path: bool = F.regexp_like(
        expr=_.path,
        pattern=r"^[a-zA-Z0-9_-]+\/[a-zA-Z0-9._-]+$",
    )
    url: str | None = F.if_then_else(
        condition=_.is_valid_repo_path,
        if_true="https://github.com/" + _.path,
        if_false=None,
    )
