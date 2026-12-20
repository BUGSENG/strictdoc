import re
from pathlib import Path
from typing import Dict, List, Pattern, Tuple

from strictdoc.core.format import ExportContext, Format
from strictdoc.formats.sdoc.models.document import SDocDocument
from strictdoc.formats.sdoc.models.node import SDocNode


class ECLFormat(Format):
    def __init__(
        self, requirements_regex: Tuple[Pattern[str], ...] = ()
    ) -> None:
        self.requirements_regex = requirements_regex

    @staticmethod
    def handles() -> List[str]:
        return ["ecl"]

    @staticmethod
    def supported_extensions() -> List[str]:
        return [".ecl"]

    @staticmethod
    def supports_import() -> bool:
        return False

    @staticmethod
    def supports_export() -> bool:
        return True

    @staticmethod
    def supports_read() -> bool:
        return False

    @staticmethod
    def supports_edit() -> bool:
        return False

    @staticmethod
    def supports_grammar() -> bool:
        return False

    def export_complete_tree(self, context: ExportContext, handle: str) -> None:
        assert handle in self.handles(), handle
        traceability_index = context.traceability_index
        document_tree = traceability_index.document_tree
        assert document_tree is not None

        output_dir = Path(context.project_config.output_dir)
        documents_by_output_path: Dict[Path, SDocDocument] = {}
        for document in document_tree.document_list:
            output_path = (
                output_dir / f"{document.meta.document_filename_base}.sdoc.ecl"
            )
            previous_document = documents_by_output_path.get(output_path)
            if previous_document is not None:
                raise ValueError(
                    f"ECL output filename collision for {output_path.name}: "
                    f"{previous_document.meta.input_doc_full_path} and "
                    f"{document.meta.input_doc_full_path}."
                )
            documents_by_output_path[output_path] = document

        output_dir.mkdir(parents=True, exist_ok=True)
        for output_path, document in documents_by_output_path.items():
            requirement_uids: List[str] = []
            document_iterator = traceability_index.get_document_iterator(
                document
            )
            for node, _ in document_iterator.all_content():
                if isinstance(node, SDocNode) and node.is_normative_node():
                    uid = node.reserved_uid
                    if uid and (
                        not self.requirements_regex
                        or any(
                            pattern.match(uid)
                            for pattern in self.requirements_regex
                        )
                    ):
                        requirement_uids.append(uid)

            output = ""
            if requirement_uids:
                description = (
                    f"Automatically extracted from "
                    f"{document.meta.input_doc_full_path}"
                )
                if re.search(r"[\x00-\x20#'\"=\\,{}\[\]():;]", description):
                    description = repr(description)
                requirements = ",\n".join(requirement_uids)
                output = (
                    f"-doc_begin={description}\n\n"
                    f"-requirements_list+=\n{requirements}\n\n"
                    "-doc_end\n"
                )
            output_path.write_text(output, encoding="utf-8")
