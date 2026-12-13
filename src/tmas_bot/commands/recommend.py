"""
Book recommendation command for TMAS Academy.
"""

import json
import re
from pathlib import Path

import discord
from discord import app_commands
from discord.ext import commands

from tmas_bot.constants import BOOKS_URL, FOOTER_TEXT, WEBSITE_URL

MAX_DISPLAY_TOPIC_LENGTH = 100

CATALOG_PATH = Path(__file__).resolve().parents[1] / "data" / "books.json"

REQUIRED_BOOK_FIELDS: tuple[str, ...] = (
    "title",
    "author",
    "pages",
    "problems",
    "description",
)

GENERIC_TITLE_WORDS = {
    "fundamentals",
    "strategies",
    "review",
    "book",
    "principles",
    "guide",
}


def _require_non_empty_str(value: object, context: str) -> str:
    """Validate that a catalog field is a non-empty string."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{context} must be a non-empty string.")
    return value.strip()


def load_book_catalog(
    catalog_path: Path = CATALOG_PATH,
) -> tuple[dict[str, dict[str, str]], dict[str, list[str]]]:
    """Load and validate book metadata and keyword mappings from JSON."""
    if not catalog_path.is_file():
        raise FileNotFoundError(f"Book catalog file not found: {catalog_path}")

    try:
        raw_content = catalog_path.read_text(encoding="utf-8")
    except UnicodeDecodeError as error:
        raise ValueError(
            f"Invalid UTF-8 encoding in book catalog {catalog_path}: {error}"
        ) from error

    try:
        payload = json.loads(raw_content)
    except json.JSONDecodeError as error:
        raise ValueError(
            f"Malformed book catalog JSON in {catalog_path}: {error}"
        ) from error

    if not isinstance(payload, dict):
        raise TypeError("Book catalog JSON root must be an object.")

    raw_books = payload.get("books")
    if not isinstance(raw_books, dict) or not raw_books:
        raise ValueError("Book catalog must contain a non-empty 'books' object.")

    books: dict[str, dict[str, str]] = {}
    book_keywords: dict[str, list[str]] = {}

    for raw_id, entry in raw_books.items():
        book_id = _require_non_empty_str(raw_id, "Book ID")
        if not isinstance(entry, dict):
            raise TypeError(f"Book '{book_id}' entry must be an object.")

        books[book_id] = {
            field: _require_non_empty_str(
                entry.get(field),
                f"Book '{book_id}' field '{field}'",
            )
            for field in REQUIRED_BOOK_FIELDS
        }

        raw_keywords = entry.get("keywords")
        if not isinstance(raw_keywords, list) or not raw_keywords:
            raise ValueError(
                f"Book '{book_id}' must define a non-empty 'keywords' list."
            )

        book_keywords[book_id] = [
            _require_non_empty_str(
                keyword,
                f"Keyword for book '{book_id}'",
            ).lower()
            for keyword in raw_keywords
        ]

    return books, book_keywords


BOOKS, BOOK_KEYWORDS = load_book_catalog()

SUBJECT_CHOICES = [
    app_commands.Choice(name="AMC 10/12", value="amc"),
    app_commands.Choice(name="AP Calculus AB", value="ace-ap-calculus-ab"),
    app_commands.Choice(name="AP Calculus BC", value="ace-ap-calculus-bc"),
    app_commands.Choice(name="AP Physics 1", value="ace-ap-physics-1"),
    app_commands.Choice(name="AP Physics C: Mechanics", value="ace-ap-physics-c"),
    app_commands.Choice(name="AP Chemistry", value="ace-ap-chemistry"),
    app_commands.Choice(name="AP Computer Science Principles", value="ace-ap-csp"),
    app_commands.Choice(name="AP Statistics", value="ace-ap-statistics"),
    app_commands.Choice(name="AP Biology", value="ace-ap-biology"),
    app_commands.Choice(name="AP Psychology", value="ace-ap-psychology"),
    app_commands.Choice(name="AP Human Geography", value="ace-ap-human-geography"),
    app_commands.Choice(
        name="Multivariable Calculus",
        value="ace-multivariable-calculus",
    ),
    app_commands.Choice(
        name="Differential Equations and Linear Algebra",
        value="ace-differential-equations-and-linear-algebra",
    ),
]


def _matches_term(term: str, text: str) -> bool:
    """Return True when term matches as a whole-word/phrase boundary inside text."""
    return re.search(rf"(?<!\w){re.escape(term)}(?!\w)", text) is not None


def find_recommendations(
    topic: str,
    subject: str | None = None,
    *,
    books: dict[str, dict[str, str]] | None = None,
    book_keywords: dict[str, list[str]] | None = None,
) -> list[dict[str, str]]:
    """Find books matching a student's topic and optional subject."""
    cleaned_topic = topic.strip()
    if not cleaned_topic:
        return []

    active_books = BOOKS if books is None else books
    active_keywords = BOOK_KEYWORDS if book_keywords is None else book_keywords

    normalized_topic = " ".join(cleaned_topic.lower().split())
    matches = []

    for index, (book_id, keywords) in enumerate(active_keywords.items()):
        if subject == "amc" and not book_id.startswith(("amc-10-12", "ace-amc")):
            continue

        if subject and subject != "amc" and book_id != subject:
            continue

        if book_id not in active_books:
            continue

        title_words = [
            word
            for word in re.findall(r"[a-z0-9]+", active_books[book_id]["title"].lower())
            if len(word) > 3 and word not in GENERIC_TITLE_WORDS
        ]

        search_terms = dict.fromkeys([*keywords, *title_words])
        score = sum(
            1 for term in search_terms if _matches_term(term, normalized_topic)
        )

        if score > 0:
            matches.append((score, index, book_id))

    matches.sort(key=lambda item: (-item[0], item[1]))
    return [active_books[book_id] for _, _, book_id in matches]


class Recommend(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(
        name="recommend",
        description="Find TMAS books related to a course or topic.",
    )
    @app_commands.describe(
        topic="What topic are you studying or struggling with?",
        subject="Optional: narrow your search to a specific course.",
    )
    @app_commands.choices(subject=SUBJECT_CHOICES)
    async def recommend(
        self,
        interaction: discord.Interaction,
        topic: str,
        subject: app_commands.Choice[str] | None = None,
    ):
        cleaned_topic = topic.strip()
        if not cleaned_topic:
            await interaction.response.send_message(
                "Please provide a topic or keyword to search for.",
                ephemeral=True,
            )
            return

        subject_value = subject.value if subject else None
        recommendations = find_recommendations(cleaned_topic, subject_value)

        if not recommendations:
            await interaction.response.send_message(
                (
                    "I couldn't find a matching book for that topic. "
                    "Try a different keyword or select a course to narrow "
                    "your search. You can also browse the "
                    f"[TMAS Academy website]({WEBSITE_URL})."
                ),
                ephemeral=True,
            )
            return

        display_topic = (
            f"{cleaned_topic[: MAX_DISPLAY_TOPIC_LENGTH - 3]}..."
            if len(cleaned_topic) > MAX_DISPLAY_TOPIC_LENGTH
            else cleaned_topic
        )

        embed = discord.Embed(
            title="📚 Your TMAS Book Recommendations",
            description=(
                f"Here are TMAS resources related to **{display_topic}**."
            ),
            color=discord.Color.blue(),
            url=BOOKS_URL,
        )

        for resource in recommendations[:5]:
            embed.add_field(
                name=f"📖 {resource['title']}",
                value=(
                    f"**Author(s):** {resource['author']}\n"
                    f"**Pages:** {resource['pages']}\n"
                    f"**Practice Problems:** {resource['problems']}\n"
                    f"{resource['description']}"
                ),
                inline=False,
            )

        embed.add_field(
            name="🌐 Explore TMAS Books",
            value=f"[Browse all our books!]({BOOKS_URL})",
            inline=False,
        )

        embed.set_footer(text=FOOTER_TEXT)

        await interaction.response.send_message(embed=embed)


async def setup(bot: commands.Bot):
    await bot.add_cog(Recommend(bot))
