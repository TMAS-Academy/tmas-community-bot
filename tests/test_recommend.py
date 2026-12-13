import json
import tempfile
import unittest
from pathlib import Path

from tmas_bot.commands.recommend import (
    BOOK_KEYWORDS,
    BOOKS,
    CATALOG_PATH,
    REQUIRED_BOOK_FIELDS,
    SUBJECT_CHOICES,
    find_recommendations,
    load_book_catalog,
)


def _write_temp_catalog(directory: str, content: str) -> Path:
    path = Path(directory) / "books.json"
    path.write_text(content, encoding="utf-8")
    return path


class RecommendTests(unittest.TestCase):
    def test_singular_and_abbreviated_topics(self) -> None:
        expected = [
            ("derivative", BOOKS["ace-ap-calculus-ab"]["title"]),
            ("calc bc", BOOKS["ace-ap-calculus-bc"]["title"]),
            ("chem", BOOKS["ace-ap-chemistry"]["title"]),
            ("bio", BOOKS["ace-ap-biology"]["title"]),
            ("stats", BOOKS["ace-ap-statistics"]["title"]),
            (
                "matrix",
                BOOKS["ace-differential-equations-and-linear-algebra"]["title"],
            ),
            ("amc 10", BOOKS["amc-10-12-key"]["title"]),
            (
                "diff eq",
                BOOKS["ace-differential-equations-and-linear-algebra"]["title"],
            ),
        ]

        for topic, expected_title in expected:
            with self.subTest(topic=topic):
                results = find_recommendations(topic)
                titles = [book["title"] for book in results]
                self.assertIn(expected_title, titles)

        bc_results = find_recommendations("calc bc")
        self.assertEqual(bc_results[0]["title"], BOOKS["ace-ap-calculus-bc"]["title"])

    def test_subject_filter_narrows_results(self) -> None:
        amc_results = find_recommendations("amc 10", subject="amc")
        self.assertEqual(
            [book["title"] for book in amc_results],
            [
                BOOKS["amc-10-12-key"]["title"],
                BOOKS["ace-amc-10-12"]["title"],
            ],
        )

        physics_c_results = find_recommendations(
            "kinematics",
            subject="ace-ap-physics-c",
        )
        self.assertEqual(
            [book["title"] for book in physics_c_results],
            [BOOKS["ace-ap-physics-c"]["title"]],
        )

    def test_false_positive_prevention(self) -> None:
        binary_codes = find_recommendations("binary codes")
        self.assertEqual(
            [book["title"] for book in binary_codes],
            [BOOKS["ace-ap-csp"]["title"]],
        )

        self.assertEqual(find_recommendations("modes"), [])
        self.assertEqual(find_recommendations("biography"), [])

        chem_review = find_recommendations("chemistry review")
        self.assertEqual(
            [book["title"] for book in chem_review],
            [BOOKS["ace-ap-chemistry"]["title"]],
        )

    def test_unknown_and_blank_topics(self) -> None:
        self.assertEqual(find_recommendations("underwater basket weaving"), [])
        self.assertEqual(find_recommendations("   "), [])

    def test_tie_breaking_preserves_catalog_order(self) -> None:
        tied_results = find_recommendations("amc")
        self.assertEqual(
            [book["title"] for book in tied_results],
            [
                BOOKS["amc-10-12-key"]["title"],
                BOOKS["ace-amc-10-12"]["title"],
            ],
        )


class BookCatalogLoaderTests(unittest.TestCase):
    def test_default_catalog_integrity_and_subject_choices(self) -> None:
        books, keywords = load_book_catalog(CATALOG_PATH)
        self.assertEqual(books, BOOKS)
        self.assertEqual(keywords, BOOK_KEYWORDS)
        self.assertEqual(set(books), set(keywords))
        self.assertEqual(len(books), 14)

        for book_id, book in books.items():
            with self.subTest(book_id=book_id):
                self.assertEqual(set(book), set(REQUIRED_BOOK_FIELDS))
                self.assertTrue(all(book[field] for field in REQUIRED_BOOK_FIELDS))
                self.assertTrue(keywords[book_id])

        choice_values = {choice.value for choice in SUBJECT_CHOICES}
        expected_non_amc = {
            book_id
            for book_id in books
            if not book_id.startswith(("amc-10-12", "ace-amc"))
        }
        self.assertIn("amc", choice_values)
        self.assertTrue(
            any(book_id.startswith(("amc-10-12", "ace-amc")) for book_id in books)
        )
        self.assertEqual(choice_values - {"amc"}, expected_non_amc)

    def test_load_custom_valid_catalog_and_recommend(self) -> None:
        payload = {
            "books": {
                "sample-calc": {
                    "title": "Sample Calculus Guide",
                    "author": "Jane Doe",
                    "pages": "100+",
                    "problems": "50+",
                    "description": "Introductory calculus guide.",
                    "keywords": ["  Limits ", "Derivatives"],
                },
                "sample-bio": {
                    "title": "Sample Biology Guide",
                    "author": "John Doe",
                    "pages": "120+",
                    "problems": "60+",
                    "description": "Cell biology review.",
                    "keywords": ["cells", "dna"],
                },
            }
        }

        with tempfile.TemporaryDirectory() as tmp_dir:
            path = _write_temp_catalog(tmp_dir, json.dumps(payload))
            books, keywords = load_book_catalog(path)

        self.assertEqual(list(books), ["sample-calc", "sample-bio"])
        self.assertEqual(keywords["sample-calc"], ["limits", "derivatives"])
        results = find_recommendations(
            "limits",
            books=books,
            book_keywords=keywords,
        )
        self.assertEqual([book["title"] for book in results], ["Sample Calculus Guide"])

    def test_missing_catalog_raises_file_not_found(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            missing_path = Path(tmp_dir) / "does_not_exist.json"
            with self.assertRaises(FileNotFoundError) as context:
                load_book_catalog(missing_path)

        self.assertIn("does_not_exist.json", str(context.exception))

    def test_directory_path_raises_file_not_found(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            dir_path = Path(tmp_dir)
            with self.assertRaises(FileNotFoundError) as context:
                load_book_catalog(dir_path)

        self.assertIn(tmp_dir, str(context.exception))

    def test_invalid_utf8_bytes_raises_value_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            bad_path = Path(tmp_dir) / "books.json"
            bad_path.write_bytes(b"\xff\xfe\x00\x00")
            with self.assertRaises(ValueError) as context:
                load_book_catalog(bad_path)

        self.assertIn("books.json", str(context.exception))
        self.assertIn("UTF-8", str(context.exception))

    def test_malformed_json_raises_value_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            bad_path = _write_temp_catalog(tmp_dir, '{"books": {')
            with self.assertRaises(ValueError) as context:
                load_book_catalog(bad_path)

        self.assertIn("Malformed book catalog JSON", str(context.exception))

    def test_invalid_catalog_schema_raises_value_error(self) -> None:
        valid_entry = {
            "title": "Valid Title",
            "author": "Author",
            "pages": "50+",
            "problems": "20+",
            "description": "Valid description.",
            "keywords": ["math"],
        }
        without_title = {
            k: v for k, v in valid_entry.items() if k != "title"
        }
        without_keywords = {
            k: v for k, v in valid_entry.items() if k != "keywords"
        }
        invalid_payloads: list[tuple[str, object, type[Exception]]] = [
            ("non_dict_root", [], TypeError),
            ("missing_books_key", {"other": {}}, ValueError),
            ("books_not_dict", {"books": []}, ValueError),
            ("blank_book_id", {"books": {"   ": valid_entry}}, ValueError),
            (
                "entry_not_dict",
                {"books": {"id-1": ["not", "a", "dict"]}},
                TypeError,
            ),
            ("missing_title", {"books": {"id-1": without_title}}, ValueError),
            (
                "non_string_pages",
                {"books": {"id-1": {**valid_entry, "pages": 250}}},
                ValueError,
            ),
            (
                "blank_description",
                {"books": {"id-1": {**valid_entry, "description": "   "}}},
                ValueError,
            ),
            ("missing_keywords", {"books": {"id-1": without_keywords}}, ValueError),
            (
                "empty_keywords",
                {"books": {"id-1": {**valid_entry, "keywords": []}}},
                ValueError,
            ),
            (
                "non_string_keyword",
                {"books": {"id-1": {**valid_entry, "keywords": ["math", 123]}}},
                ValueError,
            ),
            (
                "blank_keyword",
                {"books": {"id-1": {**valid_entry, "keywords": ["   "]}}},
                ValueError,
            ),
        ]
        with tempfile.TemporaryDirectory() as tmp_dir:
            for case_name, payload, expected_exception in invalid_payloads:
                with self.subTest(case=case_name):
                    path = _write_temp_catalog(tmp_dir, json.dumps(payload))
                    with self.assertRaises(expected_exception):
                        load_book_catalog(path)

    def test_empty_catalog_data_handling(self) -> None:
        empty_cases = [
            ("empty_file", ""),
            ("empty_object", "{}"),
            ("empty_books_mapping", '{"books": {}}'),
        ]

        with tempfile.TemporaryDirectory() as tmp_dir:
            for case_name, raw_content in empty_cases:
                with self.subTest(case=case_name):
                    path = _write_temp_catalog(tmp_dir, raw_content)
                    with self.assertRaises(ValueError):
                        load_book_catalog(path)

        self.assertEqual(
            find_recommendations("calculus", books={}, book_keywords={}),
            [],
        )

    def test_mismatched_custom_dicts_skips_missing_books(self) -> None:
        custom_books = {
            "present-book": {
                "title": "Present Math Book",
                "author": "Author",
                "pages": "100+",
                "problems": "50+",
                "description": "Present book.",
            }
        }
        custom_keywords = {
            "missing-book": ["math"],
            "present-book": ["math"],
        }

        results = find_recommendations(
            "math",
            books=custom_books,
            book_keywords=custom_keywords,
        )
        self.assertEqual([book["title"] for book in results], ["Present Math Book"])
        self.assertEqual(
            find_recommendations(
                "math",
                books={},
                book_keywords={"missing-book": ["math"]},
            ),
            [],
        )


if __name__ == "__main__":
    unittest.main()
