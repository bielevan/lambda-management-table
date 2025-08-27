import logging
from typing import Dict


logger = logging.getLogger(__name__)


class Extractor:
    """Class to extract information from event data."""


    def extract_infos_to_drop_partition(event: Dict[str, any]) -> Dict[str, any]:
        """Extract relevant information from the event.

        Event expected to have structure like:
        {
            "params": "[operation]-[table]-[partition1,partition2,partition3,...]-[True/False]"
        }

        [operation]: Operation to perform (e.g., "reproc", "msck", ...).
        [table]: Name of the table.
        [partitions]: Comma-separated list of partition values.
        [drop_files]: Boolean indicating whether to drop associated files.

        Args:
            event (Dict[str, any]): The input event data.

        Returns:
            Dict[str, any]: Extracted information.
        """
        try:
            table = event["params"].split("-")[0].replace("[", "").replace("]", "")
            partitions = event["params"].split("-")[1].replace("[", "").replace("]", "")
            drop_files = event["params"].split("-")[2].replace("[", "").replace("]", "")
            extracted_data = {
                "table": table,
                "partitions_value": partitions.split(","),
                "drop_files": drop_files.lower() == "True"
            }
            logger.info("Extracted data: %s", extracted_data)
            return extracted_data
        except Exception as e:
            logger.error("Error extracting data", e)
            raise e