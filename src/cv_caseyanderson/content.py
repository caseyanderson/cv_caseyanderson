import json
from pathlib import Path
from typing import cast

from jsonschema import Draft202012Validator, FormatChecker
from jsonschema.protocols import Validator
from referencing import Registry, Resource
from referencing.jsonschema import Schema

type JsonValue = (
    str | int | float | bool | None | list[JsonValue] | dict[str, JsonValue]
)

SECTION_SCHEMAS = [
    ("education", "education.schema.json", "Education", "CV must contain an Education section"),
    (
        "professional-experience",
        "professional-experience.schema.json",
        "Professional Experience",
        "CV must contain a Professional Experience section",
    ),
    ("teaching", "teaching.schema.json", "Teaching", "CV must contain a Teaching section"),
    (
        "guest-lectures-artist-talks",
        "guest-lectures-artist-talks.schema.json",
        "Guest Lectures & Artist Talks",
        "CV must contain a Guest Lectures & Artist Talks section",
    ),
    (
        "selected-awards-distinctions-events",
        "awards-events.schema.json",
        "Selected Awards, Distinctions, and Events",
        "CV must contain a Selected Awards, Distinctions, and Events section",
    ),
    ("conferences", "conferences.schema.json", "Conferences", "CV must contain a Conferences section"),
    ("publications", "publications.schema.json", "Publications", "CV must contain a Publications section"),
    (
        "selected-discography",
        "selected-discography.schema.json",
        "Selected Discography",
        "CV must contain a Selected Discography section",
    ),
    (
        "selected-projects-production",
        "design-production.schema.json",
        "Selected Design & Production",
        "CV must contain a Selected Design & Production section",
    ),
    ("technology", "technology.schema.json", "Technology", "CV must contain a Technology section"),
]





def _validate_section_schema(
    section: dict[str, object],
    schema_filename: str,
    section_name: str,
    registry: Registry[Schema],
) -> None:
    if not isinstance(section.get("entries"), list):
        raise TypeError(f"{section_name} entries must be a list")
    schema_directory = Path(__file__).parent / "schemas"
    schema = cast(
        dict[str, object],
        json.loads((schema_directory / schema_filename).read_text(encoding="utf-8")),
    )
    validator = cast(
        Validator,
        Draft202012Validator(
            schema,
            format_checker=FormatChecker(),
            registry=registry,
        ),
    )
    instance = cast(dict[str, JsonValue], section)
    error = next(validator.iter_errors(instance), None)

    if error is not None:
        error_path = ".".join(str(component) for component in error.absolute_path)
        raise ValueError(
            f"Invalid {section_name} at {error_path or 'section'}: {error.message}"
        )





def _validate_cv(cv: dict[str, object]) -> None:
    sections_value = cv.get("sections")

    if not isinstance(sections_value, list):
        raise TypeError("CV sections must be a list")

    sections = cast(list[object], sections_value)

    schema_directory = Path(__file__).parent / "schemas"
    registry = Registry[Schema]()
    for shared_filename in (
        "date-component.schema.json",
        "interval.schema.json",
        "dates.schema.json",
        "single-date.schema.json",
    ):
        shared_schema = cast(
            dict[str, object],
            json.loads((schema_directory / shared_filename).read_text(encoding="utf-8")),
        )
        registry = registry.with_resource(
            cast(str, shared_schema["$id"]),
            Resource.from_contents(shared_schema),
        )

    sections_by_id: dict[str, dict[str, object]] = {}
    for section_value in sections:
        if not isinstance(section_value, dict):
            raise TypeError("Each CV section must be an object")
        section = cast(dict[str, object], section_value)
        section_id = section.get("id")
        if not isinstance(section_id, str):
            raise ValueError(f"Unknown CV section ID: {section_id!r}")  # noqa: TRY004
        found = None
        for sid, schema_file, display_name, missing_message in SECTION_SCHEMAS:
            if sid == section_id:
                found = (sid, schema_file, display_name, missing_message)
                break
        if found is None:
            raise ValueError(f"Unknown CV section ID: {section_id!r}")
        sid, schema_file, display_name, missing_message = found
        if sid in sections_by_id:
            raise ValueError(f"CV must contain only one {display_name} section")
        sections_by_id[sid] = section

    for sid, schema_file, display_name, missing_message in SECTION_SCHEMAS:
        if sid not in sections_by_id:
            raise ValueError(missing_message)

    for sid, schema_file, display_name, missing_message in SECTION_SCHEMAS:
        _validate_section_schema(sections_by_id[sid], schema_file, display_name, registry)


def load_cv(path: Path) -> dict[str, object]:
    raw_data = cast(
        object,
        json.loads(path.read_text(encoding="utf-8")),
    )

    if not isinstance(raw_data, dict):
        raise TypeError("CV data must be a JSON object")

    cv = cast(
        dict[str, object],
        raw_data,
    )

    _validate_cv(cv)

    return cv
