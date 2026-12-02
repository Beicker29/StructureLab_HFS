
from ..errors import AmbiguousSectionError
from .identity import section_identity
from .models import Section


class SectionRepository:
    """Own snapshots of all records; only unique identities can be selected.

    load is additive, including repeated loads. No first/last/identical-record
    winner is inferred.
    """

    def __init__(self) -> None:
        self._sections: dict[str, list[Section]] = {}

    def load(self, sections: list[Section]):
        # Validate the entire batch before changing the index. Deep snapshots
        # prevent caller mutation from changing an identity or its evidence.
        batch = []
        for section in sections:
            record = Section.model_validate(section).model_copy(deep=True)
            batch.append((section_identity(record.name), record))
        for identity, record in batch:
            self._sections.setdefault(identity, []).append(record)

    def get(self, name: str) -> Section | None:
        identity = section_identity(name)
        records = self._sections.get(identity, [])
        if len(records) > 1:
            raise AmbiguousSectionError(
                "Identidad de sección ambigua: no se seleccionó ningún registro del catálogo.",
                details={
                    "requested_name": name,
                    "identity": identity,
                    "record_count": len(records),
                    "records": [record.model_dump(mode="json") for record in records],
                },
            )
        return records[0].model_copy(deep=True) if records else None

    def sheet(self, name: str) -> list[Section]:
        """The shapes of one catalog sheet (a family, e.g. W_IPE_HEA_HEB) whose identity is unique, in catalog order."""
        found = [records[0] for records in self._sections.values()
                 if len(records) == 1 and records[0].source is not None and records[0].source.sheet.strip() == name]
        return [record.model_copy(deep=True) for record in sorted(found, key=lambda r: r.source.row)]   # type: ignore[union-attr]
